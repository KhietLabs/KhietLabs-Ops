# Tiếp quản Shift Review 1.0.0

Làm việc trong kho Git P1 riêng, trên máy đã có bản sao và các phụ thuộc tại thư mục scratch cùng mã đợt. Mọi lệnh dưới đây dùng PowerShell từ gốc bản P1. Mỗi lần tạo thư mục thử mới, không ghi đè bằng chứng cũ.

## Tái hiện trên máy hiện tại

```powershell
$project = (Get-Location).Path
$workspace = Split-Path (Split-Path $project)
$batch = Split-Path $project -Leaf
$lab = Join-Path $workspace "scratch\$batch"
$run = Join-Path $workspace ("scratch\review-" + (Get-Date -Format yyyyMMdd-HHmmss))
New-Item -ItemType Directory -Path $run -ErrorAction Stop
$env:SR_PROJECT = $project
$env:SR_EVIDENCE = $run
$env:SR_LAB = $run
$env:TEMP = $run
$env:TMP = $run
$env:PYTHONPATH = Join-Path $lab 'lib'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
python -m unittest -v test_reconcile tests.test_p1
python tools\exercise.py "$run\exercise"
python tools\measure.py
python tools\e2e.py
python tools\review_reports.py
```

Lệnh đo tạo tệp 10.000 dòng cho E2E. Chạy tuần tự. Nếu bộ nhớ khả dụng dưới 1.400 MiB, phép đo hai lô 50.000 được bỏ qua. E2E cần Playwright, Chromium và ứng dụng đã build. Khi dùng bộ trình duyệt dùng chung đã có sẵn, chỉ trỏ PLAYWRIGHT_BROWSERS_PATH tới thư mục chứa chromium-1255 và đặt PLAYWRIGHT_SKIP_BROWSER_GC=1 cho tiến trình này. Không cài lại bộ dùng chung. Nếu dùng máy mới, tạo môi trường riêng và làm theo phần bên dưới.

Đối chứng nội bộ dùng `python tools\measure.py compare`. Cần bản khôi phục đủ compare_handover.py, comparator, evidence/comparator.json và biến SR_NODE trỏ tới node.exe có @oai/artifact-tool. Các tệp nghiên cứu này nằm ngoài Git và gói phát hành. Không dùng chế độ ghi lại đối chứng cũ.

Kiểm tra lệnh strict của [README](README.md) bằng `python check_shift.py`. Để chạy UI với DB riêng và tự mở URL in ra, dùng `python -m shiftops.server --store "$run\ca.db" --no-browser`. Ctrl+C tại cửa sổ đó để kết thúc.

## Build độc lập

Dùng Python 3.12 x64 và Node có npm. Cài phụ thuộc trong môi trường riêng có mạng khi được phép. Ví dụ dưới đây dành cho máy phát triển mới. Nếu có gói Windows thì chỉ giải nén và chạy theo [hướng dẫn](docs/HUONG_DAN.md).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install httpx==0.29.0 psutil==7.2.2 playwright==1.65.3 pymupdf==2.3 build setuptools wheel
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $PWD '.browser-test'
python -m playwright install chromium
Push-Location ui
npm.cmd ci --ignore-scripts
npm.cmd run build
Pop-Location
python -m unittest -v test_reconcile tests.test_p1
python -m build --wheel --no-isolation --outdir dist
```

Gói CLI độc lập với thư viện web. Để đóng gói Windows trên máy đã có đủ phụ thuộc, dùng `python tools\windows.py "$lab\lib" "$lab\embedded.zip" "$run\release"`. Trình đóng gói kiểm tra SHA-256 bản Python nhúng 3.12.10 x64 và chỉ lấy các thư viện đã chọn. Thư mục đích phải mới. Trước khi chạy, kiểm tra phụ thuộc, nguồn tải, giấy phép, quyền phân phối và quét gói. Có thể đặt SR_EXCLUDE là các chuỗi đường dẫn cần chặn, phân tách bằng dấu |. Giải nén ZIP dưới `$run\Thử gói sạch` và chạy `python tools\portable.py` để đo ba lượt mở với hồ sơ Chromium mới. Script chỉ bật tiện ích zoom trong hồ sơ thử này.

## Điều kiện còn thiếu

- **Prometheus**. Chưa có promtool trên PATH. Dùng phiên bản tin cậy được duyệt. Từ gốc P1, vào thư mục bằng chứng freshness của đợt này. Ghi lại phiên bản, stdout, stderr và mã thoát riêng vào thư mục thử mới. Hai tệp test phải chạy bằng công cụ gốc.

```powershell
Push-Location "$workspace\evidence\$batch\freshness"
promtool --version
promtool check rules freshness.rules.yml
promtool test rules baseline.test.yml
promtool test rules changed.test.yml
Pop-Location
```

- **Ưu tiên kế tiếp**. Thử trên laptop Windows thứ hai, cho người trực làm bài mù và đo thao tác, thời gian, quyết định thiếu. Cố định nhãn độc lập trước khi chạy thử. Đo lại trên nhiều ngày và nguồn. Kiểm tra bàn phím với trình đọc màn hình và Firefox.
- **Chất lượng nghiệp vụ**. Bổ sung danh mục chính sách độc lập để phát hiện thiếu cả nhật ký. Giữ bản nháp chưa lưu khi đổi dòng. Nối ca mới với bản xuất mới, lưu nguồn phê duyệt, phân biệt đã theo dõi với tồn cần hành động. Đưa bằng chứng nhiều ticket và trang dài vào kiểm thử PDF. Kiểm tra chi phí nhập và xuất rất lớn.
- **Trước phát hành**. Đưa dữ liệu so sánh đã duyệt vào bộ tái tạo độc lập, tách tài liệu nội bộ, chọn giấy phép, kiểm tra phụ thuộc và xuất danh mục thành phần, ký gói, khóa phiên bản bắc cầu. TestClient hiện cảnh báo sắp bỏ hỗ trợ httpx, cần chuyển khi đã kiểm chứng.
- **Trước vận hành**. Bổ sung xác thực, quyền theo vai trò, bảo vệ dữ liệu tại chỗ, chính sách lưu và xóa, nhật ký chống sửa và diễn tập khôi phục DB trên ổ khác. Đánh giá rủi ro tác nhân cục bộ trước khi cho phép xử lý dữ liệu thật.

