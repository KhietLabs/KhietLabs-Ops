"""Local evaluation build for KhietLabs. Never include this private build in a storefront."""
from pathlib import Path
import secrets,os,json,zipfile,subprocess,hashlib,sys
from datetime import datetime,timezone,timedelta
from host13 import HOME,PROJECT,issuer,canonical,load,check
from shiftops.business import entitlement
from shiftops.publisher import PUBLIC
from pack13 import build,verify

def main():
    home=HOME/('release' if '--release' in sys.argv else 'internal')
    home.mkdir(parents=True,exist_ok=True)
    grant=home/'internal.json'
    if home.name=='release' and not grant.exists() and (HOME/'internal'/'internal.json').is_file():
        with grant.open('xb') as f:f.write((HOME/'internal'/'internal.json').read_bytes())
    if not grant.exists():
        signer=issuer()
        data=dict(edition='internal',customer='KhietLabs · Nội bộ',team='khietlabs-18',seats=4,
             serial=secrets.token_hex(16),expires=(datetime.now(timezone.utc).date()+timedelta(days=29)).isoformat())
        with grant.open('xb') as f:f.write(canonical(dict(grant=data,signature=signer.sign(canonical(data)).signature.hex())))
    g=entitlement(grant)
    if '--prepare' in sys.argv:
        print('Internal QA profile ready')
        return
    check(g['edition']=='internal','internal')
    src=HOME.parent/'P12-Publisher'
    archive=home/'KhietLabs-Business-18-INTERNAL.zip'
    dest=home/'windows'
    if not archive.exists():
        meta=build(None,archive,issuer(),src/'template.zip',load(src/'template.klo')['sha256'],internal=grant)
        meta.update(internal_only=True,seats=g['seats'],through_utc=g['expires'])
        (home/'internal-package.json').write_text(json.dumps(meta,indent=2))
    meta=json.loads((home/'internal-package.json').read_bytes())
    check(verify(archive,PUBLIC)==meta['files'] and hashlib.sha256(archive.read_bytes()).hexdigest()==meta['sha256'],'installer')
    if not dest.exists():
        with zipfile.ZipFile(archive) as z:z.extractall(dest)
    app=dest/'KhietLabs Shift Review'
    check(entitlement(app/'organization.json')==g and not (app/'store.json').exists(),'profile')
    subprocess.run([app/'runtime'/'python.exe','-B','-m','shiftops.verify_install'],cwd=app,check=True)
    Path(os.environ['SR_EVIDENCE'],'internal18.json').write_text(json.dumps(meta,indent=2))
    print(meta)
if __name__=='__main__':main()
