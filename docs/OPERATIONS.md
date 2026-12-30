# KhietLabs Ops 19 RC1 · Tài liệu triển khai trên Windows

## 1. Bắt đầu trong một thư mục mới

Bản ứng viên dành cho thử nghiệm có giám sát. Đối chiếu SHA-256 với nhà cung cấp qua kênh độc lập trước khi mở. Giải nén vào thư mục riêng thuộc quyền người dùng trên ổ cục bộ. Không giải nén đè hoặc chạy từ thư mục đồng bộ. Giữ kín toàn bộ thư mục local. Bộ cài có chữ ký danh mục tệp riêng của KhietLabs. Chưa có chứng nhận chữ ký Windows của KhietLabs.

- **Bản khách hàng**. Chạy MO-KHIETLABS.cmd. Lần đầu chương trình tạo DE-NGHI.klreq cạnh lệnh mở. Chỉ chuyển tệp yêu cầu này cho đơn vị cấp phép qua kênh đã xác nhận. Tệp chứa khóa công khai riêng của bản cài. Nhận KHIETLABS.klorg và đặt cạnh lệnh mở. Mở lại trên cùng tài khoản Windows. Mỗi trung tâm, máy dự phòng hoặc trạm độc lập cần yêu cầu riêng cùng tổ chức. Máy truy cập qua trình duyệt dùng chứng thư thiết bị riêng. Khi gia hạn, đóng phiên, lưu giấy phép cũ riêng và dùng bản mới đúng thiết bị. Không đổi khách hàng trên kho cũ.
- **Bản nội bộ**. Dùng MO-BEN-BI.cmd để có giám sát. Giấy phép nội bộ có sẵn, không phát cho khách.
- Tạo quản trị viên, bật TOTP, bảo quản mã khôi phục riêng. Giữ tiến trình giám sát mở. Khi đang chạy, truy cập KhietLabs Shift Review/local/MO-KHIETLABS.html trên máy. Đường dẫn kích hoạt đầu tiên là riêng tư. Không chia sẻ. Tiến trình có thể khởi động lại ứng dụng bị dừng bất thường trong phiên Windows. Sau khi Windows khởi động lại cần khởi chạy lại. Chưa tự chạy như dịch vụ Windows.

## Đo độ sẵn sàng

Quản trị viên tại máy chủ mở **Độ tin cậy → Giám sát 24/7**. Chọn 24 giờ, 7 hoặc 30 ngày. Kiểm tra từng máy chủ và tín hiệu trạm sau khi ghép. Mục tiêu nội bộ 99,9% cho phép lần lượt 1, 10 hoặc 43 phút lỗi nguyên. Mỗi 30 giây kiểm tra một lần sau khi tạo quản trị viên. Dùng trạng thái xấu nhất đã thấy trong mỗi phút UTC đã kết thúc. Tuyến dự phòng vẫn phục vụ được tính tốt. Phút không có mẫu ghi thiếu, dữ liệu cũ quá 90 giây bị cảnh báo. Các lần lỗi ngắn giữa hai mẫu có thể lọt qua. Theo dõi máy chủ và nhịp trạm chưa chứng minh giao dịch đầu cuối của người dùng. Nhật ký tổng hợp tại local/availability19.sqlite, lưu khoảng 32 ngày, không đi theo bản sao kho nghiệp vụ.

Bấm nút tải để nhận JSON. Bản khách hàng ký bằng khóa của bản cài. Chỉ gửi báo cáo theo thỏa thuận vì có mã trạm, khóa công khai và số liệu hoạt động. Dữ liệu không tự gửi ra ngoài. Khi nghiệm thu, xuất cùng kỳ 30 ngày tại cả trung tâm và các trạm trong vòng 5 phút. Đối chiếu thêm địa điểm, nguồn điện, nhà mạng và quan trắc độc lập.

DO-24H-CUC-BO.cmd tạo phiên diễn tập riêng ba trạm mTLS trong KhietLabs Shift Review/local-lab19. Xem THEO-DOI-24H.html ở đó. Dừng bằng tệp DUNG không có phần mở rộng. Chạy lại cùng thư mục sau khi tắt máy sẽ giữ mốc kết thúc ban đầu. Chỉ dùng kết quả này cho bài thử một máy.

## 2. SLA theo trạm và khách hàng

- Chọn **SLA khách hàng → Thêm SLA**. Ghi mã khách và mã trạm đúng như nguồn cảnh báo. Có thể gán nhiều trạm cho một khách. Mỗi mã trạm chỉ có một cấu hình hiệu lực. Dùng mã trạm duy nhất trong đơn vị. Đây là phân nhóm để tính SLA, không phải phân tách dữ liệu giữa các tổ chức.
- Hạn tính bằng phút theo thứ tự P1 đến P4, tối thiểu 1, tối đa 10.080, không giảm dần. Mặc định 5, 15, 30, 60 phút. Ghi lý do rồi lưu. Bấm **Sửa** để thay đổi hoặc **Đặt lại** để dùng mặc định cho các hồ sơ sau. Xem 25 thay đổi gần nhất trong **Lịch sử SLA**.
- Mỗi hồ sơ mới lưu phiên bản được áp dụng. Với dữ liệu từ nguồn, mốc tính hạn là thời điểm sớm hơn giữa lúc phát sinh và lúc vào hàng. Một cảnh báo cũ mới được nhập sẽ dùng hợp đồng tại lúc nhập. SLA đo tiếp nhận lần đầu, bao gồm ngày nghỉ. Hạn kiểm tra sau khi nhận có thể đổi riêng bằng Ghi tiến độ.
- Chọn **Phòng trực → SLA** rồi chọn khách để xem báo cáo 24 giờ, 7 hoặc 30 ngày. Tỷ lệ đúng hạn chỉ tính trên việc đã nhận hoặc quá hạn chưa nhận. Thời gian P95 chỉ tính hồ sơ đã có mốc nhận. Nhấp tên trạm để chuyển sang việc đang mở tại trạm. Số liệu hợp đồng không tự tạo khoản thu.

## 3. Truy cập qua mạng riêng

1. Chuẩn bị tài khoản và đăng ký TOTP tại máy chủ. Chỉ cấu hình hạ tầng thuộc đơn vị được phép. Dùng IPv4 riêng của máy chủ trong mạng nội bộ hoặc VPN. Địa chỉ 127.0.0.1 chỉ phù hợp thử tại máy.
2. Dừng phiên máy chủ cũ. **THIET-LAP-CONG-TAC.cmd** tạo bộ chứng thư mới trong local/shared17, mặc định cổng 8743. Đặt mật khẩu riêng cho mỗi tệp máy trạm. Công cụ từ chối ghi đè bộ có sẵn. Dùng hồ sơ mới tạo riêng cho bản cài này.
3. Đối chiếu vân tay CA qua kênh độc lập và triển khai clients.crt trong phạm vi do đơn vị kiểm soát. Mỗi máy chỉ nhận một desk-NN.p12, chuyển mật khẩu qua kênh khác. Ghi sổ máy tương ứng với từng số. Giữ kín server.pem, access.klo, members18.klo và các tệp quản trị. Không bỏ qua cảnh báo chứng thư.
4. Chỉ cho phép địa chỉ máy trạm cần thiết tại tường lửa riêng của đơn vị. Mở **MO-CONG-TAC.cmd** trên máy chủ. Quản trị dùng đường cục bộ, người trực truy cập HTTPS theo địa chỉ đã cấp và xác thực TOTP.
5. Nếu mất máy, vào **Độ tin cậy → Máy trạm → Thu hồi**, đối chiếu mã máy rồi xác nhận bằng mật khẩu quản trị. Khóa tài khoản nếu thông tin cá nhân cũng bị lộ. Quyền truy cập bị từ chối ở lớp ứng dụng ngay cả trên kết nối đã mở khi gửi yêu cầu kế tiếp. Tác vụ đã tiếp nhận trước thời điểm thu hồi có thể hoàn tất. Lệnh thu hồi không có nút hoàn tác. Chứng thư có hạn xấp xỉ 90 ngày. Chưa tự động cấp lại hoặc luân chuyển chứng thư.

## 4. Giám sát, dự phòng và khôi phục

### Tại máy

MO-BEN-BI và MO-CONG-TAC chạy một bộ giám sát. Khi tiến trình con thoát bất thường, bộ giám sát chờ 1, 2, 4 giây theo số lần thử, giữ nguyên cổng và dừng nếu cần khởi động lại lần thứ tư trong hai phút. Người trực đăng nhập lại. Kho có khóa ghi độc quyền. Nếu kho đã khởi tạo bị mất, bộ giám sát từ chối tự tạo kho mới. Bộ giám sát không tự giành quyền từ máy chủ khác, không xử lý khi Windows tắt hoặc khi tiến trình còn sống nhưng bị treo.

Khi bật giám sát, sau mỗi lần ghi kho thành công, hệ thống cập nhật thêm một bản mã hóa local/replica18/last.klo. Nếu cập nhật thất bại, kiểm tra quyền ghi, dung lượng và thời điểm bản sao. Bản này có thể cũ, cùng tài khoản Windows và cùng ổ đĩa. Kết hợp ảnh chụp định kỳ và bản sao ngoài máy. **KHOI-PHUC-TAI-MAY.cmd** đọc, xác minh và tạo kho ứng viên trong local/restore18, giữ nguyên kho chính.

### Trung tâm dự phòng

- Dùng **Độ tin cậy → Dự phòng → Kết nối và dự phòng** để ghép trung tâm chính, máy dự phòng và các trạm theo quy trình của đơn vị. Cấu hình đồng bộ chính sách và bật nhận bản sao tại trung tâm dự phòng trước khi bật gửi. Giữ mật khẩu bản sao riêng.
- Trên trung tâm chính, đặt chu kỳ 1, 5 hoặc 15 phút bằng **Đổi chu kỳ**. Đây là khoảng kiểm tra thay đổi. Theo dõi lần gửi thành công và dung lượng kho nhận. Giới hạn kích thước một bản 64 MiB, tổng thư mục nhận 2 GiB. Khi đầy phải lưu trữ theo quy trình của đơn vị. Bản sao chỉ chứa kho, không mang khóa máy chủ, ghép trạm hay mật khẩu truy cập nguồn.
- Sau sự cố, đảm bảo máy chính cũ đã bị cách ly khỏi mọi đường ghi. Đối chiếu thời điểm, kiểm tra bản sao trong giao diện máy dự phòng và dùng **KHOI-PHUC-TU-TRUNG-TAM.cmd**. Nhập mật khẩu riêng tại máy dự phòng. Công cụ chỉ dựng kho ứng viên, không thay đổi dữ liệu đang chạy.
- Với bản nội bộ, thay local/customer19.klo bằng organization.json trong lệnh dưới. Bên trong thư mục KhietLabs Shift Review của bản cài đã xác minh, dùng runtime\python.exe -B -m shiftops.server --business local/customer19.klo --store "đường dẫn kho ứng viên\business.db" để kiểm tra cục bộ. Đối chiếu bản ghi, tài khoản, MFA và SLA. Chỉ cho phép ghi sau khi đã kiểm soát máy chính cũ, kiểm tra phần dữ liệu từ sau lần sao lưu và lập lại cấu hình kết nối riêng. Không chạy hai trung tâm cùng ghi. Không đồng nhất chuyển tuyến chính sách với chuyển kho nghiệp vụ.
