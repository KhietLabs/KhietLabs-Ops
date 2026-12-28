"""Minimal mTLS control channel. Operational counts only, no remote commands or personal log data."""
from __future__ import annotations
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import hashlib,ipaddress,json,os,re,secrets,socket,ssl,threading,time
from .inputs import check,Invalid,parse_json,identifier
from .store import now,dump
from .teams import request_info
from . import wan

MODES=('local','mfa','readonly','blocked')
COUNT=('pending','gaps','reports','flags','reviewed','users','factors')
DESK=('opened','late','unowned','sources','impaired')
def site(s):
    check(type(s) is str and re.fullmatch('[A-Z][A-Z0-9-]{1,13}',s),'site')
    return s

def tls(server,ca,cert,key,password=None):
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_3
    ctx.verify_mode=ssl.CERT_REQUIRED
    ctx.load_verify_locations(cafile=str(ca))
    ctx.load_cert_chain(str(cert),str(key),password=password)
    if server:ctx.num_tickets=0
    return ctx

def fingerprint(cert):
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(Path(cert).read_text(encoding='ascii'))).hexdigest()

def validate(body):
    check(type(body) is dict and set(body)=={'site','time','seq','version','boot','counts','demo'},'pulse')
    site(body['site'])
    check(type(body['demo']) is bool and type(body['boot']) is str and re.fullmatch('[0-9a-f]{32}',body['boot']),'boot')
    check(all(type(body[k]) is int and 0<=body[k]<2**53 for k in ('time','seq','version')),'pulse')
    check(abs(time.time()-body['time'])<=45,'clock')
    counts=body['counts']
    check(type(counts) is dict and set(counts) in (set(COUNT),set(COUNT+DESK)),'counts')
    check(all(type(v) is int and 0<=v<=100000000 for v in counts.values()),'counts')
    check(counts['reviewed']<=counts['flags'] and counts['factors']<=counts['users'],'counts')

    if 'opened' in counts:
        check(max(counts['unowned'],counts['late'])<=counts['opened'] and counts['impaired']<=counts['sources'],'counts')

def totals(vault,desk=False):
    with vault.session() as db:
        result=dict.fromkeys(COUNT,0)
        result['users']=db.execute('SELECT count(*) FROM member WHERE active=1').fetchone()[0]
        result['factors']=db.execute('SELECT count(*) FROM factor JOIN member USING(name) WHERE active=1').fetchone()[0]
        shift=db.execute("SELECT id FROM shift WHERE family='import' AND parent IS NULL ORDER BY id DESC LIMIT 1").fetchone()
        demo=True
        if shift:
            d=vault.info(db,shift[0])
            result.update(pending=d['pending'],gaps=d.get('gap_ids',d.get('unknown_count',0)))
            demo=bool(d.get('simulated'))
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='auth_runs'").fetchone():
            result['reports']=db.execute('SELECT count(*) FROM auth_runs').fetchone()[0]
            row=db.execute("SELECT id,json_extract(body,'$.flagged') FROM auth_runs ORDER BY id DESC LIMIT 1").fetchone()
            if row:
                result['flags']=row[1]
                result['reviewed']=db.execute('SELECT count(*) FROM auth_reviews WHERE run=?',(row[0],)).fetchone()[0]
        if desk:
            result.update(dict.fromkeys(DESK,0))
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='watch14'").fetchone():
                result['opened'],result['late'],result['unowned']=db.execute(
                    "SELECT count(*),count(CASE WHEN due<=? THEN 1 END),count(CASE WHEN owner='' THEN 1 END) FROM watch14 WHERE due>0",
                    (int(time.time()),)).fetchone()
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='links16'").fetchone():
                result['sources'],result['impaired']=db.execute(
                    "SELECT count(*),count(CASE WHEN enabled=0 OR error<>'' OR seen=0 OR ?-seen>period*2+20 THEN 1 END) FROM links16",
                    (int(time.time()),)).fetchone()
        return result,demo

class Hub:
    def __init__(self,vault,peers,interval=15,lab=False):
        check(type(interval) is int and 1<=interval<=60 and 1<=len(peers)<=64,'fleet_config')
        self.lock=threading.RLock()
        self.interval=interval
        self.lab=lab
        self.vault=vault
        self.states={}
        self.recent={}
        self.history=[]
        self.denied=0
        self.replica=self.mirror=self.recovery=None
        for name,pin in peers.items():
            check(re.fullmatch('[a-f0-9]{64}',pin),'cert_pin')
            self.states[site(name)]=dict(site=name,pin=pin,mode='mfa',version=1)
        check(len(set(peers.values()))==len(peers),'cert_pin')
        if vault:
            with vault.session() as db:
                if db.execute("SELECT 1 FROM sqlite_master WHERE name='fleet_policy'").fetchone():
                    for r in db.execute('SELECT site,version,mode,actor,stamp FROM fleet_policy ORDER BY rowid'):
                        obj=dict(r)
                        if r['site'] in self.states:
                            self.states[r['site']].update(version=r['version'],mode=r['mode'])
                        self.history.append(obj)
            self.history=self.history[-32:]
    def apply_replica(self,updates):
        rows=[dict(site=name,version=v,mode=m,actor='mirror',stamp=now()) for name,v,m in updates]
        if self.vault:
            request_info.set(('fleet.mirror',None,None))
            with self.vault.session(True) as db:
                db.execute('CREATE TABLE IF NOT EXISTS fleet_policy(site TEXT,version INTEGER,mode TEXT,actor TEXT,stamp TEXT,PRIMARY KEY(site,version))')
                db.executemany('INSERT INTO fleet_policy VALUES(:site,:version,:mode,:actor,:stamp)',rows)
        for name,v,m in updates:self.states[name].update(version=v,mode=m)
        self.history=(self.history+rows)[-32:]
    def control(self,name,version,mode,actor):
        check(not self.replica,'standby')
        check(mode in MODES and type(version) is int and site(name) in self.states,'policy')
        with self.lock:
            st=self.states[name]
            check(st['version']==version and st['mode']!=mode,'conflict')
            update=dict(site=name,version=version+1,mode=mode,actor=actor,stamp=now())
            if self.vault:
                request_info.set(('fleet.'+mode,None,name))
                with self.vault.session(True) as db:
                    db.execute('CREATE TABLE IF NOT EXISTS fleet_policy(site TEXT,version INTEGER,mode TEXT,actor TEXT,stamp TEXT,PRIMARY KEY(site,version))')
                    db.execute('INSERT INTO fleet_policy VALUES(:site,:version,:mode,:actor,:stamp)',update)
            st.update(mode=mode,version=version+1)
            self.history=(self.history+[update])[-32:]
            if self.mirror:self.mirror.event.set()
            return dict(version=st['version'])
    def pulse(self,pin,body):
        validate(body)
        with self.lock:
            st=self.states.get(body['site'])
            check(st and st['pin']==pin and st['mode']!='blocked','unauthorized')
            check(body['version']<=st['version'],'older_policy')
            key=(body['site'],body['boot'])
            ts=time.monotonic()
            self.recent={k:v for k,v in self.recent.items() if ts-v[1]<120}
            check(len(self.recent)<1024 and self.recent.get(key,(-1,0))[0]<body['seq'],'replayed')
            self.recent[key]=(body['seq'],ts)
            lease=self.interval*3
            if self.replica:
                lease=max(0,min(lease,int(self.replica.deadline-ts)))
            st.update(heartbeat=ts,observed=now(),counts=body['counts'],demo=body['demo'],
                      monitoring=lease==0,applied=body['version'],samples=st.get('samples',0)+1,
                      trail=(st.get('trail',[])+[body['counts']['pending']])[-24:])
            return dict(version=st['version'],mode=st['mode'],seq=body['seq'],site=body['site'],lease=lease,desk=1)
    def snapshot(self):
        with self.lock:
            out=[]
            for st in self.states.values():
                age=time.monotonic()-st['heartbeat'] if 'heartbeat' in st else None
                health=('blocked' if st['mode']=='blocked' else 'waiting' if age is None else
                        'offline' if age>=3*self.interval else 'late' if age>=2*self.interval else 'online')
                out.append(dict({k:v for k,v in st.items() if k not in ('heartbeat','pin')},
                                age=int(age) if age is not None else None,health=health))
            return dict(kind='hub',lab=self.lab,interval=self.interval,sites=out,history=self.history[::-1],denied=self.denied,
                        ha=(self.replica or self.mirror).report() if self.replica or self.mirror else None)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        try:
            if self.path=='/v1/recovery':
                target=self.server.hub.recovery
                check(target,'recovery')
                self.connection.settimeout(10)
                pin=hashlib.sha256(self.connection.getpeercert(True)).hexdigest()
                self.respond(target.receive(pin,self.headers,self.rfile))
                return
            mirror=self.path=='/v1/mirror' and self.server.hub.replica
            check((mirror or self.path=='/v1/pulse') and self.headers.get('Content-Type')=='application/json','path')
            size=self.headers.get_all('Content-Length',[])
            check(len(size)==1 and size[0].isdigit() and 0<int(size[0])<=(16384 if mirror else 4096) and not self.headers.get('Transfer-Encoding'),'size')
            payload=self.rfile.read(int(size[0]))
            check(len(payload)==int(size[0]),'size')
            pin=hashlib.sha256(self.connection.getpeercert(True)).hexdigest()
            packet=(mirror.accept if mirror else self.server.hub.pulse)(pin,parse_json(payload.decode('utf8')))
            self.respond(packet)
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
            with self.server.hub.lock:self.server.hub.denied+=1
            self.send_error(403)
    def respond(self,packet):
        text=dump(packet).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(text)))
        self.end_headers()
        self.wfile.write(text)
    def handle(self):
        try:super().handle()
        except (OSError,ssl.SSLError):pass

class Listener(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,hub,addr,context):
        self.hub,self.context=hub,context
        ip=ipaddress.ip_address(addr[0])
        check(ip.version==4 and not ip.is_unspecified and not ip.is_multicast and (ip.is_loopback or ip.is_private or ip in ipaddress.ip_network('100.64.0.0/10')),'bind')
        self.limit=threading.BoundedSemaphore(16)
        super().__init__(addr,Handler)
        self.worker=threading.Thread(target=self.serve_forever,daemon=True)
        self.worker.start()
    def process_request(self,request,address):
        if not self.limit.acquire(False):
            self.shutdown_request(request)
            return
        super().process_request(request,address)
    def process_request_thread(self,request,address):
        try:
            request.settimeout(4)
            with self.context.wrap_socket(request,server_side=True) as secure:
                self.finish_request(secure,address)
        except (OSError,ssl.SSLError):pass
        finally:
            self.shutdown_request(request)
            self.limit.release()
    def stop(self):
        self.shutdown()
        self.server_close()
        self.worker.join(3)

class Agent:
    def __init__(self,name,host,port,context,interval,vault=None):
        check(type(interval) is int and 1<=interval<=60,'interval')
        self.name=site(name)
        self.host,self.port,self.context=host,port,context
        self.routes=wan.Routes((host,port,None))
        self.interval=interval
        self.lock=threading.RLock()
        self.halt=threading.Event()
        self.vault=vault
        self.desk=False
        self.seq=0
        self.boot=secrets.token_hex(16)
        self.mode='readonly'
        self.version=0
        self.until=0
        self.error=''
        if vault:
            with vault.session(True) as db:
                db.execute('CREATE TABLE IF NOT EXISTS managed(name TEXT PRIMARY KEY,version INTEGER,mode TEXT)')
                row=db.execute('SELECT * FROM managed').fetchone()
                if row:
                    check(row[0]==name,'managed_site')
                    self.version,self.mode=row[1],row[2]
                else:db.execute("INSERT INTO managed VALUES(?,0,'readonly')",(name,))
    def sync(self,counts,demo=False):
        self.seq+=1
        body=dict(site=self.name,boot=self.boot,time=int(time.time()),counts=counts,demo=demo,seq=self.seq,version=self.version)
        try:data,started=self.routes.request(self,body)
        except Exception:
            self.desk=False
            raise
        self.desk=data.get('desk')==1
        version,mode=data['version'],data['mode']
        if data['lease']==0:
            with self.lock:self.until,self.error=0,'monitor'
            return False
        if self.vault and version!=self.version:
            # Suspend the old grant immediately, including during a failed persistence attempt.
            with self.lock:self.until=0
            request_info.set(('central.'+mode,None,self.name))
            with self.vault.lock:
                with self.vault.session(True) as db:db.execute('UPDATE managed SET version=?,mode=?',(version,mode))
                with self.lock:
                    self.version,self.mode,self.until,self.error=version,mode,started+data['lease'],''
            return True
        with self.lock:
            self.version,self.mode,self.until,self.error=version,mode,started+data['lease'],''
        return True
    def snapshot(self):
        with self.lock:
            current=self.until>time.monotonic()
            return dict(kind='agent',site=self.name,version=self.version,mode=self.mode if current else 'readonly',
                        health='online' if current else 'offline',error=self.error,interval=self.interval,wan=self.routes.report(),
                        remaining=max(0,int(self.until-time.monotonic())))
    def start(self):
        def loop():
            while not self.halt.is_set():
                try:self.sync(*totals(self.vault,self.desk))
                except Exception:
                    with self.lock:self.error=self.routes.reason or 'unavailable'
                self.halt.wait(self.interval*(.95+secrets.randbelow(51)/1000))
        self.worker=threading.Thread(target=loop,daemon=True)
        self.worker.start()
    def stop(self):
        self.halt.set()
        self.worker.join(12)

class Network:
    def __init__(self):
        self.team=None
        self.lab=False
        self.node=None
        self.listener=None
        self.children=[]
        self.certificate=None
        self.recovery=None
    def permitted(self,user):
        return bool(self.lab or user and user['team']==self.team and user['role'] in ('admin','lead') and user.get('mfa'))
    def preview(self,user):
        if not self.node:return dict(kind='inactive')
        if not self.permitted(user):return dict(kind='locked')
        return dict(**self.node.snapshot(),certificate=self.certificate,canEdit=bool((self.lab or user['role']=='admin') and not getattr(self.node,'replica',None)))
    def policy(self,user,name,version,mode):
        check(self.permitted(user) and isinstance(self.node,Hub) and (self.lab or user['role']=='admin'),'role')
        return self.node.control(name,version,mode,'lab' if self.lab else user['name'])
    def configure(self,path,teams,passwords=None):
        cfg=parse_json(path.read_text(encoding='utf-8-sig'))
        self.team=cfg['team']
        vault=teams.vault(self.team)
        addr,port=cfg['host'],cfg['port']
        interval=cfg.get('interval',15)
        check(type(port) is int and 1<=port<=65535,'port')
        hub=cfg['role'] in ('hub','standby')
        if getattr(teams,'office',None):check(self.team==teams.office.team,'team_scope')
        check(hub or cfg['role']=='agent','role')
        ca,cert,key=[path.parent/cfg[k] for k in ('ca','cert','key')]
        if getattr(teams,'office',None):
            from .preflight import inspect
            self.certificate=inspect(path,cfg,passwords)
        ctx=tls(hub,ca,cert,key,passwords[0] if passwords else os.environ.pop('KL_TLS_PASSWORD',None))
        if hub:
            check(not vault.managed(),'managed_site')
            self.node=Hub(vault,cfg['peers'],interval)
            self.node.recovery=self.recovery
            if cfg['role']=='standby':
                check('mirror' not in cfg,'fixed_role')
                wan.Replica(self.node,cfg['mirror_pin'])
            else:
                wan.bind(self.node,'primary')
                if 'mirror' in cfg:
                    link=cfg['mirror']
                    client=tls(False,ca,path.parent/link['cert'],path.parent/link['key'],passwords[1] if passwords else os.environ.pop('KL_MIRROR_PASSWORD',None))
                    wan.Mirror(self.node,wan.endpoint(link),client)
            self.listener=Listener(self.node,(addr,port),ctx)
            if self.node.mirror:self.node.mirror.thread.start()
        else:
            self.node=Agent(cfg['site'],addr,port,ctx,interval,vault)
            if 'standby' in cfg or 'pin' in cfg:
                main=wan.endpoint(cfg)
                reserve=wan.endpoint(cfg['standby']) if 'standby' in cfg else None
                check(not reserve or main[:2]!=reserve[:2] and main[2]!=reserve[2],'distinct_route')
                self.node.routes=wan.Routes(main,reserve,cfg.get('timeout',min(4,interval)))
            self.node.start()
    def restriction(self,who,vault):
        if who['team']==self.team and isinstance(self.node,Agent):
            return self.node.snapshot()['mode']
        return 'readonly' if vault.managed() else 'local'
    def stop(self):
        if self.recovery:self.recovery.stop()
        if self.listener:self.listener.stop()
        if isinstance(self.node,Hub) and self.node.mirror:self.node.mirror.stop()
        if isinstance(self.node,Agent):self.node.stop()
        for child in self.children:
            if child.stdin:child.stdin.close()
            try:child.wait(4)
            except Exception:child.terminate()
