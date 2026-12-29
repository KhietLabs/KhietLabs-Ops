"""Render and read back share graphics for this channel using the real local worksheet."""
import cv2,json,base64,hashlib
from look import browser,sync_playwright,e
from retail20 import SHOP,keyfile
def main():
    folder=SHOP/'deploy/public'
    pagefile=folder/'sheet22.html'
    origin=keyfile()[1]['origin']
    urls={}
    with sync_playwright() as pw:
        ui=browser(pw)
        view=ui.new_page(viewport={'width':1440,'height':1000},offline=True)
        poster=ui.new_page(viewport={'width':1080,'height':1350},offline=True)
        for channel,title in (('noc','Đường truyền gặp sự cố.<br>Ai kiểm tra sau giao ca?'),('soc','Cảnh báo cuối ca.<br>Ai sẽ xác minh tiếp?')):
            url=origin+'/mau-ban-giao-ca?kenh='+channel
            view.goto(pagefile.as_uri()+'?kenh='+channel)
            view.wait_for_selector('.event')
            assert channel.upper() in view.inner_text('#mode')
            # Sample, never customer data.
            for k,value in enumerate(['2030-03-12T20:35','2030-03-12T20:50']):
                view.locator('[data-key=due]').nth(k).fill(value)
            view.evaluate("""() => {
              document.querySelector('#identity').textContent='Minh → Linh · 12/03/2030 20:25 ICT'
              document.querySelector('#mode').textContent='Dữ liệu minh họa'
              for(const el of document.querySelectorAll('#summary,.actions,#result'))el.hidden=true
              document.querySelector('aside').style.paddingBottom='12px'
            }""")
            picture=view.locator('aside').screenshot()
            sample=base64.b64encode(picture).decode()
            qr=cv2.QRCodeEncoder_create().encode(url)
            qr=cv2.copyMakeBorder(qr,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
            qr=cv2.resize(qr,None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST)
            code=base64.b64encode(cv2.imencode('.png',qr)[1]).decode()
            brand=(folder/'mark.svg').read_text('utf8')
            font=base64.b64encode((folder/'inter-latin.woff2').read_bytes()).decode()
            vi=base64.b64encode((folder/'inter-vietnamese.woff2').read_bytes()).decode()
            page="""<!doctype html><html lang=vi><meta charset=utf-8><style>
            @font-face{font-family:I;src:url(data:font/woff2;base64,FONT) format('woff2');font-weight:100 900}
            @font-face{font-family:I;src:url(data:font/woff2;base64,VIET) format('woff2');font-weight:100 900;unicode-range:U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB}
            *{box-sizing:border-box}body{position:relative;margin:0;height:1350px;padding:55px 64px;background:#f7f9f8;color:#0d2832;font:27px/1.4 I,Segoe UI,sans-serif}
            header,header div,footer{display:flex;align-items:center;justify-content:space-between}header div{gap:14px;font-size:35px;font-weight:720;letter-spacing:-1.7px}b{color:#2f737d}svg{width:58px;height:58px}header span{font-size:24px;font-weight:620;color:#2f737d}
            h1{margin:52px 0 20px;font-weight:700;font-size:75px;line-height:1.13;letter-spacing:-4px}p{margin:0;color:#415f66;font-weight:470}
            section{margin-top:36px;height:550px;border-radius:26px;background:radial-gradient(ellipse at 82% 10%,#a5edda,transparent 60%),linear-gradient(130deg,#d1eae7,#bddef1);display:flex;align-items:center;justify-content:center}
            section img{height:494px;border-radius:21px;box-shadow:0 15px 40px #10384733}
            footer{position:absolute;bottom:39px;left:64px;right:64px;border-top:2px solid #cfddda;padding-top:24px}footer strong{display:block;font-size:38px;letter-spacing:-1.5px;margin-bottom:10px}footer p{font-size:25px;max-width:664px}footer img{border-radius:14px}small{display:block;color:#06525c;font-size:18px;font-weight:620;margin-top:22px}
            </style><body><header><div>BRAND<div>KhietLabs <b>Ops</b></div></div><span>Mẫu giao ca CHANNEL</span></header>
            <h1>TITLE</h1><p>Ghi người phụ trách, giờ kiểm tra và bước tiếp theo.<br>Tải biên bản hoặc in PDF ngay trong trình duyệt.</p>
            <section><img src="data:image/png;base64,SAMPLE"></section>
            <footer><div><strong>Quét mã để lập biên bản</strong><p>Miễn phí, không cần đăng ký.<br>Nội dung bạn nhập được xử lý tại máy.</p><small>khietlabs-ops.khietlabs.workers.dev/mau-ban-giao-ca</small></div><img src="data:image/png;base64,CODE"></footer></body></html>"""
            for tag,val in [('TITLE',title),('CHANNEL',channel.upper()),('BRAND',brand),('FONT',font),('VIET',vi),('SAMPLE',sample),('CODE',code)]:
                page=page.replace(tag,val,1)
            poster.set_content(page)
            poster.evaluate("document.fonts.ready")
            assert poster.evaluate("document.querySelector('section').getBoundingClientRect().bottom+12 < document.querySelector('footer').getBoundingClientRect().top")
            dest=e/('KhietLabs-'+channel.upper()+'.png')
            poster.screenshot(path=dest)
            assert cv2.QRCodeDetector().detectAndDecode(cv2.imread(str(dest)))[0]==url
            urls[channel]=url
        ui.close()
    (e/'share22.json').write_text(json.dumps(urls,indent=2))
    print('2 QR verified')
if __name__=='__main__':main()
