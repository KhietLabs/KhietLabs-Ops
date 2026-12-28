"""Business distribution without an embedded license. One independent Windows installation per organization."""
import argparse,os,re,secrets,webbrowser
from datetime import date,datetime,timezone
from pathlib import Path
from nacl.signing import VerifyKey,SigningKey
from .publisher import PUBLIC
from .business import canonical,validate
from .continuity11 import atomic
from .teams import protect
from .inputs import check,parse_json

FORMAT='khietlabs-organization-19'
def signed(doc):
    check(type(doc) is dict and set(doc)=={'data','signature'},'license')
    data=doc['data']
    VerifyKey(bytes.fromhex(PUBLIC)).verify(canonical(data),bytes.fromhex(doc['signature']))
    check(set(data)=={'format','installation','grant','version'} and data['format']==FORMAT,'license')
    check(type(data['version']) is int and data['version']>=1,'license')
    check(re.fullmatch('[a-f0-9]{64}',data['installation']),'license')
    obj=validate(data['grant'])
    check(obj['edition']=='business' and obj['expires'] and obj['team'].startswith('b19-'),'license')
    return data

def safe(path):
    check(path.is_file() and path.stat().st_size<=16384 and not path.is_symlink()
        and path.resolve().parent==path.parent.resolve(),'license')
    return path.read_bytes()

def device_signer(root):
    key=protect(safe(root/'installation19.klo'),True)
    check(len(key)==32,'license')
    return SigningKey(key)

def installation(root):
    return device_signer(root).verify_key.encode().hex()

def export_report(path,report):
    license_data=current(path)
    payload=canonical(dict(format='khietlabs-availability-19',installation=license_data['installation'],
                   revision=license_data['version'],report=report))
    return dict(payload=payload.decode(),signature=device_signer(path.parent).sign(payload).signature.hex())

def current(path):
    doc=parse_json(protect(safe(path),True).decode())
    result=signed(doc)
    check(result['installation']==installation(path.parent),'station')
    return result

def grant(path):
    return current(path)['grant']

def request(root):
    key=root/'installation19.klo'
    if not key.exists():
        check(not (root/'customer19.klo').exists() and not (root/'business.db.teams').exists(),'station')
        with key.open('xb') as f:
            f.write(protect(secrets.token_bytes(32)))
            f.flush()
            os.fsync(f.fileno())
    return dict(format=FORMAT,installation=installation(root))

def accept(root,doc):
    profile=signed(doc)
    check(profile['installation']==installation(root),'station')
    selected=profile['grant']
    check(date.fromisoformat(selected['expires'])>=datetime.now(timezone.utc).date(),'license_expired')
    path=root/'customer19.klo'
    if path.exists():
        old=current(path)
        if profile==old:return path
        check(old['grant']['team']==selected['team'] and old['grant']['customer']==selected['customer'],'tenant')
        check(profile['version']>old['version'] and selected['expires']>=old['grant']['expires'],'conflict')
        vault=root/'business.db.teams'/('team-'+selected['team']+'.klo')
        if vault.exists():
            from .business import sanity
            from .teams import decode_database
            sanity(decode_database(vault.read_bytes()),selected['team'],selected)
    else:check(not (root/'business.db.teams').exists() and not (root/'initialized18').exists(),'station')
    atomic(path,protect(canonical(doc)))
    return path

def configure(app):
    import msvcrt
    root=app/'local'
    root.mkdir(exist_ok=True)
    check(not root.is_symlink() and root.resolve().parent==app.resolve(),'destination')
    with (root/'registration19.lock').open('a+b') as lock, (root/'supervisor18.lock').open('a+b') as supervisor:
        msvcrt.locking(supervisor.fileno(),msvcrt.LK_NBLCK,1)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        req=request(root)
        source=app.parent/'KHIETLABS.klorg'
        if source.exists():return accept(root,parse_json(safe(source).decode('utf-8-sig')))
        if (root/'customer19.klo').exists():
            path=root/'customer19.klo'
            current(path)
            return path
        atomic(app.parent/'DE-NGHI.klreq',canonical(req))
        return None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--desk-tls',action='store_true')
    parser.add_argument('--pair',action='store_true')
    parser.add_argument('--stage',choices=('local','remote'))
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    app=Path.cwd()
    from .verify_install import verify
    verify(app.parent)
    try:path=configure(app)
    except Exception:raise SystemExit('Không thể xác minh giấy phép. Kiểm tra đúng tổ chức, bản cài, phiên bản và hạn dùng. Kho cũ vẫn được giữ.') from None
    if path is None:
        print('Đã tạo DE-NGHI.klreq cạnh MO-KHIETLABS.cmd. Chỉ gửi tệp yêu cầu này cho nhà cung cấp.')
        if not args.no_browser:webbrowser.open((app/'KICH-HOAT.html').as_uri())
        return
    from . import guard18
    if args.pair:
        from .pair17 import main as pair
        pair()
    elif args.stage:
        import getpass
        remote=args.stage=='remote'
        password=getpass.getpass('Mật khẩu bản sao > ') if remote else None
        candidate=guard18.stage(path,app/'local',password,remote)
        print('Kho ứng viên đã xác minh, chưa chuyển quyền ghi.',candidate.parent.parent)
    else:guard18.run(path,app/'local'/'business.db',args.desk_tls,args.no_browser)
if __name__=='__main__':main()
