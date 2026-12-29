# Bàn giao sau P6

Giữ checkpoint P6 và các gói gốc. Xem docs/P6.md, bảng đo và dự đoán trong gói bàn giao.

1. Thử trên hai máy của hai trạm độc lập. Xác minh thời gian, khóa qua kênh được phê duyệt, người ký và nhật ký nhận trở lại. Thử đổi khóa, khôi phục và hủy quyền ở cả hai đầu. Không coi biên nhận đọc là xác nhận đủ điều kiện đóng.
2. Lấy cặp bản xuất đồng thời đã ẩn danh từ cùng phạm vi và nhãn do đội vận hành cung cấp. Đo số ca chặn nhầm, việc bỏ sót và thời gian đến quyết định đúng theo docs/PILOT.md. Hiện nhật ký ticket và sự cố công khai không có khóa ghép.
3. Đánh giá hàng chờ SOC với dữ liệu phiên có nhãn độc lập. Duy trì nhóm phản ví dụ máy dùng chung và mã truy vết mâu thuẫn. Bổ sung lý do và quy trình sửa kết luận có kiểm toán trước mở rộng.
4. Thẩm định độc lập phân quyền, xác thực tổ chức, lưu nhật ký ngoài máy, luân chuyển khóa, ký mã phát hành và phục hồi theo mục tiêu nghiệp vụ. Xác định quyền sở hữu mã và mức hỗ trợ được cam kết. Chỉ công bố qua quy trình được chủ sở hữu duyệt.
