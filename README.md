# Kiểm tra bàn giao ca · Shift reconciliation

**Private engineering pilot · Thử nghiệm nội bộ.** Không kết nối mạng. Chưa có máy chủ, bản cài đặt, tài khoản, cam kết SLA hay khách hàng. [Nghiên cứu](RESEARCH.md) · [Kiến trúc](ARCHITECTURE.md) · [Hồ sơ nghề nghiệp](KDDI.md) · [Kết quả](evidence/run-20261214.json)

## Cách chạy không cần AI

Chạy từ thư mục gốc dự án bằng PowerShell và Python 3.12. Bộ kiểm thử dùng tệp giả lập. Khi đối soát thực tế, dùng bản xuất đã được phép và giờ thu thập thật kèm múi giờ.

```powershell
node tools/runner/storage.mjs check
if ($LASTEXITCODE -ne 0) { throw 'Insufficient space' }
. ./tools/Use-ProjectStorage.ps1
node tools/check.mjs run cyber-reconcile
python Cybersecurity/check_shift.py --help
```

**Legacy / Tệp cũ.** Set the two paths and actual extraction times. Without a receipt, even exit 0 gives an advisory comparison. Đặt hai đường dẫn và hai mốc xuất thật. Báo cáo hiện `coverage: advisory` kể cả khi không tìm thấy ngoại lệ.

```powershell
python Cybersecurity/check_shift.py $eventFile --adapter zabbix --scope hcm-demo --observed $eventTime --register $ticketFile --ticket-time $ticketTime --limit 0
$LASTEXITCODE
```

**Input contract / Dữ liệu đầu vào**

- Use one site and event-ID namespace per run. The CLI checks every CSV row's scope. For legacy JSON the operator checks the source and coverage manually. Không ghép ID từ hai nguồn hoặc hai lần khởi tạo khác nhau.
- Zabbix JSON-RPC 2.0 result array with string eventid and r_eventid. Zero recovery means still open. Export all applicable rows including recent recoveries if the workflow requires them.
- Statuspage adapter reads an incidents array with id and status. An unresolved incident is not automatically a security issue. Lần thử thực sử dụng dữ liệu GitHub công khai, không kết nối hạ tầng của KDDI.
- UTF-8 CSV header **scope,event_id,ticket_id,state,owner,next_check_utc**. One unique ticket per row, open or closed. Use pseudonymous owner codes. Empty owner or date means missing, not automatically overdue. Use timestamps like 2026-12-14T20:00:00+07:00. Input size limit 16 MiB and 50,000 rows per file. IDs use letters, digits and . _ : - after an initial alphanumeric. Do not export descriptions, credentials or free-form notes.
- CLI prints JSON to stdout. Use --limit 0 for counts only. The default includes up to 200 reference IDs. Never paste raw output into public tickets. The SHA-256 values identify bytes, not the submitting person or the truth of the data.

| Exit | Operator action | Thao tác |
| --- | --- | --- |
| 0 | No configured discrepancy in supplied files. Check coverage. | Kiểm tra phạm vi trước khi bàn giao. Không suy ra hệ thống khỏe. |
| 1 | Review the exceptions and their supporting records. | Kiểm tra ticket gốc, người phụ trách và hạn cập nhật. |
| 2 | Input rejected. Verify headers, age, time zone and scope. | Kiểm tra định dạng, ID trùng, tệp và đồng hồ. Không sửa kết quả bằng cách đổi giờ. |
| 3 | One file only, or a receipt declares partial or unknown coverage. Review any reported exceptions and obtain the missing evidence. | Thiếu tệp đối chiếu hoặc biên nhận ghi thiếu/chưa rõ. Kiểm tra các ngoại lệ đã thấy và yêu cầu bổ sung bằng chứng. |

## Receipt check · Đối soát có biên nhận

Choose the expected source identities, scope and filter from the shift's export instructions. Use the event source's ID namespace, including its generation if IDs can be recycled. The ticket export must identify the same namespace for its event references. Use a shared, versioned `filter_id` for the pair of saved selections, including sites, states and time window. A change to either selection needs a new identifier.

Lấy mã nguồn, phạm vi và mã bộ lọc dự kiến từ hướng dẫn của ca, độc lập với biên nhận. Khi nguồn được tạo lại và có thể dùng lại ID, cấp mã nguồn mới theo thế hệ. Nếu chưa xác định được ID trên ticket thuộc thế hệ nào, chỉ dùng báo cáo tham khảo. Chọn mã bộ lọc đại diện cho cả hai truy vấn, bao gồm địa điểm, trạng thái và cửa sổ thời gian.

```powershell
python Cybersecurity/check_shift.py $eventFile --adapter zabbix --scope demo --observed $eventTime --register $ticketFile --ticket-time $ticketTime --receipt $receiptFile --event-source monitor.gen1 --ticket-source register.gen1 --filter-id handoff.v1 --limit 0
$LASTEXITCODE
```

The synthetic example has two events on two pages and two tickets on one page. At its recorded 14:00 UTC snapshot it produces `declared_complete`, zero exceptions and `operator_review_required`. Run the matrix command above to replay it at that time. The live CLI checks the current clock. Với ví dụ này, đổi riêng `tickets.completeness` thành `unknown` sẽ cho báo cáo tham khảo dù số ngoại lệ vẫn bằng 0. Chạy bộ kiểm thử để tái hiện cả hai trường hợp ở mốc giờ mẫu. [Events](examples/events.json) · [Tickets](examples/tickets.csv) · [Receipt v1](examples/receipt.json)

| Receipt v1 field | What to record | Cách ghi |
| --- | --- | --- |
| `version`, `events`, `tickets` | Use integer 1 and both side objects with the exact fields in the example. | Dùng phiên bản 1 và đủ hai phía như mẫu. |
| `source_id`, `format`, `export_id`, `scope`, `filter_id` | Record each side's source, format (`zabbix`, `statuspage` or `ticket-csv-v1`), distinct extraction ID, site and agreed selection. Tickets also carry `event_source_id`. | Ghi nguồn, định dạng, mã lần xuất riêng, phạm vi và mã bộ lọc. Phía ticket ghi thêm nguồn của khóa sự kiện. Dùng bí danh cục bộ. |
| `extracted_at`, `sha256` | Record extraction finish time with offset and lowercase SHA-256 of the final file's exact bytes, including any BOM and line endings. | Ghi giờ kết thúc xuất và hash toàn bộ byte của từng tệp sau khi ghép trang. |
| `completeness`, `expected_rows` | Use `complete` only with source evidence for the whole agreed selection, its independent row total and the terminal page. Use `partial` for a known gap or `unknown` when coverage is uncertain. Use JSON `null` for an unavailable total. | Lấy tổng số dòng từ nguồn theo đúng bộ lọc. Ghi `partial` khi biết có thiếu, `unknown` khi chưa xác minh quyền xem, phân trang hoặc phạm vi. Chỉ đếm dòng trong tệp tải về chưa đủ căn cứ để khai `complete`. |
| `pages` | Record pages in acquisition order starting at 1, with a page ID unique within the extraction, parent export ID, capture time, row count and digest. Set `last` only on a source-confirmed terminal page. For an observed empty result record one zero-row page. | Ghi từng trang tại lúc lấy dữ liệu. Trang giữ mã lô gốc và giờ lấy thật. Đánh dấu `last: true` khi nguồn xác nhận hết trang. Với kết quả rỗng đã quan sát, ghi một trang 0 dòng. |

**Page digest / Hash từng trang.** Compute `rows_sha256` at capture from the following fields in source order. Join fields with one ASCII tab, append one LF per row and hash the concatenated bytes with SHA-256. For an empty page hash the empty byte string. Zabbix uses `eventid, r_eventid`. Statuspage uses `id, status`. CSV uses all six decoded columns in header order, excluding the header and retaining empty fields and the original timestamp spelling. Preserve raw file hashes separately. Ví dụ trang sự kiện đầu chứa bốn byte `31 09 30 0A` (hex). Giữ thứ tự và giá trị gốc của từng trường khi ghép bằng tab và LF. Hash trang cho phép kiểm tra ranh giới trang sau khi ghép tệp.

**Reading the result / Đọc kết quả.** A valid receipt with either side `partial` or `unknown` returns 3 even when exceptions are present. A contradiction in the receipt returns 2 and suppresses the comparison. Both exports and every page must be at most 15 minutes old. From the earliest page to the latest extraction the allowed span is 120 seconds. Page times must follow acquisition order through extraction finish. A missing page, count mismatch or expired page requires fresh evidence from the exporter.

Hai hash tệp khớp xác nhận đúng nội dung đã ghi nhận. Trạng thái `declared_complete` thể hiện lời khai của bên xuất đã qua kiểm tra nhất quán. Công cụ ngoại tuyến vẫn phụ thuộc vào việc bên xuất ghi đúng nguồn, quyền xem, thời gian và bộ lọc. Mã 0 chỉ cho biết không thấy ngoại lệ đã cấu hình trong cặp tệp. Ticket còn mở mà thiếu sự kiện tương ứng sẽ hiện `open_ticket_outside_export`. Verify recovery in the source history before closing a ticket or signing off the shift.

## Xử lý ngoại lệ

Không tự đóng ticket. Nếu chỉ thấy sự kiện, kiểm tra phân trang, cửa sổ thời gian và quyền xem trước khi tạo ticket. Nếu chỉ thấy ticket, xem lịch sử hồi phục, không tự suy ra sự cố đã hết. Nhiều ticket mở có thể là nhiều đội đang xử lý hợp lệ. Kiểm tra quy định của từng khách hàng. Tuổi dữ liệu tối đa 15 phút và độ lệch 120 giây là tham số thử nghiệm, không phải SLA của KDDI.

## Reproducibility

The native Windows CLI processed 50 real public incident summaries with no real ticket register. It returned exit 3. Synthetic JSON-RPC and CSV tests use controlled IDs, five planted issues and separate output. The second 10,000-event run took 223.98 ms median across five fresh CLI processes on this host. No throughput or time-saved claim. Run `python Cybersecurity/record_demo.py` only on the original D workspace with its private saved snapshot and existing FFmpeg. The bilingual 28-second demo renders real JSON excerpts, with separate synthetic examples. It is not a capture of a customer system.
