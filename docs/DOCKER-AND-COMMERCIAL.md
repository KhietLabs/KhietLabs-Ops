# Hướng dẫn Triển khai Docker Đa Máy Trạm, Webhook & Thương mại hóa

Tài liệu này hướng dẫn cách vận hành **KhietLabs Ops** cho đội trực NOC/SOC nhiều người trên mạng nội bộ (LAN/VPN) bằng **Docker**, tích hợp cảnh báo **Webhook**, và lộ trình đóng gói **MSIX lên Microsoft Store** để thương mại hóa thực tế.

---

## 1. Triển khai Docker cho đội NOC/SOC nhiều máy trạm (Linux / Windows Server)

Khác với bản cài `.exe` mặc định chỉ mở `127.0.0.1` trên 1 máy Windows cá nhân, bản **Docker** cho phép cả ca trực (3–20 nhân sự) cùng truy cập phòng trực từ trình duyệt trên máy trạm riêng qua mạng LAN hoặc VPN nội bộ mà vẫn giữ nguyên lớp mã hóa kho dữ liệu và chống tấn công CSRF / DNS-Rebinding.

### Các bước cài đặt

1. Tạo khóa chủ mã hóa kho (`KHIETLABS_MASTER_KEY` tối thiểu 32 ký tự):
   ```bash
   cp .env.example .env
   python3 -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
2. Cấu hình tệp `.env`:
   ```ini
   KHIETLABS_MASTER_KEY=<chuỗi-bí-mật-48-ký-tự-vừa-tạo>
   KHIETLABS_PORT=8080
   # Liệt kê chính xác các địa chỉ Host:Port mà trình duyệt nhân viên sẽ mở
   KHIETLABS_PUBLIC_HOST=localhost:8080,10.10.20.15:8080,ops.congty.internal:8080
   ```
   > **Lưu ý an toàn:** Không đặt `*`. Middleware của KhietLabs Ops đối chiếu chính xác `Host` và `Origin` với `KHIETLABS_PUBLIC_HOST` để chặn tuyệt đối tấn công DNS Rebinding và Cross-Site Request Forgery. Khi chạy qua Reverse Proxy (Nginx / Caddy / Cloudflare Tunnel) dùng HTTPS, hãy đặt TLS tại lớp Proxy hoặc chạy chế độ mTLS nội bộ.

3. Khởi chạy dịch vụ:
   ```bash
   docker compose up -d --build
   docker compose ps
   ```
   Dữ liệu kho nhóm được mã hóa bằng **AES-256-GCM (`HKDF-SHA256`)** và lưu bền vững trong Docker volume `khietlabs_vault` (`/data`).

---

## 2. Cấu hình Cảnh báo Webhook (Telegram / Slack / Microsoft Teams / Discord)

Khi có sự cố **Mức P1 (`critical`)** mới mở, yêu cầu **Báo trưởng ca (`escalate`)**, hoặc **Giao ca (`offer` / `accept`)**, KhietLabs Ops có thể bắn thông báo tức thì ra kênh chat trực của đội mà không làm chậm thao tác trên giao diện (hàng đợi bất đồng bộ giới hạn 64 bản tin, tự lọc chống SSRF).

### Tích hợp Slack / Microsoft Teams / Discord
Điền URL HTTPS Webhook vào `.env`:
```ini
KHIETLABS_WEBHOOK_URL=https://hooks.slack.com/services/T00000000/B00000000/XXXXXXXXXXXXXXXX
# Mặc định = 0 (ẩn tiêu đề/ghi chú nhạy cảm của khách hàng trên kênh chat bên thứ ba)
KHIETLABS_WEBHOOK_INCLUDE_NOTES=0
```

### Tích hợp Telegram Bot
```ini
KHIETLABS_WEBHOOK_URL=https://api.telegram.org/bot<BOT_TOKEN>/sendMessage
KHIETLABS_TELEGRAM_CHAT_ID=-1001234567890
KHIETLABS_WEBHOOK_INCLUDE_NOTES=0
```

Quản trị viên (đã bật 2FA) có thể kiểm tra trạng thái gửi và bắn tin thử qua API quản trị `GET / POST /api/watch/webhook`.

---

## 3. Lộ trình Thương mại hóa Thực chiến (Giải quyết 3 rào cản bán hàng)

### Bước A — Xóa cảnh báo Windows SmartScreen bằng gói `MSIX` trên Microsoft Store
File `.exe` chưa gắn chứng thư EV/OV Authenticode (giá \$300–\$500/năm) sẽ bị Windows Defender SmartScreen cảnh báo khi khách hàng tải về. Cách tối ưu chi phí nhất đã được chuẩn bị sẵn trong `tools/windows24.py`:
1. Đăng ký tài khoản **Microsoft Partner Center (Individual Developer)** (phí một lần khoảng \$19).
2. Đặt tên ứng dụng `KhietLabs Ops` trên Partner Center và lấy thông tin `Identity Name`, `Publisher (CN=...)`, `PublisherDisplayName` lưu vào `.private/identity24.json`.
3. Chạy lệnh đóng gói bản chính thức:
   ```powershell
   .\.private\runtime\python.exe tools\windows24.py --associated
   ```
4. Tải gói `.private\shop\KhietLabs-Ops-20.1-Store.msix` lên Microsoft Store. Khi được duyệt, **Microsoft tự động ký số Authenticode của Microsoft** lên gói cài, khách hàng cài 1-click không bao giờ bị SmartScreen chặn.

### Bước B — Phân tầng sản phẩm & Định giá B2B hợp lý
Thay vì chỉ bán một mức lẻ 99.000đ/tháng/1 máy Windows:
1. **Phễu miễn phí (Lead Magnet / SEO):** Giữ công cụ web `/mau-ban-giao-ca` và 3 trang hướng dẫn (`/ban-giao-ca-noc-zabbix`, `/ban-giao-ca-soc-wazuh`, `/kiem-tra-wan`) hoàn toàn miễn phí trên Cloudflare để thu hút kỹ sư trực NOC/SOC tìm kiếm trên Google.
2. **Gói Nhóm Nhỏ / Cá nhân (Self-Serve — 99.000đ – 199.000đ/tháng):** Tải qua Microsoft Store hoặc Cloudflare, thanh toán QR payOS tự động kích hoạt giấy phép Ed25519 trong 5 giây — dùng để trưởng ca thử nghiệm thực tế không cần xin ngân sách lớn.
3. **Gói Doanh nghiệp / MSP On-Premises (1.500.000đ – 4.000.000đ/tháng hoặc Hợp đồng năm):** Triển khai bằng **Docker Compose** trên máy chủ Linux nội bộ của doanh nghiệp (5–25 tài khoản, tích hợp đọc Zabbix/Wazuh trực tiếp, Webhook Telegram/Teams, mTLS đa trạm, xuất biên bản PDF/Markdown kiểm toán SLA). Đây là phân khúc mang lại doanh thu B2B thực sự.
