"""On-premises deployment. No cloud, no pre-provisioned accounts, no sample workspace."""
from __future__ import annotations
from datetime import datetime, timezone, date
from pathlib import Path
import hashlib, re, secrets, threading, json, sqlite3, time, os
from nacl.signing import VerifyKey
from .inputs import check, parse_json, Invalid
from .teams import decode_database, encode_database
from .store import now

def canonical(data):
    return json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()

def validate(doc):
    check(type(doc) is dict and set(doc)=={'customer','team','seats','expires','serial','edition'},'license')
    check(type(doc['seats']) is int and 1<=doc['seats']<=10000,'seats')
    check(doc['edition'] in ('internal','business'),'edition')
    check(re.fullmatch('[a-z0-9][-a-z0-9]{1,39}',doc['team']),'team_id')
    check(re.fullmatch('[a-f0-9]{32}',doc['serial']),'serial')
    check(type(doc['customer']) is str and doc['customer'].isprintable() and 1<=len(doc['customer'].strip())<=80,'customer')
    if doc['expires']:check(date.fromisoformat(doc['expires']).isoformat()==doc['expires'],'expiry')
    else:check(doc['expires'] is None,'expiry')
    return doc

def entitlement(path):
    if path.name=='customer19.klo':
        from .customer19 import grant as customer_grant
        try:return customer_grant(path)
        except Exception:raise Invalid('license_invalid') from None
    if path.name=='license13.klo':
        from .online13 import grant
        try:return grant(path)
        except Exception:raise Invalid('license_invalid') from None
    from .publisher import PUBLIC
    try:
        check(path.stat().st_size<=4096,'license')
        obj=parse_json(path.read_text(encoding='utf-8-sig'))
        check(set(obj)=={'grant','signature'},'license')
        VerifyKey(bytes.fromhex(PUBLIC)).verify(canonical(obj['grant']),bytes.fromhex(obj['signature']))
        return validate(obj['grant'])
    except Exception:raise Invalid('license_invalid') from None

def sanity(raw,team,base=None):
    conn=sqlite3.connect(':memory:')
    try:
        conn.deserialize(raw)
        conn.execute('PRAGMA trusted_schema=OFF')
        conn.execute('PRAGMA query_only=ON')
        check(conn.execute('PRAGMA quick_check').fetchall()==[('ok',)],'snapshot')
        check(conn.execute('PRAGMA user_version').fetchone()[0]==4,'snapshot_version')
        check(conn.execute('SELECT team FROM business_install').fetchall()==[(team,)],'tenant')
        check(conn.execute("SELECT count(*) FROM member WHERE active AND role='admin'").fetchone()[0]>0,'admin')
        count=conn.execute('SELECT count(*) FROM member WHERE active').fetchone()[0]
        if base:
            from .billing import effective
            check(count<=effective(conn,base)['seats'],'seats')
        return count
    finally:conn.close()

def seal(raw,password):
    from nacl import secret, pwhash
    check(type(password) is str and 16<=len(password)<=256,'backup_password')
    salt=secrets.token_bytes(pwhash.argon2id.SALTBYTES)
    key=pwhash.argon2id.kdf(secret.SecretBox.KEY_SIZE,password.encode(),salt,
        opslimit=pwhash.argon2id.OPSLIMIT_INTERACTIVE,memlimit=pwhash.argon2id.MEMLIMIT_INTERACTIVE)
    return b'KLB9'+salt+bytes(secret.SecretBox(key).encrypt(raw))

def unseal(blob,password):
    from nacl import secret,pwhash
    check(blob.startswith(b'KLB9') and len(blob)>60 and 16<=len(password)<=256,'backup')
    i=4+pwhash.argon2id.SALTBYTES
    key=pwhash.argon2id.kdf(secret.SecretBox.KEY_SIZE,password.encode(),blob[4:i],
        opslimit=pwhash.argon2id.OPSLIMIT_INTERACTIVE,memlimit=pwhash.argon2id.MEMLIMIT_INTERACTIVE)
    try:return secret.SecretBox(key).decrypt(blob[i:])
    except Exception:raise Invalid('backup') from None

def restore(src,root,grant,password=None):
    """Offline restore to a NEW location only, validate before writing any output."""
    check(not root.exists() and src.is_file() and src.stat().st_size<=512*1024*1024,'destination')
    blob=src.read_bytes()
    raw=unseal(blob,password) if password is not None else decode_database(blob)
    sanity(raw,grant['team'],grant)
    target=root/'business.db.teams'/('team-'+grant['team']+'.klo')
    encrypted=encode_database(raw)
    check(decode_database(encrypted)==raw,'restore')
    root.mkdir(parents=True,exist_ok=False)
    target.parent.mkdir()
    with target.open('xb') as f:
        f.write(encrypted)
        f.flush()
        os.fsync(f.fileno())
    sanity(decode_database(target.read_bytes()),grant['team'])
    return target

class Office:
    def __init__(self,license_file,store):
        self.license_file=license_file
        self.base=self.grant=entitlement(license_file)
        self.team=self.grant['team']
        self.root=store.parent
        self.path=self.root/(store.name+'.teams')/('team-'+self.team+'.klo')
        self.ready=self.path.exists()
        self.code=secrets.token_hex(32) if not self.ready else None
        self.lock=threading.RLock()
        self.snap_lock=threading.Lock()
        self.halt=threading.Event()
        self.fault=False
        self.folder=self.root/'snapshots'/self.team
        self.latest=None
        self.link=None
        self.url=None
        self.worker=None
        self.last_hash=None
        self.started=time.monotonic()
        self.instance=None
    def lock_installation(self):
        import msvcrt
        self.instance=(self.root/'office.lck').open('a+b')
        try:msvcrt.locking(self.instance.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            self.instance.close()
            raise SystemExit('Business workspace already running or locked.') from None
    def attach(self,teams):
        self.teams=teams
        if self.ready:
            v=teams.vault(self.team)
            from .billing import effective
            sanity(v.conn.serialize(),self.team,self.grant)
            self.grant=effective(v.conn,self.grant)
            prior=sorted(self.folder.glob('*.klo')) if self.folder.exists() else []
            if prior:self.latest=datetime.fromtimestamp(prior[-1].stat().st_mtime,timezone.utc).isoformat()
    def expired(self):
        return bool(self.grant['expires'] and datetime.now(timezone.utc).date().isoformat()>self.grant['expires'])
    def link_to(self,url):
        with self.lock:
            self.url=url
            self.link=self.root/'MO-KHIETLABS.html'
            dest=url+('/#activate-'+self.code if self.code else '/')
            html=('<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="referrer" content="no-referrer">'
                '<meta http-equiv="refresh" content="0;url='+dest+'"><title>KhietLabs Ops</title>'
                '<a href="'+dest+'">Mở KhietLabs Ops</a></html>')
            self.link.write_text(html,encoding='utf8')
            return dest
    def activate(self,fields):
        with self.lock:
            key=fields.pop('activation')
            check(not self.ready and not self.expired() and self.code is not None and key.isascii() and
                  secrets.compare_digest(self.code,key),'activation')
            check(fields['team']==self.team,'team_scope')
            result=self.teams.login(**fields)
            self.ready=True
            self.code=None
            if self.url:self.link_to(self.url)
            return result
    def snapshot(self,manual=False):
        check(self.ready,'setup')
        with self.snap_lock:
            v=self.teams.vault(self.team)
            with v.lock:
                blob=v.path.read_bytes()
            digest=hashlib.sha256(blob).hexdigest()
            if self.last_hash==digest and not manual and any(self.folder.glob('*-'+digest[:12]+'.klo')):return
            sanity(decode_database(blob),self.team)
            self.folder.mkdir(exist_ok=True,parents=True)
            if not manual:
                used=sum(f.stat().st_size for f in self.folder.glob('*.klo'))
                check(used+len(blob)<=2*1024**3,'backup_quota')
            name=str(time.time_ns())+'-'+digest[:12]
            target=self.folder/(name+'.klo')
            tmp=target.with_suffix('.part')
            with tmp.open('xb') as f:
                f.write(blob)
                f.flush()
                os.fsync(f.fileno())
            check(tmp.read_bytes()==blob,'snapshot')
            os.replace(tmp,target)
            self.latest=now()
            self.last_hash=digest
            self.fault=False
            return dict(stamp=self.latest,bytes=len(blob),sha256=digest)
    def start(self):
        def periodic():
            while not self.halt.wait(15 if not self.latest else 900):
                if not self.ready:continue
                try:self.snapshot()
                except Exception:self.fault=True
        self.worker=threading.Thread(target=periodic,daemon=True)
        self.worker.start()
    def stop(self):
        self.halt.set()
        if self.worker:self.worker.join(5)
        if self.instance:self.instance.close()
    def status(self,v,actor,network):
        ret=dict(identity=actor)
        if not actor['mfa']:return ret
        with v.session() as db:
            def scalar(sql):return db.execute(sql).fetchone()[0]
            users=scalar("SELECT count(*) FROM member WHERE active=1")
            mfa=scalar('SELECT count(*) FROM member JOIN factor USING(name) WHERE active=1')
            tables={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            report=next(iter(db.execute("SELECT id,json_extract(body,'$.flagged') FROM auth_runs ORDER BY id DESC LIMIT 1")),None) if 'auth_runs' in tables else None
            signals=report[1]-scalar('SELECT count(*) FROM auth_reviews WHERE run=(SELECT max(id) FROM auth_runs)') if report else None
            cases=scalar("SELECT json_array_length(body,'$.rows') FROM case_runs ORDER BY id DESC LIMIT 1")-scalar('SELECT count(*) FROM case_actions WHERE run=(SELECT max(id) FROM case_runs)') if 'case_runs' in tables and scalar('SELECT count(*) FROM case_runs') else None
            row=db.execute('SELECT id,name,created FROM shift ORDER BY id DESC LIMIT 1').fetchone()
            shift=dict(row) if row else None
            if row:
                info=v.info(db,row[0])
                shift.update({k:info.get(k) for k in ('pending','gap_ids','total_ids','cutoff','ack','child','current_policy')})
            if actor['role'] in ('admin','lead'):
                ret['log']=[dict(r) for r in db.execute('SELECT actor,action,stamp FROM activity ORDER BY id DESC LIMIT 6')]
            ret.update(users=users,factors=mfa,signals=signals,cases=cases,shift=shift)
        ret.update(license=self.grant,expired=self.expired(),network=network.preview(actor)['kind'],
                   restriction=network.restriction(actor,v),snapshot=self.latest,backupError=self.fault)
        return ret
