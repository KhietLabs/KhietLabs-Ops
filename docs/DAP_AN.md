# Gợi ý trả lời phỏng vấn

1. Khớp phạm vi, nguồn, bộ lọc và đồng hồ với hướng dẫn độc lập. Kiểm tra số dòng, trang, dấu kết thúc, độ mới và băm. Hỏi người xuất về quyền xem và khoảng lịch sử bị loại.
2. Kiểm tra độ phủ, thời gian chờ tạo phiếu và phạm vi của ticket cha. Nếu chính sách đòi chứng cứ mà chưa có, giữ trạng thái cần xác minh.
3. Hạn thông báo được theo dõi riêng. Đối chiếu thời điểm gửi thực và xác nhận với cam kết liên lạc, giao một đầu mối và đặt giờ cập nhật.
4. Sắp theo thời điểm áp dụng rồi so với thời điểm khởi tạo, biên nhận và người trên ticket. Phân biệt cập nhật cũ đến muộn với chuyển giao mới có phê duyệt. Nếu không phân biệt được, yêu cầu nhật ký.
5. Đối chiếu sổ tồn ca trước. Khi cả hai tệp không còn mã và chưa có chứng cứ đóng, mở rộng cửa sổ kiểm tra. Nguồn thiếu thì giữ nháp.
6. Strict ưu tiên đầu vào sai (2), thiếu bằng chứng (3), có phát hiện (1), đủ theo khai báo và chưa thấy ngoại lệ (0). Mã 3 vẫn có thể kèm phát hiện. Người nhận quyết định việc nhận ca.
7. Một ID có thể có hai ticket và nhiều vi phạm. Đếm ID để phân việc và đếm lý do để xác định cần sửa gì. Tách thêm hồ sơ chưa kết luận.
8. Khóa thao tác giúp nhận biết gửi lại. Kiểm phiên bản tránh ghi đè quyết định cũ. Lịch sử và quyết định nằm cùng giao dịch SQLite. Nhiều người dùng thực cần cơ chế xác thực và phân quyền riêng.
9. Xin dữ kiện đăng nhập đã được phép, đối chiếu thời gian, chủ tài khoản, ngữ cảnh thiết bị và thay đổi được phê duyệt. Ghi rõ điều chưa biết và chuyển nhóm SOC theo quy trình. Bản mẫu chỉ diễn tập bàn giao.
10. Báo cả dương giả và âm giả trên cùng nhãn, chỉ rõ dữ kiện bổ sung được tạo có chủ đích. Tách thời gian lõi, khởi động tiến trình và chọn dòng. Đề xuất đo trên bộ độc lập và quan sát người trực trước khi hứa tiết kiệm thời gian.
