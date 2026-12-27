# Ai sẽ dùng KhietLabs Ops và khi nào nên dừng?

**Khuyến nghị ngày 27/12/2026** — chỉ đầu tư thử nghiệm đối soát trước khi đổi ca. Giữ giao diện điều tra để truy nguyên, bản tin để trưởng ca duyệt nhanh. Nếu công việc hiện tại chỉ cần một bộ lọc Jira hoặc một truy vấn SQL, chi phí thêm công cụ khó biện minh.

## Quy trình cần kiểm chứng

Một cảnh báo mở lúc 20:42 có ticket hẹn kiểm tra lúc 21:20. Hạn thông báo cho nhà mạng là 20:55. Lúc 21:00, ticket chưa trễ nhưng ca trực cần kiểm tra biên nhận thông báo. Trường hợp này trong demo là dữ liệu tổng hợp. Muốn tìm lỗi tương tự ngoài thực tế phải có nguồn hạn độc lập và thông tin nhật ký đã thu đủ hay chưa. Hai tệp cảnh báo và ticket thường chỉ đủ để hỏi về khóa ghép, trạng thái, chủ việc và hạn kiểm tra.

Người dùng giả định là người trực NOC. Trưởng nhóm có thể tài trợ pilot nếu nhiều người phải kiểm tra chéo hằng ngày. Nhà cung cấp dịch vụ quản trị có nhiều ca là giả thuyết kế tiếp. Người phụ trách dữ liệu, an toàn thông tin và vận hành phải chấp thuận xuất dữ liệu, phạm vi lưu và hỗ trợ máy trạm. Chưa phỏng vấn, chưa có cam kết ngân sách hoặc xác nhận từ một tổ chức cụ thể.

## So sánh cùng hành trình

Các tài liệu dưới đây được tra ngày 27/12/2026 theo giờ máy. Cột cuối là nhận định cần kiểm chứng. Không coi tài liệu tính năng là bằng chứng sẵn sàng trả tiền.

|Phương án và căn cứ|Từ cảnh báo đến chủ việc|Khi đổi ca|Phần cần cấu hình và lý do chọn hoặc bỏ KhietLabs|
|---|---|---|---|
|SQL, SQLite 3.49.1 trong phép đo cục bộ và Power Query, tài liệu chung chưa gắn SKU. [SQLite SELECT](https://www.sqlite.org/lang_select.html) và [Microsoft Merge queries](https://learn.microsoft.com/en-us/power-query/merge-queries-overview)|Ghép bảng theo khóa, anti join để tìm thiếu một phía, dùng biểu thức lọc trạng thái và hạn.|Tự định nghĩa lần xuất, lưu bản cũ và ghi người nhận vào bảng hoặc ticket.|Chi phí chuyển đổi thấp với nhóm đã có truy vấn tốt. Thử thay bước ghép thủ công, kiểm tra phạm vi, truy vết lệnh muộn và in biên bản. Nếu script đã làm được và ít sai, giữ script.|
|Jira Service Management Cloud, chưa kiểm tra quyền theo gói. [Queues](https://support.atlassian.com/jira-service-management-cloud/docs/what-are-queues/)|Hàng đợi hỗ trợ phân loại, xem yêu cầu và phân công theo điều kiện như SLA.|Có thể cấu hình hàng đợi theo người trực, hạn hoặc việc mở.|Cần khóa sự kiện bên giám sát và thông tin hạn thông báo riêng. Chỉ nên bổ sung đối soát khi có việc ngoài Jira bị bỏ sót. Nếu toàn bộ bằng chứng ở Jira, thử JQL trước.|
|Zabbix 7.0 [event.get](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/event/get) và [cập nhật sự kiện](https://www.zabbix.com/documentation/7.0/en/manual/acknowledgment)|Có sự kiện, phục hồi, ghi nhận và cập nhật vấn đề. Có thể lấy theo khoảng mã sự kiện.|Có thể lưu ghi chú theo vấn đề. Cần thống nhất cách đọc tác vụ mở của ca tới.|Phải ánh xạ ticket và quy ước phạm vi. Giá trị gia tăng có thể đến từ phát hiện thiếu ticket, sai chủ việc hoặc vắng cả hai phía khi so với ca trước.|
|PagerDuty Incident Management, trang tổng quan SaaS, gói cụ thể chưa xác minh. [Incidents](https://docs.pagerduty.com/incident-management/incidents/overview)|Có vòng đời kích hoạt, nhận, giao lại và xử lý sự cố.|Chủ việc, chuyển tiếp và chính sách leo thang có thể đã đáp ứng phần lớn nhu cầu.|Khách hàng đã chuẩn hóa vòng đời và thông báo trên một nền tảng có ít động lực đổi. KhietLabs chưa có trực tuyến nhiều người, phân ca, gọi người hoặc đồng bộ trạng thái.|

## Ba hướng đầu tư

|Hướng|Hành vi phải đổi|Dữ liệu và công duy trì|Quyết định|
|---|---|---|---|
|Đối soát ngoại tuyến|Xuất tệp, kiểm tra mã nguồn và nhận báo cáo trước lúc chốt.|Cần biên nhận xuất, khóa ổn định, quy tắc theo ca. Duy trì hợp đồng tệp, bộ kiểm thử và hướng dẫn.|Chọn cho pilot. Chi phí thử thấp và đo được công chuẩn bị bị phát sinh.|
|Tiện ích đọc hai nguồn|Cho phép quyền đọc có giới hạn, đưa kết quả vào quy trình sẵn có.|Cần ánh xạ từng dự án, xử lý quyền, phân trang, thay đổi API và sự cố kết nối.|Nếu nhân viên thích danh sách chênh lệch nhưng ngại mở thêm app, thu hẹp thành bộ đối soát chạy theo yêu cầu.|
|Ứng dụng vận hành độc lập|Thay điểm tiếp nhận, sổ phân công và xác nhận của đội.|Cần danh tính, phân quyền, lưu trữ, nhật ký đáng tin, nhiều người, trực hỗ trợ, SLA và chính sách dữ liệu.|Chưa có bằng chứng đủ để đầu tư hoặc thay hệ thống đang chạy.|

## Thử hợp đồng đọc Zabbix và Jira

Chọn cặp này vì có hai loại bản ghi độc lập để đối chiếu. Cơ sở kỹ thuật là [Zabbix 7.0 event.get](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/event/get) và [Jira Cloud REST v3 issue search](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/). Chưa kiểm tra JSM tenant, tài khoản hay plugin SLA.

1. Bộ đọc chỉ nối 127.0.0.1, không nhận URL, token hay thông tin đăng nhập. POST JSON-RPC event.get theo eventid tăng dần. Mốc từ có tính cả đầu dưới nên trang tiếp theo đi từ mã cuối + 1. Đọc lại các mã còn mở để nhận r_eventid mới. Nếu thiếu mã đang theo dõi, dừng lượt đọc.
2. POST /rest/api/3/search/jql chỉ tìm kiếm. Tập thử cố định project NOC, thời gian tài khoản UTC. Có nextPageToken và kiểm tra vòng lặp. Lần hai đọc lùi hai phút, loại trùng theo issue id và updated. Trường customfield_10101 giả lập khóa sự kiện, customfield_10102 giả lập hạn kiểm tra. Người nhận là bí danh thử. Không giả định số trường này dùng được ở nơi khác.
3. Mô phỏng 429 với Retry-After một giây, số lần thử hữu hạn theo [hướng dẫn Atlassian](https://developer.atlassian.com/cloud/jira/platform/rate-limiting/). Khi quá ngưỡng chờ hai giây bộ thử ngừng, không thử dồn. Ba lỗi mạng liên tiếp buộc quay lại checkpoint đủ cặp. Checkpoint SQLite của quá trình kéo chỉ trong RAM, hai snapshot đã nhập lưu trên đĩa. Bật lại demo sẽ chạy lại từ đầu và chống trùng. Biên nhận nội bộ chỉ chứng minh dữ liệu sau chuẩn hóa, không chứng minh đủ quyền đọc toàn hệ thống.
4. Trước thử kết nối thật phải có sandbox do chủ hệ thống cho phép. Cần kiểm tra schema, sai số thời gian, ánh xạ bí danh, giới hạn tốc độ theo tenant, quyền ẩn bản ghi, vấn đề bị xóa, mã đến trễ, hết hạn token và đối chiếu toàn phần định kỳ. Cần lưu bền checkpoint sau commit dữ liệu và thử tắt đột ngột. Giao diện hiện chưa hỗ trợ cấu hình ngoài máy.

## Kinh tế đơn vị và câu hỏi phỏng vấn

Bảng tính hai mô hình nằm tại `ui/public/cost.html` trong mã nguồn hoặc mở **Tính chi phí** từ trang giới thiệu. Mô hình theo nhóm phù hợp thử nhóm trực nhỏ, có rủi ro khó định nghĩa nhóm khi đổi lịch. Mô hình theo điểm triển khai dễ dự toán cho máy tách mạng, rủi ro hỗ trợ nhiều cấu hình. So cả chi phí phía khách và phía cung cấp. Không ghi nhận chi phí tránh sự cố nếu chưa có số liệu. Nếu công chuẩn bị xuất, làm sạch và rà soát cờ sai lớn hơn thời gian tiết kiệm, giá trị ròng có thể âm kể cả phí bằng không.

- Hãy kể lại lần bàn giao gần nhất từ lúc xuất cảnh báo đến lúc có người nhận. Mở những màn hình nào, làm lại bước nào và ai ký nhận?
- Một việc biến mất khỏi danh sách có thể do những nguyên nhân nào? Cho xem ví dụ đã lược dữ liệu nếu được phép.
- Ai quy định hạn thông báo và lưu biên nhận ở đâu? Khi người nhận đổi, căn cứ nào được coi là đúng?
- Trong tháng qua có bao nhiêu ca phải tra lại? Có sổ đối chiếu độc lập nào để đếm cả lần không lỗi?
- Bước nào có thể làm bằng truy vấn hiện có? Nếu bỏ ứng dụng hôm nay, điều gì buộc nhóm phải thêm việc?
- Ai cấp quyền xuất và chịu chi phí hỗ trợ? Ngân sách nào đã được duyệt cho vấn đề này? Mua theo nhóm hay theo điểm sẽ bị từ chối vì lý do gì?

## Pilot 14 ngày được đề xuất

Chưa tiến hành. Chỉ dùng dữ liệu được phép và đã lược định danh. Đội vẫn dùng hệ thống chính để phân công. Người chấm độc lập đối chiếu hồ sơ gốc trước khi xem kết luận KhietLabs. Không gửi dữ liệu ra ngoài. Sổ trống đi kèm gói đánh giá. Mỗi hàng là một ca, mọi con số có nguồn, để ô trống khi chưa đo.

|Ngày|Cách làm|Kết quả cần ghi|
|---|---|---|
|1–2|Thống nhất quyền, định nghĩa việc sót, khóa mẫu, tiêu chí và cách dừng. Tập dượt bằng ca giả.|Phạm vi được phép, tình huống không được thử và mẫu biểu.|
|3–5|Quan sát quy trình hiện tại. Tính cả chuẩn bị, xuất và sửa sai.|Phút mỗi bước, ca được kiểm tra, số việc thực sự cần can thiệp.|
|6–11|Dùng cặp ca tương đồng, đổi thứ tự A/B giữa hai người để giảm hiệu ứng nhớ. B chạy song song ngoại tuyến.|Thời gian từ chuẩn bị đến bản giao, số thao tác, cờ sai, sót, chưa kết luận, xác nhận sai, chênh lệch giữa người chấm.|
|12–13|Rà từng bất đồng, đối chiếu độ đủ quyền, hỏi đội trực và người mua. Dùng số đo điền bảng tính.|Chi phí thực, phản đối, nhu cầu giữ, thu hẹp hay loại bỏ.|
|14|Duyệt với trưởng nhóm. Kiểm kê dữ liệu theo quy định đã được chấp thuận.|Quyết định và điều kiện cần cho vòng sau.|

Các ngưỡng sau là đề xuất để thương lượng trước thử. Tiếp tục nếu có ít nhất 12 cặp hợp lệ, không xác nhận sai hay mất việc nghiêm trọng, trung vị tổng phút giảm ít nhất 15%, số sót không tăng và hai phía có đường hòa vốn với số đo. Chuyển hướng tiện ích nếu danh sách chênh lệch có ích nhưng công nhập hoặc đổi màn hình xóa lợi ích. Dừng ngay khi có rủi ro dữ liệu hoặc xác nhận sai nghiêm trọng. Dừng hướng sản phẩm nếu công cụ sẵn có đạt ngang với chi phí thấp hơn và người phụ trách không muốn tiếp tục. Thiếu mẫu thì kết quả chưa xác định.
