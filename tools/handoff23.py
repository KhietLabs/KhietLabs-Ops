"""Prepare a review package from public files and explicitly allowlisted evidence."""
import json,zipfile,hashlib,base64
from look import e,browser,sync_playwright
from retail20 import SHOP,SETUP23,ZIP
from build23 import digest
def offline():
    public=SHOP/'deploy/public'
    data=(public/'index.html').read_text('utf8')
    origin='https://khietlabs-ops.khietlabs.workers.dev'
    for name in ('trial23.js','store21.js'):
        src=(public/name).read_text('utf8').replace('</script',r'<\/script')
        data=data.replace('<script defer src="/'+name+'"></script>','').replace('</body>','<script>'+src+'</script></body>')
    data=data.replace('<link rel="stylesheet" href="/trial23.css">','<style>'+(public/'trial23.css').read_text('utf8')+'</style>')
    data=data.replace('<link rel="icon" href="mark.svg">','')
    logo='data:image/svg+xml;base64,'+base64.b64encode((public/'mark.svg').read_bytes()).decode()
    data=data.replace('src="/mark.svg"','src="'+logo+'"')
    for part in ('latin','latin-ext','vietnamese'):
        f='inter-'+part+'.woff2'
        data=data.replace('url('+f+')','url(data:font/woff2;base64,'+base64.b64encode((public/f).read_bytes()).decode()+')')
    for name in ('board21','offer21','review22','report21','forecast23'):
        data=data.replace('/'+name+'.png','./'+name+'.png')
    data=data.replace("href='/'+id+'.png'","href='./'+id+'.png'").replace('href="/','href="'+origin+'/')
    data=data.replace('<head>',"""<head><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' data: file:; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'">""")
    out=e/'Xem-thu-P23'
    out.mkdir(exist_ok=True)
    (out/'MO-TRUOC.html').write_text(data,encoding='utf8')
    for n in ('board21','offer21','review22','report21','forecast23'):
        (out/(n+'.png')).write_bytes((public/(n+'.png')).read_bytes())
    (out/'inter-LICENSE.txt').write_bytes((public/'inter-LICENSE.txt').read_bytes())
    with sync_playwright() as pw:
        ui=browser(pw)
        page=ui.new_page(offline=True)
        page.set_default_timeout(6000)
        page.goto((out/'MO-TRUOC.html').as_uri())
        page.click('#begin')
        page.wait_for_selector('#offer23')
        assert page.inner_text('#score23 em')=='0'
        for b in page.locator('[data-img]').all():
            b.click()
            page.locator('#screen').scroll_into_view_if_needed()
            page.evaluate('document.querySelector("#screen").decode()')
        ui.close()
    (e/'offline23.json').write_text(json.dumps(dict(offline=True,sample=True,images=5)))
    print('Offline OK')
def archive():
    release=json.loads((e/'live.json').read_bytes())
    assert release['setup']==digest(SHOP/SETUP23) and release['sha256']==digest(SHOP/ZIP)
    assert json.loads((e/'public-site23.json').read_bytes())['html_sha256']==digest(SHOP/'deploy/public/index.html')
    assert json.loads((e/'launch23.json').read_bytes())['sha256']==release['setup']
    tests=(e/'final-suite23.txt').read_text('utf8').splitlines()
    passed=[line for line in tests if line.startswith('test_') and line.endswith(' ... ok')]
    assert len(passed)==92 and tests[-1]=='OK'
    report=e/'KHIETLABS_P23.md'
    files=[(report,report.name),(SHOP/SETUP23,'Windows/'+SETUP23)]
    for name in ('MO-TRUOC.html','board21.png','offer21.png','review22.png','report21.png','forecast23.png','inter-LICENSE.txt'):
        files.append((e/'Xem-thu-P23'/name,'Xem-thu-P23/'+name))
    for name in ('public-site23-1440','public-site23-390','public-site23-move-1440','public-site23-move-390','public-sheet23-1440','public-sheet23-390','board21-1440','board21-390','forecast23-1440','forecast23-390','night23','offer21-1440','offer21-390','accept21-1440','accept21-390','review22-1440','review22-390','report21-1440','welcome23','plan23'):
        files.append((e/(name+'.png'),'Giao-dien/'+name+'.png'))
    for name in ('live','offline23','desk23','metrics23','upgrade23','launch23','public-site23','site23','public-sheet23','sheet23','forecast23','forecast23-first'):
        files.append((e/(name+'.json'),'Kiem-chung/'+name+'.json'))
    path=e/'KhietLabs-P23.zip'
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for src,dest in files:
            assert src.is_file() and not src.is_symlink()
            z.write(src,dest)
        z.writestr('Kiem-chung/92-tests.txt','\n'.join(passed+tests[-4:]))
        z.writestr('DOC-TRUOC.txt','Giải nén toàn bộ rồi mở Xem-thu-P23/MO-TRUOC.html để chia việc thử ngoại tuyến. Các liên kết ngoài ca mẫu dẫn tới cửa hàng công khai.\nXem báo cáo KHIETLABS_P23.md và ảnh tại Giao-dien.\nBộ cài Windows x64 ở thư mục Windows. So khớp SHA-256 trên cửa hàng trước khi chạy.\n')
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        assert all(z.read(dest)==src.read_bytes() for src,dest in files)
    print(path.name,path.stat().st_size,digest(path))
if __name__=='__main__':
    import sys
    if '--archive' in sys.argv:archive()
    else:offline()
