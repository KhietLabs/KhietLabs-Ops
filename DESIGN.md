# Thiết kế phòng trực P6

GNOC là khu vực riêng tải theo yêu cầu. Lịch trực dùng trục UTC đồng nhất, giờ địa phương và trạng thái bằng chữ. Số liệu ticket dùng giờ của bản xuất. Tách nhóm cần xác minh khỏi liên hệ trực tiếp, chỉ chuyển bản tin khi trạm đích đã được đăng ký.

Bốn đích điều hướng là Điều tra, Tổng hợp, Đối chiếu và Phân tích. Tách tình hình cả kỳ khỏi biểu đồ theo ngày. Thiết kế giữ tên chủ việc và giờ ở màn hình rộng, đưa hành động phụ vào trình đơn khi hẹp. Hàng đợi tách số ngoại lệ chờ quyết định và số hồ sơ thiếu bằng chứng.

Câu hỏi chính của ca sau là việc gì có thể bị bỏ sót, bằng chứng nào đã đến và ai tiếp tục. Trục thời gian tách hạn dự kiến khỏi sự kiện đã ghi nhận. Đoạn gạch đỏ có độ dài theo thời gian quá hạn thật tại mốc chốt. Ảnh chụp ban đầu và chứng từ được duyệt sau đó có nhãn riêng.

- Giao diện tối mặc định, xanh ngọc cho lựa chọn và thao tác chính, hổ phách cho thiếu dữ liệu, đỏ cho mốc bất lợi. Mức ảnh hưởng là dữ liệu đầu vào. Mã, chữ và hình thoi vẫn thể hiện ý nghĩa khi không phân biệt màu.
- Hàng đợi giữ giờ ngay trên dòng. Màn hình rộng có bản ghi bên phải, màn hình nhỏ xem qua nút dữ liệu gốc và danh sách mốc. Cửa sổ hẹp thu gọn nhãn chốt, ưu tiên đủ chỗ cho giờ và hành động.
- Hàng điều hướng không được dùng chung tên lớp với vạch chú giải. Kiểm tra độ rộng thực của thanh, chiều cao nhãn, cạnh phải hành động, khả năng cuộn và ảnh Edge ở tỷ lệ hiển thị 125%.
- Trưởng ca có thể lọc và trình chiếu. Người trực đối chiếu tối đa tám mã, nhảy lại hồ sơ và mở chứng từ. Bản trình chiếu không phải bản đã ẩn thông tin. Chỉ chiếu trong nhóm được phép.
- Dữ liệu thử có chữ tiếng Việt dài, bàn phím, mức thu phóng, hồ sơ vắng mặt và thời điểm tiếp nhận lệnh. Chưa có nghiên cứu khả dụng với người dùng độc lập. Không suy ra năng suất con người từ số đo thời gian dựng khung hình.
