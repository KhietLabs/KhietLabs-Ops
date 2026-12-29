"""Only for the operator. No local credential prompts."""
import logging
from retail20 import execute,keyfile
logging.disable(logging.CRITICAL)
def main():
    origin=keyfile()[1]['origin']
    while True:
        print('\nKHIETLABS OPS    /    QUẢN LÝ CỬA HÀNG')
        print(origin)
        print('99.000đ · 30 ngày lịch UTC · 3 tài khoản · 1 máy chủ · tối đa 20 đơn mới mỗi 24 giờ')
        print('1   Đơn gần nhất và tình trạng giao bản quyền')
        print('2   Xem và trả lời yêu cầu từ khách')
        print('3   Xác minh tải xuống và trạng thái mở bán')
        print('4   Tạm ngừng nhận đơn mới')
        print('5   Mở lại sau khi tạm dừng')
        print('6   Doanh số, giao giấy phép và hỗ trợ · 1 / 7 / 30 ngày')
        print('7   Lượt xem, mẫu miễn phí và lượt tải · EXE và ZIP')
        print('0   Thoát')
        try:
            key=input('Chọn > ').strip()
            if not key or key=='0':return
            action={'1':'orders','2':'support','3':'verify','4':'pause','5':'open','6':'summary','7':'reach'}.get(key)
            if not action:continue
            if key in ('4','5'):
                word='DUNG' if key=='4' else 'MO BAN'
                if input('Gõ '+word+' để xác nhận > ')!=word:continue
            execute(action)
        except (EOFError,KeyboardInterrupt):return
        except Exception:print('Chưa xác nhận kết quả. Kiểm tra kết nối, trạng thái thực tế và phiên Wrangler của KhietLabs.')
if __name__=='__main__':main()
