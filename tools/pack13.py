"""Only the signed public profile enters the customer package."""
from pathlib import Path
import argparse, json, hashlib, zipfile, sys
from host13 import PROJECT, HOME, issuer, canonical, load, policy, check
from business9 import BASE
from scan import check as clean
from verify_delivery import verify
from shiftops import publisher

def build(profile,output,signer,template,expected,*,internal=None,business19=False):
    if business19:check(profile is None and internal is None,'distribution')
    elif internal is None:policy(profile)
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
    if business19:
        from channel19 import inventory
        files[BASE+'distribution19.json']=canonical(dict(release='19.0.0-rc1',channel='business'))
        files['DEPENDENCIES.json']=canonical(inventory(files))
        files[BASE+'KICH-HOAT.html']=(PROJECT/'docs/activate19.html').read_bytes()
    elif internal is None:files[BASE+'store.json']=canonical(profile)
    else:files[BASE+'organization.json']=internal.read_bytes()
    files[BASE+'docs/OPERATIONS.md']=files['HUONG-DAN.md']=(PROJECT/'docs/OPERATIONS.md').read_bytes()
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
        files[BASE+'docs/OPERATIONS.md']=files['HUONG-DAN.md']=(PROJECT/'docs/OPERATIONS.md').read_bytes()
    files['MO-KHIETLABS.cmd']=b'@echo off\r\nsetlocal\r\ncd /d "%~dp0KhietLabs Shift Review" || exit /b 1\r\ncall "Business.cmd"\r\n'
    if internal is not None or business19:
        files['HUONG-DAN.md']=files[BASE+'docs/OPERATIONS.md']=(PROJECT/'docs/OPERATIONS.md').read_bytes()
        starter=('@echo off\r\nsetlocal\r\ncd /d "%~dp0KhietLabs Shift Review" || exit /b 1\r\n'
          '"runtime\\python.exe" -B -m shiftops.verify_install || exit /b 1\r\n'
          '"runtime\\python.exe" -B -m ').encode()
        files['DO-24H-CUC-BO.cmd']=starter+b'shiftops.observation19 --folder local-lab19\r\nif errorlevel 1 pause\r\n'
        if business19:
            files={k:v for k,v in files.items() if not (k.startswith(BASE+'docs/') and k!=BASE+'docs/OPERATIONS.md')
                   and k not in {BASE+x for x in ('capture.cmd','check_shift.py','reconcile.py','shiftops/shop13.html','shiftops/shop13.py')}}
            for cmd,mode in [('MO-KHIETLABS',''),('MO-CONG-TAC',' --desk-tls'),('THIET-LAP-CONG-TAC',' --pair'),('KHOI-PHUC-TAI-MAY',' --stage local'),('KHOI-PHUC-TU-TRUNG-TAM',' --stage remote')]:
                files[cmd+'.cmd']=starter+b'shiftops.customer19'+mode.encode()+b'\r\nif errorlevel 1 pause\r\n'
            files[BASE+'Business.cmd']=b'@echo off\r\ncall "%~dp0..\\MO-KHIETLABS.cmd"\r\n'
    if profile is not None and not business19 and internal is None:
        from channel19 import inventory
        files={k:v for k,v in files.items() if not k.startswith(BASE+'docs/')
               and k not in (BASE+'capture.cmd',BASE+'check_shift.py',BASE+'reconcile.py')}
        files['HUONG-DAN.md']=(PROJECT/'docs/Store20.md').read_bytes()
        files[BASE+'docs/VanHanh.md']=(PROJECT/'docs/OPERATIONS.md').read_text(encoding='utf8').split('## Đo độ sẵn sàng')[-1].replace('Bản khách hàng ký bằng khóa của bản cài.', 'Bản tự phục vụ xuất số liệu JSON tại máy.').replace('local/customer19.klo','local/license13.klo').encode('utf8')
        from win23 import compile_host
        files['KhietLabs.exe']=compile_host()
        for name in ('trial23.js','trial23.css'):
            files[BASE+'shiftops/'+name]=(PROJECT/'cloud'/name).read_bytes()
        parts=inventory(files)
        parts['release']='20.1.0-store'
        files['DEPENDENCIES.json']=canonical(parts)
        starter=('@echo off\r\nsetlocal\r\ncd /d "%~dp0KhietLabs Shift Review" || exit /b 1\r\n'
          '"runtime\\python.exe" -B -m shiftops.verify_install || exit /b 1\r\n'
          '"runtime\\python.exe" -B -m ').encode()
        for cmd,mode in [('NANG-CAP-TU-19','shiftops.migrate21'),('MO-CONG-TAC','shiftops.shop13 --desk-tls'),('THIET-LAP-CONG-TAC','shiftops.pair17'),
                  ('KHOI-PHUC-TAI-MAY','shiftops.guard18 --business local/license13.klo --stage local --store local/business.db'),
                  ('DO-24H-CUC-BO','shiftops.observation19 --folder local-lab19')]:
            files[cmd+'.cmd']=starter+mode.encode()+b'\r\npause\r\n'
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
    return dict(files=count,sha256=hashlib.sha256(output.read_bytes()).hexdigest(),bytes=output.stat().st_size,local=True if internal or business19 else profile['data']['test'])

def pack(home):
    profile=json.loads((home/'store.json').read_bytes())
    seller=HOME/'template'
    output=home/'KhietLabs-Ops-19-Windows.zip'
    meta=build(profile,output,issuer(),seller/'template.zip',load(seller/'template.klo')['sha256'])
    (home/'retail19-package.json').write_text(json.dumps(meta,indent=2))
    return meta
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('path',type=Path)
    print(pack(parser.parse_args().path))
