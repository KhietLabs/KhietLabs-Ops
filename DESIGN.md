# KhietLabs Ops 20.0

Trưởng ca cần nhìn thấy ai đang chịu trách nhiệm và việc nào có khả năng trễ. Giao diện sáng mặc định, có tùy chọn tối. Màu xanh lam đánh dấu lựa chọn, cam đi cùng số phút có nguy cơ trễ, mốc hình thoi chỉ hạn kiểm tra. Hiển thị giờ ICT trên dự báo, thời hạn giấy phép theo ngày lịch UTC.

- Trên máy lớn, dùng thanh điều hướng bên trái. Ở màn hình nhỏ, nút điều hướng mở danh sách khu vực và nút Công cụ mở các thao tác phụ. Cảnh báo quan trọng phải có nhãn.
- Giao ca, rà soát và dự báo có trang riêng. Hành động gửi phải qua bước xem lại. Giữ trách nhiệm của người cũ đến khi có xác nhận mới.
- Thành phần Runway23 dùng chung giữa trang chủ, ca mẫu của bộ cài và trang dự báo của phòng trực. Ca mẫu chỉ thay đổi dữ liệu trong bộ nhớ. Khi thay đổi thành phần, chạy ui/render23.cjs trong thư mục ui và đóng gói lại cả hai nơi.
- Dùng ảnh chụp từ dữ liệu mẫu được tạo trong tools/desk23.py. Chỉ công bố các ảnh nằm trong danh sách cho phép. Kiểm tra cả bản sáng, bản tối và màn hình hẹp.

## Quy ước sẵn có của khu vực điều tra

GNOC là khu vực riêng tải theo yêu cầu. Lịch trực dùng trục UTC đồng nhất, giờ địa phương và trạng thái bằng chữ. Số liệu ticket dùng giờ của bản xuất. Tách nhóm cần xác minh khỏi liên hệ trực tiếp, chỉ chuyển bản tin khi trạm đích đã được đăng ký.

Bốn đích điều hướng là Điều tra, Tổng hợp, Đối chiếu và Phân tích. Tách tình hình cả kỳ khỏi biểu đồ theo ngày. Thiết kế giữ tên chủ việc và giờ ở màn hình rộng, đưa hành động phụ vào trình đơn khi hẹp. Hàng đợi tách số ngoại lệ chờ quyết định và số hồ sơ thiếu bằng chứng.

Câu hỏi chính của ca sau là việc gì có thể bị bỏ sót, bằng chứng nào đã đến và ai tiếp tục. Trục thời gian tách hạn dự kiến khỏi sự kiện đã ghi nhận. Đoạn gạch đỏ có độ dài theo thời gian quá hạn thật tại mốc chốt. Ảnh chụp ban đầu và chứng từ được duyệt sau đó có nhãn riêng.

- Mức độ ảnh hưởng lấy từ dữ liệu đầu vào. Dùng cả mã, chữ và hình thoi để người xem phân biệt mà không cần dựa vào màu.
- Hàng đợi giữ giờ ngay trên dòng. Màn hình rộng có bản ghi bên phải, màn hình nhỏ xem qua nút dữ liệu gốc và danh sách mốc. Cửa sổ hẹp thu gọn nhãn chốt, ưu tiên đủ chỗ cho giờ và hành động.
- Hàng điều hướng không được dùng chung tên lớp với vạch chú giải. Kiểm tra độ rộng thực của thanh, chiều cao nhãn, cạnh phải hành động, khả năng cuộn và ảnh Edge ở tỷ lệ hiển thị 125%.
- Trưởng ca có thể lọc và trình chiếu. Người trực đối chiếu tối đa tám mã, nhảy lại hồ sơ và mở chứng từ. Bản trình chiếu không phải bản đã ẩn thông tin. Chỉ chiếu trong nhóm được phép.
- Dữ liệu thử có chữ tiếng Việt dài, bàn phím, mức thu phóng, hồ sơ vắng mặt và thời điểm tiếp nhận lệnh. Chưa có nghiên cứu khả dụng với người dùng độc lập. Không suy ra năng suất con người từ số đo thời gian dựng khung hình.
