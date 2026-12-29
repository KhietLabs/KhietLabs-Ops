# KhietLabs Ops 20.0

Phần mềm điều phối sự cố và bàn giao cho đội vận hành nhỏ dùng Windows. Gói hiện hành gồm 3 tài khoản trên một máy chủ. Chủ cũ giữ trách nhiệm và hạn kiểm tra cho tới khi đồng nghiệp nhận việc. Dự báo mô phỏng thời lượng kiểm tra tuần tự, không tự phân công. Dữ liệu minh họa trên cửa hàng và khi mở bộ cài lần đầu được tách khỏi kho nhóm.

Xem [hướng dẫn vận hành hiện hành](docs/Store20.md) và [phạm vi kiểm chứng](../../evidence/P23-20261229-1010/KHIETLABS_P23.md).

## Lịch sử sản phẩm

### KhietLabs Ops P6 · Phạm vi sản phẩm

Có thể xem lịch sử công bố từ tệp Statuspage, nhập kết quả Jira Cloud, đối chiếu trước khi lưu và thử đo theo cặp ca. Dữ liệu thật đi kèm chỉ ở dạng tổng hợp. Nhật ký ServiceNow UCI 498 và bản xuất Statuspage được phân tích riêng. Dùng lịch trực và chuyển bản tin liên trạm để thử luân phiên nhiều địa điểm. Đã kiểm tra trên hai tiến trình cùng máy, chưa có đánh giá ngoài hiện trường. Chức năng capture.cmd tách riêng, yêu cầu quyền và xác nhận tại máy, chỉ xuất tệp bảo vệ bằng DPAPI phục vụ rà soát. Chưa kiểm chứng với tài khoản tổ chức.

Người trực NOC kiểm việc tồn, trưởng ca xem hạn và chủ việc, người trực SOC tham khảo liên hệ trực tiếp giữa các đăng nhập. Ca thử không kết nối hệ thống thật. Tính năng khác biệt cần kiểm chứng là phát hiện thiếu bằng chứng khi kết hợp nhiều bản xuất và lịch sử ca. Giá trị phải được đo so với quy trình đang dùng.

Bản thử chạy trên một máy. Tệp xuất có khai báo không chứng minh người xuất có quyền nhìn toàn bộ dữ liệu. Không quy kết người trực chỉ từ sự vắng mặt của biên nhận. Chưa ký nhận điện tử và không thay hệ thống ticket. Hướng tiếp theo là đo chặn nhầm, độ đầy đủ của nhật ký và chi phí mỗi ca. Xem docs/P4.md và docs/PILOT.md.
