from look import *
sys.path.insert(0,str(p))
from shiftops.demo import make_receipt,CONFIG,AT
from shiftops.store import Store
from shiftops.inputs import COLUMNS
from playwright.sync_api import expect
results={'errors':[],'widths':{}}
lab=s/('extra'+str(time.time_ns())+'.db')
store=Store(lab)
eid='9'*96
events=json.dumps(dict(jsonrpc='2.0',result=[dict(eventid=eid,r_eventid='0')])).encode()
tickets=(','.join(COLUMNS)+'\nlab,'+eid+','+'a'*96+',open,'+'b'*96+',2026-12-14T13:20:00Z\n').encode()
store.ingest('c'*96,'import',[events,tickets,make_receipt(events,tickets),None],CONFIG)
root=s/'Thử gói sạch'/'KhietLabs Shift Review'
proc,u,_=start(None,[root/'runtime/python.exe','-B','-m','shiftops.server','--no-browser','--store',lab],root)
try:
    with sync_playwright() as pw:
        b=browser(pw)
        page=b.new_page(viewport=dict(width=1440,height=900))
        page.set_default_timeout(6500)
        page.on('pageerror',lambda err:results['errors'].append(str(err)[:120]))
        page.on('console',lambda x:results['errors'].append(x.text[:160]) if x.type=='error' else None)
        page.goto(u)
        page.wait_for_selector('#raw')
        for w,h in [(1440,900),(1366,768),(1920,1080),(2560,1080),(390,844)]:
            page.set_viewport_size(dict(width=w,height=h))
            if page.locator('.queueRow').first.is_visible():page.locator('.queueRow').first.click()
            page.wait_for_timeout(250)
            results['widths'][w]=stats(page)
        page.set_viewport_size(dict(width=1440,height=900))
        page.click('#shift');page.click('#demo-noc');page.wait_for_selector('#raw')
        results['themes']=[]
        for i in range(4):
            if i:page.click('#theme' if i%2 else '#language')
            for w,h in [(1440,900),(1366,768),(1920,1080),(2560,1080),(390,844)]:
                page.set_viewport_size(dict(width=w,height=h))
                page.wait_for_timeout(110)
                if w==390:page.locator('.queueRow').first.click()
                r=stats(page)
                results['themes'].append([w,page.evaluate('document.documentElement.lang'),page.evaluate('document.documentElement.dataset.theme'),r['wide'],r['clipped']])
                if w==390:page.keyboard.press('Escape')
        page.set_viewport_size(dict(width=1366,height=768))
        page.locator('.queueRow').last.click()
        page.wait_for_selector('#raw')
        before=page.locator('.queue').evaluate('e=>e.scrollTop')
        page.click('#raw');page.keyboard.press('Escape')
        assert before>0 and before==page.locator('.queue').evaluate('e=>e.scrollTop')
        expect(page.locator('#raw')).to_be_focused()
        results['scroll_retained']=before
        page.click('#import')
        page.fill('dialog input[name=name]','bad')
        page.fill('dialog input[name=scope]','lab')
        page.locator('dialog input[name=source]').set_input_files({'name':'empty.json','mimeType':'application/json','buffer':b''})
        page.click('dialog button[type=submit]')
        expect(page.locator('dialog [role=alert]')).to_contain_text('file_size')
        results['retry']=page.inner_text('dialog button[type=submit]')
        page.keyboard.press('Escape')
        page.goto((e/'index.html').as_uri())
        page.wait_for_selector('#hero')
        page.evaluate("document.fonts.ready")
        snap(page,'gallery')
        for button in page.locator('nav button').all():
            button.click()
            page.evaluate("document.getElementById('hero').decode()")
        for img in page.locator('img').all():
            img.scroll_into_view_if_needed();img.evaluate('el=>el.decode()')
        results['gallery_images']=page.locator('img').count()
        print(results)
        (e/'ui-extra.json').write_text(json.dumps(results,indent=2))
        b.close()
finally:
    proc.terminate();proc.wait()
