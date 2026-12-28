# Vận hành cửa hàng KhietLabs Business 13

## Một máy là đủ để quản lý

Máy chủ cửa hàng là Cloudflare Workers. D1 giữ đơn và biên nhận. Khách chạy ứng dụng trên Windows, kết nối HTTPS ra ngoài. Sau khi triển khai thành công, máy của nhà phát hành có thể tắt. Khách đã kích hoạt có thể dùng kho Business ngoại tuyến trong thời hạn giấy phép. Mất mạng làm chậm đặt hàng và kích hoạt lần đầu.

Có ba vùng riêng trong thư mục private của P13.

| Vùng | Phạm vi | Đặc điểm |
| --- | --- | --- |
| pilot | Nghiệm thu cục bộ | Dùng máy bán làm máy chủ. Không phát hành ZIP này |
| cloud-pilot | Thử riêng qua Internet | Chỉ cho phép bản cài đã ghép. Không công khai trang tải. Một đơn mới mỗi 24 giờ, hồ sơ đăng ký 7 ngày |
| cloud | Mở bán | Trang tải, bộ cài và D1 riêng. Chủ cửa hàng duyệt giá, tài khoản, thời hạn, giới hạn và điều khoản. Hồ sơ đăng ký 90 ngày |

Hồ sơ hết hạn sẽ ngừng nhận đơn mới trước một giờ. Lên lịch chuyển sang gói mới trước hạn. Duy trì Worker cũ cho đến khi đã xử lý xong các đơn cũ. Việc gia hạn hồ sơ và chuyển máy cần chủ cửa hàng xử lý. Không có cam kết mức dịch vụ. Phải theo dõi hạn mức, nhật ký lỗi và các đơn cần kiểm tra.

## Thao tác trên máy chủ cửa hàng

Dùng CHU-CUA-HANG-P13.cmd trong private của P13 bằng đúng tài khoản Windows đã cấu hình payOS. Bộ công cụ cần Python, Node, Wrangler 4.59.2 trong thư mục thử, thư viện P11, mẫu Windows P12 đã ký và khóa nhà phát hành. Không gửi cho khách thư mục này, kho mã nguồn, ảnh quản trị hoặc biểu mẫu thiết lập.

1. Dùng L để đăng nhập bằng Wrangler. Tự xác thực trên trang Cloudflare, chọn đúng tài khoản Free và kiểm tra quyền đọc tài khoản, ghi Workers Scripts và D1. K kiểm tra workers.dev. Nếu chưa có tên miền con, đăng ký trong Workers & Pages. Không thay tên miền con đã dùng cho dịch vụ khác. X đăng xuất phiên riêng của dự án sau khi hoàn thành. Bảo vệ thư mục wrangler-session như khóa triển khai trong thời gian đăng nhập.
2. Dùng mục T sau khi đăng nhập. Xác nhận bằng cách nhập 2000 trên máy của bạn để triển khai đợt thử riêng và mở bản cài. Đợt thử này dùng giá 2.000 đồng cho một bản cài, hai tài khoản và ba ngày lịch UTC tính cả ngày cấp. Không tự tạo lệnh chuyển tiền. Tùy chọn thủ công số 3 sử dụng token do chủ tài khoản nhập ẩn. Không gửi token qua chat. Bước này tạo tài nguyên và lưu thông tin kênh payOS cùng khóa cấp phép giới hạn trong Workers Secrets. Khóa ký gốc chỉ dùng trên máy chủ cửa hàng.
3. Mở cloud-pilot/windows/MO-KHIETLABS.cmd sau khi dịch vụ đã sẵn sàng. Xác nhận đúng giá và người thụ hưởng trước khi chuyển một lần. Có thể đóng ứng dụng sau khi đã mở liên kết payOS. Khi mở lại đúng thư mục và đúng tài khoản Windows, yêu cầu chưa xong được tiếp tục. Mục 4 kiểm tra biên nhận và trạng thái tại payOS. Mục 5 xem 50 đơn gần nhất. Mục 6 dừng đơn mới. Đơn đã tạo vẫn được đối soát. Các mục 1 và 2 chỉ dùng cho vùng cục bộ và phát sinh giao dịch riêng.
4. Mục 7 dành cho đợt mở bán do chủ cửa hàng phê duyệt riêng. Cần đường dẫn HTTPS thật đến điều khoản, bảo mật, hỗ trợ, hoàn tiền và thông tin người bán. Kiểm tra quyền phân phối phần mềm, chính sách lưu dữ liệu, thuế và hóa đơn trước khi mở bán. Không áp dụng giá thử làm giá bán. Xem danh sách đơn bằng mục 8 và dừng nhận đơn mới bằng mục 9. Các thao tác thủ công yêu cầu Account ID và token giới hạn đúng tài khoản. Hãy tự nhập trên máy tin cậy.
5. Nếu triển khai hoặc thay khóa không trọn vẹn, kiểm tra biến SALES của Worker, chuyển sang paused nếu cần, kiểm tra /health và bảng purchases trước khi thử lại. Không tạo thêm cửa hàng để thay thế đơn đang chờ. Kiểm tra thêm bằng kết nối khác, gửi yêu cầu tới địa chỉ thật và chạy thử định kỳ. Không suy ra độ sẵn sàng 24/7 chỉ từ một lần thành công.

## Đối soát và xử lý sai lệch

- Mỗi lần cài có một giá trị bí mật ngẫu nhiên được Windows DPAPI bảo vệ. D1 chỉ lưu mã băm của giá trị này. Giới hạn theo địa chỉ mạng sử dụng mã băm có muối thay đổi mỗi giờ. Không gửi dữ liệu ca trực đi để thanh toán. Không xem đây là khóa phần cứng hoặc cơ chế chống sao chép tuyệt đối.
- Worker chỉ nhận giá từ gói đã cấu hình và đặt trước mã đơn trong D1 trước khi gọi payOS. Không tin đường dẫn quay lại từ trình duyệt. Kiểm tra chữ ký, mã đơn, mã liên kết, trạng thái PAID, số tiền đủ, số dư bằng 0 và tổng giao dịch. Bảng transfer_refs chặn tham chiếu lặp. Khi áp dụng thành công, máy khách gửi ACK. Đã thu tiền và khách đã nhận là hai trạng thái riêng.
- Worker kiểm tra theo lịch mỗi phút với tối đa sáu đơn đến hạn mỗi lượt. Khách mở ứng dụng có thể kích hoạt lượt kiểm tra sớm. Tốc độ thực tế phụ thuộc mạng, hạn mức, số đơn và thời điểm lịch chạy. Khi có tải lớn cần theo dõi độ trễ hàng chờ, lỗi 429 và nâng năng lực trước khi nhận thêm đơn.
- Nếu trạng thái review hoặc đã trừ tiền nhưng không có giấy phép, giữ nguyên local. Tra mã đơn trong payOS và D1. Không yêu cầu khách trả thêm. Đối chiếu riêng trước khi quyết định giải quyết, cấp lại bằng quy trình đã duyệt hoặc hoàn tiền. Không có chức năng tự hoàn tiền, tự ghép giao dịch thiếu thông tin hay tự thu hồi giấy phép ngoại tuyến.
- Chữ ký bộ cài là chữ ký danh mục tệp của KhietLabs. Cung cấp mã SHA-256 và khóa công khai bằng kênh độc lập. Chưa ký Authenticode của Windows. Không yêu cầu khách bỏ qua cảnh báo bảo mật.
- Gói Free có hạn mức. Không tự chuyển gói trả phí. Xem [Workers](https://developers.cloudflare.com/workers/platform/pricing/), [D1](https://developers.cloudflare.com/d1/platform/pricing/), [lịch chạy](https://developers.cloudflare.com/workers/configuration/cron-triggers/), [Workers Secrets](https://developers.cloudflare.com/workers/configuration/secrets/) và [payOS](https://payos.vn/docs/api/).

## Kiểm tra trước phát hành

Trong môi trường KhietLabs đã tách, chạy unittest discover, tools/flow13.py, tools/cloud13.py dry-run, tools/download13.py rồi tools/check13.py. Dùng thư mục SR_LAB, SR_EVIDENCE và SR_PROJECT riêng. Các bài mô phỏng không tạo giao dịch. Nghiệm thu tiền thật phải có mã đơn mới, xác minh riêng với payOS, giấy phép đã lưu và ACK từ máy khách. Không dùng đơn của phiên bản cũ làm bằng chứng cho phiên bản mới.
