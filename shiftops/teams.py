"""Local workgroups. Each Windows vault is independent from the public simulation."""
import ctypes,hashlib,hmac,os,re,secrets,sqlite3,threading,time,zlib
from pathlib import Path
from contextvars import ContextVar
from contextlib import contextmanager
from .inputs import check,identifier,Invalid
from .store import Store,DDL,now
from .sequence import upgrade
from . import factors

# Recheck the lease inside the vault transaction after a slow import or a queued write.
write_policy=ContextVar('write_policy',default=None)
viewer=ContextVar('viewer',default=None)
request_info=ContextVar('request_info',default=('',None,None))

def protect(data,opening=False):
    with _DPAPI_LOCK:
        return _protect(data,opening)

_DPAPI_LOCK=threading.Lock()
_AEAD_MAGIC=b'KLO-AEAD1\x00'

def lock_file(handle):
    if os.name=='nt':
        import msvcrt
        msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
    else:
        import fcntl
        fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)

def aead_protect(data,master_key,opening=False):
    check(isinstance(master_key,str) and len(master_key.strip())>=32,'master_key_required')
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives import hashes
    key=HKDF(algorithm=hashes.SHA256(),length=32,salt=b'KhietLabs-Ops-Vault-Salt-v1',info=b'vault-aead-key').derive(master_key.strip().encode('utf8'))
    aes=AESGCM(key)
    aad=b'KhietLabs-Vault-v1'
    if not opening:
        nonce=secrets.token_bytes(12)
        return _AEAD_MAGIC+nonce+aes.encrypt(nonce,data,aad)
    check(isinstance(data,(bytes,bytearray)) and bytes(data).startswith(_AEAD_MAGIC) and len(data)>len(_AEAD_MAGIC)+28,'vault_locked')
    raw=bytes(data)
    nonce=raw[len(_AEAD_MAGIC):len(_AEAD_MAGIC)+12]
    ct=raw[len(_AEAD_MAGIC)+12:]
    try:return aes.decrypt(nonce,ct,aad)
    except Exception:raise Invalid('vault_locked') from None

def _protect(data,opening=False):
    if os.name!='nt':
        return aead_protect(data,os.environ.get('KHIETLABS_MASTER_KEY',''),opening)
    from ctypes import wintypes as w
    class Blob(ctypes.Structure):
        _fields_=[('size',w.DWORD),('data',ctypes.c_void_p)]
    buf=ctypes.create_string_buffer(data)
    src=Blob(len(data),ctypes.addressof(buf))
    out=Blob()
    fn=ctypes.windll.crypt32.CryptUnprotectData if opening else ctypes.windll.crypt32.CryptProtectData
    fn.argtypes=[ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,w.DWORD,ctypes.POINTER(Blob)]
    if not fn(ctypes.byref(src),None,None,None,None,1,ctypes.byref(out)):raise Invalid('vault_locked')
    try:return ctypes.string_at(out.data,out.size)
    finally:ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.data))

# Protect the format marker as well as the payload. Only decompress after DPAPI.
_PACKED=b'KLO-4Z\x00'

def encode_database(data):
    return protect(_PACKED+zlib.compress(data,level=1))

def decode_database(blob):
    raw=protect(blob,True)
    if raw.startswith(_PACKED):
        try:raw=zlib.decompress(raw[len(_PACKED):])
        except zlib.error:raise Invalid('vault_locked') from None
    # Early P4 vaults stored the protected SQLite serialization directly.
    check(raw.startswith(b'SQLite format 3\x00'),'vault_locked')
    return raw

def derive(password,salt):
    check(isinstance(password,str) and 12<=len(password)<=256,'password_length')
    return hashlib.scrypt(password.encode('utf8'),salt=salt,n=32768,r=8,p=3,maxmem=64*1024*1024)

class Vault(Store):
    def __init__(self,path,create=False,office=None):
        self.office=office
        self.path=path
        self.lock=threading.RLock()
        self.guard=path.with_suffix('.lck').open('a+b')
        try:lock_file(self.guard)
        except OSError:
            self.guard.close()
            raise Invalid('vault_busy') from None
        try:
            check(create!=path.exists(),'team_exists' if create else 'login')
            self.conn=sqlite3.connect(':memory:',check_same_thread=False)
            self.conn.row_factory=sqlite3.Row
            self._previous=None if create else path.read_bytes()
            if not create:
                self.conn.deserialize(decode_database(self._previous))
                check(self.conn.execute('pragma user_version').fetchone()[0]==4,'vault_version')
            else:
                upgrade(path,self.conn,DDL)
                self.conn.execute('CREATE TABLE member(name TEXT PRIMARY KEY,role TEXT, salt BLOB, digest BLOB, active INTEGER DEFAULT 1)')
                self.conn.commit()
            exists=self.conn.execute("SELECT 1 FROM sqlite_master WHERE name='business_install'").fetchone()
            if create and office:
                self.conn.execute('CREATE TABLE business_install(team TEXT PRIMARY KEY)')
                self.conn.execute('INSERT INTO business_install VALUES(?)',(office.team,))
            elif not create:
                check(bool(office)==bool(exists),'deployment')
                if office:check(self.conn.execute('SELECT team FROM business_install').fetchone()[0]==office.team,'tenant')
            factors.enroll(self.conn)
            self.conn.commit()
            self.conn.execute('PRAGMA temp_store=MEMORY')
        except BaseException:
            self.guard.close()
            raise

    def managed(self):
        with self.lock:
            return bool(self.conn.execute("SELECT 1 FROM sqlite_master WHERE name='managed'").fetchone())

    def sensitive_mfa(self):
        with self.lock:
            if not self.conn.execute("SELECT 1 FROM sqlite_master WHERE name='controls'").fetchone():return False
            row=self.conn.execute('SELECT enabled FROM controls ORDER BY rev DESC LIMIT 1').fetchone()
            return bool(row and row[0])

    def secure(self,enabled):
        check(viewer.get() and viewer.get().get('mfa') and viewer.get()['role']=='admin','otp_required')
        with self.session(True) as db:
            db.execute('CREATE TABLE IF NOT EXISTS controls(rev INTEGER PRIMARY KEY,enabled INTEGER,stamp TEXT)')
            db.execute('INSERT INTO controls(enabled,stamp) VALUES(?,?)',(enabled,now()))
        return dict(enabled=enabled)

    def persist(self):
        data=encode_database(self.conn.serialize())
        tmp=self.path.with_suffix('.saving')
        with tmp.open('wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp,self.path)
        self._previous=data
        if self.office and os.environ.get('KL_GUARD18'):
            try:
                from .continuity11 import atomic
                folder=self.office.root/'replica18'
                folder.mkdir(exist_ok=True)
                check(not folder.is_symlink() and folder.resolve().parent==self.office.root.resolve(),'destination')
                if not (self.office.root/'initialized18').exists():atomic(self.office.root/'initialized18',b'initialized')
                atomic(folder/'last.klo',data)
                self.office.shadow_fault=False
            except Exception:
                self.office.shadow_fault=True

    @contextmanager
    def session(self,write=False):
        with self.lock:
            db=self.conn
            # Keep the last committed, encrypted file in memory. Only a new vault needs
            # a temporary plaintext rollback copy before the first persisted transaction.
            original=db.serialize() if write and self._previous is None else None
            committed=False
            try:
                db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
                actor=viewer.get()
                if actor:
                    member=db.execute('SELECT role FROM member WHERE name=? AND active=1',(actor['name'],)).fetchone()
                    check(member and member[0]==actor['role'],'session_expired')
                yield db
                if write:
                    guard=write_policy.get()
                    if guard:guard()
                    action,sid,eid=request_info.get()
                    db.execute('INSERT INTO activity(actor,action,sid,eid,stamp) VALUES(?,?,?,?,?)',
                            (actor['name'] if actor else 'delivery' if action.startswith('billing.') else 'setup',action or 'setup',sid,eid,now()))
                db.commit()
                committed=True
                if write:self.persist()
            except BaseException:
                db.rollback()
                if write and committed:
                    db.deserialize(original if original is not None else decode_database(self._previous))
                    factors.enroll(db)
                    db.commit()
                raise

    def add(self,name,role,password):
        identifier(name)
        check(role in ('admin','lead','operator','viewer'),'role')
        salt=secrets.token_bytes(16)
        secret=derive(password,salt)
        with self.session(True) as db:
            if self.office:
                check(db.execute('SELECT count(*) FROM member WHERE active').fetchone()[0]<self.office.grant['seats'],'seats')
            check(db.execute('INSERT OR IGNORE INTO member(name,role,salt,digest) VALUES(?,?,?,?)',
                        (name.lower(),role,salt,secret)).rowcount,'member_exists')

    def factor(self,name,password,seed,otp):
        with self.session(True) as db:
            row=db.execute('SELECT salt,digest FROM member WHERE name=? AND active=1',(name,)).fetchone()
            check(row and hmac.compare_digest(derive(password,row[0]),row[1]),'login')
            if seed:
                actor=viewer.get()
                if self.office and actor and actor.get('recovered') and actor['name']==name:
                    check(db.execute('DELETE FROM factor WHERE name=? AND length(recovery)=0',(name,)).rowcount,'recovery')
                return factors.enable(db,name,seed,otp)
            check(db.execute('SELECT 1 FROM factor WHERE name=?',(name,)).fetchone(),'otp_required')
            factors.consume(db,name,otp)
            db.execute('DELETE FROM factor WHERE name=?',(name,))
            return None

    def rotate(self,name,current,password):
        with self.session() as db:
            row=db.execute('SELECT salt,digest FROM member WHERE name=? AND active=1',(name,)).fetchone()
            check(row and hmac.compare_digest(derive(current,row[0]),row[1]),'login')
        check(current!=password,'same_password')
        salt=secrets.token_bytes(16)
        digest=derive(password,salt)
        with self.session(True) as db:
            check(db.execute('UPDATE member SET salt=?,digest=? WHERE name=? AND digest=? AND active=1',
                        (salt,digest,name,row[1])).rowcount,'conflict')

    def close(self):
        self.conn.close()
        self.guard.close()

class Teams:
    def __init__(self,path,office=None):
        self.office=office
        self.root=Path(path).parent/(Path(path).name+'.teams')
        self.open={}
        self.lock=threading.RLock()
        self.sessions={}
        self.failures=[]

    def vault(self,team,create=False):
        if self.office:check(team==self.office.team,'team_scope')
        check(os.name=='nt' or len(os.environ.get('KHIETLABS_MASTER_KEY','').strip())>=32,'master_key_required')
        check(re.fullmatch('[a-z0-9][-a-z0-9]{1,39}',team),'team_id')
        if team in self.open:
            check(not create,'team_exists')
            return self.open[team]
        target=self.root/('team-'+team+'.klo')
        if not create:check(target.is_file(),'login')
        self.root.mkdir(exist_ok=True,parents=True)
        obj=Vault(target,create,self.office)
        self.open[team]=obj
        return obj

    def login(self,team,name,password,create=False,otp='',shared=False):
        team=team.lower()
        identifier(name)
        name=name.lower()
        with self.lock:
            ts=time.monotonic()
            self.failures=[x for x in self.failures if ts-x<60]
            check(len(self.failures)<8,'rate_limited')
            self.failures.append(ts)
            check(12<=len(password)<=256,'password_length')
            obj=self.vault(team,create)
            if create:
                try:obj.add(name,'admin',password)
                except Exception:
                    self.open.pop(team).close()
                    raise
            recovered=False
            with obj.session() as db:
                row=db.execute('SELECT role,salt,digest FROM member WHERE name=? AND active=1',(name,)).fetchone()
                digest=derive(password,row[1] if row else bytes(16))
                check(row and hmac.compare_digest(digest,row[2]),'login')
                enabled=bool(db.execute('SELECT 1 FROM factor WHERE name=?',(name,)).fetchone())
            identity=dict(name=name,role=row[0],team=team)
            if shared:
                check(self.office and not create and enabled and len(otp)==6 and otp.isascii() and otp.isdigit(),'login')
                identity['shared']=True
            actor=viewer.set(identity)
            try:
                with obj.session(True) as db:
                    check(db.execute('SELECT 1 FROM member WHERE name=? AND digest=? AND active=1',(name,digest)).fetchone(),'login')
                    if enabled:
                        recovered=factors.consume(db,name,otp,retain=bool(self.office))
                        if recovered:
                            self.revoke(team,name)
                            request_info.set(('recover',None,None))
            finally:viewer.reset(actor)
            self.failures.pop()
            token=secrets.token_urlsafe(36)
            for k,v in list(self.sessions.items()):
                if ts-v[1]>1800 or ts-v[2]>28800:self.sessions.pop(k,None)
            if self.office:identity['business']=True
            self.sessions[token]=[dict(identity,mfa=enabled and not recovered,recovered=recovered),ts,ts,secrets.token_hex(12)]
            return dict(token=token,identity=self.sessions[token][0])

    def get(self,token,touch=True):
        with self.lock:
            pair=self.sessions.get(token)
            ts=time.monotonic()
            if not pair or ts-pair[1]>1800 or ts-pair[2]>28800:
                self.sessions.pop(token,None)
                raise Invalid('session_expired')
            if touch:pair[1]=ts
            return pair[0]

    def list_sessions(self,token):
        with self.lock:
            owner=self.get(token,False)
            check(owner.get('mfa') and owner['role']=='admin','role')
            ts=time.monotonic()
            result=[]
            for key,(who,active,start,ref) in list(self.sessions.items()):
                if ts-active>1800 or ts-start>28800:
                    self.sessions.pop(key,None)
                elif who['team']==owner['team']:
                    result.append(dict(id=ref,name=who['name'],role=who['role'],mfa=who['mfa'],
                                       current=key==token,idle=int(ts-active),age=int(ts-start)))
            return result

    def end_sessions(self,token,ref):
        with self.lock:
            targets={x['id'] for x in self.list_sessions(token)
                     if not x['current'] and (ref=='others' or x['id']==ref)}
            check(targets,'session_missing')
            request_info.set(('session.revoke',None,str(len(targets))))
            vault=self.open[self.sessions[token][0]['team']]
            with vault.lock:
                with vault.session(True):pass
                for k,v in list(self.sessions.items()):
                    if v[3] in targets:self.sessions.pop(k,None)
            return dict(ended=len(targets))

    def revoke(self,team,name):
        with self.lock:
            for k,v in list(self.sessions.items()):
                if v[0]['team']==team and v[0]['name']==name:self.sessions.pop(k,None)

class Scoped:
    def __init__(self,plain,teams):
        self.demo=plain
        self.teams=teams
    def __getattr__(self,key):
        who=viewer.get()
        return getattr(self.teams.open[who['team']] if who else self.demo,key)

def access(role,method,path):
    if role=='admin':return True
    if path in ('/api/watch/wan24','/api/watch/webhook'):return False
    if path in ('/api/watch/closeout','/api/watch/forecast'):return method=='GET' and role in ('operator','lead')
    if path=='/api/watch/brief':return role in ('lead','operator') or (role=='viewer' and method=='GET')
    if path=='/api/watch/query':return role in ('operator','lead','viewer')
    if path=='/api/watch/handoff':return role=='lead'
    if path in ('/api/watch/sync','/api/watch/action','/api/watch/import','/api/watch/group-claim'):return role in ('operator','lead')
    if path in ('/api/team/logout','/api/team/password','/api/team/factor','/api/team/seed'):return True
    if path.startswith('/api/team/'):
        return role=='lead' and path in ('/api/team/activity','/api/team/relay','/api/team/offer','/api/team/receive','/api/team/confirm','/api/team/repeat')
    if path in ('/api/cases/inspect','/api/cases/register','/api/signals/inspect','/api/signals/register'):return role in ('operator','lead')
    if path in ('/api/rota','/api/exceptions','/api/cases/decide','/api/signals/decide'):return role=='lead'
    if method=='GET':return '/export/' not in path or role=='lead'
    if path.startswith('/api/demo/'):return role!='viewer'
    if path in ('/api/archive/analyze','/api/pilot','/api/tickets/analyze'):return True
    if path in ('/api/import','/api/archive/open','/api/import/inspect'):return role in ('operator','lead')
    if not re.fullmatch(r'/api/[0-9]+/[a-z]+',path):return False
    action=path.rsplit('/',1)[1]
    return ((action in ('save','group','draft','submit') and role in ('operator','lead')) or
            (action in ('accept','assume','next','review','triage') and role=='lead'))
