from look import *
import statistics,sqlite3
from playwright.sync_api import expect
filename=s/('web'+str(time.time_ns())+'.db')
data={'errors':[],'console':[],'views':{},'passed':[],'external':[]}
def mark(name):
    print('OK',name,flush=True)
    data['passed'].append(name)
    (e/'browser.json').write_text(json.dumps(data,indent=2))
def wait(selector):
    page.locator(selector).first.wait_for()
def click(selector):
    page.locator(selector).first.click()
def close():page.keyboard.press("Escape")
def pick(name):
    click('#shift');click('#demo-'+name)
    page.locator('dialog').wait_for(state='hidden')
    wait('#raw')
def see(slug):
    snap(page,slug)
    d=stats(page); data['views'][slug]=d
    print(slug,d,flush=True)
def go():
    page.on('pageerror',lambda err:data['errors'].append(str(err)[:120]))
    page.on('console',lambda x:data['console'].append(x.text[:130]) if x.type=='error' else None)
    page.on('request',lambda r:data['external'].append(r.url.split('/')[2]) if not r.url.startswith(u+'/') else None)
    page.set_default_timeout(7000)
    page.goto(u)
    wait('#raw')
    page.evaluate("document.fonts.ready")
def upload(folder,name,missing=False):
    click('#import')
    for k,v in dict(scope='lab',name=name,observed=at,ticket_time=at,event_source='monitor.lab',ticket_source='register.lab',filter_id='handover.v1').items():
        page.fill('dialog [name='+k+']',v)
    files=dict(source='events.json',register='tickets.csv')
    if not missing:files['receipt']='receipt.json'
    for k,v in files.items():page.locator('dialog [name='+k+']').set_input_files(folder/v)
    click('dialog [type=checkbox]');page.fill('dialog [name=replay]',at)
    startUpload=time.perf_counter()
    click('dialog button[type=submit]')
    page.locator('dialog').wait_for(state='hidden',timeout=30000)
    wait('#raw')
    return round((time.perf_counter()-startUpload)*1000,1)
def export(label,lang='vi'):
    click('#export')
    page.select_option('.export select',lang)
    for fmt in ['md','pdf']:
        with page.expect_download(timeout=13000) as dl: click('#export-'+fmt)
        dl.value.save_as(e/(label+'.'+fmt))
    close()
at='2026-12-14T14:00:00Z'
with sync_playwright() as pw:
    b=browser(pw)
    data['chromium']=b.version
    page=b.new_page(viewport={'width':1440,'height':900})
    proc,u,t=start(filename)
    try:
        go()
        data['startup_ms']=round(1000*(time.perf_counter()-t),2)
        expect(page.locator('.eyebrow .mono')).to_have_text('#106')
        for w,h,slug in [(1440,900,'final'),(1366,768,'short'),(1920,1080,'desktop'),(2560,1080,'wide'),(390,844,'mobile')]:
            page.set_viewport_size(dict(width=w,height=h));see(slug)
        click('#row-106');see('detail');close()
        expect(page.locator('#row-106')).to_be_focused()
        page.set_viewport_size(dict(width=1440,height=900))
        page.keyboard.press('ArrowDown')
        expect(page.locator('.eyebrow .mono')).to_have_text('#117')
        page.keyboard.press('Enter')
        click('#raw');wait('dialog pre')
        assert 'desk-b' in page.inner_text('dialog pre')
        close();expect(page.locator('#raw')).to_be_focused()
        page.keyboard.press('ArrowUp');expect(page.locator('.eyebrow .mono')).to_have_text('#106')
        page.keyboard.press('Control+k');expect(page.locator('input[type=search]')).to_be_focused()
        page.keyboard.type('no-such-key');wait('.queue .blank')
        close();wait('#row-106')
        page.fill('input[type=search]','108');wait('#row-108')
        expect(page.locator('.lead')).to_contain_text('107')
        page.fill('input[type=search]','')
        page.select_option('#filter','open')
        click('#row-106');wait('#raw')
        click('#theme');click('#language');see('dark')
        click('#language');click('#theme')
        mark('layouts, keyboard, focus, search, evidence #117 and parent #108')
        page.close()
        page=b.new_page(viewport=dict(width=1152,height=720),device_scale_factor=1.25,reduced_motion='reduce')
        go();see('zoom');assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
        page.close()
        page=b.new_page(viewport=dict(width=1440,height=900))
        go()
        click('#coverage');wait('dialog pre');close()
        pick('soc');see('soc')
        click('#handoff');click('#next'); wait('#raw')
        click('#handoff');assert page.is_disabled('#accept'); close()
        export('soc-draft','en')
        mark('SOC draft remains gated, EN MD PDF')
        data['incomplete_ms']=upload(p/'shiftops/fixtures','draft',True)
        wait('.gap')
        assert page.is_disabled('.decision option[value=resolved]')
        click('#handoff');click('#next');wait('#raw')
        click('#handoff');assert page.is_disabled('#accept');close()
        export('draft')
        mark('receipt missing, draft export, acknowledgement blocked')
        data['import_10000_ms']=upload(s/'10000','lab-10000')
        assert page.locator('.queueRow').count()==40
        assert '10000' in page.inner_text('.pager')
        click('.pager [data-page=next]')
        expect(page.locator('.pager')).to_contain_text('41–80')
        times=page.evaluate("""async()=>{let nums=[]; for(let r of Array.from(document.querySelectorAll('.queueRow')).slice(1,22)){
          const start=performance.now();r.click();
          while(document.querySelector('.eyebrow .mono')?.innerText!=='#'+r.id.slice(4)){
            if(performance.now()-start>2500)throw Error('detail timeout');await new Promise(requestAnimationFrame)}
          await new Promise(requestAnimationFrame);nums.push(+(performance.now()-start).toFixed(2))}return nums}""")
        data['row_ms']={'median':statistics.median(times),'samples':times}
        data['second_import_ms']=upload(s/'10000','lab-10000')
        with sqlite3.connect(filename) as con:assert con.execute("select count(*) from shift where name='lab-10000'").fetchone()[0]==1
        mark('10k import and duplicate, fetch second page, select rows')
        pick('noc')
        count=page.locator('.queueRow').count()
        assert count==11,count
        t0=time.perf_counter()
        for k in range(count):
            r=page.locator('.queueRow').nth(k)
            eid=r.get_attribute('id').split('-')[1]
            if k:r.click()
            expect(page.locator('.eyebrow .mono')).to_have_text('#'+eid)
            page.fill('.decision [name=owner]','ops-2')
            page.fill('.decision textarea','Đối chiếu phiếu '+eid+' và xác minh với đầu mối ca sau.')
            click('#save');wait('.decision .tag')
        data['automation_save_11_s']=round(time.perf_counter()-t0,2)
        expect(page.locator('footer')).to_contain_text('0 việc')
        click('#handoff');click('#next');wait('#raw');click('#handoff')
        page.fill('dialog [name=owner]','lead-2');click('#accept')
        expect(page.locator('#handoff')).to_contain_text('Đã nhận')
        mark('11 decisions + next + accept')
        page.close();proc.terminate();proc.wait()
        proc,u,t=start(filename)
        page=b.new_page(viewport=dict(width=1440,height=900))
        go()
        expect(page.locator('#handoff')).to_contain_text('Đã nhận')
        expect(page.locator('.decision textarea')).to_have_value('Đối chiếu phiếu 106 và xác minh với đầu mối ca sau.')
        assert page.is_disabled('.decision textarea')
        see('accepted')
        click('.footerNote button')
        assert 'ops-2' in page.inner_text('dialog')
        close()
        export('report-vi')
        export('report-en','en')
        assert 'ops-2' not in (e/'report-vi.md').read_text(encoding='utf8')
        mark('process restart, history, locked shift and redacted MD PDF VI EN')
        print(data['errors'],data['console'],data['external'])
        assert not data['errors'] and not data['external'] and not data['console']
        mark('browser passed')
    finally:
        b.close()
        proc.terminate();proc.wait()
        (e/'browser.json').write_text(json.dumps(data,indent=2))
