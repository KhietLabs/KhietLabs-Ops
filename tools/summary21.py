"""Read-only store totals. No individual customer data or web tracking."""
import time

STATS="""WITH periods(days) AS (VALUES(1),(7),(30))
SELECT periods.days AS window_days, count(code) AS total,
count(CASE WHEN state IN ('creating','pending') THEN 1 END) AS waiting,
count(CASE WHEN state='closed' THEN 1 END) AS closed,
count(CASE WHEN state='review' THEN 1 END) AS review,
count(CASE WHEN state='paid' THEN 1 END) AS paid,
count(CASE WHEN state='paid' AND acknowledged IS NOT NULL THEN 1 END) AS received,
count(CASE WHEN state='paid' AND acknowledged IS NULL AND settled<=? THEN 1 END) AS delayed,
coalesce(sum(CASE WHEN state='paid' THEN amount ELSE 0 END),0) AS gross
FROM periods LEFT JOIN purchases p
ON p.campaign=? AND p.created >= ?-periods.days*86400 AND p.created<=?
GROUP BY periods.days ORDER BY periods.days"""
BACKLOG="""SELECT count(*) AS waiting_help,
count(CASE WHEN created<=? THEN 1 END) AS old_help FROM helpdesk WHERE answer IS NULL"""
def ratio(n,base):
    return f'{100*n/base:.1f}%'.replace('.',',') if base else 'chưa có mẫu'
def report(query,campaign,stamp=None):
    now=int(time.time()) if stamp is None else stamp
    rows=query(STATS,[now-900,campaign,now,now])
    helpdesk=query(BACKLOG,[now-86400])[0]
    print('Đơn của gói hiện tại, tính theo thời điểm tạo. Các khoảng thời gian có chồng lấn.')
    for row in rows:
        print('\n',row['window_days'],'ngày qua ·',row['total'],'đơn ·',row['waiting'],'đang xử lý ·',row['closed'],'đã đóng ·',row['review'],'cần xem')
        print('Đã đối soát',row['paid'],'đơn ·',ratio(row['paid'],row['total']),'· Tổng giá trị',format(row['gross'],',').replace(',','.'),'₫')
        print('Máy khách đã xác nhận',row['received'],'·',ratio(row['received'],row['paid']),'trong các đơn đã đối soát · Chưa xác nhận sau 15 phút',row['delayed'])
    print('\nHộp hỗ trợ còn',helpdesk['waiting_help'],'yêu cầu ·',helpdesk['old_help'],'từ 24 giờ trở lên.')
    print('Chưa trừ phí hay hoàn tiền. Tỷ lệ theo đơn, không phản ánh tỷ lệ khách truy cập mua hàng.')
    return rows,helpdesk
