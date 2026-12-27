# KhietLabs Ops · Hướng dẫn Shift Review

## Mở và dừng

1. Giải nén toàn bộ gói Windows x64 vào một thư mục riêng có quyền ghi. Mở **Shift Review.cmd**. Giữ cửa sổ lệnh mở trong lúc làm việc. Nếu trình duyệt chưa hiện, mở địa chỉ 127.0.0.1 kèm cổng in trong chính cửa sổ đó.
2. Lần đầu hiện ca NOC mô phỏng. Chọn tên ca phía trên để xem ca SOC, NOC hai nguồn hoặc ca đã lưu. Giao diện dùng giờ ICT (UTC+7). Ngày trong ô chọn hạn theo thiết lập trình duyệt. Nhập giờ 24 tiếng HH:mm.
3. Kết thúc bằng Ctrl+C ở đúng cửa sổ Shift Review, xác nhận dừng nếu Windows hỏi. Mở lại từ cùng thư mục. Cổng có thể đổi nên trình duyệt có thể quên ngôn ngữ và giao diện. Dữ liệu ca ở `local/shifts.db`. Nếu ca gần nhất không phải ca cần xem, dùng mục **Ca đã lưu trên máy**.

Dùng một máy chủ cho một thư mục. Xem [P6](P6.md) và [P5](P5.md) để thao tác với kho nhóm. Cơ sở dữ liệu mô phỏng mặc định chứa mã thật, ghi chú, lịch sử và dữ kiện đã chọn, chưa mã hóa. Chỉ dùng dữ liệu giả lập hoặc dữ liệu rút gọn đã được phép trên máy tin cậy. Không nhập nhật ký thô, mật khẩu hoặc token. Không chia sẻ cả thư mục đã chạy. Sao lưu thư mục local sau khi đã dừng ứng dụng.

## Quy trình ca

- Bấm **2/2 nguồn** hoặc phần nguồn hiện có để xem nguồn, tuổi bản xuất theo mốc, số trang và SHA-256. Bên xuất khai báo phạm vi. Băm trùng không chứng minh tài khoản xuất có quyền xem toàn bộ hệ thống.
- Mặc định hiện 40 dòng đầu, nhóm theo việc cần xử lý, xác minh và theo dõi. Mỗi tiêu đề đếm nhóm trong trang hiện tại. Chọn **Việc tồn** để chỉ xem ngoại lệ và việc cần xác minh. Ctrl+K tìm ID, ticket, bí danh R hoặc mã phụ trách. Dùng ↑ ↓, Enter, Esc. Trên màn hẹp, chạm dòng để xem chi tiết, mở **Ghi quyết định** để nhập rồi đóng ngăn để quay lại.
- Đối chiếu người đã nhận với người trên ticket. Ba làn dùng chung trục giờ ICT. Chấm tròn là dữ kiện, dấu K là mốc chốt hoặc mốc xem lại, hình thoi là hạn. Nhấn vào mốc hoặc từng thay đổi để tra trường nguồn. Kéo thước hoặc dùng ← → để tua. Nút về hiện tại trả lại kết luận lúc chốt. Tệp nhập thiếu lịch sử đến từng trường chỉ cho xem ảnh đã ghi nhận. Dấu gạch ngang nghĩa là không có giá trị. Mở **Bản ghi nguồn** để xem các trường nghiệp vụ đã lọc, gồm mã và thời gian gốc. Nội dung tự do của nguồn không được đưa vào đây.
- Ghi hướng xử lý, mã người nhận, hạn tiếp sau mốc chốt và ghi chú cụ thể. Mã dùng ký tự ASCII, bắt đầu bằng chữ hoặc số, thêm được `_ . : -`, tối đa 96 ký tự. Tự lưu nháp theo ca, ID và phiên bản. Kiểm tra dòng báo đã lưu. Ghim ngăn để chuyển nhanh giữa các việc. Nếu báo xung đột, sao chép ghi chú chưa lưu rồi tải lại. Nháp không đi vào biên bản hay ca nhận. Ghi chú tối đa 1.000 ký tự. **Chưa lưu** lọc việc thiếu quyết định. Ghi quyết định giữ nguyên kết quả máy.
- **… → Xuất biên bản** tạo Markdown hoặc PDF A4 tiếng Việt hay tiếng Anh. Bản mặc định thay mã, ẩn ghi chú nhưng vẫn có thời điểm và một phần mã băm. Kiểm tra trước khi chia sẻ. Bản nội bộ có mã, tên người phụ trách và ghi chú. Mỗi hồ sơ in chi tiết tối đa 5 ticket. Xem đủ trong ứng dụng. Không xuất CSV.
- **Bàn giao ca → Mở ca nhận** khóa ca giao và chuyển hồ sơ, quyết định cùng lịch sử tại cùng mốc. Ca nhận hoàn tất phần chưa ghi, nhập mã trưởng ca và xác nhận tại máy. Không thể xác nhận khi thiếu nguồn, còn dữ kiện cần xác minh hoặc thiếu quyết định. Khi có việc tồn được phép nhận có điều kiện, mở mục này ở ca nhận, nhập chủ việc, hạn sau giờ chốt và lý do. Biên bản vẫn là nháp. Lọc **Thiếu hồ sơ** hoặc xem **Tổng hợp** để tra từng việc. Bổ sung bằng chứng bằng một lần nhập mới và rà soát lại. Mỗi ảnh chụp hỗ trợ một bản nhận cùng mốc. Chuỗi lần nhập liên kết theo tổ chức, kịch bản, phạm vi, bộ lọc, định dạng, hai mã nguồn và chế độ mô phỏng. Thiếu thông tin thì không ghép tự động. Nhập theo thứ tự tăng dần, hai tệp cùng mốc không được tính là hai ca. Lịch sử duyệt tối đa 30 mốc.
- Mô phỏng chỉ dùng bí danh. Kho nhóm dùng tài khoản ứng dụng tại máy. Phần mềm không sửa ticket và không tự cập nhật khi nguồn thay đổi. Nhật ký hiển thị tối đa 50 quyết định gần nhất cho một mã. Thời điểm lưu là giờ thực, tách khỏi mốc mô phỏng. Đặt lại chỉ có ở ca mẫu và tác động cả hai phía của đúng mẫu. Ca nhập được bảo vệ khỏi thao tác này.

## Tự nhập ca mẫu có biên nhận

Mở **Nhập ca trực**, nhập tổ chức `team-a` và đặt mã ca `lab-01`. Các đường dẫn dưới đây tính từ thư mục `shiftops/fixtures`.

| Trường | Giá trị |
|---|---|
| Phạm vi, định dạng | `lab`, Zabbix |
| Sự kiện, ticket | `events.json`, `tickets.csv` |
| Biên nhận, nhật ký | `receipt.json`, `journal.json` |
| Cả hai giờ xuất | `2026-12-14T14:00:00Z` |
| Nguồn sự kiện, ticket, bộ lọc | `monitor.lab`, `register.lab`, `handover.v1` |
| Chọn mô phỏng, mốc chốt | `2026-12-14T14:00:00Z` |

Bỏ nhật ký khi muốn thử với hai nguồn. Với SOC, thay định dạng thành Statuspage và lần lượt chọn `soc.json`, `soc.csv`, `soc-receipt.json`, `soc-context.json`. Đây là dữ liệu giả lập đăng nhập bất thường qua cấu trúc sự cố, chưa kết nối SIEM. Nhập lại cùng dữ liệu và tham số sẽ mở hồ sơ cũ dù đổi tên ca. Ca nhập tách khỏi ca mẫu.

## Hợp đồng dữ liệu

Mỗi tệp UTF-8 tối đa 16 MiB, tối đa 50.000 dòng dữ liệu một nguồn. Sự kiện Zabbix dùng JSON-RPC 2.0 có result, eventid dạng chuỗi số dương chính tắc và r_eventid bằng "0" khi mở. Statuspage dùng incidents gồm id và status. Ticket CSV đúng thứ tự `scope,event_id,ticket_id,state,owner,next_check_utc`, trạng thái open hoặc closed. Mã ticket duy nhất trong bản xuất. Không tự bỏ số 0 đầu để ghép. Tất cả thời gian ISO 8601 có giây và múi giờ rõ ràng. Dùng thời gian xuất thực của từng phía. Tuổi tối đa 900 giây, chênh tối đa 120 giây. Không sửa mốc để ép kết quả.

Biên nhận v1 dùng khi có đủ cặp tệp. Kiểm tra định danh, bộ lọc và phạm vi từ chỉ dẫn độc lập. Giữ nguyên byte gốc, kể cả xuống dòng. Đối chiếu số dòng dự kiến, thứ tự trang, cờ cuối, băm tệp và từng trang theo ví dụ. Nếu một phía không có, nhập phía có dữ liệu cùng giờ xuất, bỏ biên nhận và chỉ lập nháp.

Nhật ký v1 có version, scope và facts theo ID. Xem `journal.json`. Chính sách KL-2026.3 đặt kiểm tra bắt buộc theo loại carrier, transfer, followup và cờ prior. Mảng required chỉ có thể bổ sung yêu cầu. Bộ lọc journal.v2 bắt buộc có tệp nhật ký. Tên bộ lọc, loại và độ đầy đủ cần được đối chiếu với cấu hình thực của bên xuất. Các nhóm notice, assignment, carry, parent, follow, grace, roles lần lượt kiểm thông báo, phân công, tồn ca, bao phủ của cha, theo dõi phục hồi, khoảng chờ và vai trò. Chỉ ghi notice_record khi đã kiểm tra được sổ gửi. Thiếu nhật ký hoàn toàn thì máy không thể tự biết mọi chính sách, đặc biệt việc không xuất hiện ở cả hai phía. Luôn xác minh phạm vi độc lập.

## Ca SOC, tích hợp và nâng cấp

- Chọn **SOC · Ba ca đăng nhập**, xem lịch sử AUTH-63. Ca giữa thiếu ticket. Hai cảnh báo có cùng bí danh, dịch vụ và cách nhau tối đa 300 giây được liên kết theo cặp. Tách hoặc hoàn tác không sửa dữ liệu gốc. Mỗi việc vẫn phải được đánh giá riêng. Không coi một nhóm là xác nhận tấn công.
- Chọn **Zabbix × Jira · Máy chủ mô phỏng**, xem số lượt đọc và phục hồi trong cửa sổ chất lượng dữ liệu. Không nhập tài khoản ngoài máy.
- Chỉ thử nâng cấp trên bản sao. Dừng ứng dụng, sao lưu thư mục local vào nơi bảo mật và giữ bản cũ tách biệt. P4 lưu trước một tệp .before-p4-…bak khi mở bản sao P1, P2 hoặc P3 rồi nâng lên lược đồ SQLite 4. Hồ sơ cũ giữ chính sách cũ, phải nhập lại để xác nhận mới. Khôi phục bản sao lưu với tên local/shifts.db trong thư mục thử nghiệm trống chạy đúng bản cũ. Giữ riêng DB đã nâng cấp.

## CLI và xử lý lỗi

Xem lệnh mẫu và di trú trong [README](../README.md). Trong gói Windows có thể thay `shift-review` bằng `.\runtime\python.exe -B check_shift.py`. UI luôn dùng strict. Mã 2 báo đầu vào sai. Mã 3 báo thiếu chứng cứ và vẫn giữ phát hiện có căn cứ. Mã 1 báo ngoại lệ. Mã 0 chỉ cho biết chưa thấy ngoại lệ trong phạm vi đủ theo khai báo. Không mã nào thay xác nhận của người trực.

Kiểm tra định dạng, giờ xuất, phạm vi và băm nếu nhập lỗi. Không tự chế biên nhận cho dữ liệu thực. Khi có xung đột phiên bản, tải lại và xem nhật ký trước khi nhập lại ghi chú. Nếu cổng cũ không hoạt động, dùng địa chỉ trong cửa sổ chạy hiện tại.
