# KhietLabs Ops P6 · Phạm vi sản phẩm

Có thể xem lịch sử công bố từ tệp Statuspage, nhập kết quả Jira Cloud, đối chiếu trước khi lưu và thử đo theo cặp ca. Dữ liệu thật đi kèm chỉ ở dạng tổng hợp. Nhật ký ServiceNow UCI 498 và bản xuất Statuspage được phân tích riêng. Dùng lịch trực và chuyển bản tin liên trạm để thử luân phiên nhiều địa điểm. Đã kiểm tra trên hai tiến trình cùng máy, chưa có đánh giá ngoài hiện trường. Chức năng capture.cmd tách riêng, yêu cầu quyền và xác nhận tại máy, chỉ xuất tệp bảo vệ bằng DPAPI phục vụ rà soát. Chưa kiểm chứng với tài khoản tổ chức.

Người trực NOC kiểm việc tồn, trưởng ca xem hạn và chủ việc, người trực SOC tham khảo liên hệ trực tiếp giữa các đăng nhập. Ca thử không kết nối hệ thống thật. Tính năng khác biệt cần kiểm chứng là phát hiện thiếu bằng chứng khi kết hợp nhiều bản xuất và lịch sử ca. Giá trị phải được đo so với quy trình đang dùng.

Bản thử chạy trên một máy. Tệp xuất có khai báo không chứng minh người xuất có quyền nhìn toàn bộ dữ liệu. Không quy kết người trực chỉ từ sự vắng mặt của biên nhận. Chưa ký nhận điện tử và không thay hệ thống ticket. Hướng tiếp theo là đo chặn nhầm, độ đầy đủ của nhật ký và chi phí mỗi ca. Xem docs/P4.md và docs/PILOT.md.
