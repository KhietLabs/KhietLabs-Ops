"""Read-only status page. Deliberately reports missing probes as unknown."""
from pathlib import Path
import json,os,html,webbrowser,sys
from datetime import datetime,timezone,timedelta
from observer14 import Monitor,EVIDENCE,ICT

def render():
    proof=json.loads((EVIDENCE/'external14.json').read_bytes())
    q=proof['summary']
    checked=datetime.fromisoformat(q['tested_at'])
    limit=q.get('end_slot',int(checked.timestamp()//300)-1)+1
    samples={r['slot']:r for r in proof['samples'] if r['kind']=='schedule'}
    def label(k):return datetime.fromtimestamp(300*k,ICT).strftime('%d/%m %H:%M')
    def mark(k):
        r=samples.get(k)
        if not r:return f'<i title="{label(k)} · Chưa có mẫu"></i>'
        ok=r['synthetic'] and r['live']
        return '<i class="'+('ok' if ok else 'no')+'" title="'+label(k)+' · '+html.escape(r['stage'])+'"></i>'
    history=''.join(mark(i) for i in range(limit-287,limit+1))
    rows=''
    for r in proof['samples'][:40]:
        stamp=datetime.fromtimestamp(r['started']/1000,ICT).strftime('%d/%m %H:%M:%S')
        fields=[stamp,'Theo lịch' if r['kind']=='schedule' else 'Thủ công',r['colo'], 'Đạt' if r['live'] else 'Chưa xác minh',
            'Đạt' if r['synthetic'] else r['stage'],str(r['elapsed'] or '—')]
        rows+='<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in fields)+'</tr>'
    document="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>KhietLabs · Kiểm tra ngoài máy</title>
    <style>*{box-sizing:border-box}body{font:16px/1.55 'Segoe UI',sans-serif;color:#eef5ff;background:#091420;margin:0}main{margin:auto;width:min(1040px,92%);padding:40px 0}
    header,.stats{display:flex;align-items:center;gap:24px;flex-wrap:wrap;justify-content:space-between}
    header{border-bottom:1px solid #344555;padding-bottom:20px}header b{font-size:21px}h1{letter-spacing:-.04em;font-size:clamp(27px,4vw,42px);margin:30px 0 4px}
    em{color:#76e6d0;font-style:normal}small,p{color:#adbdcf}section{margin:24px 0;background:#111f2e;border:1px solid #2b4154;padding:24px;border-radius:14px}strong{display:block;font-size:26px}
    .history{display:grid;grid-template-columns:repeat(48,1fr);gap:4px;margin:24px 0 12px}i{display:block;border-radius:2px;background:#354658;height:16px}.ok{background:#4fdbbd}.no{background:#ed9375}
    table{border-collapse:collapse;width:100%;font-size:14px;text-align:left}td,th{border-bottom:1px solid #2b4154;padding:11px 8px;white-space:nowrap}th{color:#9baec2;font-weight:500}article{overflow:auto}
    @media(max-width:680px){.history{grid-template-columns:repeat(24,1fr)}section{padding:16px}}</style>
    <main><header><b>KhietLabs <em>Ops</em></b><small>Ảnh chụp số liệu lúc """+checked.strftime('%d/%m/%Y %H:%M:%S')+""" ICT</small></header>
    <h1>Kiểm tra từ bên ngoài máy bán</h1><p>Worker gọi qua HTTPS công khai mỗi 5 phút. Mỗi ô đại diện một lần đo. Mở KIEM-TRA-24H.cmd để lấy số liệu mới.</p>
    <section><div class="stats"><div><small>Lượt theo lịch đã đạt</small><strong>"""+str(q['complete'])+""" / 288</strong></div><div><small>Chưa có số liệu</small><strong>"""+str(288-len(samples))+"""</strong></div>
    <div><small>Lỗi hoặc chưa xong</small><strong>"""+str(len(samples)-q['complete'])+"""</strong></div>
    <div><small>Khoảng đo 24 giờ</small><strong>"""+('Đủ 288 lượt đạt' if q['full_24h'] else 'Chưa đủ bằng chứng')+"""</strong></div></div>
    <div class="history">"""+history+"""</div><small><em>Xanh · Đạt</em> &nbsp; Cam · Lỗi hoặc chưa xong &nbsp; Xám · Chưa có mẫu</small></section>
    <article><table><thead><tr><th>Giờ Việt Nam</th><th>Cách chạy</th><th>Điểm mạng</th><th>HTTPS P13</th><th>Luồng thử P14</th><th>ms</th></tr></thead><tbody>"""+rows+"""</tbody></table></article>
    <p>HTTPS P13 kiểm tra trạng thái cấu hình dịch vụ thật. Luồng P14 dùng cổng thanh toán mô phỏng, xác minh chữ ký, thiết bị và báo nhận. Lượt thủ công không tính vào 288 mốc. Kết quả không chứng minh Windows của khách đã chạy, máy chủ vật lý đã tắt hoặc payOS đã thu tiền mới.</p></main></html>"""
    path=EVIDENCE/'GIAM-SAT-P14.html'
    path.write_text(document,'utf8')
    return path

if __name__=='__main__':
    import logging
    logging.disable(logging.CRITICAL)
    try:
        if '--cache' not in sys.argv:Monitor().report()
        page=render()
        if '--open' in sys.argv:webbrowser.open(page.as_uri())
    except Exception as e:raise SystemExit('Kiểm tra phiên Wrangler KhietLabs. Số liệu chưa cập nhật. '+type(e).__name__)
