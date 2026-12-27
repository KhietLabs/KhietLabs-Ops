# Sau P4

Bắt đầu từ nhánh p4. Xác thực mã băm gói được lưu trong handoff.json ở ngoài ZIP và danh mục SHA256SUMS.txt bên trong. Giữ bản gốc và toàn bộ cơ sở dữ liệu tách riêng. Đọc docs/P4.md, docs/QUYEN.md và docs/PILOT.md.

1. Thử nghiệm quan sát trên ca giả có người trực thật. Chia thứ tự sử dụng công cụ hiện có và P4, ghi thời gian đến quyết định đúng, lỗi chuyển người, cảnh báo giả và số lần phải mở hệ thống khác. Người gán nhãn độc lập với người viết quy tắc.
2. Kiểm tra độ tin cậy của biên nhận và dữ kiện phân loại. Thử mã tham chiếu đúng định dạng nhưng nội dung sai, nguồn không đồng bộ, sai giờ, nhiều ticket, cùng người nhiều thiết bị. Không cho dữ kiện thiếu tự trở thành xác nhận đủ.
3. Tách người quản trị máy khỏi người dùng nghiệp vụ trước pilot thật. Bổ sung danh tính tổ chức, tách quyền xuất nội bộ, thu hồi khi đổi vai trò, kiểm toán độc lập, sao lưu và kiểm thử phục hồi trên hạ tầng được duyệt.
4. Đo độ trễ ghi theo dung lượng kho DPAPI và số người dùng đồng thời. Chỉ xem xét hệ quản trị dữ liệu dùng chung sau khi có nhu cầu chạy nhiều máy. Tiếp tục kiểm thử bản desktop độc lập.
5. Lập hợp đồng tệp và chạy đối soát song song với nguồn chỉ đọc khi có dữ liệu được phép. Giữ hai bộ hồi quy cũ và tập v4 độc lập. Điều tra 20 cặp thiếu bằng chứng trước khi cân nhắc đổi cửa sổ thời gian.
6. Duyệt quyền phân phối, giấy phép, kiểm tra phụ thuộc, ký bộ cài và lập quy trình cập nhật. Chưa đẩy mã hoặc gửi bản có dữ liệu cục bộ.
