# Việc kế tiếp sau P3

Bắt đầu từ HEAD nhánh p3, gốc P2 a43bfb5. Giữ bản này nguyên vẹn và xác minh SHA-256 của gói review. Không dùng DB thật. Đọc docs/P3.md, docs/QUYEN.md và docs/PILOT.md trước khi thay đổi.

1. Chốt với trưởng ca khi nào nhật ký xác nhận loại việc thông thường có giá trị. Thu thêm thời điểm nhận từng trường, tham chiếu gửi và đóng. Đánh giá giảm chặn nhầm trên tập mới độc lập, giữ cả hai tập P3 làm hồi quy.
2. Thử tham chiếu phiên SOC được bên nguồn cấp, đánh giá riêng đa tổ chức và các cặp mơ hồ. Không suy nhãn từ ID. Giữ quyền tách và hoàn tác.
3. Đo thao tác trên cùng điểm kết thúc. Hiện chỉ giảm được một lần bấm nếu bắt buộc mở đúng hồ sơ. Đo độ trễ bản giao ca lớn, bàn phím ảo, NVDA, độ dài nhãn, chế độ 125% trên thiết bị thật.
4. Chỉ sau phê duyệt mới thử sandbox Zabbix và Jira bằng quyền đọc. Chạy promtool chuẩn khi có sẵn. Thay phụ thuộc TestClient đang cảnh báo, chạy CI trên hạ tầng được phép.
5. Trước dữ liệu thật cần danh tính, phân quyền từng tổ chức, kiểm soát lưu giữ, mã hóa, sao lưu, xác minh nguồn và lịch sử chống sửa. Trước công bố cần quyết định phạm vi, giấy phép và rà soát độc lập. Chưa có căn cứ thu phí.
