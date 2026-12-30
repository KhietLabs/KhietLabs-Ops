"""Reproduce the public P23 rollback bundle from Git and digest-pinned public downloads."""
import hashlib,subprocess,json,zipfile,httpx
from retail20 import PROJECT,SHOP,SETUP23,ZIP,PUBLIC,verify,check,keyfile,ASSETS
from build24 import PREV,BEFORE,digest
ORIGIN='https://khietlabs-ops.khietlabs.workers.dev'
OLD_EXE='8a2ccf9821fa398ac4576cf8bf143442a0f6d1c942bc1ab85ee4b10b1c269aa2'
def previous(name):
    return subprocess.check_output(['git','show','eb7a4c3:cloud/'+name],cwd=PROJECT)
def save(path,blob):
    check(not path.is_symlink() and path.resolve().is_relative_to(PREV.resolve()),'path')
    if path.exists():check(path.read_bytes()==blob,'baseline_diff_'+path.name)
    else:
        with path.open('xb') as f:f.write(blob)
def main():
    check(keyfile()[1]['origin']==ORIGIN,'origin')
    check(PREV.parent==SHOP.parent and PREV.name=='shop-23b' and not PREV.is_symlink(),'dir')
    folder=PREV/'deploy'
    public=folder/'public'
    public.mkdir(exist_ok=True,parents=True)
    with httpx.Client(timeout=70,trust_env=False,follow_redirects=False,headers={'X-KhietLabs-Check':'22'}) as client:
        for name,path,expected,prefix in ((ZIP,'/download',BEFORE,'bundle'),(SETUP23,'/setup',OLD_EXE,'setup')):
            if not (PREV/name).exists():
                r=client.get(ORIGIN+path)
                check(r.status_code==200 and hashlib.sha256(r.content).hexdigest()==expected,'previous_'+name)
                save(PREV/name,r.content)
            check(digest(PREV/name)==expected,'digest')
            content=(PREV/name).read_bytes()
            for i,part in enumerate((content[:len(content)//2],content[len(content)//2:])):save(public/f'{prefix}{i}.bin',part)
        check(verify(PREV/ZIP,PUBLIC)>1000,'signed_manifest')
        with zipfile.ZipFile(PREV/ZIP) as z:check(json.loads(z.read('KhietLabs Shift Review/store.json'))==keyfile()[0],'store')
        for f in ('store.json','dbid.txt'):save(PREV/f,(SHOP/f).read_bytes())
        for f in ('schema.sql','worker.mjs'):save(folder/f,previous(f))
        db=(PREV/'dbid.txt').read_text().strip()
        cfg=json.loads(previous('wrangler.jsonc'))
        cfg['name']='khietlabs-ops'
        cfg['d1_databases'][0].update(database_name='khietlabs-ops-orders',database_id=db)
        save(folder/'wrangler.jsonc',json.dumps(cfg).encode())
        for f in (*ASSETS,'support.js','support.html','policies.html'):
            if f not in ('noc24.html','soc24.html','wan24.html','guide24.css','guide24.js'):save(public/f,previous(f))
        page=previous('site.html').decode()
        for a,b in (('HASH',BEFORE),('EXEHASH',OLD_EXE),('SIZE',(PREV/ZIP).stat().st_size),('EXESIZE',(PREV/SETUP23).stat().st_size)):
            page=page.replace('__'+a+'__',str(round(b/1_000_000,1)).replace('.',',') if isinstance(b,int) else b)
        r=client.get(ORIGIN+'/')
        check(r.status_code==200 and r.content.replace(b'\r\n',b'\n')==page.encode(),'live_html')
        save(public/'index.html',r.content)
    print('Confirmed signed package, original setup, HTML and profile.')
if __name__=='__main__':main()
