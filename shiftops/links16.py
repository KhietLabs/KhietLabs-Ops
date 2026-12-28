"""Member-authorized polling. Credentials never enter a portable vault or an HTTP response."""
import json,re,os,secrets,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import reader16,import15,watch14
from .inputs import check,Invalid
from .teams import viewer,request_info,write_policy,protect
from .store import dump

def exists(db):
    return db.execute("SELECT 1 FROM sqlite_master WHERE name='links16'").fetchone()

def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS links16(
        id TEXT PRIMARY KEY,site TEXT,kind TEXT,url TEXT,period INTEGER,owner TEXT,enabled INTEGER,
        rev INTEGER,seen INTEGER DEFAULT 0,attempt INTEGER DEFAULT 0,latency INTEGER DEFAULT 0,
        received INTEGER DEFAULT 0,changes INTEGER DEFAULT 0,error TEXT DEFAULT '',fails INTEGER DEFAULT 0,
        credential TEXT, UNIQUE(site,kind))""")
    db.execute("""CREATE TABLE IF NOT EXISTS readings16(
        seq INTEGER PRIMARY KEY,source TEXT,stamp INTEGER,latency INTEGER,total INTEGER,changes INTEGER,error TEXT)""")
    columns={r[1] for r in db.execute("PRAGMA table_info(links16)")}
    for field in ('pages','backlog'):
        if field not in columns:db.execute(f'ALTER TABLE links16 ADD COLUMN {field} INTEGER DEFAULT 0')
    db.execute('CREATE INDEX IF NOT EXISTS readings16_source ON readings16(source,seq)')

def fault(e):
    allowed={'source_timeout','source_offline','source_http','source_incomplete','source_denied','source_limit','source_tls',
        'source_rpc','source_size','source_format','source_clock','source_ca','source_address','source_auth',
        'watch_collision','source_local','central_readonly','license_expired','session_expired','conflict','source_busy'}
    return str(e) if isinstance(e,Invalid) and str(e) in allowed else 'source_format'

def public(db,admin):
    if not exists(db):return []
    items=[]
    for x in db.execute('SELECT * FROM links16 ORDER BY site,kind'):
        obj={k:x[k] for k in x.keys() if k not in ('credential','url','owner')}
        if admin:obj.update(url=x['url'],owner=x['owner'])
        obj['recent']=[dict(r) for r in db.execute("""SELECT stamp,latency,total,changes,error FROM readings16
            WHERE source=? ORDER BY seq DESC LIMIT 12""",(x['id'],))]
        items.append(obj)
    return items

class Poller:
    def __init__(self,office,network,teams):
        self.office,self.network,self.teams=office,network,teams
        self.stop_event=threading.Event()
        self.lock=threading.Lock()
        self.running=set()
        self.cooldown={}
        self.blocked={}
        self.thread=None
        self.pool=ThreadPoolExecutor(max_workers=3,thread_name_prefix='site16')
        self.credentials=Path(office.root)/'sources16'

    def vault(self):
        return self.teams.open[self.office.team]

    def check(self,who):
        check(who and who['role']=='admin' and who.get('mfa') and who['team']==self.office.team,'role')
        check(not self.office.expired(),'license_expired')
        check(self.network.restriction(who,self.vault())!='readonly','central_readonly')

    def view(self):
        who=viewer.get()
        check(who and who['team']==self.office.team and who.get('mfa'),'role')
        with self.vault().session() as db:items=public(db,who['role']=='admin' and not who.get('shared'))
        now=int(time.time())
        with self.lock:
            for x in items:
                if x['enabled'] and x['id'] in self.blocked:x['error']=self.blocked[x['id']]
                x['running']=x['id'] in self.running
                x['next']=max(self.cooldown.get(x['id'],0),self.due(x)) if x['enabled'] else 0
                x['status']='paused' if not x['enabled'] else ('error' if x['error'] else
                    'catchup' if x.get('backlog') else 'stale' if not x['seen'] or now-x['seen']>x['period']*2+20 else 'online')
        return dict(now=now,items=items)

    @staticmethod
    def due(x):
        if x.get('backlog') and not x['fails']:return x['attempt']+8
        return x['attempt']+min(x['period']*2**min(x['fails'],4),max(x['period'],900))

    def configure(self,d):
        who=viewer.get()
        self.check(who)
        site=import15.text(d.site,44).upper()
        check(re.fullmatch('[A-Z0-9][A-Z0-9._-]{0,31}',site),'watch_site')
        profile=dict(kind=d.kind,site=site,url=d.url,user=d.user,secret=d.secret,ca=d.ca)
        with self.vault().session() as db:
            prev=db.execute('SELECT * FROM links16 WHERE kind=? AND site=?',(d.kind,site)).fetchone() if exists(db) else None
            check((not prev and d.rev==0) or (prev and d.rev==prev['rev'] and d.url==prev['url']),'conflict')
        start=time.perf_counter()
        try:records,now=reader16.read(profile,prev['seen'] if prev else 0)
        except Exception as e:raise Invalid(fault(e)) from None
        elapsed=round((time.perf_counter()-start)*1000)
        request_info.set(('source16.configure',None,site))
        with self.vault().session(d.save) as db:
            old=db.execute('SELECT * FROM links16 WHERE kind=? AND site=?',(d.kind,site)).fetchone() if exists(db) else None
            check(not old or (old['url']==d.url and old['rev']==d.rev),'conflict')
            check((old and prev and old["seen"]==prev["seen"]) or (not old and d.rev==0),'conflict')
            _,preview,counts,plan=import15.prepare(db,d.kind,site,records)
            result=dict(site=site,received=len(records),**counts,saved=d.save,preview=preview[:5],pages=getattr(records,'pages',1),backlog=bool(getattr(records,'more',False)))
            if not d.save:return result
            self.check(who)
            schema(db)
            check(old or db.execute('SELECT count(*) FROM links16').fetchone()[0]<24,'source_capacity')
            sid=old['id'] if old else secrets.token_hex(12)
            credential=secrets.token_hex(16)
            self.credentials.mkdir(exist_ok=True)
            check(not self.credentials.is_symlink() and self.credentials.resolve().parent==self.office.root.resolve(),'source_local')
            blob=protect(dump(dict(**profile,id=sid,team=self.office.team)).encode())
            with (self.credentials/(credential+'.klo')).open('xb') as f:
                f.write(blob)
                f.flush()
                os.fsync(f.fileno())
            # A changed endpoint needs a separate station code. No credentials are forwarded to it.
            db.execute("""INSERT INTO links16(id,site,kind,url,period,owner,enabled,rev,credential)
                VALUES(?,?,?,?,?,?,1,1,?) ON CONFLICT(site,kind) DO UPDATE SET
                credential=excluded.credential,owner=excluded.owner,period=excluded.period,
                enabled=1,rev=rev+1,error='',fails=0""",(sid,site,d.kind,d.url,d.period,who['name'],credential))
            import15.commit(db,plan,site,who['name'])
            self.record(db,sid,now,elapsed,len(records),counts['add']+counts['archive']+counts['recover'],'',records)
            result.update(id=sid,ms=elapsed)
        with self.lock:self.blocked.pop(sid,None)
        if old:self.forget(old['credential'])
        return result

    def record(self,db,sid,now,elapsed,total,changes,error,records):
        schema(db)
        attempted=int(time.time())
        if not error:
            db.execute('UPDATE links16 SET pages=?,backlog=? WHERE id=?',
                       (getattr(records,'pages',1),int(getattr(records,'more',False)),sid))
        db.execute("""UPDATE links16 SET attempt=?,seen=CASE WHEN ?='' THEN ? ELSE seen END,
          latency=?,received=?,changes=?,error=?,fails=CASE WHEN ?='' THEN 0 ELSE fails+1 END
          WHERE id=?""",(attempted,error,now,elapsed,total,changes,error,error,sid))
        db.execute('INSERT INTO readings16(source,stamp,latency,total,changes,error) VALUES(?,?,?,?,?,?)',
                   (sid,attempted,elapsed,total,changes,error))
        db.execute("""DELETE FROM readings16 WHERE source=? AND seq < (
            SELECT seq FROM readings16 WHERE source=? ORDER BY seq DESC LIMIT 1 OFFSET 287)""",(sid,sid))

    def one(self,db,sid,rev):
        check(exists(db),'conflict')
        x=db.execute('SELECT * FROM links16 WHERE id=?',(sid,)).fetchone()
        check(x and x['rev']==rev,'conflict')
        return dict(x)

    def control(self,d):
        who=viewer.get()
        self.check(who)
        if d.action=='pull':
            with self.lock:
                check(d.id not in self.running and len(self.running)<3,'source_busy')
                self.running.add(d.id)
            return self.pull(d.id,d.rev)
        request_info.set(('source16.'+d.action,None,d.id))
        with self.vault().session(True) as db:
            old=self.one(db,d.id,d.rev)
            check(old['credential'],'source_local')
            if d.action=='revoke':
                db.execute("UPDATE links16 SET enabled=0,rev=rev+1,credential='',error='source_local' WHERE id=?",(d.id,))
            else:
                db.execute("UPDATE links16 SET enabled=?,rev=rev+1 WHERE id=?",(int(d.action=='resume'),d.id))
        if d.action=='revoke':
            # Replace the local secret with an encrypted tombstone only on explicit disconnection.
            self.forget(old['credential'])
        return dict(ok=True)

    def path(self,credential):
        check(re.fullmatch('[a-f0-9]{32}',credential),'source_local')
        path=self.credentials/(credential+'.klo')
        check(not path.is_symlink() and path.resolve().parent.parent==self.office.root.resolve(),'source_local')
        return path

    def forget(self,credential):
        if not credential:return
        path=self.path(credential)
        if path.is_file():
            tmp=path.with_name(secrets.token_hex(12)+'.tmp')
            tmp.write_bytes(protect(b'{}'))
            os.replace(tmp,path)

    def profile(self,row):
        try:
            p=json.loads(protect(self.path(row['credential']).read_bytes(),True))
            check(p['team']==self.office.team and all(p[k]==row[k] for k in ('id','kind','url','site')),'source_local')
            return p
        except Exception:raise Invalid('source_local') from None

    def pull(self,sid,rev,background=False):
        token=actor=guard=None
        try:
            with self.vault().session() as db:r=self.one(db,sid,rev)
            check(r['enabled'],'conflict')
            if background:
                who=dict(team=self.office.team,name=r['owner'],role='admin',mfa=True)
                actor=viewer.set(who)
                guard=write_policy.set(lambda:self.check(who))
            else:who=viewer.get()
            self.check(who)
            with self.vault().session() as db:
                self.one(db,sid,rev)
                check(db.execute('SELECT 1 FROM factor WHERE name=? AND length(recovery)>0',(who['name'],)).fetchone(),'mfa_policy')
            start=time.perf_counter()
            error=''
            now=int(time.time())
            rows=[]
            try:
                rows,now=reader16.read(self.profile(r),r['seen'])
            except Exception as exc:error=fault(exc)
            elapsed=round((time.perf_counter()-start)*1000)
            token=request_info.set(('source16.auto' if background else 'source16.pull',None,sid))
            with self.vault().session(True) as db:
                self.check(who)
                check(db.execute('SELECT 1 FROM factor WHERE name=? AND length(recovery)>0',(who['name'],)).fetchone(),'mfa_policy')
                current=self.one(db,sid,rev)
                check(current['enabled'] and current['seen']==r['seen'],'conflict')
                changes=0
                if not error:
                    try:_,_,counts,plan=import15.prepare(db,r['kind'],r['site'],rows)
                    except Invalid as exc:error=fault(exc)
                    if not error:
                        changes=counts['add']+counts['recover']+counts['archive']
                        if changes:import15.commit(db,plan,r['site'],who['name'])
                self.record(db,sid,now,elapsed,len(rows),changes,error,rows)
            with self.lock:self.blocked.pop(sid,None)
            return dict(ok=not error,issue=error,received=len(rows),changes=changes,ms=elapsed)
        finally:
            if actor is not None:viewer.reset(actor)
            if guard is not None:write_policy.reset(guard)
            if token is not None:request_info.reset(token)
            with self.lock:self.running.discard(sid)

    def scheduled(self,sid,rev):
        try:self.pull(sid,rev,True)
        except Exception as e:
            # A non-writable vault must not be modified solely to persist a failed check.
            if isinstance(e,Invalid) and str(e)=='conflict':return
            with self.lock:
                self.blocked[sid]='source_policy' if isinstance(e,Invalid) else 'source_storage'
                self.cooldown[sid]=int(time.time())+60

    def tick(self):
        if not self.office.ready or self.office.expired():return
        with self.vault().session() as db:
            if not exists(db):return
            rows=[dict(x) for x in db.execute('SELECT * FROM links16 WHERE enabled=1 ORDER BY attempt')]
        now=int(time.time())
        with self.lock:
            for r in rows:
                sid=r['id']
                if len(self.running)>=3 or self.stop_event.is_set():break
                if sid in self.running or max(self.cooldown.get(sid,0),self.due(r))>now:continue
                self.running.add(sid)
                self.cooldown[sid]=now+8
                self.pool.submit(self.scheduled,sid,r['rev'])

    def start(self):
        def loop():
            while not self.stop_event.wait(4):
                try:self.tick()
                except Exception:continue
        self.thread=threading.Thread(target=loop,daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:self.thread.join(5)
        self.pool.shutdown(wait=True,cancel_futures=True)
