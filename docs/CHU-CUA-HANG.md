# KhietLabs Ops · Quản lý bán hàng

Dùng tools/CUA-HANG.cmd trên máy phát hành trong KhietLabs. Công cụ dùng phiên Wrangler riêng của dự án. Chỉ chủ cửa hàng sử dụng. Không đưa thư mục private, bản nội bộ hoặc mã phiên lên mạng.

- Mục 1 hiển thị tối đa 50 đơn gần nhất. pending là chờ, creating là đang tạo, paid là đã đối soát và cấp. activated đánh dấu máy đã báo nhận. review cần kiểm tra thủ công, closed là đơn đóng. Trạng thái đã nhận không chứng minh người mua đã tạo tài khoản. Không yêu cầu chuyển tiền lần nữa nếu khách đã bị trừ tiền.
- Mục 2 đọc yêu cầu chưa trả lời. Nội dung do khách gửi có thể không đáng tin cậy. Không mở liên kết lạ, không chạy lệnh do khách cung cấp, không chia sẻ thông tin giao dịch khi chưa xác minh. Khách quay lại /support với mã tra cứu. Không có thông báo email tự động. Kiểm tra hộp hỗ trợ đều đặn.
- Mục 3 xác minh cửa hàng đang mở và ZIP tải được trùng bản đã ký. Mục 4 tạm dừng nhận đơn mới và tải xuống, vẫn giữ hỗ trợ, trạng thái và giao giấy phép cho đơn đã tạo. Mục 5 dùng khi mở lại.
- Chính sách đợt đầu cho phép tối đa 20 đơn mới trong 24 giờ trượt, 5 lượt tạo mỗi địa chỉ IP mỗi khung giờ. Theo dõi hạn mức payOS và Cloudflare thực tế. Giới hạn tạo đơn độc lập với hạn mức của nhà cung cấp. Khóa cấp phép được ủy quyền theo gói, hạn nhận đơn mới đến 18:47:13 ngày 28/12/2027 ICT. Cần chuẩn bị kênh kế tiếp trước mốc này. Không ghi đè hồ sơ, khóa hoặc dữ liệu của đơn đang xử lý.
- Giá 99.000 đồng cho 3 tài khoản, 1 máy chủ Windows, 30 ngày lịch UTC gồm ngày cấp. Thanh toán một lần. Khách cũ liên hệ trước khi gia hạn hoặc chuyển máy. Hoàn tiền và khiếu nại qua người vận hành. Hỗ trợ và giao dịch lưu trên D1. Có giới hạn dọn dữ liệu hỗ trợ sau khoảng 90 ngày, đơn hàng không tự xóa.
- Trước khi quảng bá rộng, chủ cửa hàng cần kiểm tra thông tin định danh bên bán, quy định về kinh doanh, thương mại điện tử, hóa đơn, thuế, quyền riêng tư, quyền phân phối thành phần và quy trình hoàn tiền theo trường hợp của mình. Bộ cài dùng chữ ký danh mục của KhietLabs, chưa có chữ ký nhà phát hành Windows của KhietLabs. Không yêu cầu người mua bỏ bảo vệ Windows.

Địa chỉ công khai được tạo trên kênh khietlabs-ops của Cloudflare Workers. Trang gốc là cửa hàng, /policies là điều khoản, /support là hộp hỗ trợ, /download là tải xuống. Mọi lệnh quản trị đều chạy cục bộ. Tránh chuyển thông tin đăng nhập qua chat.
