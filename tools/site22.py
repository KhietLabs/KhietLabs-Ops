"""Local production assets or public read-only smoke test. No requests to payment APIs."""
import json,sys,hashlib
from pathlib import Path
from look import browser,sync_playwright,e
from retail20 import SHOP,ZIP,ASSETS,stage,keyfile,PROJECT
def checksite(remote=False):
    origin=keyfile()[1]['origin']
    if not remote:stage(SHOP/'deploy',(SHOP/'dbid.txt').read_text().strip())
    folder=SHOP/'deploy/public'
    csp=next(s.split('"')[1] for s in (PROJECT/'cloud/worker.mjs').read_text('utf8').splitlines() if 'font-src' in s)
    allowed={'/'+k:k for k in ASSETS}
    allowed['/']='index.html'
    seen=set()
    errors=[]
    layout={}
    prefix='online' if remote else 'store'
    with sync_playwright() as pw:
        ui=browser(pw)
        page=ui.new_page(locale='vi-VN',timezone_id='Asia/Ho_Chi_Minh')
        page.set_extra_http_headers({'X-KhietLabs-Check':'22'})
        def rule(route):
            r=route.request
            path=r.url[len(origin):].split('#')[0]
            if r.method!='GET' or not r.url.startswith(origin+'/') or path not in allowed:
                errors.append('unexpected_request')
                return route.abort()
            seen.add(path)
            if remote:return route.continue_()
            name=allowed[path]
            kind={'js':'text/javascript','html':'text/html','woff2':'font/woff2','png':'image/png','svg':'image/svg+xml'}[name.split('.')[-1]]
            route.fulfill(path=folder/name,content_type=kind,headers=({'Content-Security-Policy':csp} if path=='/' else {}))
        page.route('**/*',rule)
        page.on('pageerror',lambda err:errors.append(type(err).__name__))
        page.on('response',lambda r:errors.append('response_'+str(r.status)) if r.status>=400 else None)
        page.set_default_timeout(9000)
        for w in ([1440,390] if remote else [390,320,900,820,1440,1280,1024,800,768,360]):
            page.set_viewport_size(dict(width=w,height=950 if w>800 else 860))
            page.emulate_media(reduced_motion='reduce' if w%3==0 else 'no-preference')
            resp=page.goto(origin+'/')
            assert resp.status==200 and resp.headers['content-security-policy']==csp
            page.evaluate("document.fonts.ready")
            page.wait_for_selector('#next:enabled')
            page.wait_for_timeout(675)
            def width():
                return page.evaluate("document.documentElement.scrollWidth-innerWidth")
            assert page.text_content('#hash')==hashlib.sha256((SHOP/ZIP).read_bytes()).hexdigest()
            assert page.locator('a[href="/download"]').count()>=2
            assert page.locator('a[href="/mau-ban-giao-ca"]').count()>=2
            assert page.locator('a[href="/support"]').count()>=1
            layout[str(w)]=[width()]
            if w in (1440,820,390,320):page.screenshot(path=e/f'{prefix}22-{w}.png')
            if w<=800:
                page.click('#menu')
                assert page.is_visible('#nav')
                page.click('#nav a[href="#thu"]')
                assert not page.is_visible('#nav')
            page.click('#tasks label:nth-child(1) input')
            page.click('#tasks label:nth-child(2) input')
            assert page.is_disabled('#next')
            page.click('#tasks label:nth-child(1) input')
            page.click('#next')
            assert 'Minh vẫn' in page.inner_text('#status') and page.locator('.task:visible').count()==1
            page.click('#next')
            assert 'Linh đã nhận 1' in page.inner_text('#phase') and '20:35'==page.inner_text('.task:visible time')
            layout[str(w)].append(width())
            page.click('#next')
            assert page.locator('input:checked').count()==2
            page.click('#next')
            page.click('#next')
            assert 'Linh đã nhận 2' in page.inner_text('#phase')
            if w==390:page.locator('.stage').screenshot(path=e/f'{prefix}22-done.png')
            page.click('#next')
            for i,src in enumerate(('board21.png','offer21.png','report21.png','review22.png')):
                page.locator('.switch button').nth(i).click()
                page.locator('#screen').scroll_into_view_if_needed()
                page.evaluate("document.querySelector('#screen').decode()")
                assert page.get_attribute('#screen','src')==src
                page.click('.zoom')
                page.wait_for_selector('dialog[open]')
                page.evaluate("document.querySelector('#large').decode()")
                if i==1:page.keyboard.press('Escape')
                else:page.click('#close')
                assert not page.is_visible('dialog')
            page.click('a[href="#kiem"]')
            page.wait_for_selector('#hash',state='visible')
            page.click('#upgrade summary')
            layout[str(w)].append(width())
            assert max(layout[str(w)])==0,(w,layout)
            if w in (1440,390) and not remote:
                page.evaluate('window.scrollTo({top:0,behavior:"instant"})')
                page.screenshot(path=e/f'{prefix}22-full-{w}.png',full_page=True)
            print(w,layout[str(w)],flush=True)
        ui.close()
    assert not errors,errors
    result=dict(ok=True,public=remote,layout=layout,errors=errors,resources=sorted(seen),requests='GET',order_created=False,
                html_sha256=hashlib.sha256((folder/'index.html').read_bytes()).hexdigest(),
                script_sha256=hashlib.sha256((folder/'store21.js').read_bytes()).hexdigest())
    (e/('online22.json' if remote else 'site22.json')).write_text(json.dumps(result,indent=2))
if __name__=='__main__':checksite('--remote' in sys.argv)
