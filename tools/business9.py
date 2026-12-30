"""Build an offline, organization-specific delivery from a reviewed Windows archive."""
import argparse,hashlib,json,sys,zipfile,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nacl.signing import SigningKey
from shiftops.business import entitlement
from shiftops.teams import protect
from shiftops.publisher import PUBLIC
from scan import check
from verify_delivery import verify

BASE='KhietLabs Shift Review/'
def build(archive,digest,license_file,key_path,out,extras=None):
    grant=entitlement(license_file)
    if not re.fullmatch('[a-f0-9]{64}',digest) or hashlib.sha256(archive.read_bytes()).hexdigest()!=digest:
        raise ValueError('wrong_base')
    signer=SigningKey(protect(key_path.read_bytes(),True))
    if bytes(signer.verify_key).hex()!=PUBLIC:raise ValueError('publisher')
    with zipfile.ZipFile(archive) as z:
        if z.testzip():raise ValueError('crc')
        files={}
        for name in z.namelist():
            data=z.read(name)
            if not name.startswith(BASE) or name in files or not check(name,data):raise ValueError('content')
            files[name]=data
    if PUBLIC.encode() not in files[BASE+'shiftops/publisher.py']:raise ValueError('base_publisher')
    files[BASE+'organization.json']=license_file.read_bytes()
    files['MO-KHIETLABS.cmd']=b'@echo off\r\nsetlocal\r\ncd /d "%~dp0KhietLabs Shift Review" || exit /b 1\r\ncall "Business.cmd"\r\n'
    files['HUONG-DAN.md']=files.get(BASE+'docs/OPERATIONS.md',(Path(__file__).resolve().parents[1]/'docs/OPERATIONS.md').read_bytes())
    if extras:
        for k,v in extras.items():
            if (not k.startswith('kiem-tra/') and k!='XEM-TRUOC.html') or k in files:raise ValueError('extra')
            files[k]=v.read_bytes()
    files['VERIFY-KEY.txt']=(PUBLIC+'\n').encode()
    for k,v in files.items():
        if not check(k,v) or k.endswith(('.klo','.klb','.pem','.db','.lck')):raise ValueError('private_content')
    files['SHA256SUMS.txt']=''.join(hashlib.sha256(d).hexdigest()+'  '+n+'\n' for n,d in sorted(files.items())).encode()
    files['SHA256SUMS.sig']=signer.sign(files['SHA256SUMS.txt']).signature
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for n,d in sorted(files.items()):z.writestr(n,d)
    count=verify(out,PUBLIC)
    return dict(files=count,bytes=out.stat().st_size,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                edition=grant['edition'],team=grant['team'],seats=grant['seats'],public=PUBLIC)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for n in ('archive','license-file','key-path','out'):parser.add_argument('--'+n,type=Path,required=True)
    parser.add_argument('--digest',required=True)
    print(json.dumps(build(**vars(parser.parse_args())),indent=2))
