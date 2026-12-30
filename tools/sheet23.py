"""Exercise the public worksheet under its real CSP, with a GET-only browser."""
from look import browser,sync_playwright,e
from retail20 import SHOP,keyfile,PROJECT
import json,sys,hashlib
def check(remote=False):
    origin=keyfile()[1]['origin']
    if not remote:
        from retail20 import stage
        stage(SHOP/'deploy',(SHOP/'dbid.txt').read_text().strip())
    route='/mau-ban-giao-ca'
    files={route:'sheet22.html','/sheet22.js':'sheet22.js','/mark.svg':'mark.svg'}
    kinds={'html':'text/html','js':'text/javascript','svg':'image/svg+xml'}
    folder=SHOP/'deploy/public'
    csp=next(s.split('"')[1] for s in (PROJECT/'cloud/worker.mjs').read_text('utf8').splitlines() if "connect-src 'none'" in s and "default-src" in s)
    errors=[];calls=[];layout={}
    prefix='public-sheet' if remote else 'sheet'
    with sync_playwright() as pw:
        ui=browser(pw)
        page=ui.new_page(locale='vi-VN',timezone_id='America/New_York')
        page.set_extra_http_headers({'X-KhietLabs-Check':'22'})
        page.set_default_timeout(10000)
        page.on('pageerror',lambda err:errors.append(type(err).__name__))
        page.on('dialog',lambda d:d.accept())
        def intercept(r):
            request=r.request
            path=request.url[len(origin):]
            if request.method!='GET' or not request.url.startswith(origin+'/') or path not in files:
                errors.append('unexpected_request')
                return r.abort()
            calls.append(path)
            if remote:return r.continue_()
            name=files[path]
            r.fulfill(path=folder/name,content_type=kinds[name.split('.')[-1]],headers={'Content-Security-Policy':csp} if path==route else {})
        page.route('**/*',intercept)
        for w in ([1440,390] if remote else [1440,1024,900,880,768,390,360,320]):
            page.set_viewport_size(dict(width=w,height=960 if w>=768 else 860))
            r=page.goto(origin+route)
            assert r.status==200 and r.headers['content-security-policy']==csp
            page.wait_for_selector('.event')
            assert not page.is_visible('#plain') and page.is_visible('a.jump[href="#paper"]')==(w<=880)
            assert page.locator('.event').count()==2 and page.is_enabled('#save')
            assert 'sắp đến hạn' in page.inner_text('#summary')
            if w in (1440,390,320):page.screenshot(path=e/f'{prefix}23-{w}.png')
            measure=lambda:page.evaluate("document.documentElement.scrollWidth-innerWidth")
            layout[w]=[measure()]
            hits=len(calls)
            page.click('[data-mode=soc]')
            assert 'Wazuh' in page.inner_text('#preview')
            page.click('[data-mode=blank]')
            assert page.is_disabled('#save') and page.is_disabled('#copy')
            page.fill('#sender','Người trước')
            page.fill('#receiver','Ca hai')
            for key,value in [('site','HN'),('title','<img src="invalid"> sự cố'),('owner','Ca một'),('due','2024-03-01T23:55'),('note','Kiểm tra lại lúc 0 giờ')]:
                page.fill('[data-key='+key+']',value)
            assert page.is_enabled('#save') and 'đã đến hạn' in page.inner_text('#summary')
            assert page.locator('#preview img').count()==0
            page.click('[data-mode=noc]')
            page.click('#cancel')
            assert 'Ca một' in page.inner_text('#preview')
            with page.expect_download() as event:page.click('#save')
            saved=event.value.path().read_text('utf-8-sig')
            assert 'Ca một' in saved and '01/03/2024 23:55 ICT' in saved and 'Wazuh' not in saved
            layout[w].append(measure())
            if w==1440:
                with page.expect_download() as down:page.click('#store23')
                draft=json.loads(down.value.path().read_text('utf8'))
                draft['rows'].append({**draft['rows'][0],'level':'P1','title':'Khẩn'})
                draft['rows'][0]['level']='P3'
                def load(data):
                    page.set_input_files('#import23',dict(name='ca.json',mimeType='application/json',buffer=json.dumps(data).encode()))
                load({**draft,'rows':draft['rows']*7})
                page.wait_for_selector('#info23:text-is("Tệp không hợp lệ. Cần bản nháp KhietLabs tối đa 64 KB và 12 sự cố.")')
                assert page.locator('.entry').count()==1
                load(draft)
                page.click('#replace')
                assert '5 phút' in page.inner_text('#conflict23')
                assert 'Khẩn' in page.locator('.event').first.inner_text()
                page.select_option('#order23','entry')
                assert 'Khẩn' in page.locator('.event').last.inner_text()
                page.locator('.remove').last.click()
                page.click('#replace')
                page.emulate_media(media='print')
                assert not page.is_visible('.editor') and page.is_visible('#preview')
                if not remote:
                    pdf=page.pdf(format='A4')
                    assert pdf.startswith(b'%PDF')
                page.emulate_media(media='screen')
                for _ in range(11):page.click('#add')
                assert page.locator('.entry').count()==12 and page.is_disabled('#add')
                page.locator('.remove').last.click()
                page.click('#replace')
                assert page.locator('.entry').count()==11 and page.is_enabled('#add')
            assert max(layout[w])==0 and hits==len(calls),(w,layout,errors)
            assert page.evaluate('localStorage.length+sessionStorage.length')==0
            page.click('[data-mode=noc]')
            page.click('#replace')
            print(w,layout[w],flush=True)
        ui.close()
    assert not errors,errors
    proof=dict(ok=True,public=remote,layout=layout,extra_requests_after_typing=0,errors=errors,requests='GET',max_items=12,
       hashes={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in files.values()})
    (e/(prefix+'23.json')).write_text(json.dumps(proof,indent=2))
if __name__=='__main__':check('--remote' in sys.argv)
