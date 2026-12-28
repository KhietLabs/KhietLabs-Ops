"""Build the signed Windows release and validate migration from a local P20 fixture only."""
import hashlib,json,msvcrt,secrets,shutil,zipfile,os
from pathlib import Path
from retail20 import HOME,SHOP,ZIP,PUBLIC,check,keyfile,pack,verify,E
from shiftops.migrate21 import migrate,grant,load
OLD='P20-20261228-1943'
PREV=HOME.parent/OLD/'shop'
LAB=Path(os.environ['SR_LAB'])
BASE='KhietLabs Shift Review'
BEFORE='e9e5867eefb301a262d9f7c2bcca48c43122c7d99d5ba44c6c71ad9b362d2604'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def install(archive,target):
    check(verify(archive,PUBLIC)>1000,'archive')
    with zipfile.ZipFile(archive) as z:z.extractall(target)
    return target/BASE
def main():
    check(digest(PREV/ZIP)==BEFORE,'baseline')
    SHOP.mkdir(exist_ok=True,parents=True)
    for name in ('store.json','dbid.txt'):
        data=(PREV/name).read_bytes()
        if not (SHOP/name).exists():
            with (SHOP/name).open('xb') as file:file.write(data)
        check((SHOP/name).read_bytes()==data,'channel')
    doc,p=keyfile()
    check(p['origin']=='https://khietlabs-ops.khietlabs.workers.dev','origin')
    if not (SHOP/ZIP).exists():pack(SHOP)
    check(verify(SHOP/ZIP,PUBLIC)>1000,'delivery')
    with zipfile.ZipFile(SHOP/ZIP) as z:
        check(json.loads(z.read(BASE+'/store.json'))==doc,'profile')
        check('NANG-CAP-TU-P20.cmd' in z.namelist(),'migrate')
        check(any('Watch14-' in n and n.endswith('.js') and b'brief21' in z.read(n) for n in z.namelist()),'ui')
    print('New package',digest(SHOP/ZIP),flush=True)
    fixture=next(f for f in (LAB.parent/OLD).glob('package-*') if (f/ZIP).is_file() and (f/'client'/BASE/'local/initialized18').is_file())
    sample=json.loads((fixture/'store.json').read_bytes())
    check(sample['data']['test'] and sample['data']['origin'].startswith('http://127.0.0.1:'),'mock_only')
    tmp=LAB/('upgrade-'+secrets.token_hex(6))
    tmp.mkdir()
    old=install(fixture/ZIP,tmp/'old')
    check(json.loads((old/'store.json').read_bytes())==sample,'fixture')
    source=old/'local'
    shutil.copytree(fixture/'client'/BASE/'local',source)
    key=source/'license13.klo'
    check(load(key)['profile']==sample,'fixture_key')
    g=grant(key)
    store=Path('business.db.teams')/('team-'+g['team']+'.klo')
    before=[digest(key),digest(source/store)]
    shutil.copyfile(fixture/'store.json',tmp/'store.json')
    pack(tmp)
    new=install(tmp/ZIP,tmp/'new')
    other=install(SHOP/ZIP,tmp/'other')
    def reject(target):
        try:migrate(old.parent,target)
        except (OSError,ValueError):return
        raise ValueError('accepted')
    reject(other)
    with (source/'purchase.lck').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        reject(new)
    check(not (new/'local').exists(),'busy')
    check(migrate(old,new),'activate')
    reject(new)
    for d in (source,new/'local'):
        check([digest(d/'license13.klo'),digest(d/store)]==before,'changed')
    check(grant(new/'local/license13.klo')==g,'grant')
    check(not (new/'local/MO-KHIETLABS.html').exists(),'session')
    proof=dict(sha256=digest(SHOP/ZIP),baseline=BEFORE,activated_fixture=True,grant_preserved=True,
               db_identical=True,busy_rejected=True,foreign_profile_rejected=True,overwrite_rejected=True,order_created=False)
    (E/'upgrade21.json').write_text(json.dumps(proof,indent=2))
    print(proof)
if __name__=='__main__':main()
