# Vận hành máy phát hành P12

## Hai đầu của kết nối

Ứng dụng khách Windows chạy cục bộ. Dịch vụ phát hành chạy bằng tài khoản Windows sở hữu cấu hình payOS và khóa ký đã được DPAPI bảo vệ. Chỉ máy phát hành có SDK payOS, khóa và sổ đơn. Khách dùng tệp .klpay ký riêng để ghép lần đầu. Gửi tệp một cách riêng tư cho quản trị viên đã xác minh. Ai có tệp trước khi khách ghép có thể chiếm lượt đăng ký đầu tiên. Tệp có hiệu lực 7 ngày để ghép. Kênh đã ghép chỉ chấp nhận thông tin xác thực máy đã đăng ký. Đây là ràng buộc theo thông tin xác thực của Windows, chưa có chứng thực phần cứng.

HTTPS chỉ nhận POST tại /v1/delivery. Máy khách kiểm tra tên máy chủ và chính chứng thư có trong lời mời trước khi gửi bí mật. Dịch vụ không nhận số tiền, số chỗ, đường dẫn thanh toán hoặc đơn do trình duyệt tự khai. Thông tin thanh toán do bên bán xác định. Mỗi lần khách duyệt, ứng dụng gửi dấu vân tay của báo giá đã ký cho đúng kênh. Máy bán tìm lại báo giá trong kho, tạo yêu cầu payOS rồi ký phiếu để máy khách kiểm tra.

Bên bán kiểm tra các đơn chờ khoảng 30 giây một lần. Máy khách đang mở tự kiểm tra đơn chờ mỗi 15 giây và tìm báo giá trong khoảng một phút. Khi mạng gián đoạn, máy khách tăng dần thời gian chờ đến 180 giây. Dịch vụ không cần webhook hay cổng vào ở máy khách. Không mở máy chủ trực tiếp ra Internet. Chỉ dùng mạng riêng được cấp phép. Tốc độ xử lý phụ thuộc hàng đợi và kết nối nhà cung cấp.

## Cấu hình tại KhietLabs

- Vị trí làm việc của máy bán là private/P12-Publisher. Giữ lại P11-Publisher cho SDK, account.klo, orders.db và thư mục chứng từ. P9-Publisher lưu issuer.klo. Không xóa hoặc di chuyển các thư mục này. P12 dùng chung sổ đơn có sẵn, không tạo sổ tài chính thứ hai. Không chạy hai trình bán đồng thời trên một kênh.
- CHAY-MAY-BAN.cmd chạy dịch vụ có kết nối payOS. Nếu tiến trình đã chạy, không mở bản thứ hai. Máy cần có mạng và không ngủ. QUAN-LY.cmd quản lý cấp thử, đặt giá tăng chỗ hoặc gia hạn, tạm dừng giá và lập báo giá riêng. TRANG-THAI.cmd liệt kê thông tin các kênh và đơn. Chạy trên đúng máy, đúng tài khoản Windows đã lưu thông tin.
- Phiên bản triển khai đầu tiên chỉ dùng địa chỉ 127.0.0.1. Mở ứng dụng P12, tạo quản trị viên và đăng ký MFA. Trong Quản trị, chọn Ghép máy và dùng tệp KhietLabs.klpay trong GHEP-MAY. Đây là kênh riêng của KhietLabs. Không chuyển tệp hay gói 25 chỗ này cho khách khác.
- Muốn bán cho khách, trước tiên triển khai máy bán trên địa chỉ VPN hoặc LAN có thể truy cập từ khách. Khi chưa có cấu hình, dùng python.exe -I -B -X utf8 run12.py init --host DIA_CHI_RIENG --port CONG. Lệnh không ghi đè cấu hình, không mở tường lửa. Đổi địa chỉ hoặc chứng thư cần cửa sổ bảo trì, bảo toàn cơ sở dữ liệu, dự phòng, tạo lại bộ chứng thư trên máy chủ và cấp lại lời mời. Chứng thư do máy bán tạo có hạn 365 ngày. Chưa triển khai tự luân chuyển TLS.
- Chọn 1 khi tạo đơn vị mới trong QUAN-LY.cmd. Nhập tên, mã, số chỗ dùng thử, hạn UTC rồi xác nhận. Kiểm tra ZIP và SHA-256. Chuyển bộ cài và tệp ghép máy qua hai kênh riêng đã xác minh. Máy khách phải thiết lập lần đầu trong thời hạn dùng thử. Chỉ có máy đã ghép được nhận cập nhật tự động cho kênh đó.
- Chọn 2 để đặt một gói mua lặp lại cho đơn vị. Ví dụ, đặt thêm 1 chỗ, 0 ngày cho một gói vĩnh viễn. Nếu bán gia hạn, số ngày cộng từ ngày muộn hơn giữa ngày hiện tại UTC và hạn đang có. Xác nhận giá VND, thời gian và đường dẫn HTTPS thuộc bên bán. Chọn 3 để lập báo giá riêng với tổng số chỗ sau thanh toán. Chọn 4 để dừng bán gói mới. Báo giá đã ký giữ nguyên điều khoản tới khi hết hạn. Không có trích nợ định kỳ.
- Bên bán không quyết định đã thanh toán từ ảnh, nút bấm, nội dung người dùng nhập hoặc URL chuyển hướng. Sau khi kiểm tra trạng thái PAID, chữ ký, mã đơn, mã liên kết, tổng số tiền, số còn thiếu và từng tham chiếu, dịch vụ mới phát hành biên nhận. Khi khách mở lại, ứng dụng tự tải, kiểm tra chữ ký và điều khoản, ghi vào kho, rồi gửi xác nhận. Xác nhận từ máy là tín hiệu vận hành, không phải bằng chứng phần cứng.

## Xử lý ngoại lệ

Trong thư mục P12-Publisher, dùng python.exe -I -B -X utf8 run12.py status để xem mã kênh. Các tham số bên dưới thay cho status.

| Tình huống | Cách làm |
| --- | --- |
| Khách chưa trả, mất mạng | Dùng lại cùng mã đơn. Giữ ứng dụng mở hoặc khởi động lại. Kiểm tra kết nối VPN, đồng hồ, hạn và chứng thư. |
| Đơn bị gián đoạn khi tạo | Xem sổ và tra chính mã đó trên payOS. Với CREATING, chỉ dùng bước khôi phục 6 của công cụ P11 khi xác nhận đúng mã liên kết. Sau khi khôi phục, dùng recheck MA_DON. Không tự tạo lại đơn. |
| review | Kiểm tra từng giao dịch tại ngân hàng và payOS. Không cấp quyền bằng tay dựa vào ảnh. Dùng recheck MA_DON khi nguyên nhân đã được giải quyết. Không xử lý hoàn tiền tự động. |
| Biên nhận đã trả từ P11 | Dùng deliver MA_KENH DUONG_DAN_BIEN_NHAN. Cần chữ ký và bản ghi PAID trùng khớp. Chỉ cấp cho đúng giấy phép gốc. |
| Mất máy hoặc tệp ghép | Dùng disable MA_KENH rồi rotate MA_KENH. Gửi tệp mới cho chủ kênh đã xác minh. Giữ lại tệp gốc trên máy phát hành để hỗ trợ luân chuyển. Vô hiệu hóa ngừng giao tiếp, không xóa quyền ngoại tuyến đã cấp hoặc hủy chuyển khoản đang xử lý. |
| Dự phòng | Dừng tiếp nhận thay đổi, chờ đơn đang tạo xử lý xong. Sao lưu đồng bộ sổ orders.db, chứng từ, channels.db, cấu hình, bộ ký và hồ sơ Windows bằng quy trình sao lưu mã hóa của đơn vị. Kiểm thử khôi phục trước khi thay máy. Tệp DPAPI phụ thuộc tài khoản và máy. |

## Phạm vi kiểm thử

Chạy python -m unittest discover -v trên Windows với requirements.lock và tools/merchant-requirements.txt. Đặt SR_PROJECT, SR_LAB, SR_EVIDENCE tới kho nguồn, nơi thử và nơi lưu kết quả. tools/flow12.py chạy trên Edge với nhà cung cấp mô phỏng. Chế độ --historical --portable chỉ dùng trong môi trường nghiệm thu KhietLabs có sẵn chứng từ đã trả. Không gửi thêm yêu cầu thanh toán. Kiểm tra thực địa cần hai máy, đường truyền được phép, bảng giá và quy trình kế toán đã phê duyệt.

- [Đặc tả payOS](https://payos.vn/docs/api/) cho luồng tạo liên kết, đọc trạng thái và kiểm tra chữ ký.
- [Hướng dẫn thử nghiệm payOS](https://payos.vn/docs/moi-truong-test/) cho giới hạn môi trường thật.
- [Khuyến nghị tích hợp cổng thanh toán của OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html) về xác minh tại máy bán và chống cấp trùng.
