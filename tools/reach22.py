"""Calendar-day aggregate counts only, timezone ICT."""
import time
def guidance(row):
    if row['paid']>row['active']:
        return 'Có đơn đã trả nhưng máy chưa xác nhận. Mở mục 6 để kiểm tra mốc 15 phút, rồi xem đơn ở mục 1. Không yêu cầu khách chuyển tiền lần nữa.'
    if row['started']>row['paid']:
        return 'Xem trạng thái đơn chờ, đóng hoặc cần xử lý ở mục 1 trước khi thay đổi giá.'
    if row['active']:
        return 'Đã có máy nhận giấy phép. Xem phản hồi ở mục 2 và các yêu cầu hỗ trợ chưa được trả lời.'
    if row['downloads']:
        return 'Có lượt yêu cầu EXE hoặc ZIP nhưng chưa ghi nhận đơn. Kiểm tra lại bằng mục 3 và hỏi về bước mở Windows nếu có người tự nguyện phản hồi.'
    if row['home'] or row['sheet']:
        return 'Đã có lượt xem nhưng chưa ghi nhận yêu cầu EXE hoặc ZIP. So sánh lượt mở mẫu với lượt trở về cửa hàng và kiểm tra khách có dùng Windows x64 hay không.'
    return 'Chưa có lượt ghi nhận. Kiểm tra kênh phân phối và bộ đếm trước khi thay giá. Chia sẻ đúng mẫu tại nơi cho phép giới thiệu sản phẩm.'
def report(query,campaign,stamp=None):
    now=int(time.time()) if stamp is None else stamp
    today=(now+25200)//86400
    reports=[]
    print('Lượt phục vụ trang từ khi bật P22 · Ngày theo giờ Việt Nam')
    for n in (1,7,30):
        first=today-n+1
        stats=query("""SELECT coalesce(sum(home),0) AS home,coalesce(sum(sheet),0) AS sheet,
          coalesce(sum(downloads),0) AS downloads,coalesce(sum(noc),0) AS noc,
          coalesce(sum(soc),0) AS soc,coalesce(sum(group_post),0) AS community,
          coalesce(sum(referral),0) AS referral, count(CASE WHEN home+sheet+downloads>=12000 THEN 1 END) AS capped
          FROM reach22 WHERE day BETWEEN ? AND ?""",[first,today])[0]
        orders=query("""SELECT count(*) AS started,count(CASE WHEN state='paid' THEN 1 END) AS paid,
            count(CASE WHEN state='paid' AND acknowledged IS NOT NULL THEN 1 END) AS active
            FROM purchases WHERE campaign=? AND created BETWEEN ? AND ?""",[campaign,first*86400-25200,now])[0]
        print('\n',n,'ngày · Trang chủ',stats['home'],'· Mẫu',stats['sheet'],'· Yêu cầu EXE và ZIP',stats['downloads'])
        print('Nhãn liên kết · NOC',stats['noc'],'· SOC',stats['soc'],'· Nhóm',stats['community'],'· Giới thiệu',stats['referral'])
        print('Đơn của gói trong kỳ',orders['started'],'· Đã trả',orders['paid'],'· Máy xác nhận',orders['active'])
        if stats['capped']:print('Có ngày chạm trần 12.000 lượt. Số thực có thể cao hơn.')
        reports.append({**stats,**orders})
    print('Có thể gồm lượt lặp, bot và lượt tải bị ngắt. Không ghép khách với đơn. Các kỳ có chồng lấn.')
    print('\nViệc cần xem theo 7 ngày gần đây')
    print(guidance(reports[1]))
    return reports
