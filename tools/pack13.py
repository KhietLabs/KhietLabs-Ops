"""Only the signed public profile enters the customer package."""
from pathlib import Path
import argparse, json, hashlib, zipfile, sys
from host13 import PROJECT, HOME, issuer, canonical, load, policy, check
from business9 import BASE
from scan import check as clean
from verify_delivery import verify
from shiftops import publisher

def build(profile,output,signer,template,expected,*,internal=None):
    if internal is None:policy(profile)
    else:
        from shiftops.business import entitlement
        check(profile is None and entitlement(internal)['edition']=='internal','internal')
    check(bytes(signer.verify_key).hex()==publisher.PUBLIC,'signer')
    check(hashlib.sha256(template.read_bytes()).hexdigest()==expected,'template')
    with zipfile.ZipFile(template) as z:
        files={k:z.read(k) for k in z.namelist() if k.startswith(BASE) and
               not k.startswith(BASE+'shiftops/static/') and
               not (k.startswith(BASE+'shiftops/') and k.endswith('.py'))}
    static=PROJECT/'shiftops'/'static'
    check((static/'index.html').is_file() and any((static/'assets').glob('Watch14-*.js')),'build_ui14')
    for f in static.rglob('*'):
        if f.is_file():
            check(not f.is_symlink() and f.resolve().is_relative_to(static.resolve()),'static')
            files[BASE+'shiftops/static/'+f.relative_to(static).as_posix()]=f.read_bytes()
    for f in (PROJECT/'shiftops').glob('*.py'):files[BASE+'shiftops/'+f.name]=f.read_bytes()
    files[BASE+'shiftops/shop13.html']=(PROJECT/'shiftops/shop13.html').read_bytes()
    if internal is None:files[BASE+'store.json']=canonical(profile)
    else:files[BASE+'organization.json']=internal.read_bytes()
    files[BASE+'docs/P14.md']=files['HUONG-DAN.md']=(PROJECT/'docs/P14.md').read_bytes()
    files[BASE+'Business.cmd']=('@echo off\r\nsetlocal\r\ncd /d "%~dp0" || exit /b 1\r\n'
      '"runtime\\python.exe" -B -m shiftops.verify_install\r\nif errorlevel 1 goto failed\r\n'
      '"runtime\\python.exe" -B -m shiftops.shop13\r\nif not errorlevel 1 exit /b 0\r\n:failed\r\npause\r\nexit /b 1\r\n').encode()
    if internal is not None:
        files[BASE+'Business.cmd']=files[BASE+'Business.cmd'].replace(b'-m shiftops.shop13',b'-m shiftops.server --business organization.json --store local\\business.db')
        files['DIEN-TAP-GNOC.cmd']=('@echo off\r\nsetlocal\r\ncd /d "%~dp0KhietLabs Shift Review" || exit /b 1\r\n'
          '"runtime\\python.exe" -B -m shiftops.verify_install || exit /b 1\r\n'
          '"runtime\\python.exe" -B -m shiftops.server --lab-network --store exercise18\\demo.db\r\n').encode()
        starter=files['DIEN-TAP-GNOC.cmd'].split(b'-m shiftops.server')[0]
        files['THIET-LAP-CONG-TAC.cmd']=starter+b'-m shiftops.pair17\r\npause\r\n'
        for cmd,mode in [('MO-BEN-BI',''),('MO-CONG-TAC',' --desk-tls'),('KHOI-PHUC-TAI-MAY',' --stage local'),('KHOI-PHUC-TU-TRUNG-TAM',' --stage remote')]:
            files[cmd+'.cmd']=starter+b'-m shiftops.guard18 --business organization.json --store local\\business.db'+mode.encode()+b'\r\npause\r\n'
        files[BASE+'docs/P18.md']=files['HUONG-DAN.md']=(PROJECT/'docs/P18.md').read_bytes()
    files['MO-KHIETLABS.cmd']=b'@echo off\r\nsetlocal\r\ncd /d "%~dp0KhietLabs Shift Review" || exit /b 1\r\ncall "Business.cmd"\r\n'
    files['VERIFY-KEY.txt']=(publisher.PUBLIC+'\n').encode()
    for k,data in files.items():
        if internal is not None and k==BASE+'organization.json':
            check(clean(k,data),'internal')
            continue
        check(clean(k,data) and not any(b in k.lower() for b in ('organization.json','/payos/','/tools/','license13.klo','/private/','/sdk/','orders.db')),'private_content')
    files['SHA256SUMS.txt']=''.join(hashlib.sha256(d).hexdigest()+'  '+k+'\n' for k,d in sorted(files.items())).encode()
    files['SHA256SUMS.sig']=signer.sign(files['SHA256SUMS.txt']).signature
    with zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for k,d in sorted(files.items()):z.writestr(k,d)
    count=verify(output,publisher.PUBLIC)
    return dict(files=count,sha256=hashlib.sha256(output.read_bytes()).hexdigest(),bytes=output.stat().st_size,local=True if internal else profile['data']['test'])

def pack(home):
    profile=json.loads((home/'store.json').read_bytes())
    seller=HOME.parent/'P12-Publisher'
    output=home/'KhietLabs-Ops-14-Windows.zip'
    meta=build(profile,output,issuer(),seller/'template.zip',load(seller/'template.klo')['sha256'])
    (home/'package.json').write_text(json.dumps(meta,indent=2))
    return meta
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('path',type=Path)
    print(pack(parser.parse_args().path))
