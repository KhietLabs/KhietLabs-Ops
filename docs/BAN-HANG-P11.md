# P11 · Nhận tiền khi bán KhietLabs

## Khi nào cần payOS

Bạn không cần payOS để dùng phần mềm, thử mạng riêng hoặc trình diễn. Khi bán gia hạn hay tăng số chỗ, bạn có thể dùng payOS để khách chuyển tiền vào tài khoản đã liên kết và đối chiếu theo mã đơn. Giá thử trong các ảnh không phải giá bán. Không có giao dịch thật phát sinh khi mở KhietLabs hoặc khi lưu báo giá.

## Việc chủ tài khoản tự làm

1. Nếu quyết định dùng, truy cập [trang đăng ký payOS](https://my.payos.vn/register) hoặc [đăng nhập](https://my.payos.vn). Xác minh danh tính, thông tin kinh doanh và ngân hàng theo điều kiện hiện hành của dịch vụ. Kiểm tra phí, hạn mức và tên người thụ hưởng. Mở kênh thanh toán riêng cho sản phẩm nếu đủ điều kiện.
2. Trên máy Windows tin cậy của nhà phát hành, chọn BAN-HANG.cmd trong thư mục private\P11-Publisher, chọn 1. Nhập Client ID, API key và Checksum key ngay ở lời nhắc ẩn. Không gửi cho người khác, không nhập vào giao diện khách, không lưu vào mã nguồn hoặc chụp màn hình. Đăng ký thông tin tại máy không xác nhận giao dịch hay tự tạo đơn.
3. Thống nhất hợp đồng, giá, thuế, kênh liên hệ, trang HTTPS của bên bán và chính sách hoàn tiền. Xác nhận tài khoản bằng một giao dịch nghiệm thu được phép trước khi bán cho khách. Chưa có kênh đã xác minh thì dừng ở bước kiểm tra cục bộ.

## Sử dụng công cụ riêng của bên bán

- Bản Business đã đóng gói trong đợt này cấp cho KhietLabs. Không bán lại giấy phép KhietLabs cho khách khác. Dùng công cụ issue9.py để cấp giấy phép gốc đúng khách và business9.py cho gói đã ký riêng sau khi phê duyệt. Có thể cấp thời hạn thử theo thỏa thuận. Công cụ P11 hỗ trợ gia hạn giấy phép đã cấp hoặc tăng chỗ. Đây là mô hình bán trực tiếp có đối soát, chưa có cửa hàng tự phục vụ.
- Chọn 2 khi có đơn được duyệt. Đầu vào là organization.json đã ký hoặc biên nhận gần nhất. Nhập số tiền VND nguyên, tổng số chỗ mới, hạn UTC và URL về trang HTTPS do mình kiểm soát. Kiểm tra thông tin hiện ra. Chỉ nhập lại mã đơn khi muốn tạo liên kết thật. Thao tác tạo liên kết không tự rút tiền người mua.
- Gửi riêng tệp offer.json của đúng đơn vị qua kênh tin cậy. Khách nhập trong Quản trị, kiểm tra rồi chủ động mở payOS. Chọn 3 để kiểm tra tất cả đơn đang chờ, hoặc 4 để kiểm tra định kỳ mỗi phút trong phiên theo dõi khoảng 15 phút. Cần nhập chứng từ ở máy khách. Không có webhook công khai và không cần mở cổng trên máy người mua.
- Công cụ xác minh chữ ký payOS, mã đơn, liên kết, tiền đã nhận, số dư, tổng giao dịch, mã tham chiếu không lặp trong đơn và giữa các đơn của cùng sổ. Chỉ khi đạt điều kiện mới ký biên nhận receipt.json. Tệp cancelled.json xác nhận đơn đã bị hủy hoặc hết hạn, không nhận tiền. Không đánh dấu đã trả dựa vào ảnh chụp hay URL chuyển hướng. Trường hợp trả thiếu, dư, trùng, trả muộn, sự cố ngân hàng hoặc hoàn tiền cần kiểm tra riêng với ngân hàng và payOS.
- Chọn 5 để kiểm tra một đơn hoặc xuất lại cùng chứng từ. Chọn 6 chỉ sau khi xác minh trên bảng điều khiển payOS rằng thao tác tạo đơn bị gián đoạn thực sự đã tạo liên kết tương ứng. Không tạo lại đơn khi kết quả còn mơ hồ. Không sửa hoặc xóa dòng sổ bằng tay.
- Tên tệp trong private\P11-Publisher\chung-tu có mã đơn kèm loại. Chỉ gửi chứng từ của khách được phép. Giữ duy nhất một sổ chính thức trên một máy. Không vận hành đồng thời công cụ P10 và P11 với sổ rời trên cùng kênh bán. P11 lưu khóa kênh và phần nội dung chứng từ của sổ bằng DPAPI. Mã đơn, trạng thái, định danh cấp quyền và dấu vân tay tham chiếu có thể đọc được bởi tài khoản có quyền với cơ sở dữ liệu. Bảo vệ cả thư mục, lưu bản sao ngoại tuyến và chuẩn bị phương án phục hồi đúng tài khoản Windows. Khi đổi khóa, dừng công cụ, lưu và cô lập cấu hình cũ rồi tạo lại cấu hình qua lựa chọn 1. Chưa tự động sao lưu sổ bán hàng.
- Trình chạy dành riêng cho máy phát hành hiện tại, cần Python 3.12, kho phụ thuộc nội bộ và khóa ký ban đầu. Có thể kiểm tra tại máy bằng tools/sales11.py --status trong môi trường có PyNaCl và phụ thuộc tools/merchant-requirements.txt. Xem [tài liệu API payOS](https://payos.vn/docs/api/).
