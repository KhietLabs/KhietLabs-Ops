# Vận hành KhietLabs Ops Business 14

## Các môi trường

| Môi trường | Chức năng | Giới hạn |
|---|---|---|
| Nội bộ Windows | Phòng trực, quản trị nhóm và các nghiệp vụ trên máy chủ sở hữu | Khóa riêng cho nội bộ, không phát tán |
| Cửa hàng thử tại máy | Kiểm tra trang tải, chữ ký danh mục, nhận giấy phép trong bộ cài mới | Không thu tiền |
| P13 thử riêng | Cửa hàng giới hạn một bản cài, kiểm tra trạng thái cấu hình qua HTTPS | Không dùng lại giấy phép hoặc đơn này cho P14 |
| P14 kiểm thử Cloudflare | Worker quan sát và cửa hàng giả lập, một D1 riêng, chữ ký dùng riêng cho thử nghiệm | Không chứa khóa payOS, không phát giấy phép thương mại |
| Bán công khai | Công cụ soạn thông tin, cấu hình, phát hành và tạm dừng | Mặc định chưa mở. Cần chủ tài khoản phê duyệt |

## Thử bằng một máy và điện thoại

Mở KIEM-TRA-BANG-DIEN-THOAI.html trong private của P14 bằng trình duyệt ở máy bán. Mã riêng có hiệu lực 48 giờ. Không chia sẻ ảnh màn hình chứa mã. Quét bằng camera điện thoại qua dữ liệu di động và giữ trang trong trình duyệt. Nếu ứng dụng quét làm mất phần sau dấu #, hãy dùng camera mặc định để mở đầy đủ đường dẫn trong trình duyệt hiện đại hỗ trợ Ed25519.

Lưu mọi công việc, ghi giờ tắt máy. Sau 10 đến 15 phút, trên điện thoại chọn **Cập nhật**, đối chiếu mốc mới nhất và các ô vừa xuất hiện. Chọn **Thử quy trình trên thiết bị này**. Trình duyệt tạo định danh tạm trong phiên, gửi hai lần yêu cầu tạo đơn, kiểm tra cùng mã, lấy chứng từ thử, xác minh chữ ký và phạm vi thiết bị tại chỗ rồi xác nhận đã nhận. Gọi lại phải thấy đúng chữ ký. Bốn dấu kiểm xác nhận luồng thử. Không chuyển tiền. Phép thử không cài ứng dụng Windows lên điện thoại.

Mỗi mã chỉ cho một định danh thử trong mỗi khung 30 phút và tối đa 20 yêu cầu giao dịch mỗi khung. Đợi khung tiếp theo nếu đã thử bằng thiết bị khác. Trình duyệt đọc số liệu tự động mỗi phút khi hiển thị. Mã chỉ dùng với dịch vụ thử, không mở khóa API quản trị. Mục M cấp lại mã và vô hiệu mã cũ. Mục V thu hồi ngay. Dữ liệu đọc trước đó có thể còn trên màn hình. Mở G để xem lại số liệu từ Cloudflare khi máy tính hoạt động trở lại.

## Giám sát tách khỏi máy bán

Hai Workers kiểm thử chạy trên hạ tầng Cloudflare. [Cron Triggers](https://developers.cloudflare.com/workers/configuration/cron-triggers/) kích hoạt kiểm tra mỗi 5 phút. Worker quan sát dùng [global_fetch_strictly_public](https://developers.cloudflare.com/workers/configuration/compatibility-flags/#global-fetch-strictly-public) để gọi qua HTTPS. Kiểm tra trạng thái P13 chỉ xác nhận dịch vụ trả cấu hình hợp lệ. Đường kiểm tra P14 dùng bộ thay thế payOS, bỏ thời gian chờ đối soát và dùng hạn mức thử. Khóa thử được tách biệt khỏi khóa phát hành.

Mỗi lần theo lịch có một ô duy nhất, dùng giờ do nền tảng lập lịch. Xanh khi cả hai phần đạt. Cam khi lỗi hoặc còn chạy. Xám khi chưa có mẫu. Chạy tay, kiểm tra trên điện thoại và thử từ Windows không được cộng vào 288 ô. Chứng cứ chỉ áp dụng cho các thời điểm lấy mẫu, không loại trừ gián đoạn giữa hai mốc. Muốn đối chiếu khi tắt máy phải so thời gian tắt thực tế với giờ trên báo cáo. Không suy diễn máy đã tắt từ việc có mẫu.

Khi Windows không phân giải được tên cửa hàng thử, bộ kiểm tra Windows thử đường dẫn dự phòng trên Worker quan sát, vẫn yêu cầu HTTPS và mã riêng. Đường này chỉ dùng trong công cụ thử. Cần kiểm tra độc lập DNS của tên miền bán trước khi đưa tới khách. Nếu báo cáo trên máy không cập nhật được, kiểm tra phiên Wrangler bằng K hoặc đăng nhập lại bằng L. Giữ nguyên thư mục riêng chứa cấu hình đã mã hóa. Worker vẫn chạy theo lịch độc lập. Theo dõi hạn mức, dung lượng D1 và thời hạn hồ sơ. Có thể dừng lịch của đúng Worker P14 trong mục Triggers của Cloudflare mà không xóa chứng cứ.

## Trước khi bán

1. Dùng **H** trong CHU-CUA-HANG-P14.cmd để chuẩn bị tên bên bán, email, thời gian phản hồi, phạm vi giấy phép, chuyển máy, gia hạn, hoàn tiền, dữ liệu và hóa đơn. Dữ liệu ở máy cho đến khi chủ sở hữu phát hành. Không điền khóa hoặc OTP. Kiểm duyệt văn bản, giá, thời hạn, số tài khoản và giới hạn đơn trước khi đăng. Công cụ chỉ kiểm tra định dạng.
2. Kiểm tra giấy phép phân phối các thành phần, ký mã Windows, hồ sơ cửa hàng, điều kiện vận hành và nghĩa vụ tại thị trường bán. Chuẩn bị tên miền sản xuất và kiểm tra lại địa chỉ đã ký. Trình triển khai hiện dùng workers.dev. [Cloudflare khuyến nghị tên miền hoặc route riêng cho sản xuất](https://developers.cloudflare.com/workers/configuration/routing/).
3. Nghiệm thu riêng P14 bằng một giao dịch có phê duyệt. Kênh thử T chỉ cho bản cài đã ghép. Cần đối chiếu đúng mã đơn và số tiền ở payOS, bản ghi đã đối soát và báo nhận trên D1 cùng giấy phép áp dụng được sau khi mở lại bản Windows. Không mua lại khi đã bị trừ tiền. Đơn P13 không thay thế bước này. Với kế hoạch phát hành, cần chạy thêm trên Windows bên ngoài mạng của chủ cửa hàng, không mang dữ liệu private theo.
4. Chỉ sau khi phê duyệt, dùng **7** cấu hình cửa hàng, rà soát gói, đối chiếu checksum độc lập và xác nhận từng bước trên máy tin cậy. Cấu hình có thể được chuyển tới Workers Secrets. Không cấp quyền bán công khai bằng phiên tự động thử riêng. Không đưa khóa gốc lên đám mây.
5. Dùng **8** để xem 50 đơn gần nhất. Phân biệt đã nhận tiền, đã cấp và đã xác nhận. Đối chiếu các đơn cần xem xét trước khi cấp lại hoặc hỗ trợ chuyển máy. Dùng **9** dừng đơn mới nếu có lỗi, giữ đối soát các đơn đã tạo. Phải diễn tập phục hồi dữ liệu, cấp lại và hoàn tiền trước khi vận hành rộng rãi.

Tuyệt đối không gửi thư mục private, scratch, khóa, hồ sơ local, bộ cài nội bộ hay QR giám sát cho khách. Chỉ tệp phát hành đã duyệt và ký dành cho người mua mới được tải công khai.
