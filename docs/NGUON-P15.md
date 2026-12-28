# Nguồn dữ liệu và kiểm thử P15

Tệp nhập phải do đơn vị cho phép. Chỉ các trường đã chọn được sao chép vào nhật ký nội bộ. Không đưa token, địa chỉ quản trị, tên cá nhân hay nội dung nhạy cảm vào tiêu đề và mã. Các ví dụ dưới đây là dữ liệu tự tạo. Dùng trong kho thử riêng.

## NOC và GNOC

Nguồn [Zabbix problem.get](https://www.zabbix.com/documentation/current/en/manual/api/reference/problem/get) và [các trường của problem](https://www.zabbix.com/documentation/current/en/manual/api/reference/problem/object). Lưu JSON đã xuất tại trạm. Ví dụ tối thiểu cho một sự cố đang mở.

```json
{"result":[{"eventid":"9101","clock":"1767258000","name":"Ví dụ đường truyền dự phòng","severity":"3"}]}
```

Khi có thông tin phục hồi của cùng sự cố, giữ nguyên lựa chọn trạm và eventid. Ví dụ cập nhật sau 300 giây.

```json
{"result":[{"eventid":"9101","clock":"1767258000","name":"Ví dụ đường truyền dự phòng","severity":"3","r_clock":"1767258300","r_eventid":"9102"}]}
```

Nếu hai máy chủ cùng dùng eventid, đặt hai mã trạm riêng. Không dùng một mã trạm cho cả máy chủ cũ và máy chủ vừa khởi tạo lại bộ đếm. Sự kiện đã khôi phục được nhập lần đầu sẽ vào Lịch sử. Khi có người tiếp nhận, thay đổi từ nguồn giữ nguyên người phụ trách. Dữ liệu không được làm mới qua kết nối WAN tự động.

## SOC

Ví dụ JSONL dạng cảnh báo có đối tượng rule.

```json
{"timestamp":"2026-01-01T16:00:00+0700","id":"lab.101","rule":{"id":"501","level":10,"description":"Ví dụ thay đổi quyền cần xác nhận"}}
```

Ví dụ xuất kết quả có cấu trúc [Wazuh WCS](https://documentation.wazuh.com/current/user-manual/reference/wazuh-common-schema/wcs-field-reference/findings-fields.html). KhietLabs hỗ trợ một tập trường lồng trong _source. Mức được ánh xạ sang ưu tiên xử lý riêng của ứng dụng.

```json
{"hits":{"hits":[{"_id":"lab-02","_source":{"@timestamp":"2026-01-01T09:00:00Z","wazuh":{"rule":{"id":"qa-501","name":"Ví dụ rà soát quyền","level":"high"}}}}]}}
```

Định dạng khác hoặc thiếu trường bắt buộc bị từ chối cả lô trước khi ghi. Các mã đã lưu không được nhập lại thành sự cố mới. Cặp trạm và mã nguồn cần ổn định. Đợt SOC đăng nhập dùng bản đã lưu trong cùng kho, đọc trạng thái quyết định tại lúc nhập. Lần nhập này không ghi ngược về hệ thống gốc.

## Tái kiểm tra nội bộ

- tests/test_p15.py kiểm tra quyền, yêu cầu MFA, phân trang, tìm kiếm và làm mới chỉ mục sau thao tác. Các bài riêng xác minh lỗi lưu, không tự đóng khi nguồn hồi phục, báo trưởng ca và phân trang nhật ký.
- tools/bench15.py so sánh thuật toán P14 với P15 trên cùng kho Windows và cùng dữ liệu tổng hợp. Hai màn hình trả về số dòng khác nhau. Không dùng kết quả làm cam kết tốc độ mạng.
- tools/check15.py --release mở bản cài đã kiểm tra chữ ký trong thư mục tạm, tạo quản trị dùng một lần, kiểm tra thao tác trên Edge và dùng nguồn trạng thái GitHub, Cloudflare. Cần cấu hình SR_PROJECT, SR_LAB, SR_EVIDENCE và môi trường nội bộ. Không dùng kho vận hành cho kiểm thử.
- Các chức năng chuyển dữ liệu giữa máy thực, hiệu năng khi nhiều nhóm truy cập và tích hợp trực tiếp máy chủ nguồn cần nghiệm thu riêng trước khi đưa vào vận hành rộng rãi.
