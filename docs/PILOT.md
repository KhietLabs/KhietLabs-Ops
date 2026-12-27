# Pilot quan sát 14 ngày cho trưởng ca

Chưa bắt đầu. Lợi ích, giá sẵn lòng trả và chi phí thật còn trống. Không dùng hồ sơ nội bộ khi chưa có phê duyệt. Người trực làm theo quy trình chính thức. Quan sát viên chỉ dùng bản sao được phép, không gửi lệnh, không thay chủ việc hoặc ra quyết định trong hệ thống thật.

## Chuẩn bị

Trưởng ca duyệt trước giờ bắt đầu, điểm kết thúc, danh mục bằng chứng và tiêu chí hợp lệ. Phụ trách dữ liệu phê duyệt phạm vi, thời gian lưu và cách hủy. Gán mã ngẫu nhiên cho các cặp ca, tránh tên người, nội dung ticket, bí mật hoặc mã nguồn thật. Có thể luyện với mẫu ngoài tập đo. Ghi dữ liệu vào examples/pilot.csv, một dòng mỗi ca. Bỏ trống chỉ số chưa biết. Dừng nếu quan sát gây chậm xử lý sự cố hay lộ thông tin.

| Thời gian | Hoạt động | Đối chứng |
|---|---|---|
| Ngày 1–7 | Đo cách cũ tới khi trưởng ca nhận đủ danh sách cần rà | Ghi kíp, dịch vụ, độ lớn hàng đợi, số ngoại lệ, phút và gián đoạn |
| Ngày 8–14 | Quan sát viên chuẩn bị bản giao ca bằng P3 trên dữ liệu được phép | Ghép cùng kíp, ngày trong tuần, dịch vụ và nhóm tải đã thống nhất. Đo cả thời gian chuẩn bị, nhập và sửa lỗi |
| Sau ca | Người đánh giá độc lập tra sổ gốc và hồi đáp trong một ca kế | Gắn nhãn hợp lệ trước khi biết kết quả ứng dụng. Ghi cả ca không ghép được và lý do loại |

## Cách tổng hợp

- Tính từ lúc bắt đầu tập hợp dữ kiện đến lúc sẵn sàng duyệt, tính cả phút làm lại. Ghi riêng sự cố làm gián đoạn. So trung vị và trung bình chênh lệch trên cặp, công bố cả số cặp và ca bị loại.
- Việc quên là ID đáng lẽ phải chuyển theo người duyệt nhưng vắng khỏi danh sách giao. Đếm mỗi ID một lần mỗi ca. Lần hỏi lại là lượt yêu cầu bổ sung thông tin sau giao trong một ca kế. Ghi riêng lượt phát sinh do thay đổi mới.
- Chặn nhầm bằng số ca được duyệt hợp lệ nhưng công cụ chặn chia số ca hợp lệ. Đếm cả cho qua sai, thiếu dữ liệu và việc mất dấu. Mẫu số 0 ghi chưa đo. Dừng thử nghiệm và điều tra nếu có xác nhận sai.
- Bảng **… → Giới thiệu và chi phí → Tính chi phí** nhận phút trung bình hai tuần trên các cặp khớp. Dùng chênh lệch có dấu. Với N ca/tháng, w chi phí mỗi giờ, C phần triển khai nội bộ phân bổ và F phí tháng giả định, phút hòa vốn mỗi ca = 60 × (F + C) / (N × w). Tính riêng theo nhóm và theo điểm. Báo cả chi phí hỗ trợ, hạ tầng và triển khai của bên cung cấp.
- Không suy lợi ích từ lượt click. Kiểm tra hiệu ứng học, tuần bất thường, khác biệt quan sát viên. Chỉ tiếp tục khi trưởng ca chấp thuận mức chặn nhầm, xác nhận giá trị của thời gian tiết kiệm và có nguồn duy trì nhật ký.
