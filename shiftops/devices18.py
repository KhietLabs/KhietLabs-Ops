"""Per-device membership on top of TLS client authentication. No caller-supplied identity headers."""
import hashlib,json,time,threading
from .inputs import check
from .teams import protect,viewer,request_info
from .continuity11 import atomic

def register(root,devices):
    data=dict(revision=1,issued=int(time.time()),expires=int(time.time())+90*86400,devices=devices)
    atomic(root/'members18.klo',protect(json.dumps(data).encode()))

class Registry:
    def __init__(self,root):
        self.path=root/'members18.klo'
        check(self.path.is_file() and not self.path.is_symlink() and self.path.resolve().parent==root.resolve(),'private_bind')
        self.lock=threading.RLock()
        self.data=json.loads(protect(self.path.read_bytes(),True))
        self.seen={}
    def identify(self,fingerprint):
        with self.lock:
            row=self.data['devices'].get(fingerprint)
            if not row or row.get('revoked') or int(time.time())>=self.data['expires']:return None
            self.seen[row['name']]=int(time.time())
            return row['name']
    def public(self):
        with self.lock:
            return dict(enabled=True,revision=self.data['revision'],expires=self.data['expires'],
                devices=[dict(name=r['name'],revoked=r.get('revoked'),seen=self.seen.get(r['name'])) for r in self.data['devices'].values()])
    def revoke(self,d,teams):
        who=viewer.get()
        check(who and who['role']=='admin' and who['mfa'] and not who.get('shared'),'role')
        with self.lock:
            data=json.loads(json.dumps(self.data))
            row=next((x for x in data['devices'].values() if x['name']==d.name),None)
            check(row and not row.get('revoked') and data['revision']==d.revision,'conflict')
            row.update(revoked=int(time.time()),actor=who['name'])
            data['revision']+=1
            atomic(self.path,protect(json.dumps(data).encode()))
            self.data=data
        with teams.lock:
            for k,v in list(teams.sessions.items()):
                if v[0].get('device')==d.name:teams.sessions.pop(k,None)
        return self.public()

def protocol():
    from uvicorn.protocols.http.h11_impl import H11Protocol
    class DeviceProtocol(H11Protocol):
        def connection_made(self,transport):
            super().connection_made(transport)
            channel=transport.get_extra_info('ssl_object')
            cert=channel.getpeercert(binary_form=True) if channel else None
            if not cert:
                transport.close()
                return
            fingerprint=hashlib.sha256(cert).hexdigest()
            app=self.app
            async def scoped(scope,receive,send):
                scope['client_certificate18']=fingerprint
                return await app(scope,receive,send)
            self.app=scoped
    return DeviceProtocol
