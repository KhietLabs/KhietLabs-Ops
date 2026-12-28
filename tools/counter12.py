"""Console for the publisher's Windows account only. No command creates a transfer."""
from pathlib import Path
import sys, json, time, secrets, logging, datetime as dt, sqlite3
from dispatch12 import Channels, HOME, sales, SigningKey, protect, open_data, check, Invalid
from shiftops.business import entitlement
from issue9 import issue
from business9 import build
from verify_delivery import verify

def customer(service,customer,team,seats,expires,template,template_digest,issuer):
    check(expires and dt.date.fromisoformat(expires)>=dt.datetime.now(dt.timezone.utc).date(),'expiry')
    target=service.home/'customers'/(str(time.time_ns())+'-'+secrets.token_hex(4))
    target.mkdir(parents=True)
    file=target/'organization.json'
    issue(issuer,file,customer,team,seats,expires=expires)
    grant=entitlement(file)
    archive=target/('KhietLabs-12-'+grant['team']+'.zip')
    info=build(template,template_digest,file,issuer,archive)
    invitation=service.invite(grant)
    return archive,invitation,info

def listing(service):
    with service.db() as db:
        rows=db.execute('SELECT * FROM channels ORDER BY rowid').fetchall()
        for index,row in enumerate(rows,1):
            base=open_data(row['base'])
            state='Đã khóa' if row['disabled'] else 'Đã ghép' if row['device'] else 'Chờ ghép'
            plan=service.catalog(db,row['id'],base)
            print(index,base['customer'],'·',base['team'],'·',base['seats'],'chỗ ·',base['expires'] or 'vĩnh viễn','·',state)
            if plan:print('   Giá',format(plan['price'],','),'VND · thêm',plan['extra'],'chỗ · gia hạn',plan['days'],'ngày')
            for r in db.execute('SELECT code,stage,ack,attempts FROM jobs WHERE channel=? ORDER BY rowid DESC LIMIT 5',(row['id'],)):
                print('  #',r['code'],r['stage'],'·',('Máy đã xác nhận' if r['ack'] and r['stage']!='expired' else 'Chưa có xác nhận'))
        return rows

def confirm():
    check(input('Nhập XAC NHAN để lưu, Enter để bỏ qua > ').strip()=='XAC NHAN','cancel')

def main():
    logging.disable(logging.CRITICAL)
    key=SigningKey(protect(sales.ISSUER.read_bytes(),True))
    service=Channels(HOME,key,sales.LEDGER,sales.STORE/'chung-tu')
    if '--status' in sys.argv:
        listing(service)
        return
    check(sys.stdin.isatty(),'terminal')
    print('KhietLabs Ops · Quản lý bản quyền P12')
    print('Chỉ dùng tại máy phát hành. Tuyệt đối không gửi thư mục này cho khách.')
    while True:
        print()
        rows=listing(service)
        print('1  Tạo gói dùng thử và lời mời mới')
        print('2  Đặt giá tự phục vụ cho một đơn vị')
        print('3  Tạo báo giá hợp đồng riêng')
        print('4  Tạm dừng giá tự phục vụ')
        print('5  Cập nhật trạng thái')
        print('0  Đóng')
        mode=input('Chọn > ').strip()
        if mode=='0':return
        if mode=='5':continue
        if mode=='1':
            name=input('Tên khách hàng > ').strip()
            team=input('Mã đơn vị (chữ thường không dấu, số, dấu gạch ngang) > ').strip()
            seats=int(input('Số chỗ dùng thử > '))
            expires=input('Ngày hết hạn YYYY-MM-DD theo UTC > ').strip()
            check(not any(open_data(x['base'])['team']==team for x in rows),'existing_team')
            print('Cấp gói',name,team,seats,'chỗ, đến',expires,'UTC')
            confirm()
            archive,invitation,info=customer(service,name,team,seats,expires,HOME/'template.zip',
                open_data(HOME/'template.klo')['sha256'],sales.ISSUER)
            print('Gói cho khách',archive)
            print('SHA-256',info['sha256'])
            print('Gửi riêng qua kênh đã xác minh',invitation)
            continue
        if mode not in ('2','3','4'):continue
        i=int(input('Số thứ tự đơn vị > '))
        check(1<=i<=len(rows),'customer')
        row=rows[i-1]
        base=open_data(row['base'])
        print(base['customer'],'·',base['team'])
        if mode=='4':
            confirm()
            with service.db() as db:db.execute("UPDATE plans SET policy=X'' WHERE channel=?",(row['id'],))
            print('Đã dừng giá mới. Báo giá đã phát hành vẫn giữ hiệu lực.')
            continue
        amount=int(input('Tổng tiền VND đã phê duyệt > '))
        redirect=input('Đường dẫn HTTPS trở về của đơn vị bán > ').strip()
        if mode=='2':
            extra=int(input('Số chỗ tăng thêm mỗi lần mua > '))
            days=int(input('Số ngày gia hạn mỗi lần (0 nếu vĩnh viễn) > '))
            print(amount,'VND · tăng',extra,'chỗ · thêm',days,'ngày ·',redirect)
            confirm()
            service.plan(row['id'],amount,extra,days,redirect)
        else:
            seats=int(input('Tổng số chỗ sau khi thanh toán > '))
            expires=input('Hạn mới YYYY-MM-DD, Enter để giữ hạn > ').strip() or None
            print(amount,'VND ·',seats,'chỗ ·',expires or base['expires'] or 'vĩnh viễn',redirect)
            confirm()
            print('Mã báo giá',service.quote(row['id'],amount,seats,expires,redirect))
        print('Chưa phát sinh giao dịch. Khách phải duyệt trước khi tạo liên kết.')

if __name__=='__main__':
    try:main()
    except (EOFError,KeyboardInterrupt):pass
    except Invalid as err:sys.exit('Chưa hoàn thành · '+str(err))
    except sqlite3.IntegrityError:sys.exit('Còn đơn mở cho giấy phép này. Hãy kiểm tra trước khi lập đơn mới.')
    except Exception:sys.exit('Kiểm tra dữ liệu nhập, quyền Windows và trạng thái kênh trước khi tiếp tục.')
