"""Publisher console. Never distributed to customers. No provider calls unless explicitly selected."""
from __future__ import annotations
import getpass
import hashlib
import json
import logging
from pathlib import Path
import secrets
import sqlite3
import sys
import time
import warnings

from merchant10 import Merchant,previous
from shiftops.business import canonical
from shiftops.inputs import check,Invalid,parse_json
from shiftops.publisher import PUBLIC
from shiftops.teams import protect
from nacl.signing import SigningKey

ROOT=Path(__file__).resolve().parents[3]/'private'
STORE=ROOT/'P11-Publisher'
CONFIG=STORE/'account.klo'
ISSUER=ROOT/'P9-Publisher'/'issuer.klo'
LEDGER=STORE/'orders.db'


def save_account(path,client_id,api_key,checksum_key):
    fields=dict(client_id=client_id,api_key=api_key,checksum_key=checksum_key)
    check(all(v.isascii() and v.isprintable() and not any(c.isspace() for c in v)
              and 12<=len(v)<=256 for v in fields.values()),'account')
    check(len(set(fields.values()))==3,'account')
    blob=protect(canonical(fields))
    check(protect(blob,True)==canonical(fields),'account')
    with path.open('xb') as f:f.write(blob)


def export(folder,doc):
    from shiftops.billing import verify
    bill=verify(doc)
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/(str(bill['order'])+'-'+bill['kind']+'.json')
    raw=canonical(doc)
    if path.exists():check(path.read_bytes()==raw,'file_conflict')
    else:
        with path.open('xb') as f:f.write(raw)
    return path.name


def pending(db):
    return db.execute("SELECT code FROM orders WHERE stage='PENDING' ORDER BY rowid").fetchall()


def sync(service,folder,only=None,delay=.5):
    rows=[(only,)] if only else pending(service.db)
    results={}
    for i,(code,) in enumerate(rows):
        if i and delay:time.sleep(delay)
        try:
            doc=service.reconcile(code)
            results[code]=export(folder,doc)
        except Exception:
            results[code]='Cần kiểm tra riêng, chưa xuất chứng từ'
    return results


def ledger_status(ledger):
    if not ledger.is_file():return {}
    with sqlite3.connect(ledger.as_uri()+'?mode=ro',uri=True) as db:
        check(db.execute('pragma quick_check').fetchone()[0]=='ok','ledger')
        return dict(db.execute('SELECT stage,count(*) FROM orders GROUP BY stage'))


def status():
    print('KhietLabs · Quầy thu tiền P11')
    print('Đã lưu cấu hình tại máy' if CONFIG.is_file() else 'Chưa kết nối tài khoản payOS')
    print('Phân bố đơn',ledger_status(LEDGER))
    print('Kiểm tra tại máy không gọi API và không tạo đơn.')


def console():
    status()
    if '--status' in sys.argv:return
    check(sys.stdin.isatty(),'terminal')
    warnings.simplefilter('error',getpass.GetPassWarning)
    print('\n1  Lưu thông tin kênh payOS bằng tài khoản Windows này')
    print('2  Tạo liên kết thu tiền thật cho hợp đồng đã duyệt')
    print('3  Đối chiếu tất cả đơn chờ một lần')
    print('4  Theo dõi đơn chờ tối đa 15 phút')
    print('5  Đối chiếu lại một đơn hoặc xuất lại biên nhận')
    print('6  Khôi phục đơn bị gián đoạn khi khởi tạo')
    print('0  Thoát')
    choice=input('Chọn thao tác > ').strip()
    if choice not in ('1','2','3','4','5','6'):return
    STORE.mkdir(exist_ok=True)
    if choice=='1':
        check(not CONFIG.exists(),'account_exists')
        print('Chỉ nhập tại máy tin cậy. Không gửi các khóa qua chat.')
        save_account(CONFIG,getpass.getpass('Client ID > '),getpass.getpass('API key > '),getpass.getpass('Checksum key > '))
        print('Đã lưu khóa bằng DPAPI. Chưa kiểm tra với payOS.')
        return
    check(CONFIG.is_file(),'missing_account')
    if choice=='2':
        base=previous(Path(input('Đường dẫn giấy phép gốc hoặc biên nhận gần nhất > ').strip().strip('"')))
        amount=int(input('Số tiền VND theo hợp đồng > '))
        seats=int(input('Tổng số tài khoản sau giao dịch > '))
        expires=input('Ngày hết hạn mới YYYY-MM-DD, bỏ trống để giữ hạn > ').strip() or base['expires']
        url=input('URL HTTPS về trang của đơn vị > ').strip()
        code=secrets.randbelow(8*10**12)+10**12
        print('Khách hàng',base['customer'],'·',base['team'],'·',amount,'VND ·',seats,'tài khoản ·',expires or 'vĩnh viễn','· Mã',code)
        check(input('Kiểm tra điều khoản. Nhập lại mã đơn để tạo liên kết thu thật > ').strip()==str(code),'cancel')
    elif choice in ('5','6'):
        code=int(input('Mã đơn > '))
        if choice=='6':link=input('Payment link ID đã đối chiếu thủ công trên payOS > ').strip()
    key=SigningKey(protect(ISSUER.read_bytes(),True))
    check(bytes(key.verify_key).hex()==PUBLIC,'publisher')
    logging.disable(logging.CRITICAL)
    from payos import PayOS
    import httpx
    with httpx.Client(timeout=12,trust_env=False,follow_redirects=False) as http:
        sdk=PayOS(**parse_json(protect(CONFIG.read_bytes(),True).decode()),base_url='https://api-merchant.payos.vn',
                  max_retries=0,timeout=12,http_client=http)
        service=Merchant(LEDGER,key,sdk,secure=True)
        out=STORE/'chung-tu'
        try:
            if choice=='2':print(export(out,service.create(base,code,amount,seats,expires,url)))
            elif choice=='6':print(export(out,service.reconcile(code,link)))
            elif choice=='5':print(sync(service,out,code))
            else:
                end=time.monotonic()+900
                while True:
                    print(sync(service,out))
                    if choice!='4' or not pending(service.db) or time.monotonic()+60>end:break
                    time.sleep(60)
            print('Thư mục xuất',out)
        finally:service.db.close()


if __name__=='__main__':
    try:console()
    except KeyboardInterrupt:sys.exit('Đã dừng. Kiểm tra mã đơn trước khi thao tác lại.')
    except Invalid as err:sys.exit('Chưa hoàn tất · '+str(err))
    except Exception:sys.exit('Thao tác chưa hoàn tất. Đối chiếu sổ và payOS trước khi tạo đơn khác.')
