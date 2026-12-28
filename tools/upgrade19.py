"""Rehearse a side-by-side upgrade and rollback using only new temporary stores."""
from pathlib import Path
import os,hashlib,base64,secrets,time,re,json
from host13 import HOME
from shiftops import business as b,factors
from shiftops.verify_install import verify
from customercheck19 import call
from soak18 import launch

def run():
    old=HOME.parent/'P18-20261228-1857/release/windows/KhietLabs Shift Review'
    new=HOME/'release/windows/KhietLabs Shift Review'
    for app in (old,new):verify(app.parent)
    license_path=new/'organization.json'
    base=b.entitlement(license_path)
    root=Path(os.environ['SR_LAB'])/('upgrade19-'+secrets.token_hex(8))
    root.mkdir()
    folder=root/'old'
    folder.mkdir()
    phrase=secrets.token_urlsafe(24)
    login=dict(name='manager',password=phrase,team=base['team'])
    def open_server(app,store):
        pr,url=launch([app/'runtime/python.exe','-B','-m','shiftops.server','--business',license_path,'--store',store/'business.db','--no-browser'],app)
        return pr,int(url.rsplit(':',1)[1])
    def stop(pr):
        if pr.poll() is None:pr.terminate()
        pr.wait(timeout=15)
        pr.stdout.close()
    def code(offset):return factors.code(base64.b32decode(seed),int(time.time())//30+offset)
    def create(port,key,title):
        call(port,'watch/action',dict(action='open',site='HAN',title=title,severity='critical',note='Rehearsal'),key)
    pr,port=open_server(old,folder)
    try:
        link=(folder/'MO-KHIETLABS.html').read_text()
        activation=re.search(r'#activate-([a-f0-9]{64})',link).group(1)
        key=call(port,'team/login',dict(login,activation=activation,create=True))['token']
        seed=factors.generate()
        key=call(port,'team/factor',dict(password=phrase,seed=seed,otp=code(-1)),key)['token']
        call(port,'watch/contracts',dict(site='HAN',customer='TRIAL',revision=0,reason='Upgrade trial',targets=[2,5,12,30]),key)
        create(port,key,'Initial incident')
    finally:stop(pr)
    source=b.Office(license_path,folder/'business.db').path
    frozen=hashlib.sha256(source.read_bytes()).digest()
    results=[]
    for label,app in [('candidate',new),('rollback',old)]:
        store=root/label
        b.restore(source,store,base)
        pr,port=open_server(app,store)
        try:
            key=call(port,'team/login',dict(login,otp=code(0)))['token']
            def rows():return call(port,'watch/query',dict(page=1),key)
            r=rows()
            assert r['total']==1 and r['rows'][0]['policy18']['minutes']==2
            if label=='candidate':
                create(port,key,'New record in temporary candidate')
                assert rows()['total']==2
            results.append(rows()['total'])
        finally:stop(pr)
        assert hashlib.sha256(source.read_bytes()).digest()==frozen
    Path(os.environ['SR_EVIDENCE'],'upgrade19.json').write_text(json.dumps(dict(ok=True,internal=True,
        original_untouched=True,initial=1,candidate=results[0],rollback=results[1],mfa=True,policy_retained=True,
        new_writes_merged=False),indent=2))
    print('P18 to P19 and rollback from frozen P18 store verified')
if __name__=='__main__':run()
