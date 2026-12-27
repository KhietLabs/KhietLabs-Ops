# Quy trình payOS cho nhà phát hành P10

Tài liệu này chỉ dành cho người vận hành bán hàng. Tách máy phát hành khỏi máy khách. Bộ cài khách không có sổ đơn, công cụ thu tiền, SDK hay khóa ký. Bản phát hành mặc định dành riêng cho KhietLabs. Cấp giấy phép và đóng gói riêng theo hợp đồng từng khách. Quy trình này hỗ trợ nâng số chỗ và gia hạn một giấy phép đã cấp, chưa tự mở tài khoản mới, thu định kỳ, hoàn tiền hoặc xuất hóa đơn điện tử.

## Trước khi thu

Dùng tài khoản doanh nghiệp đã xác minh với payOS. Kiểm tra người thụ hưởng, quyền bán, phí, điều khoản, chính sách dữ liệu, hoàn tiền và hóa đơn ở đơn vị. Đặt khóa ký có sẵn, sổ SQLite và các chứng từ trong vùng riêng được kiểm soát quyền truy cập. Không tạo lại khóa đã cấp. Dùng duy nhất một sổ đơn cho kênh thanh toán. Không phân nhánh sổ. Sao lưu sau khi ghi và đối chiếu sổ với báo cáo ngân hàng. Tạo môi trường Python riêng, dùng PyNaCl của dự án và phụ thuộc trong tools/merchant-requirements.txt. Nhập thông tin API qua lời nhắc ẩn trong console tin cậy. Không đưa vào mã nguồn, ZIP, tham số hoặc nhật ký.

Đối chiếu các trường và chữ ký theo [tài liệu API payOS](https://payos.vn/docs/api/). Công cụ dùng SDK payOS, gọi API HTTPS chính thức, không tự thử lại thao tác tạo đơn. Giá, thuế, ngày hiệu lực và số chỗ phải lấy từ hợp đồng. Lệnh mẫu dùng tên trường tượng trưng. Cờ --live gửi yêu cầu thật. Chỉ dùng sau khi người có thẩm quyền chấp nhận. Không có chế độ giả lập thanh toán trong bản chạy khách.

## Tạo đơn

Dùng mã đơn số nguyên dương duy nhất. Tệp gốc là organization.json đã ký hoặc biên nhận gần nhất nếu đã nâng cấp. Ngày hết hạn là ngày UTC cuối cùng bao gồm trong hợp đồng. Bỏ --expires để giữ hạn hiện tại. Gói vĩnh viễn chỉ được tăng số chỗ. URL trở về là trang HTTPS của nhà phát hành, không có truy vấn, bí mật hoặc chỉ thị cấp quyền. Báo giá hiệu lực tối đa 24 giờ.

    python tools/merchant10.py create --live --ledger <so-don> --key <khoa-ky> --order <ma-don> --base <tep-goc> --amount <so-VND> --seats <tong-so-cho> --expires <YYYY-MM-DD> --return-url <trang-HTTPS> --out <bao-gia-moi.json>

Chỉ chuyển báo giá đã ký cho đúng khách. Không lấy tệp trực tiếp từ sổ. Nếu không nhận được kết quả sau khi đã ghi trạng thái CREATING, không lập lại đơn. Kiểm tra cùng mã trên bảng điều khiển payOS. Khi đã xác minh đúng liên kết mới dùng --recover-link-id với lệnh đối chiếu. Nếu không có đơn tương ứng, giữ sổ, chuyển xử lý cho người có thẩm quyền. Không xóa dòng hoặc tự đánh dấu đã trả.

## Đối chiếu

    python tools/merchant10.py reconcile --live --ledger <so-don> --key <khoa-ky> --order <ma-don> --out <ket-qua-moi.json>

Đọc loại chứng từ trả về. offer là đơn còn chờ. receipt là biên nhận phát hành sau khi SDK kiểm tra chữ ký phản hồi GET, trạng thái PAID, mã đơn, mã liên kết, số tiền, số dư bằng 0, tổng các giao dịch và mã tham chiếu không trùng. Không dựa vào trang chuyển hướng hay ảnh chụp. Nếu sai số tiền, trả thiếu, giao dịch trùng, không rõ kết quả hoặc hoàn tiền, ngừng cấp quyền tự động, lưu chứng cứ và đối soát với kênh thu. Đơn hết hạn hoặc bị hủy hoàn toàn, không thu đồng nào, được ghi nhận đóng khi đối chiếu. Nếu khách đã nhập báo giá cũ, đợi hết hạn báo giá đó trước khi thay thế. Đối chiếu lại đơn đã hoàn tất chỉ xuất lại cùng biên nhận. Không ghi đè tệp đã có. Không gửi sổ hoặc khóa cho khách.

## Kiểm thử

tools/paycheck10.py sử dụng httpx.MockTransport và khóa sinh tạm với SDK thật. tools/payui10.py kết nối dịch vụ chỉ trên máy thử, chặn truy cập HTTPS từ trang và kiểm tra bằng trình duyệt. Những phép thử này không có giá trị xác nhận giao dịch ngân hàng. Trước khi thu tiền khách, cần xác nhận đối soát với tài khoản thật bằng một giao dịch nghiệm thu được duyệt, kiểm tra biên nhận, sổ ngân hàng, quy trình hủy và hoàn tiền. Không sử dụng thông tin khách để chạy bài thử.
