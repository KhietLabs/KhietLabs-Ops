"""Wall-clock, one-host 24-hour exercise. Three independent TLS clients, no public network."""
import argparse,datetime as dt,json,os,secrets,time,math,html
from pathlib import Path
from .fleet import Network
from .lab import exercise
from .continuity11 import atomic

def report(folder,items,stamp,until,total,ended=False):
    summary=[]
    for name in ('HAN','TYO','LON'):
        values=[x.get(name,'missing') for x in items.values()]
        good=values.count('online')
        summary.append(dict(site=name,online=good,observed=len(values),unhealthy=len(values)-good,
                            missing=max(0,total-len(values)),planned=8640))
    data=dict(synthetic=True,physical_hosts=1,protocol='mTLS',start=until-86400,scheduled_end=until,
              observed_at=stamp,slots_elapsed=total,completed=ended and total==8640,stopped=ended,
              stations=summary,period_s=10,version=19)
    atomic(folder/'observation19.json',json.dumps(data,indent=2).encode())
    zone=dt.timezone(dt.timedelta(hours=7))
    def fmt(v):return dt.datetime.fromtimestamp(v,zone).strftime('%d/%m/%Y %H:%M:%S')
    tiles=''
    for s in summary:
        cells=[]
        for i in range(24):
            points=[items[j][s['site']] for j in range(i*360,(i+1)*360) if j in items]
            past=max(0,min(360,total-i*360))
            style='future' if not past else 'bad' if any(x!='online' for x in points) else 'gap' if len(points)<past else 'good'
            cells.append(f'<i class="{style}" title="Giờ {i+1} · {len(points)} / {past} mẫu"></i>')
        tiles+=f"""<section><strong>{s['site']}</strong><span>{s['online']:,} tốt · {s['unhealthy']} bất thường · {s['missing']} thiếu</span><div>{''.join(cells)}</div></section>"""
    status='Đã kết thúc' if ended else 'Đang theo dõi'
    page=f"""<!doctype html><html lang=vi><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
    {'' if ended else '<meta http-equiv=refresh content=15>'}<title>KhietLabs · Theo dõi 24 giờ</title>
    <style>body{{background:#0b1520;color:#e6f1ff;font:16px/1.6 'Segoe UI',sans-serif;max-width:940px;margin:6vh auto;padding:2vw 5vw}}
    b,strong{{color:#65e4c6}}span,p{{color:#b8cbe0}}h1{{line-height:1.2;font-size:clamp(24px,4vw,38px)}}
    section{{border-top:1px solid #2b4052;padding:18px 0}}span{{margin-left:18px}}div{{display:grid;grid-template-columns:repeat(24,1fr);gap:3px;margin-top:10px}}i{{height:30px;border-radius:3px;background:#213342}}.good{{background:#58d9c0}}.bad{{background:#fe867d}}.gap{{background:#ffd27b}}</style>
    <b>KHIETLABS OPS &nbsp; / &nbsp; P19</b><h1>Giám sát liên tục trên một máy</h1><p id="state">{status} · {total:,} / 8.640 mốc · {fmt(stamp)} ICT</p>
    <p>{fmt(until-86400)} → {fmt(until)} ICT</p>{tiles}
    <p>Mỗi ô là một giờ. Xanh là các mẫu đã nhận đều tốt, đỏ có mẫu bất thường, vàng thiếu mẫu, xám chưa đến giờ.</p>
    <p>Ba trạm diễn tập giao tiếp qua mTLS trên máy này. Mỗi 10 giây lấy một mẫu. Thời gian máy tắt hoặc ngủ không được tính là trực tuyến. Đây là dữ liệu thử cục bộ.</p>
    <script>if({str(not ended).lower()} && Date.now()/1000-{stamp}>40)document.getElementById('state').textContent='Chưa có dữ liệu mới từ {fmt(stamp)} ICT. Kiểm tra tiến trình giám sát.'</script></html>"""
    atomic(folder/'THEO-DOI-24H.html',page.encode('utf8'))

def main():
    import msvcrt
    parser=argparse.ArgumentParser()
    parser.add_argument('--folder',type=Path,required=True)
    opts=parser.parse_args()
    root=opts.folder.resolve()
    root.mkdir(parents=True,exist_ok=True)
    lock=(root/'observer.lck').open('a+b')
    msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    journal=root/'slots.jsonl'
    first=root/'started.txt'
    stop=root/'DUNG'
    if stop.exists():return
    items={}
    if journal.exists():
        for line in journal.read_text(encoding='utf8').splitlines():
            try:i,entry=json.loads(line)
            except ValueError:continue
            items.setdefault(i,entry)
    n=Network()
    try:
        exercise(n,root)
        for _ in range(50):
            if all(r['health']=='online' for r in n.node.snapshot()['sites']):break
            time.sleep(.2)
        if not first.exists():atomic(first,str(int(time.time())).encode())
        start=int(first.read_text())
        until=start+86400
        while True:
            stamp=int(time.time())
            slot=(stamp-start)//10
            if stop.exists() or stamp>=until:
                report(root,items,stamp,until,min(8640,max(0,slot)),True)
                return
            if 0<=slot<8640 and slot not in items:
                entry={r['site']:r['health'] for r in n.node.snapshot()['sites']}
                with journal.open('ab') as stream:
                    stream.write(('\n'+json.dumps([slot,entry])+'\n').encode())
                    stream.flush()
                    os.fsync(stream.fileno())
                items[slot]=entry
                report(root,items,stamp,until,slot+1)
            time.sleep(2)
    finally:
        n.stop()
        lock.close()

if __name__=='__main__':main()
