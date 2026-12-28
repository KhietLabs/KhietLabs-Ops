"""Side-by-side upgrade for the same Windows account and the same signed shop."""
from contextlib import ExitStack
from pathlib import Path
import json,os,shutil,secrets,stat
from .inputs import check
from .verify_install import verify
from .online13 import grant,load,policy
from .business import sanity
from .teams import decode_database

def ordinary(path):
    check(not path.is_symlink() and not (path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT),'link')

def migrate(source,app):
    import msvcrt
    source=source.resolve(strict=True)
    app=app.resolve(strict=True)
    old=source/'KhietLabs Shift Review'
    if not old.is_dir():old=source
    root=old/'local'
    target=app/'local'
    check(root.is_dir() and root.resolve()!=target.resolve() and not target.exists(),'destination')
    ordinary(root)
    check(not app.is_relative_to(root) and not root.is_relative_to(app),'destination')
    verify(old.parent)
    verify(app.parent)
    expected=json.loads((app/'store.json').read_bytes())
    policy(expected)
    check(json.loads((old/'store.json').read_bytes())==expected,'shop')
    with ExitStack() as locks:
        for name in ('purchase.lck','supervisor18.lock','office.lck'):
            file=root/name
            if file.exists():
                ordinary(file)
                stream=locks.enter_context(file.open('r+b'))
                msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        key=root/'license13.klo'
        ordinary(key)
        state=load(key)
        check(state['profile']==expected and (state['receipt'] or state.get('accepted')),'license')
        g=grant(key) if state['receipt'] else None
        skip={'guard18.json','MO-KHIETLABS.html','MUA-KHIETLABS.html','purchase.lck','supervisor18.lock','office.lck'}
        jobs=[]
        for src in root.rglob('*'):
            ordinary(src)
            if src.is_dir():continue
            check(src.is_file(),'source')
            if src.name in skip or src.suffix in ('.part','.lck','.lock'):continue
            check(not src.name.endswith(('-journal','-wal','-shm')),'busy')
            jobs.append((src,src.stat().st_size,src.stat().st_mtime_ns))
        check(shutil.disk_usage(app).free>sum(x[1] for x in jobs)+10_000_000,'space')
        stage=app/('upgrade-'+secrets.token_hex(6))
        stage.mkdir()
        for src,size,stamp in jobs:
            out=stage/src.relative_to(root)
            out.parent.mkdir(exist_ok=True,parents=True)
            with src.open('rb') as inp,out.open('xb') as dest:shutil.copyfileobj(inp,dest)
            check(out.stat().st_size==size and src.stat().st_mtime_ns==stamp,'changed')
        check(load(stage/'license13.klo')==state,'license')
        if g:
            vault=stage/'business.db.teams'/('team-'+g['team']+'.klo')
            if vault.exists():sanity(decode_database(vault.read_bytes()),g['team'],g)
            else:check(not (stage/'initialized18').exists(),'missing')
        else:check(not (stage/'initialized18').exists(),'missing')
        check(not target.exists(),'destination')
        stage.rename(target)
        return bool(g)

def main():
    print('Đóng cửa sổ chạy KhietLabs cũ. Giữ bản sao lưu riêng. Chỉ nâng cấp trên cùng máy và tài khoản Windows.')
    print('Dùng bộ cài vừa giải nén, chưa chạy. Thư mục cũ sẽ được giữ nguyên.')
    source=input('Dán đường dẫn thư mục cũ chứa MO-KHIETLABS.cmd > ').strip().strip('"')
    if not source:return
    try:
        activated=migrate(Path(source),Path.cwd())
        print('Đã chuyển giấy phép và dữ liệu.' if activated else 'Đã chuyển trạng thái đơn đang xử lý.')
        print('Mở MO-KHIETLABS.cmd ở thư mục mới. Chỉ vận hành một bản, không mở lại bản cũ đồng thời.')
    except Exception:
        raise SystemExit('Chưa chuyển dữ liệu. Kiểm tra cùng tài khoản, đúng thư mục, dung lượng và ứng dụng cũ đã đóng. Nếu từng mở bản mới, giải nén lại vào thư mục khác. Không thanh toán lại.') from None
if __name__=='__main__':main()
