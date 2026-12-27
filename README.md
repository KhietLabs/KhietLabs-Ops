# KhietLabs Ops · Shift Review P2

Công cụ rà soát trước lúc đổi ca cho một người trên Windows. Đối chiếu sự kiện với ticket và sổ giao ca, truy nguyên thời điểm, ghi quyết định, mở ca nhận rồi in biên bản. Bản thử dùng dữ liệu giả lập. Giao diện có tiếng Việt và tiếng Anh.

## Mở bản Windows x64

Giải nén toàn bộ vào thư mục riêng có quyền ghi rồi bấm đúp **Shift Review.cmd**. Giữ cửa sổ lệnh mở. Ứng dụng chỉ nghe trên 127.0.0.1 với cổng tự chọn. Bấm dấu K để xem trang giới thiệu và bảng tính. Nhấn Ctrl+C ở đúng cửa sổ chạy để dừng. Xem [hướng dẫn tiếng Việt](docs/HUONG_DAN.md) và [kế hoạch thử với đội trực](docs/THUONG_MAI.md).

- Thử #106, #117, #121. Bấm mốc, dùng phím mũi tên khi chọn thước thời gian, mở bản tin và quay lại điều tra.
- Chọn SOC ba ca, xem lịch sử AUTH-63, tách rồi hoàn tác nhóm, ghi quyết định, mở ca nhận và xác nhận tại máy. Tên người nhận do người dùng tự nhập, chưa xác minh danh tính.
- Nhập tệp chỉ sau khi có quyền. Chỉ thử kết nối mô phỏng trên máy. Không có dịch vụ đám mây hoặc lệnh sửa hệ thống nguồn.
- Hồ sơ và nháp ở `local/shifts.db` chưa mã hóa. Không gửi thư mục đã chạy. Đóng ứng dụng trước khi sao lưu. Tùy chọn hiển thị có thể thay đổi khi cổng thay đổi. Khi thử nâng cấp, chỉ dùng bản sao dữ liệu. Ưu tiên thư mục trống cho P2.

## Từ mã nguồn

Cần Windows, Python 3.12 và Node.js đáp ứng Vite 6. Dùng môi trường Python riêng, cài `python -m pip install -r requirements.txt`. Chạy một lệnh `.\Build.cmd` từ gốc dự án để cài theo `ui/package-lock.json` và dựng lại giao diện. Gói mã nguồn không mang theo `shiftops/static`. Bản Windows có sẵn giao diện và Python riêng.

```powershell
.\Build.cmd
python -m shiftops.server
```

Khi đóng ứng dụng, cài thêm `httpx` để kiểm thử. Chạy `python -m unittest -v test_reconcile tests.test_p1 tests.test_p2` sau khi dựng giao diện. Các script UAT cần thư mục thử độc lập, xem NEXT_TASK.md trong mã nguồn.

## CLI độc lập

Cài wheel với `python -m pip install --no-deps .\khietlabs_shift_review-2.0.0-py3-none-any.whl`. CLI dùng thư viện chuẩn, chỉ kiểm một lần nhập. Chuỗi ca, tự lưu, giao diện và biên bản cần ứng dụng Windows hoặc bản dựng từ mã nguồn. Ví dụ chạy từ gốc bộ mã hoặc gói Windows có tệp mẫu.

```powershell
$f = 'shiftops/fixtures'
$at = '2026-12-14T14:00:00Z'
shift-review "$f/events.json" --adapter zabbix --scope lab --observed $at --register "$f/tickets.csv" --ticket-time $at --receipt "$f/receipt.json" --event-source monitor.lab --ticket-source register.lab --filter-id handover.v1 --strict --replay-at $at --context "$f/journal.json"
```

Kết quả mẫu là 11 ID có lý do trên 21 ID và mã thoát 1. Bỏ `--context` để thử hai nguồn. Lệnh cũ thiếu `--strict` giữ ngữ nghĩa v1, có thể trả 0 khi thiếu biên nhận. Giao diện dùng strict v2. Đọc coverage, coverage_reasons, unresolved, findings, unique_ids, reason_count và eligible_for_review. Bản đối soát không xác nhận thay trưởng ca.

## Phạm vi

Mỗi nguồn tối đa 50.000 dòng và 16 MiB. Chỉ đối soát được trong phạm vi bằng chứng đã nhận. Thuật toán không thể suy ra mọi dữ liệu bị thiếu ở nguồn. Bản phát hành thử dùng nội bộ để đánh giá. Chưa chọn giấy phép phân phối công khai cho phần mã dự án. Giấy phép thành phần bên thứ ba nằm trong gói Windows.
