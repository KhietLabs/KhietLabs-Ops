# Quyết định thiết kế P3

**Câu hỏi đầu tiên của người nhận ca** là hạn nào đã qua, có gì làm bằng chứng và ai tiếp tục. Vì vậy #106 hiển thị hạn thông báo và hạn kỹ thuật riêng. Hổ phách biểu thị thiếu dữ liệu. Đỏ chỉ sự kiện bất lợi hoặc hạn đã qua. Ảnh trạng thái không cung cấp mức ảnh hưởng nên không gán mức nghiêm trọng từ đồng hồ.

Đã dựng hai bố cục tương tác từ cùng dữ liệu. A đặt trục giờ và giải thích trước hành động, phù hợp tra soát. B đưa nút lên trước, rút ngắn đường di chuyển tới nút ở màn rộng nhưng ít ngữ cảnh hơn. Giữ A mặc định, B trong … để đánh giá tiếp với người trực. Chưa có phép thử A/B với người dùng.

Mốc giao ca dùng nét gấp của K. Chấm là ghi nhận, hình thoi là hạn, nét đứt là khoảng còn lại, đoạn đỏ chỉ khi biết hạn và mốc đang xem. Biên nhận thiếu neo tại hạn. Mốc đầu và mốc cuối của nhật ký được sắp theo thời gian. Phần của trục ngoài khung có thể xem qua danh sách mốc. Trên #117 lệnh tạo cũ chỉ hiện từ lúc áp dụng. Khi thiếu lịch sử đến, ứng dụng giới hạn tua theo ảnh chụp. Trong mẫu nhà mạng, hạn được giả định đã biết từ lúc mở.

Tham khảo cách phân tách khoảng và dữ liệu trống trong [Grafana State timeline](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/state-timeline/). Bảng trưởng ca ưu tiên cột quét nhanh và chạm để đi sâu theo [IBM Carbon](https://carbondesignsystem.com/components/data-table/usage/). Dùng thanh chia có phím trái phải cùng bộ chọn thời gian có giá trị giờ đọc được theo [W3C Window Splitter](https://www.w3.org/WAI/ARIA/apg/patterns/windowsplitter/) và [W3C Slider](https://www.w3.org/WAI/ARIA/apg/patterns/slider/). Chưa kiểm chứng với trình đọc màn hình, thao tác chạm trợ năng hay thiết bị vật lý.

Lỗi thực tế vòng 1 là lớp .bar dùng chung với mẫu màu chú giải và giờ có thể ngắt chữ. Tách tên lớp, cố định hàng điều hướng, đặt nhãn giờ một dòng và kiểm tra lại trên Edge. Sửa cả nét liền kéo qua hạn tương lai, chữ phụ bị rút ngắn, đếm dòng trên mobile, khoảng thừa ở 1696×813 và thông báo lưu che thao tác. Sáng và tối dùng chung bố cục, Inter và Be Vietnam Pro lưu tại máy.
