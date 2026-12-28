"""Opt-in off-host recovery copies over the pinned mirror channel, independent of policy sync."""
from __future__ import annotations
import hashlib
import hmac
import os
import secrets
import threading
import time
from . import wan,business
from .inputs import check,Invalid,parse_json
from .teams import protect,derive,viewer,request_info
from .store import now

CAP=64*1024*1024
QUOTA=2*1024**3


def atomic(path,data):
    pending=path.with_name(secrets.token_hex(16)+'.part')
    with pending.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    for delay in (0,.015,.03,.06,.12,.24,.48):
        if delay:time.sleep(delay)
        try:
            os.replace(pending,path)
            return
        except PermissionError:
            if delay==.48:raise


class Recovery:
    def __init__(self,office,network):
        self.office=office
        self.network=network
        self.folder=office.root/'recovery-inbox'
        self.settings=office.root/'continuity11.klo'
        self.state=dict(send=False,receive=False,passphrase=None,latest=None,verified=None,digest=None,raw=None)
        if self.settings.exists():
            self.state=parse_json(protect(self.settings.read_bytes(),True).decode())
        self.lock=threading.Lock()
        self.challenge=threading.Lock()
        self.fails=[]
        self.error=None
        self.stop_signal=threading.Event()
        self.worker=None

    def authorize(self,password,action):
        check(self.challenge.acquire(False),'analysis_busy')
        try:
            actor=viewer.get()
            check(actor and actor['role']=='admin' and actor.get('mfa') and actor['team']==self.office.team,'role')
            tick=time.monotonic()
            self.fails=[x for x in self.fails if tick-x<60]
            check(len(self.fails)<5,'rate_limited')
            self.fails.append(tick)
            request_info.set((action,None,None))
            v=self.office.teams.open[self.office.team]
            with v.session(True) as db:
                row=db.execute('SELECT salt,digest FROM member WHERE name=? AND active=1',(actor['name'],)).fetchone()
                check(row and hmac.compare_digest(row[1],derive(password,row[0])),'reauth')
            self.fails.pop()
        finally:self.challenge.release()

    def update(self,**fields):
        revised=dict(self.state,**fields)
        atomic(self.settings,protect(business.canonical(revised)))
        self.state=revised

    def role(self):
        node=self.network.node
        if getattr(node,'mirror',None):return 'primary'
        if getattr(node,'replica',None):return 'standby'
        return 'single'

    def binding(self):
        node=self.network.node
        if self.role()=='primary':return [node.mirror.group,node.mirror.route[2]]
        if self.role()=='standby':return [node.replica.group,node.replica.identity]
        return None

    def enabled(self,field):
        return self.state[field] and bool(self.binding()) and self.state.get('binding')==self.binding()

    def latest_file(self):
        if self.folder.is_dir():
            return max(self.folder.glob('*.klb'),key=lambda x:x.name,default=None)
        return None

    def status(self):
        st=self.state
        role=self.role()
        last=self.latest_file() if role=='standby' else None
        return dict(role=role,send=self.enabled('send'),receive=self.enabled('receive'),busy=self.lock.locked(),
                    last=st['latest'],verified=st['verified'] if last and last.stem.endswith(st['digest'] or '!') else None,
                    size=last.stat().st_size if last else None,filename=last.name if last else None,
                    error=self.error,installed=(self.office.root/'link11').exists(),
                    legacy=(self.office.root/'fleet.json').exists(),interval=st.get('interval',900))

    def configure(self,action,phrase,interval=900):
        check(self.lock.acquire(False),'analysis_busy')
        try:
            role=self.role()
            if action=='interval':
                check(role=='primary' and interval in (60,300,900),'primary_only')
                self.update(interval=interval)
            elif action=='receive':
                check(role=='standby','standby_only')
                self.update(receive=True,binding=self.binding())
            elif action=='enable':
                check(role=='primary' and not self.enabled('send'),'primary_only')
                check(16<=len(phrase)<=256 and len(phrase.strip())>=16,'backup_password')
                self.update(send=True,passphrase=phrase,raw=None,binding=self.binding())
            elif action=='pause':
                self.update(send=False,receive=False,passphrase=None,raw=None)
            elif action=='verify':
                last=self.latest_file()
                check(role=='standby' and last and last.stat().st_size<=CAP,'no_backup')
                content=last.read_bytes()
                digest=hashlib.sha256(content).hexdigest()
                check(last.stem.endswith(digest),'snapshot')
                raw=business.unseal(content,phrase)
                business.sanity(raw,self.office.team,self.office.base)
                self.update(verified=now(),digest=digest)
            elif action!='copy':raise Invalid('action')
            self.error=None
        finally:self.lock.release()
        if action in ('enable','copy'):self.send(True)
        return self.status()

    def receive(self,peer,headers,stream):
        node=self.network.node
        check(self.role()=='standby' and self.enabled('receive') and node.replica.identity==peer,'unauthorized')
        check(headers.get_all('Content-Type')==['application/octet-stream'] and not headers.get_all('Transfer-Encoding'),'type')
        lengths=headers.get_all('Content-Length',[])
        check(len(lengths)==1 and lengths[0].isdigit() and 60<int(lengths[0])<=CAP,'size')
        check(headers.get_all('X-KL-Group')==[node.replica.group],'mirror')
        stamps=headers.get_all('X-KL-Time',[])
        check(len(stamps)==1 and stamps[0].isdigit() and abs(time.time()-int(stamps[0]))<=30,'clock')
        check(self.lock.acquire(False),'analysis_busy')
        try:
            check(self.enabled('receive'),'unauthorized')
            self.folder.mkdir(exist_ok=True)
            size=int(lengths[0])
            used=sum(p.stat().st_size for p in self.folder.iterdir() if p.is_file())
            check(used+size<=QUOTA,'backup_quota')
            deadline=time.monotonic()+60
            payload=bytearray()
            while len(payload)<size:
                buf=stream.read(min(size-len(payload),65536))
                check(buf and time.monotonic()<deadline,'transfer')
                payload.extend(buf)
            digest=hashlib.sha256(payload).hexdigest()
            check(payload[:4]==b'KLB9' and headers.get_all('X-KL-SHA256')==[digest],'snapshot')
            if not any(self.folder.glob('*-'+digest+'.klb')):
                target=self.folder/(str(time.time_ns())+'-'+digest+'.klb')
                atomic(target,payload)
                check(hashlib.sha256(target.read_bytes()).hexdigest()==digest,'snapshot')
                self.update(latest=now(),digest=digest,verified=None)
            self.error=None
            return dict(digest=digest,size=size)
        except (Invalid,OSError):
            self.error='receive'
            raise
        finally:self.lock.release()

    def send(self,manual=False):
        check(self.lock.acquire(False),'analysis_busy')
        try:
            check(self.role()=='primary' and self.enabled('send'),'disabled')
            link=self.network.node.mirror
            check(link.report()['ready'],'mirror_pending')
            v=self.office.teams.open[self.office.team]
            with v.lock:blob=v.path.read_bytes()
            checksum=hashlib.sha256(blob).hexdigest()
            if not manual and checksum==self.state['raw']:return
            raw=business.decode_database(blob)
            check(len(raw)<CAP-128,'backup_size')
            business.sanity(raw,self.office.team,self.office.base)
            data=business.seal(raw,self.state['passphrase'])
            digest=hashlib.sha256(data).hexdigest()
            headers={'Content-Type':'application/octet-stream','X-KL-Group':link.group,
                     'X-KL-Time':str(int(time.time())),'X-KL-SHA256':digest}
            result=wan.exchange(link.route,link.context,'/v1/recovery',data,60,headers)
            check(result==dict(digest=digest,size=len(data)),'snapshot')
            self.update(latest=now(),digest=digest,raw=checksum)
            self.error=None
        except Exception:
            self.error='transfer'
            raise Invalid('replica_failed') from None
        finally:self.lock.release()

    def start(self):
        def loop():
            tick=time.monotonic()-880
            retry=0
            while not self.stop_signal.wait(3):
                now=time.monotonic()
                if now-tick<self.state.get('interval',900) or now<retry:continue
                if self.role()=='primary' and self.enabled('send'):
                    try:
                        self.send()
                        tick=time.monotonic()
                    except Exception:retry=time.monotonic()+min(90,self.state.get('interval',900))
        self.worker=threading.Thread(target=loop,daemon=True)
        self.worker.start()

    def stop(self):
        self.stop_signal.set()
        if self.worker:self.worker.join(3)
