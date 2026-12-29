"""Portable worksheet. Test generated file without network and without any real records."""
import json,base64,hashlib
from retail20 import E,SHOP,keyfile
from look import browser,sync_playwright
def main():
    folder=SHOP/'deploy/public'
    base=keyfile()[1]['origin']
    icon='data:image/svg+xml;base64,'+base64.b64encode((folder/'mark.svg').read_bytes()).decode()
    raw=(folder/'sheet22.html').read_text('utf8').replace('mark.svg',icon)
    js=(folder/'sheet22.js').read_text('utf8')
    raw=raw.replace('<script defer src="sheet22.js"></script>','').replace('</body>','<script>'+js+'</script></body>')
    raw=raw.replace('href="/','href="'+base+'/').replace("link.href='/","link.href='"+base+"/")
    raw=raw.replace('Công cụ miễn phí cho NOC và SOC','Bản ngoại tuyến · NOC và SOC')
    raw=raw.replace('<meta charset="utf-8">',"""<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; connect-src 'none'">""")
    dest=E/'KhietLabs-Mau-giao-ca.html'
    dest.write_text(raw,encoding='utf8')
    with sync_playwright() as pw:
        ui=browser(pw)
        page=ui.new_page(offline=True,viewport={'width':1440,'height':960})
        errors=[]
        page.on('request',lambda r:errors.append('external') if r.url.startswith('http') else None)
        page.on('pageerror',lambda err:errors.append(type(err).__name__))
        page.set_default_timeout(5000)
        page.goto(dest.as_uri())
        page.wait_for_selector('.entry')
        page.click('[data-mode=soc]')
        with page.expect_download() as download:page.click('#save')
        assert 'Wazuh' in download.value.path().read_text('utf-8-sig')
        page.click('[data-mode=blank]')
        assert page.is_disabled('#save') and not errors
        assert page.get_attribute('.price a','href')==base+'/?kenh=gioi-thieu#xem'
        ui.close()
    print('Offline export OK')
    (E/'offline22.json').write_text(json.dumps(dict(export=True,network=0,errors=errors,sha256=hashlib.sha256(dest.read_bytes()).hexdigest()),indent=2))
if __name__=='__main__':main()
