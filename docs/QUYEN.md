# Ranh giới công bố đề xuất

Kho ứng viên nằm riêng trên máy, không remote, không push. Chưa gán giấy phép cho mã, nhận diện K, tài liệu và ảnh tự tạo. Chủ sở hữu cần xác nhận quyền và phạm vi được phép trước khi gửi người khác, kể cả gói review chứa mã. Không suy ra quyền sử dụng thương hiệu từ giấy phép thư viện.

| Hạng mục | Đề xuất cho chủ sở hữu |
|---|---|
| Ví dụ tổng hợp, đặc tả dữ liệu, CLI đọc tệp, bài kiểm thử và ảnh demo | Có thể trích thành bản công khai sau khi chọn giấy phép, duyệt quyền tác giả, tên và rà soát bảo mật |
| Giao diện, chính sách, mã thu phí, trình đóng gói, định danh phiên, ánh xạ khách hàng | Giữ riêng tới khi chốt mô hình quyền. Bản ứng viên hiện chứa đầy đủ mã nguồn nên vẫn là bản riêng |
| DB, nhật ký, tài khoản, ánh xạ người dùng, cấu hình tổ chức, dữ liệu pilot và kết quả gốc từ khách hàng | Luôn tách khỏi kho ứng viên và gói chia sẻ |

## Kiểm kê

- React, React DOM và Scheduler có thông báo MIT. Lucide React có điều khoản ISC và phần kế thừa Feather theo MIT. Giữ nguyên sáu tệp notices của UI. Phông Be Vietnam Pro và Inter có văn bản OFL trong gói. Kiểm tra quy định tên dành riêng trước khi đổi font.
- Python nhúng đi kèm LICENSE.txt. Giữ nguyên metadata và tệp quyền của từng thư viện trong runtime. Đối chiếu phiên bản và tệp kèm ở licenses.json của đợt kiểm tra. Kiểm kê tự động chỉ xác nhận sự hiện diện của văn bản và khai báo. Cần rà thủ công cả mã nhị phân phụ thuộc trước phân phối.
- TypeScript, Vite, công cụ kiểm thử và mã hóa video là công cụ xây dựng. Không phân phối trình duyệt, ffmpeg hoặc bộ môi trường phát triển trong gói chạy. Video là bản ghi giao diện chạy thật với phụ đề, không có nhạc.
- Bộ lọc đóng gói kiểm tên, đường dẫn, dấu hiệu khóa phổ biến, cấu trúc và CRC. Ba tệp thư viện có mẫu đường dẫn Windows được đối chiếu bằng SHA-256 riêng. Không đảm bảo nhận ra mọi thông tin nhạy cảm. Cần tiếp tục kiểm tra độc lập, ký gói, quản lý cập nhật và phê duyệt phát hành.
