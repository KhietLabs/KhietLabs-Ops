# KhietLabs Ops · Chuyển tiếp P2

Dòng gốc a25acbcfeedece95803653e650d21df6c4480252. Mã hiện tại ở nhánh p2 của bản sao độc lập. Xem mã commit tại HEAD và tệp CHECKPOINT.txt đi cùng bằng chứng. Chưa có remote. Giữ P1, vùng sao lưu và dữ liệu cá nhân ngoài mọi thao tác kiểm thử.

## Tái hiện từ gốc repo P2

Mở PowerShell trong môi trường Python 3.12 và Node.js riêng. Chọn một thư mục thử mới. Lệnh dưới đây dành cho người phát triển, gói Windows chỉ cần giải nén và chạy Shift Review.cmd.

```powershell
python -m pip install -r requirements.txt httpx psutil playwright pymupdf
python -m playwright install chromium
.\Build.cmd
python -m unittest -v test_reconcile tests.test_p1 tests.test_p2
$env:SR_PROJECT = (Get-Location).Path
$env:SR_LAB = Join-Path $env:TEMP ("kl-" + [guid]::NewGuid())
$env:SR_EVIDENCE = Join-Path $env:SR_LAB "reports"
New-Item -ItemType Directory -Path $env:SR_EVIDENCE
python tools\e2e.py
python tools\quality.py
python tools\measure.py
python tools\demo_video.py
```

Video cần ffmpeg có libass và ffprobe trong PATH. Dùng thư mục trống. Để so P1, trỏ KL_BASE tới bản sao riêng của checkpoint đã build, sau đó chạy `python tools\paired.py`. So với bản dựng P2 trên cùng dữ liệu giả lập. Không dùng bản static của P1 trong P2. Khi thẩm định gói, giải nén Windows vào SR_LAB/Thử gói sạch và chạy `python tools\portable.py`. Nếu cần CLI wheel, cài build, setuptools từ 77 và wheel trong môi trường riêng rồi chạy `python -m build --wheel --no-isolation`.

Dữ liệu giữ lại được khóa trong holdout của bộ hồ sơ đánh giá. Muốn phát lại, sao chép các tệp đầu vào, nhãn, lock và baseline21.json sang SR_EVIDENCE/holdout mới rồi chạy `python tools\holdout.py p2-repeat`. Có thể chạy `python tools\holdout.py p1` nếu đã khai báo KL_BASE. Không dùng lại bộ này để chứng minh chính sách mới. Đăng ký một tập mới và người gán nhãn độc lập trước lần chỉnh luật tiếp theo.

## Phần tiếp theo theo thứ tự ưu tiên

1. Lấy sự đồng ý thử dữ liệu tối thiểu từ đội trực. Đối chiếu mã tổ chức, quyền xem, quy tắc bắt buộc theo phạm vi do quản trị viên sở hữu và thời điểm dữ liệu đến. Chưa có người dùng hoặc tenant được phép. Không kết nối thật khi chưa được cấp quyền.
2. Bỏ giả định mặc định rằng không có loại nghiệp vụ thì không có yêu cầu ngoài hai tệp. Xác định tình huống phải chặn ngay cả khi chưa nhận nhật ký. Kiểm tra thêm sự cố biến mất sau khi mất nguồn liên tiếp và việc liên kết lại sau thay đổi bộ lọc.
3. Tách thời điểm tạo, hiệu lực và thực nhận từng trường từ nguồn thật. Xử lý thay đổi đã xóa, phân trang không ổn định và lưu checkpoint bền sau commit. Chạy thử tắt giữa chừng, sau đó phục hồi trên môi trường được phép.
4. Đánh giá lại các cặp khác dịch vụ và ngoài năm phút với người phân tích SOC. Giữ cơ chế không tự gộp hay tự đóng. Kiểm tra truy vấn liên kết ở tải cao, hành vi nhiều tab và dàn nhãn khi có nhiều mốc gần nhau.
5. Tách quyền ghi, bảo vệ dữ liệu trên đĩa, quy định lưu giữ và audit, đối chiếu vai trò người nhận. Trước khi công khai cần chốt quyền phân phối, kiểm toán giấy phép phụ thuộc, quy trình vá, CI trên máy sạch và ký gói khi phù hợp. promtool chưa có trên máy kiểm tra. Không khẳng định đã kiểm quy tắc Prometheus.
