"""Issue a short-lived QA pass for an external phone, or immediately expire that pass."""
from pathlib import Path
from hashlib import sha256
import os, sys, secrets, io, datetime, time, base64, webbrowser
from observer14 import Monitor, HOME, ICT
PAGE=HOME/'KIEM-TRA-BANG-DIEN-THOAI.html'

def authorize(m,valid_seconds):
    token=secrets.token_hex(24)
    until=int(time.time()+valid_seconds)
    m.query('INSERT OR REPLACE INTO phone_access(id,digest,expires) VALUES(1,?,?)',[sha256(token.encode()).hexdigest(),until*1000])
    return token,until

def issue(m,show=True):
    sys.path.insert(0,str(Path(os.environ['SR_LAB'])/'qr'))
    import qrcode
    from qrcode.image.svg import SvgPathFillImage
    token,until=authorize(m,48*3600)
    link=m.url('observer')+'/mobile#'+token
    qr=qrcode.QRCode(border=4,box_size=8,error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(link)
    qr.make(fit=True)
    buf=io.BytesIO()
    qr.make_image(image_factory=SvgPathFillImage).save(buf)
    img=base64.b64encode(buf.getvalue()).decode()
    expires=datetime.datetime.fromtimestamp(until,ICT).strftime('%H:%M %d/%m/%Y')
    assert not PAGE.is_symlink()
    PAGE.write_text(f"""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="referrer" content="no-referrer">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>KhietLabs · Kiểm tra bằng điện thoại</title>
    <style>body{{background:#0b1827;color:white;margin:0;font:16px/1.55 system-ui}}main{{width:min(92%,580px);margin:36px auto}}
    strong,a{{color:#62edc8}}h1{{font-size:30px;line-height:1.17;letter-spacing:-1px}}p,li{{color:#b6c9db}}li{{margin:10px 0}}
    img{{display:block;width:min(100%,340px);height:auto;margin:24px auto;background:white}}</style><main>
    <strong>KhietLabs Ops · Kiểm tra riêng P14</strong><h1>Kiểm chứng bằng điện thoại</h1>
    <p>Chỉ dùng mã này để thử. Mã hết hạn lúc {expires} ICT. Giữ riêng mã và đường dẫn. Không phải QR chuyển khoản.</p>
    <img alt="Quét bằng camera điện thoại" width="340" height="340" src="data:image/svg+xml;base64,{img}">
    <ol><li>Bật dữ liệu di động, tắt Wi-Fi trên điện thoại và quét bằng camera. Giữ trang trong trình duyệt.</li>
    <li>Lưu công việc trên máy tính. Bạn có thể tắt máy, ghi lại thời điểm rồi chờ 10–15 phút.</li>
    <li>Bấm Cập nhật trên điện thoại, đối chiếu giờ mới nhất. Chọn Thử quy trình trên thiết bị này. Bốn dấu kiểm gồm cả kiểm tra chữ ký ngay trên trình duyệt.</li></ol>
    <p>Thanh toán mô phỏng, không trừ tiền. Đây là chứng từ thử. Một lần thử trên một trình duyệt cho mỗi khung 30 phút.</p>
    <a href="{link}" rel="noreferrer">Mở thử ngay trên trình duyệt máy tính</a>
    <p>Tạo lại hoặc vô hiệu hóa mã trong mục M hoặc V của công cụ chủ cửa hàng.</p></main></html>""",'utf8')
    if show:webbrowser.open(PAGE.as_uri())
    print('Mã riêng sẵn sàng đến',expires,'ICT')
    return token

def revoke(m):
    m.query('UPDATE phone_access SET expires=0 WHERE id=1')
    print('Đã thu hồi quyền thử bằng mã hiện tại.')

if __name__=='__main__':
    try:
        cmd=sys.argv[1]
        if cmd=='issue':issue(Monitor())
        elif cmd=='revoke':revoke(Monitor())
    except Exception as exc:sys.exit('Không cập nhật được mã thử · '+type(exc).__name__)
