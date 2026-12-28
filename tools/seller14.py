"""Local preview and publishable terms from the operator's approved words only."""
from pathlib import Path
import re,json,html,os
from urllib.parse import urlsplit
from host13 import HOME,check,Invalid
from datetime import datetime,timezone

FIELDS={'seller':'Tên người hoặc đơn vị bán','support':'Email hỗ trợ công khai','reply':'Thời gian phản hồi hỗ trợ',
    'terms':'Phạm vi giấy phép, chuyển máy, thay đổi và gia hạn','refund':'Điều kiện, kênh yêu cầu và thời gian xử lý hoàn tiền',
    'privacy':'Chính sách bảo mật, thời gian lưu, nơi xử lý dữ liệu và quyền của khách',
    'invoice':'Thuế, hóa đơn và giá cuối cùng phải trả'}
FILE=HOME/'public-details.json'
def validate(data):
    check(set(data)==set(FIELDS),'fields')
    for k,v in data.items():
        check(type(v) is str and 2<=len(v.strip())<=6000 and not any(ord(c)<32 and c not in '\r\n\t' for c in v),'empty_'+k)
    check(re.fullmatch(r'[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+[.][A-Za-z]{2,}',data['support']),'email')
    check(not data['support'].lower().endswith(('.test','.invalid','.example','@example.com','@example.org')),'email')
    return data
def render(data,origin='/'):
    validate(data)
    esc=lambda s:html.escape(str(s),quote=True)
    body=''.join('<h2>'+esc(title)+'</h2><p>'+esc(data[k])+'</p>' for k,title in FIELDS.items())
    return """<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>KhietLabs · Điều khoản và hỗ trợ</title>
    <style>body{max-width:760px;margin:auto;padding:36px 6%;font:17px/1.6 'Segoe UI',sans-serif;color:#e9f4fa;background:#0b1622}
    a{color:#70edcf}h1{letter-spacing:-.04em;line-height:1.2}h2{font-size:18px;margin-top:32px}p{color:#b8ccdb;white-space:pre-wrap;overflow-wrap:anywhere}</style>
    <main><a href="/">KhietLabs Ops</a><h1>Điều khoản và hỗ trợ</h1><p>Giao dịch một lần qua payOS. Chỉ tạo đơn trên máy Windows cần dùng. Giấy phép tính theo ngày lịch UTC, kể cả ngày cấp. Khi ngân hàng đã trừ tiền, giữ mã đơn và liên hệ hỗ trợ. Không gửi mật khẩu, thư mục local hoặc OTP.</p>"""+body+'</main></html>'
def approved():
    check(FILE.is_file() and not FILE.is_symlink(),'Chọn H để hoàn tất thông tin người bán trước khi mở bán')
    raw=FILE.read_text('utf8')
    try:d=json.loads(raw)
    except ValueError:raise Invalid('Kiểm tra định dạng hồ sơ cửa hàng')
    check(type(d) is dict,'fields')
    validate(d)
    return render(d)
def prepare():
    if not FILE.exists():
        with FILE.open('x',encoding='utf8') as f:json.dump(dict.fromkeys(FIELDS,''),f,indent=2,ensure_ascii=False)
        print('Đã tạo hồ sơ trống tại',FILE)
    print('Chỉ điền thông tin đã duyệt để hiển thị công khai. Không nhập khóa. Lệnh này chỉ lưu vào máy.')
    data=json.loads(FILE.read_text('utf8'))
    for k,v in FIELDS.items():
        s=input(v+' (Enter để giữ nguyên) > ').strip()
        if s:data[k]=s
    page=render(data)
    print('Xem lại thông tin dự kiến công khai')
    for k,v in FIELDS.items():print(v,'·',data[k])
    check(input('Gõ LƯU để xác nhận nội dung > ')=='LƯU','cancel')
    if any(json.loads(FILE.read_text('utf8')).values()):
        old=FILE.with_name('details-'+datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')+'.json')
        old.write_bytes(FILE.read_bytes())
    tmp=FILE.with_suffix('.pending')
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False),'utf8')
    os.replace(tmp,FILE)
    (HOME/'preview-policy.html').write_text(page,'utf8')
    print('Đã lưu bản xem trước cục bộ. Chưa đăng lên Internet.')
if __name__=='__main__':
    try:prepare()
    except Invalid as exc:raise SystemExit('Cần kiểm tra hồ sơ · '+str(exc))
