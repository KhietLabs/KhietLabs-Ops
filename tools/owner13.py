"""Operator menu. No scheduled tasks, no automatic deployment or live purchase."""
import logging, subprocess, sys
from pathlib import Path

def main():
    print("""
KhietLabs Business 14 · Dành cho chủ cửa hàng

G   Xem giám sát từ Cloudflare trong 24 giờ gần nhất
M   Tạo lại mã kiểm tra 48 giờ trên điện thoại, vô hiệu hóa mã cũ
V   Thu hồi mã kiểm tra trên điện thoại
H   Soạn thông tin người bán, hỗ trợ và chính sách trong máy

T   Thử riêng 2.000 đồng qua Cloudflare, đăng nhập và mở bản cài đã ghép

1   Mở nghiệm thu 2.000 đồng ngay trên máy này
2   Kiểm tra đơn, xác nhận payOS và bản quyền trên máy này
3   Thiết lập thử riêng qua Cloudflare, chỉ cho phép máy đã ghép
4   Kiểm tra đơn và bản quyền thử riêng qua Cloudflare
5   Xem danh sách đơn thử riêng trên Cloudflare
6   Tạm dừng nhận đơn thử riêng
7   Triển khai cửa hàng công khai với gói và giá riêng
8   Xem danh sách đơn cửa hàng công khai
9   Tạm dừng tạo đơn công khai, giữ đối soát

L   Đăng nhập Cloudflare bằng trình duyệt cho riêng KhietLabs
K   Kiểm tra kết nối Cloudflare và workers.dev
X   Đăng xuất phiên Wrangler riêng này

0   Thoát

Không gửi token hay khóa qua chat. Đây là kênh thật. Không trả tiền hai lần.
""")
    items={'1':['pilot13.py','--amount','2000'],'2':['receipt13.py'],'3':['cloud13.py','trial'],
           '4':['receipt13.py','--cloud'],'5':['cloud13.py','report','--trial'],
           '6':['cloud13.py','pause','--trial'],'7':['cloud13.py','publish'],
           '8':['cloud13.py','report'],'9':['cloud13.py','pause']}
    items.update(T=['trial13.py'],L=['oauth13.py','login'],K=['oauth13.py','check'],X=['oauth13.py','logout'],G=['report14.py','--open'])
    items['H']=['seller14.py']
    items.update(M=['phone14.py','issue'],V=['phone14.py','revoke'])
    selected=input('Chọn thao tác > ').strip().upper()
    if selected not in items:return 0
    name,*args=items[selected]
    return subprocess.call([sys.executable,'-B',str(Path(__file__).with_name(name)),*args])
if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    sys.exit(main())
