"""Test the public store using read-only GETs. No payOS or support form submissions."""
from look import browser,sync_playwright,e,snap
from retail20 import SHOP,ZIP,SETUP23,PROJECT,keyfile,stage,ASSETS
import sys,json,hashlib,mimetypes
from urllib.parse import urlparse
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main(remote):
    origin=keyfile()[1]['origin']
    if not remote:stage(SHOP/'deploy',(SHOP/'dbid.txt').read_text().strip())
    folder=SHOP/'deploy/public'
    csp=next(row.split('"')[1] for row in (PROJECT/'cloud/worker.mjs').read_text('utf8').splitlines() if "font-src 'self'" in row and "connect-src" not in row)
    errors=[];layout={}
    prefix='public-site24' if remote else 'site24'
    with sync_playwright() as pw:
        ui=browser(pw)
        page=ui.new_page(locale='vi-VN',reduced_motion='reduce')
        page.set_extra_http_headers({'X-KhietLabs-Check':'22'})
        page.set_default_timeout(12000)
        page.on('pageerror',lambda err:errors.append(type(err).__name__))
        page.on('console',lambda v:errors.append(v.text[:120]) if v.type=='error' else None)
        def rule(route):
            r=route.request
            path=urlparse(r.url).path
            name={'/':'index.html','/support':'support.html','/policies':'policies.html'}.get(path,path[1:])
            if r.method!='GET' or not r.url.startswith(origin+'/') or name not in [*ASSETS,'index.html','policies.html','support.html','support.js']:
                errors.append('blocked');return route.abort()
            if remote:return route.continue_()
            kind={'js':'text/javascript','css':'text/css','woff2':'font/woff2','svg':'image/svg+xml','html':'text/html'}.get(name.split('.')[-1],'image/png')
            route.fulfill(path=folder/name,content_type=kind,headers={'Content-Security-Policy':csp} if path=='/' else {})
        page.route('**/*',rule)
        for w in ([1440,390] if remote else [1440,1920,1366,1280,1120,1024,900,820,768,760,680,430,390,360,320]):
            page.set_viewport_size(dict(width=w,height=980 if w>=760 else 860))
            response=page.goto(origin+'/')
            assert response.status==200 and response.headers['content-security-policy']==csp
            page.wait_for_selector('#auto23')
            page.evaluate('document.fonts.ready')
            assert page.inner_text('#score23 em')=='2' and page.locator('.lane23').count()==6
            measure=lambda:page.evaluate("""()=>Math.max(document.documentElement.scrollWidth-innerWidth,...[...document.querySelectorAll('.run23,.head23,.lead,.nav,.lane23,.decision23,.price,.wrap')].map(x=>x.scrollWidth-x.clientWidth))""")
            layout[w]=[measure()]
            if w in [1440,390]:snap(page,prefix+'-'+str(w))
            page.click('#begin')
            page.wait_for_selector('#offer23')
            assert page.inner_text('#score23 em')=='0'
            layout[w].append(measure())
            if w in [1440,390]:snap(page,prefix+'-move-'+str(w))
            page.click('#offer23')
            assert 'Nhận việc' in page.inner_text('#offer23')
            page.click('#offer23')
            assert 'đã nhận việc' in page.inner_text('.notice23')
            layout[w].append(measure())
            page.click('.decision23 .go23')
            page.wait_for_url('**/#gia')
            assert page.get_attribute('#setup','href')=='/setup' and page.get_attribute('#zip','href')=='/download'
            page.click('a[href="#upgrade"]')
            page.wait_for_selector('#upgrade[open]')
            assert 'NANG-CAP-TU-19.cmd' in page.inner_text('#upgrade')
            page.click('a[href="#kiem"]')
            page.wait_for_selector('#kiem[open]')
            assert page.inner_text('#hash')==digest(SHOP/ZIP) and page.inner_text('#exeHash')==digest(SHOP/SETUP23)
            layout[w].append(measure())
            if w==1440:
                page.set_input_files('#local24',dict(name='altered.exe',mimeType='application/octet-stream',buffer=b'invalid'))
                page.wait_for_selector('#match24[data-match=no]')
                for path in (SHOP/SETUP23,SHOP/ZIP):
                    page.set_input_files('#local24',[])
                    page.set_input_files('#local24',str(path))
                    page.wait_for_selector('#match24[data-match=yes]')
                assert page.locator('nav.tools24 a').count()==3
                for button in page.locator('[data-img]').all():
                    button.click()
                    page.locator('#screen').scroll_into_view_if_needed()
                    page.evaluate('document.querySelector("#screen").decode()')
                    assert page.evaluate('document.querySelector("#screen").naturalWidth')==1440
                for name in ('support','policies'):
                    assert page.goto(origin+'/'+name).status==200
                    page.locator('h1').wait_for()
            print(w,layout[w],flush=True)
        ui.close()
    assert not errors and all(max(values)<=1 for values in layout.values()),(errors[:3],layout)
    proof=dict(ok=True,public=remote,layout=layout,errors=errors,html_sha256=digest(folder/'index.html'),script_sha256=digest(folder/'store21.js'),file_checks=3,sample_only=True,orders=0)
    (e/(prefix+'.json')).write_text(json.dumps(proof,indent=2))
if __name__=='__main__':main('--remote' in sys.argv)
