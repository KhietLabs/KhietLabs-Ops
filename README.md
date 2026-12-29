# KhietLabs Ops 20.0

Phòng trực cho nhóm NOC và SOC nhỏ. Bản Windows lưu sự cố, theo dõi thời hạn, gợi ý cách chia việc và chỉ đổi người phụ trách khi có xác nhận.

[Thử ca mẫu](https://khietlabs-ops.khietlabs.workers.dev/) · [Cài và nâng cấp](docs/Store20.md) · [Thiết kế](DESIGN.md) · [Báo cáo P23](../../evidence/P23-20261229-1010/KHIETLABS_P23.md)

## Bắt đầu

- Khách hàng tải bộ cài tại cửa hàng. Chọn **Dùng dữ liệu bản cũ** khi nâng cấp. Với ZIP, dùng NANG-CAP-TU-19.cmd trước khi mở ứng dụng. Trên máy mới, chỉ chuyển dữ liệu theo quy trình hỗ trợ.
- Người trực vào Phòng trực, chọn Dự báo trễ, Giao ca hoặc Cuối ca. Công cụ chứa báo cáo SLA, trạm, nhập và xuất dữ liệu.
- Chủ cửa hàng mở [công cụ quản trị](tools/CUA-HANG.cmd) trong môi trường riêng đã cấu hình. Nguồn và khóa phân phối tách biệt. Giữ các thiết lập trong private ngoài Git.
- Người phát triển mở [workspace](../../Cybersecurity.code-workspace). Tiếp tục tại đây bằng Git, tránh tạo thêm thư mục cho từng mốc. Giữ nguyên tên thư mục vì hệ thống phát hành lấy tên làm định danh.

## Kiểm tra thay đổi

1. Trong ui, chạy `npm run build` để biên dịch bản thử và ứng dụng. Khi thiếu thư viện, Build.cmd cài theo tệp khóa trước khi biên dịch.
2. Dùng môi trường thử với SR_PROJECT, SR_EVIDENCE và SR_LAB trỏ vào KhietLabs. Trong ui, chạy `node check23.cjs` để so dự báo với phép thử toàn bộ phương án và đo thời gian tính.
3. Từ thư mục gốc của mã nguồn, chạy `python -B -m unittest tests.test_p23 tests.test_p22 tests.test_p21` với các thư viện của dự án. Dùng tools/desk23.py để kiểm tra hai người trực bằng kho mẫu.
4. Kiểm tra thành phần thay đổi rồi đóng gói trong vùng thử riêng. Công cụ phát hành có quyền ký hoặc triển khai chỉ dành cho chủ kênh. Tránh chạy lại lệnh phát hành của bản cũ.

[Hồ sơ và hướng dẫn các bản trước](docs/Lich-su.md) · [Việc còn lại](NEXT_TASK.md)
