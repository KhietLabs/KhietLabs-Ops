# KhietLabs Ops · Business 15.0

P15 đưa sự cố từ Zabbix, Wazuh và đợt rà soát đăng nhập SOC vào hàng đợi của từng trạm. Người trực có thể xem trước dữ liệu, tìm không dấu, xem việc chờ nhận và bàn giao có xác nhận. Trưởng ca xuất tất cả việc đang mở kể cả khi chỉ xem một trang. Chỉ mục tìm kiếm được tạo trong bộ nhớ của kho đang mở. Bản này dành cho nội bộ, không triển khai cổng bán.

[Hướng dẫn P15](docs/P15.md) · [Định dạng nhập và kiểm thử](docs/NGUON-P15.md)

## Từ P14

Phòng trực giúp một nhóm thay ca theo dõi sự cố tại đơn vị, đọc thông báo GitHub và Cloudflare, nhận việc, bàn giao có xác nhận và lưu lý do kết thúc trong kho Windows. Các nguồn công khai chỉ được đọc khi bật đồng bộ. Để theo dõi phát hành, Worker riêng chạy thử toàn bộ vòng đời giấy phép bằng cổng mô phỏng và đọc trạng thái của kênh thử thật mỗi 5 phút.

[Hướng dẫn sử dụng P14](docs/P14.md) · [Vận hành và kiểm chứng P14](docs/VAN-HANH-P14.md)

## Phân phối từ P13

Khách tải ứng dụng Windows, xem gói, tạo đơn payOS ngay trên bản cài cần kích hoạt. Worker đối soát định kỳ trên D1, ký giấy phép theo bản cài và chờ máy khách báo nhận. Khách có thể đóng ứng dụng rồi mở lại. Mã nguồn không kèm thông tin đăng nhập hoặc giấy phép đã cấp. Trạng thái dịch vụ phụ thuộc vào việc triển khai và cấu hình thực tế.

[Hướng dẫn người mua](docs/P13.md) · [Vận hành cửa hàng và nghiệm thu](docs/PHAN-PHOI-P13.md)

## Các phiên bản trước

P12 cho phép đặt giá theo hợp đồng hoặc theo gói tự phục vụ. Khách ghép máy một lần, duyệt báo giá rồi thanh toán qua payOS. Máy bán đối soát, ký và giữ biên nhận cho đến khi máy khách xác nhận đã áp dụng. Có thể tiếp tục dùng chứng từ ngoại tuyến. [Hướng dẫn máy khách](docs/P12.md) · [Vận hành máy bán](docs/PHAN-PHOI-P12.md).

Bản P11 bổ sung bộ ghép trạm mã hóa riêng cho mỗi máy, thay hồ sơ ngoại tuyến, xác nhận lại mật khẩu, đổi phiên sau khi bật MFA, truyền và kiểm tra bản sao mã hóa ở máy dự phòng, kiểm tra báo giá, đóng đơn và xuất lại biên nhận. [Hướng dẫn P11](docs/P11.md) · [Công cụ phía bán hàng](docs/BAN-HANG-P11.md).

Xem [hướng dẫn triển khai P10](docs/P10.md) và [quy trình riêng của nhà phát hành](docs/THU-TIEN-P10.md). P10 có hai tuyến mTLS, đồng bộ chính sách dự phòng, số đo đường truyền, thu hồi phiên và nhận chứng từ đã ký. Bản doanh nghiệp dùng giấy phép tổ chức đã ký, kho riêng, xác thực hai bước bắt buộc, sao lưu và khôi phục. Khởi động bằng MO-KHIETLABS.cmd trong bản phát hành đã ký. Dữ liệu và tài khoản thuộc đơn vị vận hành. Các lệnh bên dưới dành cho môi trường phát triển và diễn tập.

## Nền tảng Shift Review P8

Công cụ cục bộ giúp người trực kiểm tra ngoại lệ khi bàn giao. Đối chiếu sự kiện, ticket, biên nhận bản xuất và nhật ký bổ sung. Có hai vùng dữ liệu tách biệt. Khu mô phỏng mặc định dùng bí danh và SQLite thông thường. Kho nhóm Windows có tài khoản riêng, bốn vai trò, duyệt chứng từ hai người và bảo vệ tệp bằng DPAPI. Nguồn xuất vẫn do con người xác minh. Chưa được dùng cho ca sản xuất.

![Ca NOC mô phỏng](ui/public/preview.png)

## [Hướng dẫn bản P8](docs/P8.md)

**Điều phối liên trạm** dùng một trung tâm và các tác nhân qua mTLS 1.3. Mở Exercise.cmd để thực hành tại máy với ba trạm mô phỏng. Chỉ định --fleet khi có cấu hình và chứng thư của đơn vị. **Đăng nhập** đọc OpenSSH, Entra ID hoặc Windows 4624/4625 đã chuẩn hóa, tổng hợp tại trạm, giữ quyết định và tham chiếu ticket trong kho nhóm. Tệp log nghiên cứu không phân phối trong gói.

## [Hướng dẫn bản P7](docs/P7.md)

**Khắc phục SOC** đối chiếu hồ sơ đã có, ticket và xác nhận theo người nhận. Dữ liệu danh mục là tập trường tối thiểu từ CISA KEV ngày 23/12/2026 theo CC0. Ca minh họa dùng dữ liệu mô phỏng. **GNOC** bổ sung lịch bảy ngày, điều chỉnh một lần theo UTC và theo dõi cùng nhóm ticket sau tám giờ. Quản trị có thể yêu cầu MFA cho thao tác ghi và xuất nhật ký ký theo trạm. Xem [hướng dẫn nền P6](docs/P6.md) cho tệp chuyển ca.

**GNOC** gồm lịch trực theo IANA, phân tích ticket, kiểm tra cặp đăng nhập và chuyển bản tin giữa kho nhóm bằng tệp mã hóa có chữ ký. Dữ liệu ticket kèm theo là số liệu tổng hợp từ UCI 498, Incident management process enriched event log, Amaral, Fantinato và Peres. DOI 10.24432/C57S4H. Giấy phép CC BY 4.0. Xem docs/P6.md để biết phương pháp và giới hạn.

Chọn **Đối chiếu** để ghép tối đa 8 hồ sơ trên cùng trục giờ. **Tổng hợp** cho lọc theo hạn, mức ảnh hưởng, người nhận và chứng cứ. Dùng **Nhóm** để tách ca và thực hành duyệt với hai tài khoản.

Chọn **Phân tích** để xem 48 ngày sự cố công khai hoặc đối chiếu thời gian theo cặp ca. Kho nhóm có xác thực hai bước. Công cụ capture.cmd đọc nguồn theo cấu hình riêng do người vận hành xác nhận. Xem docs/P5.md trước khi dùng.

## Mở bản Windows

Giải nén đầy đủ vào thư mục riêng. Chạy **Shift Review.cmd**, giữ cửa sổ lệnh mở, dùng Ctrl+C ở cửa sổ đó để dừng. Nếu trình duyệt chưa mở, dùng địa chỉ cục bộ hiện trong cửa sổ. Mỗi bản sử dụng local/shifts.db của chính thư mục đó. Không gửi lại thư mục đã chạy. Chi tiết trong [hướng dẫn](docs/HUONG_DAN.md).

- Chọn #106, xem lại 20 giờ 50 rồi dùng phím phải qua hạn. Đối chiếu biên nhận trước khi ghi quyết định.
- Chọn #117 để kiểm tra thời điểm áp dụng lệnh. Chọn #121 để kiểm tra lần thấy gần nhất. Chọn **Tổng hợp** để đọc việc tồn theo hạn.
- **Bàn giao ca → Mở ca nhận** khóa bản giao. Khi thiếu bằng chứng, thử nhận trách nhiệm có điều kiện. Kịch bản SOC ba ca cho thử xác nhận đủ hồ sơ sau khi ghi quyết định cho AUTH-63. Thao tác chỉ lưu trên máy.
- Mục **…** có nhập tệp, xuất PDF, chuyển bố cục A/B và bảng tính hòa vốn. Bản mặc định thay ID và lược ghi chú.

## Chạy từ nguồn

Dùng Python 3.12 x64 và Node có npm trong môi trường riêng. Build UI trước khi mở ứng dụng hoặc chạy kiểm thử API. CI mẫu cho Windows cài từ hai lockfile, tạo wheel CLI, ZIP mã nguồn và gói Windows rồi rà soát từng gói. Chưa chạy trên GitHub.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\Build.cmd
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m shiftops.server
```

## CLI chỉ đọc

```powershell
python check_shift.py shiftops/fixtures/events.json --strict --scope lab --adapter zabbix --observed 2026-12-14T14:00:00Z --ticket-time 2026-12-14T14:00:00Z --register shiftops/fixtures/tickets.csv --receipt shiftops/fixtures/receipt.json --context shiftops/fixtures/journal.json --event-source monitor.lab --ticket-source register.lab --filter-id handover.v1 --replay-at 2026-12-14T14:00:00Z
python -m shiftops.status --store local/shifts.db --sid 3
```

Lệnh đầu chỉ đánh giá tệp. Ca NOC mẫu trả mã 3, có 11 ID ngoại lệ trên 21 ID. Lệnh thứ hai đọc trạng thái lưu của ca có ID chỉ định, gồm chủ việc và lý do nội bộ. Không chia sẻ đầu ra riêng tư. Wheel chỉ phục vụ CLI, không đóng gói máy chủ, font và giao diện tĩnh. Giữ công cụ đối soát cũ khi bỏ --strict để tương thích, không dùng nó quyết định bàn giao.

Xem [phạm vi P5](docs/P5.md), [kết quả lịch sử P3](docs/P3.md), [pilot](docs/PILOT.md), [quyền công bố](docs/QUYEN.md) và [đánh giá thương mại](docs/THUONG_MAI.md). Tài liệu luyện tập và CV của các vòng cũ chỉ có giá trị lịch sử.
