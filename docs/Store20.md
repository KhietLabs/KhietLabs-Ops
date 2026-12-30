# KhietLabs Ops 20.1 · Giấy phép nhóm nhỏ

**Đã có bản 19.0, 19.1, 19.2 hoặc 20.0 của cửa hàng?** Không tạo đơn mới. Với bộ cài Windows, sao lưu kho, đóng phiên cũ và chọn **Dùng dữ liệu bản cũ** để chuyển sang thư mục mới. Nếu dùng bản ZIP, làm theo hướng dẫn sau. Sao lưu kho, đóng cửa sổ chạy bản cũ và giải nén bộ mới ở nơi riêng. Trước khi mở ứng dụng lần đầu, chạy NANG-CAP-TU-19.cmd trên cùng máy và tài khoản Windows rồi dán đường dẫn thư mục chứa MO-KHIETLABS.cmd cũ. Giữ bản cũ riêng để quay lui. Không chạy hai kho cùng lúc. Dữ liệu phát sinh sau nâng cấp không tự quay về kho cũ. Nâng cấp giữ nguyên ngày hết hạn.

**Giao nhiều việc.** Mở Phòng trực → Giao ca → Tôi phụ trách, chọn tối đa 12 việc trên một trang. Chọn đồng nghiệp và ghi bước tiếp theo. Xem lại trước khi gửi. Người nhận mở Gửi cho tôi và xác nhận. Chủ cũ giữ trách nhiệm đến khi xác nhận. Hạn không được cộng lại. Danh sách Giao ca áp dụng cho toàn phòng trực, độc lập với bộ lọc bên ngoài.

**Rà soát cuối ca.** Vào Phòng trực → Giao ca → Rà soát cuối ca trước khi chọn việc. Lọc theo trạm và nhóm. Xem việc P1 trước, tiếp đến là việc đã báo trưởng ca, quá hạn hoặc thiếu người. Các nhóm có thể trùng nhau. Hạn kiểm tra khác với SLA tiếp nhận. Bấm làm mới để cập nhật mốc thời gian. Trưởng ca và quản trị có thể lưu trang hiện tại thành tệp TXT, tối đa 12 việc mỗi trang. Ghi chú được loại trừ mặc định. Chỉ chia sẻ nội bộ theo quyền của nhóm.

**Trước khi mua.** Có thể lập thử biên bản thủ công tại https://khietlabs-ops.khietlabs.workers.dev/mau-ban-giao-ca bằng dữ liệu mẫu. Công cụ độc lập không đồng bộ với kho doanh nghiệp và không đổi người trực.

## Đo WAN theo yêu cầu

Đăng nhập với quyền quản trị đã xác thực hai bước tại máy chủ. Mở Độ tin cậy → WAN → Đo WAN để thực hiện 6 kết nối HTTPS mới đến dịch vụ KhietLabs. Mỗi yêu cầu chỉ mang mã ngẫu nhiên và thông tin kết nối thông thường. Không gửi hồ sơ sự cố. Ứng dụng kiểm tra phản hồi, lưu tạm kết quả lần đo và tóm tắt lần trước. Có thể tải JSON để so sánh sau này.

Mỗi phút chỉ khởi động được một lượt đo. Lỗi TLS cần được kiểm tra tại máy và mạng. Giữ nguyên bảo vệ hệ thống. Không dùng phép đo này để cam kết SLA hay suy ra tình trạng WAN của một chi nhánh khác.

## Mở ứng dụng

Chạy bộ cài Windows x64 trong thư mục riêng, rồi mở KhietLabs.exe. Có thể dùng bản ZIP ở thư mục trống. Cửa sổ điều khiển cho phép dừng dịch vụ khi kết thúc. Giấy phép chưa kích hoạt sẽ mở ca mẫu, không tự tạo đơn. Muốn mua, chọn Xem gói cho nhóm.

**Dự báo trễ** ở Phòng trực cho phép chọn số phút dự kiến mỗi việc và một khoảng thời gian. Thử đổi người nhận, xem lại rồi mới gửi. Thời gian dự kiến chỉ giúp chia việc, không thay cho SLA đã ghi. Người nhận vẫn phải xác nhận.

## Mua lần đầu

1. Dùng Windows x64 và một tài khoản Windows tin cậy. So khớp SHA-256 trên cửa hàng trước khi mở. Chọn thư mục mới, riêng tư và có quyền ghi. Nếu dùng ZIP, giải nén đầy đủ. Chữ ký danh mục KhietLabs chưa thay thế chữ ký Windows. Không tắt bảo vệ máy để cài.
2. Mở KhietLabs.exe, dùng thử và chọn Xem gói cho nhóm. MO-KHIETLABS.cmd là lối mở dự phòng. Kiểm tra giá, số tài khoản, số ngày, điều khoản và thông tin thụ hưởng trước khi chuyển. Chỉ tạo đơn trên máy chủ sẽ sử dụng. Mã QR mở tại payOS. Không chuyển lần hai nếu ngân hàng đã trừ tiền. Lưu mã đơn để đối soát.
3. Khi nhận đủ tiền và xác minh giao dịch, máy tự tải giấy phép và mở KhietLabs. Nếu đóng ứng dụng, mở lại trên cùng tài khoản Windows và thư mục để tiếp tục. Không cần sao chép mã bản quyền. Nếu chưa nhận được sau khi bị trừ tiền, dùng Liên hệ KhietLabs tại cửa hàng, lưu mã tra cứu riêng.
4. Tạo tài khoản quản trị, bật xác thực hai bước và cất mã khôi phục an toàn. Giữ cửa sổ giám sát mở trong ca. Nếu máy chủ đang chạy, mở KhietLabs Shift Review/local/MO-KHIETLABS.html ngay trên máy này. Thư mục local chứa dữ liệu riêng, không chia sẻ.
5. Gói này gồm một máy chủ và tối đa ba tài khoản. Hạn 30 ngày lịch UTC tính cả ngày cấp. Không gia hạn tự động. Sao lưu có mật khẩu trước khi hết hạn, đổi máy hoặc thay đổi tài khoản Windows. Hỏi hỗ trợ trước khi thay đổi thiết bị. Mua lại ở thư mục mới không tự chuyển dữ liệu. Không áp dụng cam kết vận hành liên tục hoặc dịch vụ trực hộ.
6. Xem KhietLabs Shift Review/docs/VanHanh.md cho nghiệp vụ giám sát, SLA và cộng tác qua mạng riêng. Mục trung tâm dự phòng cần triển khai doanh nghiệp riêng. Không mở cổng máy chủ ra Internet. DO-24H-CUC-BO.cmd là diễn tập độc lập trên máy, không đo WAN thực địa.
