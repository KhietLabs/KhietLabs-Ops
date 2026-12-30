# Cẩm nang Đưa Dự Án Vào CV & Trả Lời Phỏng Vấn Chuyên Sâu (Senior / AppSec / Backend)

Tài liệu này giúp bạn trình bày **KhietLabs Ops** trong CV một cách trung thực, sắc bén, đúng ngôn ngữ kỹ thuật mà các **Tech Lead / Security Engineering Manager** đánh giá cao nhất, kèm bộ câu hỏi – đáp án phỏng vấn xoáy sâu vào kiến trúc thật của mã nguồn.

---

## 1. Cách viết vào CV / Resume (Copy & Tinh chỉnh theo vị trí)

> **Nguyên tắc vàng khi viết CV:** Tuyệt đối không phóng đại thành *"hệ thống đã vận hành cho hàng chục doanh nghiệp lớn"* nếu chưa có khách hàng thật. Nhà tuyển dụng cực kỳ tôn trọng ứng viên nói rõ **"Self-hosted product / Live production storefront & pilot-ready system"** nhưng chứng minh được **số liệu benchmark thật, thiết kế mật mã học thật và kiểm thử tự động thật**.

### Bản Tiếng Anh (Chuẩn ứng tuyển Cybersecurity / AppSec / Backend / DevSecOps)

**KhietLabs Ops — Self-Hosted NOC/SOC Shift Handover & Security Operations Platform** | *Python (FastAPI), React 19, TypeScript, SQLite, Cloudflare Workers (D1), C# (.NET/MSIX), Docker*
*Live Demo: `khietlabs-ops.khietlabs.workers.dev`*
- **Engineered an accountable incident handover & reconciliation system** ingesting read-only alerts from **Zabbix 7 (JSON-RPC)**, **Wazuh/OpenSearch**, and **SSH/Windows/Entra auth logs**, enforcing optimistic concurrency (`BEGIN IMMEDIATE` + row revisions) and two-phase ownership transfer so SLA responsibility never drops at shift boundaries.
- **Hardened outbound connectors & webhooks against SSRF and DNS rebinding** by implementing single-resolution socket pinning (`socket.getaddrinfo` + direct TLS SNI wrapping), blocking private/link-local/cloud-metadata IP ranges (including IPv4-mapped IPv6), and rejecting HTTP redirects.
- **Designed multi-platform encrypted storage & mTLS 1.3 control plane:** protected embedded SQLite vaults at rest using **Windows DPAPI** and **HKDF-SHA256 + AES-256-GCM** (Linux/Docker) with atomic `fsync` + `os.replace` crash recovery, `scrypt` + TOTP 2FA, and mutual TLS 1.3 station heartbeats with SHA-256 certificate pinning and replay protection.
- **Optimized sequential SLA late-risk forecasting by ~330×** (reducing 300-incident reassignment advice from **1,482 ms to 4.5 ms**) via $O(N \cdot P)$ reverse-suffix cost accumulation in TypeScript, validated against an exhaustive brute-force oracle across 350 datasets and **100+ automated unit/integration tests**.
- **Built an automated cryptographic licensing & edge storefront** on Cloudflare Workers + D1 integrated with **payOS** (`HMAC-SHA256`), using idempotent order reservations and **Ed25519-signed** device-bound offline license receipts.

### Bản Tiếng Việt (Ứng tuyển Kỹ sư An toàn thông tin / Backend / Hệ thống)

**KhietLabs Ops — Nền tảng Điều phối Sự cố, Đối soát Bằng chứng & Bàn giao Ca NOC/SOC** | *FastAPI, React 19, TypeScript, SQLite, Cloudflare Workers/D1, Docker, C#*
- **Xây dựng hệ thống bàn giao ca có kiểm chứng trách nhiệm:** Tích hợp đọc cảnh báo chỉ-đọc từ **Zabbix 7**, **Wazuh/OpenSearch** và nhật ký xác thực (SSH/Windows/Entra), đối chiếu chênh lệch với ticket Jira/CSV; áp dụng khóa lạc quan (Optimistic Concurrency) giữ nguyên chủ việc và hạn SLA cho tới khi người nhận xác nhận.
- **Thiết kế kiến trúc bảo mật chiều sâu (Defense-in-Depth):** Chống SSRF & DNS Rebinding ở tầng socket cho bộ đọc HTTPS và Webhook; mã hóa kho dữ liệu nghỉ bằng **Windows DPAPI** và **AES-256-GCM (HKDF-SHA256)** trên Linux/Docker kết hợp ghi atomic (`fsync` + `os.replace`); xác thực `scrypt` + TOTP 2FA; điều phối đa trạm qua **mTLS 1.3** có ghim chứng chỉ SHA-256 và chống phát lại (Replay Protection).
- **Tối ưu thuật toán dự báo trễ hạn nhanh gấp ~330 lần:** Giảm thời gian gợi ý chia việc cho 300 sự cố từ **1.482 ms xuống 4,49 ms** bằng quy hoạch cộng dồn hậu tố ngược $O(N \cdot P)$, kiểm chứng tương đương tuyệt đối với thuật toán vét cạn trên 350 bộ dữ liệu và **>100 bài kiểm thử tự động**.
- **Triển khai kênh phân phối & cấp phép mật mã học thực tế:** Vận hành cửa hàng trên Cloudflare Workers + D1 tích hợp đối soát thanh toán **payOS (HMAC-SHA256)** chống tạo đơn trùng, tự động ký và xác minh giấy phép ngoại tuyến bằng chữ ký số **Ed25519**.

---

## 2. 10 Câu Hỏi Phỏng Vấn "Xoáy Sâu" Chắc Chắn Sẽ Gặp & Cách Trả Lời Điểm 10

### Câu 1: *"Tại sao trong `reader16.py` và `webhooks.py` em không dùng `requests.post()` hay `httpx` cho nhanh mà phải tự gọi `socket.getaddrinfo` rồi bọc `ssl_context.wrap_socket`?"*
- **Trả lời:** Nếu kiểm tra URL chống SSRF bằng cách phân giải DNS trước rồi mới truyền hostname vào `requests.post(url)`, hệ thống sẽ dính lỗ hổng **TOCTOU / DNS Rebinding**: lần phân giải đầu trả về IP công khai hợp lệ (TTL = 0), nhưng mili-giây sau khi `requests` mở kết nối thật thì DNS trả về `127.0.0.1` hoặc IP metadata của Cloud (`169.254.169.254`). Vì vậy em chỉ phân giải `socket.getaddrinfo` **đúng 1 lần**, kiểm tra toàn bộ IP trả về (kể cả IPv4-mapped IPv6 `::ffff:...`), mở `socket.connect()` thẳng tới tuple IP đã duyệt, rồi mới bọc `ctx.wrap_socket(sock, server_hostname=host)` để vừa giữ nguyên SNI/kiểm tra chứng chỉ TLS hợp lệ, vừa triệt tiêu hoàn toàn cửa sổ DNS Rebinding và cấm mọi HTTP Redirect.

### Câu 2: *"Cách em mã hóa SQLite bằng cách `deserialize` vào `:memory:` rồi `serialize` ra file `.klo` có ưu nhược điểm gì? Nếu đang ghi mà sập nguồn hoặc DB lên tới 1 GB thì sao?"*
- **Trả lời:**
  - **Ưu điểm & Chống sập nguồn:** Không cần phụ thuộc thư viện C ngoài luồng như SQLCipher trên bản cài Windows nhúng. Toàn bộ DB được nén `zlib` rồi bọc trong một khối xác thực duy nhất (DPAPI hoặc AES-256-GCM). Khi ghi (`Vault.persist`), em ghi ra file tạm `.saving`, gọi `flush()` + `os.fsync()` ép xuống đĩa vật lý rồi mới gọi `os.replace()` (atomic rename ở tầng filesystem). Nếu bước ghi đĩa lỗi (ví dụ đầy ổ), khối `except` trong `Vault.session` lập tức `deserialize` lại bản ciphertext đã commit gần nhất đang giữ trong RAM, đảm bảo trạng thái RAM và đĩa không bao giờ lệch nhau.
  - **Nhược điểm (Trade-off):** Độ phức tạp ghi đĩa là $O(\text{Kích thước toàn bộ DB})$ cho mỗi transaction ghi (Write Amplification). Với quy mô nhóm NOC nhỏ (vài nghìn sự cố, file nén vài MB) thì mỗi lần lưu chỉ mất vài mili-giây. Nhưng nếu DB phình lên hàng trăm MB – 1 GB thì sẽ nghẽn I/O và tốn RAM. Hướng nâng cấp khi mở rộng lên Enterprise là tách các ca đã đóng sang các phân đoạn lưu trữ chỉ-đọc theo tháng hoặc chuyển tầng `Store` sang PostgreSQL / SQLCipher chế độ WAL (mã hóa theo từng page 4KB).

### Câu 3: *"Làm sao hệ thống chống được CSRF và tấn công từ trang web độc hại khi người trực đang mở trình duyệt trên cùng máy (`127.0.0.1`)?"*
- **Trả lời:** Dựa vào 3 lớp chặn đồng thời trong HTTP middleware (`shiftops/server.py`):
  1. Kiểm tra chặt header `Host` theo danh sách trắng (`127.0.0.1:<port>` hoặc `KHIETLABS_PUBLIC_HOST`).
  2. Mọi lệnh thay đổi dữ liệu (`POST`) bắt buộc phải có `Content-Type: application/json`, header tùy chỉnh `X-Shift: 1` và `Origin` khớp tuyệt đối với host đang phục vụ. Trình duyệt khi gửi request cross-origin có custom header `X-Shift` bắt buộc phải gửi preflight `OPTIONS` trước, và server không cấp CORS header nào nên trình duyệt chặn ngay từ trứng nước.
  3. Token phiên làm việc truyền qua header riêng `X-Workspace` (không dùng Cookie tự động đính kèm), tự hết hạn sau 30 phút không tương tác (`1800s`) hoặc tối đa 8 tiếng ca trực (`28800s`).

### Câu 4: *"Giải thích cách em tối ưu thuật toán dự báo trễ hạn từ 1.482 ms xuống 4,49 ms trong `ui/slots23.ts`?"*
- **Trả lời:** Mỗi người trực xử lý các việc của mình tuần tự theo thứ tự deadline tăng dần, mỗi việc tốn $m$ phút. Nếu thử chuyển việc $i$ của người gửi sang cho một trong $P$ đồng nghiệp và mỗi lần đều mô phỏng lại toàn bộ danh sách $N$ việc thì tốn $O(N^2 \cdot P)$. Em nhận thấy việc rút 1 tác vụ khỏi người gửi chỉ làm các việc **đứng sau nó** của người gửi được làm sớm lên $m$ phút, và chỉ làm các việc **có hạn muộn hơn nó** của người nhận bị lùi lại $m$ phút. Bằng cách duyệt ngược từ cuối danh sách về đầu (reverse-suffix scan), em cộng dồn sẵn chi phí thay đổi hậu tố của người gửi (`earlier`) và từng người nhận (`delayed.get(person)`), đồng thời đánh dấu `unsafe` những người nhận nào mà nếu chèn thêm $m$ phút sẽ làm phát sinh việc trễ mới. Nhờ đó toàn bộ phép tìm phương án tối ưu giảm xuống đúng 1 vòng duyệt $O(N \cdot P)$, đồng thời được kiểm chứng bằng bài test đối chiếu kết quả 1-1 với thuật toán vét cạn trên 350 bộ dữ liệu ngẫu nhiên (`ui/check23.cjs`).

### Câu 5: *"Nếu khách hàng bấm mua trên ứng dụng, vừa gọi sang Cloudflare Worker tạo link payOS thì rớt mạng — làm sao đảm bảo không tạo 2 mã QR thu tiền trùng cho cùng 1 máy?"*
- **Trả lời:** Trong `cloud/worker.mjs`, trước khi gọi `fetch` sang API của payOS, Worker thực hiện câu lệnh `INSERT OR IGNORE INTO purchases (device, ..., state) VALUES (?, ..., 'creating')` trên Cloudflare D1 với khóa chính/duy nhất là `device = SHA256(device_key)`.
  - Nếu câu lệnh `POST` sang payOS thành công, trạng thái chuyển sang `pending` kèm `paymentLinkId`.
  - Nếu mạng đứt giữa chừng khi gọi payOS, bản ghi vẫn giữ trạng thái `creating` (tuyệt đối không tự động `POST` tạo đơn thứ hai). Khi ứng dụng desktop hỏi lại (`/v1/status` dùng cùng `device_key`), hệ thống luôn tra về đúng đơn duy nhất đó và đưa các ca đứt mạng không rõ trạng thái sang `review` để đối soát an toàn, kết hợp bảng `transfer_refs` lưu mã băm tham chiếu ngân hàng để chống cộng tiền trùng.

### Câu 6: *"Hai người trực cùng chọn bàn giao chung 1 sự cố hoặc người trực bấm gửi 2 lần liên tiếp thì điều gì xảy ra?"*
- **Trả lời:** Mỗi sự cố có trường phiên bản `rev` tăng đơn điệu (và mỗi quyết định ca có khóa thao tác duy nhất `op`). Khi gửi bàn giao đơn lẻ hay hàng loạt 12 việc (`brief21.py`), câu lệnh cập nhật kiểm tra `row['rev'] == item.rev` bên trong transaction SQLite `BEGIN IMMEDIATE` (khóa ghi ngay từ đầu transaction). Nếu bất kỳ 1 việc nào trong lô 12 việc đã bị người khác sửa trước đó (`rev` lệch), toàn bộ lô 12 việc đều rollback nguyên tử và trả mã lỗi `409 conflict` để người trực tải lại trạng thái mới nhất, không bao giờ có chuyện ghi đè mất dữ liệu âm thầm (Lost Update).

### Câu 7: *"Tại sao kênh mTLS giữa Hub trung tâm và các trạm (`fleet.py`) không cho phép Hub gửi lệnh điều khiển từ xa (Remote Code/Command Execution) xuống trạm?"*
- **Trả lời:** Đây là nguyên tắc **Blast-Radius Containment (Cô lập bán kính thiệt hại)**. Nếu Hub trung tâm bị chiếm quyền mà có khả năng đẩy lệnh thực thi hoặc sửa dữ liệu xuống mọi trạm thì kẻ tấn công sẽ chiếm toàn mạng lưới. Trong `fleet.py`, trạm chỉ gửi số đếm tổng hợp (không gửi dữ liệu nhạy cảm), còn Hub chỉ trả về **chế độ chính sách (`local`, `mfa`, `readonly`, `blocked`) kèm thời hạn thuê bao (`lease`)**. Nếu mất kết nối tới Hub quá thời gian `lease` hoặc Hub yêu cầu khóa khẩn cấp (`blocked` / `readonly`), trạm tự động hạ quyền ghi cục bộ về `readonly` theo cơ chế **Fail-Closed**.

### Câu 8: *"Khi đọc dữ liệu lớn từ Wazuh/OpenSearch qua Scroll API (`reader16.py`), nếu 1 giờ có đợt bùng phát (burst) vượt ngưỡng 50.000 cảnh báo thì hệ thống xử lý thế nào để không treo RAM hoặc bỏ sót cảnh báo?"*
- **Trả lời:** Bộ đọc giới hạn cứng `LIMIT = 50.000` bản ghi và ngân sách thời gian `45 giây` cho mỗi cửa sổ đọc, đồng thời luôn xóa `_scroll_id` trong khối `finally` để không làm rò rỉ bộ nhớ OpenSearch. Nếu cửa sổ `[start, end)` gặp lỗi vượt kích thước (`source_size`), hàm `read()` tự động **chia đôi khoảng thời gian (binary window halving)** `end = (max(start, previous) + end) // 2` và đặt cờ `records.more = True`. Nhờ vậy con trỏ checkpoint chỉ tiến tới đúng mốc thời gian `end` đã đọc trọn vẹn 100%, không bao giờ nhảy cóc qua vùng dữ liệu bị cắt cụt.
