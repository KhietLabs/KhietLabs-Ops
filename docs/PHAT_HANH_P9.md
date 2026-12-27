# KhietLabs Ops Business · Hướng dẫn nhà phát hành

Chỉ dùng trên máy phát hành của chủ dự án. Không giao khóa ký, thư mục dữ liệu, nhật ký thử, tệp khởi tạo hoặc mã nguồn cho khách hàng trong ZIP vận hành. Dùng một mã nhóm duy nhất cho mỗi đơn vị. Không tái sử dụng mã giữa khách hàng. Việc ký quyền sử dụng là kiểm soát cấp gói ngoại tuyến, không thay thế hợp đồng.

## Cấp cho một đơn vị mới

Từ thư mục mã P9 có Python 3.12 và các thư viện trong requirements.lock, thay các tham số bằng thông tin hợp đồng đã xác nhận. Đường dẫn khóa dùng tệp DPAPI do nhà phát hành nắm giữ. Chỉ tài khoản Windows đã tạo khóa mới mở được. Không dùng --initialize với bản đã có khóa công khai. Mọi tệp đầu ra cần có tên mới.

    python tools\issue9.py --key "<issuer.klo>" --customer "<tên đơn vị>" --team "<mã nhóm>" --seats 10 --expires 2028-12-31 --out "<giấy phép mới.json>"

Giới hạn tính trên mỗi kho. Bỏ --expires cho quyền không thời hạn. Mã nhóm dài 2–40 ký tự gồm chữ thường, số và dấu gạch ngang, bắt đầu bằng chữ hoặc số. Số chỗ từ 1 đến 10.000 là giới hạn cấu hình, chưa xác minh tải 10.000 người. Chỉ dùng gói nền Windows đúng mã băm trên biên bản phát hành. Không đóng gói lại từ thư mục đã mở.

    python tools\business9.py --archive "<ZIP nền Windows>" --digest "<SHA256 đã xác nhận>" --license-file "<giấy phép mới.json>" --key-path "<issuer.klo>" --out "<ZIP khách hàng mới>"

Xác minh bằng công cụ và khóa công khai đã lưu riêng, giải nén vào máy thử sạch và kiểm tra người nhận cùng số tài khoản trước khi gửi gói gốc. Không đưa khóa DPAPI của nhà phát hành vào môi trường máy thử.

    python tools\verify_delivery.py "<ZIP khách hàng mới>" "<khóa công khai 64 ký tự hex>"

## Gia hạn, lưu trữ và khôi phục

Khi gia hạn, giữ mã nhóm cũ và số chỗ không thấp hơn số tài khoản đang hoạt động. Tạo gói mới, kiểm tra bản sao lưu ở môi trường tách biệt. Dừng máy chủ cũ trước khi mở máy chủ mới với kho phục hồi. Đối chiếu quyền, MFA, ca gần nhất, chính sách trạm. Nếu phải quay lui, giữ riêng dữ liệu đã phát sinh tại cả hai phiên bản để đối soát. Không xóa kho cũ. Khóa phát hành DPAPI cần một kế hoạch lưu giữ và phục hồi do chủ dự án kiểm soát. Kho nguồn chỉ chứa khóa công khai. Nếu mất khả năng giải mã khóa phát hành, phải dựng bản ứng dụng mới với cặp khóa mới qua quy trình chuyển đổi có kiểm soát.

## Phạm vi

Bản ký theo đơn vị không tự thu tiền, kích hoạt trên Internet, quản lý số thiết bị từ xa hay cung cấp chứng thư Authenticode. Mọi lần chia sẻ ra ngoài yêu cầu chủ dự án quyết định điều khoản, kiểm tra giấy phép thành phần, phê duyệt và chuyển gói qua kênh tin cậy. Cần có thỏa thuận dịch vụ, thử nghiệm trên hạ tầng đích và rà độc lập trước khi cam kết SLA.
