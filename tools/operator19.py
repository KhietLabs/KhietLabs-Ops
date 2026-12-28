"""Vendor-only local console. No network, payments, publication or automatic issuance."""
from types import SimpleNamespace
from pathlib import Path
from channel19 import HOME,issue,directory,customer19,parse_json,check
from verify_delivery import verify
import hashlib,os

def choose(paths):
    rows=sorted(paths)
    check(rows,'empty')
    for i,p in enumerate(rows,1):print(f'{i:3d}   {p.name if p.is_dir() or p.suffix==".klreq" else p.parent.name[:10]}')
    n=int(input('Chọn số > '))
    check(1<=n<=len(rows),'choice')
    return rows[n-1]

def review():
    archive=directory()/'KhietLabs-Ops-19-Windows-RC1.zip'
    info=parse_json((directory()/'metadata.json').read_text())
    check(verify(archive,customer19.PUBLIC)==info['files'] and hashlib.sha256(archive.read_bytes()).hexdigest()==info['sha256'],'package')
    print('Gói RC1 đã xác minh. Không kèm giấy phép. Chưa công bố.')
    print(archive)
    print('SHA-256',info['sha256'])

def provision(mode):
    folder=HOME/'requests'
    folder.mkdir(exist_ok=True)
    print('Chỉ dùng tệp yêu cầu đã xác nhận nguồn trong',folder)
    req=choose(folder.glob('*.klreq'))
    check(req.is_file() and not req.is_symlink() and req.stat().st_size<=16384,'request')
    original=req.read_bytes()
    profile=parse_json(original.decode('utf-8-sig'))
    check(profile['format']==customer19.FORMAT,'format')
    previous=None
    if mode!='1':
        print('Chọn giấy phép gốc hoặc bản gia hạn mới nhất của tổ chức.')
        previous=choose((HOME/'entitlements').glob('*/KHIETLABS.klorg'))
        old=customer19.signed(parse_json(previous.read_text(encoding='utf-8')))['grant']
        customer=old['customer']
        seats,expires=old['seats'],old['expires']
        print('Hiện tại',customer,seats,'tài khoản, hạn UTC',expires)
    else:customer=input('Tên tổ chức > ').strip()
    if mode!='3':
        seats=int(input('Số tài khoản tại bản cài > '))
        expires=input('Ngày cuối hiệu lực UTC YYYY-MM-DD > ').strip()
    print('Xác nhận',customer,'·',seats,'tài khoản ·',expires,'· mã yêu cầu',hashlib.sha256(original).hexdigest()[:16])
    if input('Nhập CAP để ký ngoại tuyến, Enter để hủy > ')!='CAP':return
    check(req.read_bytes()==original,'changed')
    print(issue(SimpleNamespace(request=req,previous=previous,additional=mode=='3',customer=customer,seats=seats,expires=expires)))

def main():
    while True:
        print('\nKHIETLABS OPS 19  /  QUẢN LÝ CẤP PHÉP NGOẠI TUYẾN')
        print('1   Tổ chức mới\n2   Gia hạn cùng thiết bị\n3   Cấp thêm trạm cùng tổ chức\n4   Kiểm tra bộ cài khách hàng\n5   Đối chiếu báo cáo 30 ngày\n0   Thoát')
        try:
            mode=input('Chọn > ').strip()
            if mode in ('','0'):return
            if mode=='4':review()
            elif mode=='5':
                from field19 import inspect_folder
                print('Chọn thư mục đợt nghiệm thu trong',HOME/'field')
                result=inspect_folder(choose(p for p in (HOME/'field').iterdir() if p.is_dir() and not p.is_symlink()))
                print('Khớp chữ ký và dữ liệu kỹ thuật của',result['stations'],'trạm. Cần xác minh thực địa và duyệt riêng.')
            elif mode in ('1','2','3'):provision(mode)
        except (EOFError,KeyboardInterrupt):return
        except Exception:print('Không hoàn tất. Kiểm tra tệp yêu cầu, danh sách giấy phép, tài khoản Windows và ngày hiệu lực.')
if __name__=='__main__':main()
