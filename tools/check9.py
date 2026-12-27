"""End-to-end dry run on isolated stores. No real accounts, keys, or customer data."""
from look import *
from playwright.sync_api import expect
import secrets,base64,re,urllib.request,hashlib
from datetime import datetime,timezone,timedelta
sys.path.insert(0,str(p))
from shiftops import factors,business
from shiftops.demo import make_receipt
from measure import dataset
portable='--portable' in sys.argv
root=s/'review9'/'KhietLabs Shift Review' if portable else p
grant=root/'organization.json' if portable else e/'organization.json'
exe=root/'runtime/python.exe' if portable else sys.executable
out=s/('accept-'+str(time.time_ns()))
out.mkdir()
pwd=secrets.token_urlsafe(21)
phrase=secrets.token_urlsafe(29)
evidence={'portable':portable,'flow':[],'layout':{},'errors':[]}
def done(label):
    evidence['flow'].append(label)
    print(label,flush=True)
def boot(path):
    return start(None,[exe,'-B','-m','shiftops.server','--no-browser','--business',grant,'--store',path/'business.db'],root)[:2]
def layout(a,k):
    for w,h in [(1440,900),(1366,768),(1152,680),(920,780),(800,735),(390,844),(360,780)]:
        a.set_viewport_size(dict(width=w,height=h))
        a.mouse.move(1,1)
        a.wait_for_timeout(120)
        r=a.evaluate("""()=>[...document.querySelectorAll('html,body,.entry9,.intro9>div,.sign9,.office9,.header9,.auth9,.links9,.auth9 label,.auth9 button,.home9,.stats9,.stats9 button,.row9,.log9,.state9,.pair9,.cols9,.opsContent,.opsNav,.empty9,.admin10,.billing10,.session10,.links9 button,dialog[open]')].filter(x=>x.clientWidth&&(x.scrollWidth>x.clientWidth+2||x.matches('.stats9 button')&&x.clientHeight>182)).map(x=>x.className||x.tagName)""")
        if r:print(k,w,r)
        evidence['layout'][k+str(w)]=r
        if w in [1366,390]:snap(a,k+'-'+str(w))
    a.set_viewport_size(dict(width=1366,height=768))
def run(a,url):
    a.goto((out/'live'/'MO-KHIETLABS.html').as_uri())
    a.wait_for_selector('input[name=confirm]')
    assert 'activate-' not in a.url
    layout(a,'setup9')
    a.fill('input[name=name]','ops-admin')
    a.fill('input[name=password]',pwd)
    a.fill('input[name=confirm]',pwd)
    a.click('#enter9')
    a.wait_for_selector('#seed9',timeout=15000)
    a.click('#seed9')
    seed=a.inner_text('code.secret')
    otp=factors.code(base64.b32decode(seed),int(time.time())//30)
    a.fill('input[name=password]',pwd)
    a.fill('input[name=otp]',otp)
    a.click('#enter9')
    a.click('#done9')
    a.wait_for_selector('#home9')
    done('single-use local setup, mandatory authenticator, no seeded shifts')
    layout(a,'office9')
    a.click('#theme')
    a.click('#language')
    snap(a,'office9-en')
    a.click('#language')
    a.click('#theme')
    a.click('#gnoc9')
    a.wait_for_selector('.off8')
    a.click('#ops-cases')
    a.wait_for_selector('#import7')
    assert not a.locator('.caseLine7').count()
    a.click('#soc9')
    a.wait_for_selector('#upload8')
    layout(a,'empty9')
    a.click('#upload8')
    a.select_option('#file8 select[name=kind]','entra')
    stamp=datetime.now(timezone.utc).replace(microsecond=0)-timedelta(hours=2)
    records=[]
    for i in range(12):
        for j in range(7):
            records.append(dict(id=str(len(records)),userId='alias'+str(i),ipAddress='edge',
                createdDateTime=(stamp+timedelta(minutes=7*i+j)).isoformat(),status=dict(errorCode=int(j!=6))))
    file=out/'export.json'
    file.write_text(json.dumps(dict(value=records)))
    a.set_input_files('#file8 [name=file]',file)
    a.click('#file8 .primary')
    a.click('#save8')
    a.wait_for_selector('#save8',state='hidden')
    a.locator('.event8').first.click()
    a.fill('#decision8 [name=ref]','LAB-900')
    a.click('#decision8 .primary')
    a.wait_for_selector('dialog',state='hidden')
    a.click('#home9')
    expect(a.locator('.stats9 button').nth(1).locator('strong')).to_have_text('11')
    done('isolated test logs, 12 leads -> 1 reviewed -> 11 outstanding')
    a.click('#import9')
    stamp=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z')
    fields=dict(scope='lab',name='test-01',observed=stamp,ticket_time=stamp,event_source='monitor.lab',ticket_source='register.lab',filter_id='handover.v1')
    for k,v in fields.items():a.fill('dialog [name='+k+']',v)
    raw,csv,_=dataset(25)
    receipt=make_receipt(raw,csv,config=fields)
    for k,data in [('source',raw),('register',csv),('receipt',receipt)]:
        file=out/(k+('.csv' if k=='register' else '.json'))
        file.write_bytes(data)
        a.set_input_files('dialog [name='+k+']',file)
    assert not a.locator('[name=replay]').count()
    a.click('dialog button.primary[type=submit]')
    a.wait_for_selector('#raw')
    a.click('#shift')
    assert not a.locator('#demo-security').count()
    a.keyboard.press('Escape')
    a.click('.brand')
    expect(a.locator('.stats9 button').first.locator('strong')).to_have_text('test-01')
    done('import 25 synthetic current-time NOC records, no simulation selector')
    a.click('#gnoc9')
    a.click('#ops-gnoc')
    a.click('#plan')
    a.locator('.editRows input').first.fill('HQ')
    a.click('#saveRoster')
    a.wait_for_selector('.city:has-text("HQ")')
    expect(a.locator('.city')).to_have_count(1)
    a.click('#home9')
    done('business schedule initialized without demonstration stations')
    a.click('#snap9')
    a.wait_for_selector('.state9 [role=status]')
    assert list((out/'live/snapshots').glob('*/*.klo'))
    layout(a,'work9')
    a.click('#admin10')
    a.wait_for_selector('#bill10')
    layout(a,'admin10')
    a.click('#theme')
    a.click('#language')
    snap(a,'admin10-en')
    a.click('#language')
    a.click('#theme')
    a.set_input_files('.billing10 input',dict(name='test.json',mimeType='application/json',buffer=b'{}'))
    a.wait_for_selector('.result10')
    assert not a.locator('.billing10 a').count()
    a.click('#home9')
    done('admin sessions and billing, unsigned upload refused, no checkout')
    a.click('#transfer9')
    snap(a,'backup9')
    a.fill('#export9 [name=password]',phrase)
    a.fill('#export9 [name=verify]',phrase)
    with a.expect_download() as packet:a.click('#export9 .primary')
    path=out/'transfer.klb'
    packet.value.save_as(path)
    a.click('#exit9')
    a.wait_for_selector('input[name=name]')
    layout(a,'login9')
    done('verified snapshot, portable encrypted backup and logout')
    return seed,path
with sync_playwright() as pw:
    b=browser(pw)
    pr,url=boot(out/'live')
    a=b.new_page(viewport=dict(width=1366,height=768),reduced_motion='reduce')
    a.set_default_timeout(9000)
    a.on('pageerror',lambda x:evidence['errors'].append(type(x).__name__))
    try:
        seed,path=run(a,url)
        pr.terminate();pr.wait()
        target=out/'restored'
        business.restore(path,target,business.entitlement(grant),phrase)
        pr,url=boot(target)
        a.goto(url)
        a.fill('input[name=name]','ops-admin')
        a.fill('input[name=password]',pwd)
        a.fill('input[name=otp]',factors.code(base64.b32decode(seed),int(time.time())//30+1))
        a.click('#enter9')
        a.wait_for_selector('#home9')
        expect(a.locator('.stats9 button').first.locator('strong')).to_have_text('test-01')
        expect(a.locator('.stats9 button').nth(1).locator('strong')).to_have_text('11')
        a.click('#soc9')
        a.wait_for_selector('button.event8')
        a.locator('.event8').first.click()
        expect(a.locator('dialog .ok')).to_contain_text('LAB-900')
        done('new directory restored shifts, users, MFA, review and ticket')
        assert not any(evidence['layout'].values()) and not evidence['errors']
    except Exception:
        print('stage',len(evidence['flow']),'alerts',a.locator('[role=alert]').count(), 'js',evidence['errors'])
        raise
    finally:
        pr.terminate();pr.wait()
        b.close()
        (e/('check9-portable.json' if portable else 'check9.json')).write_text(json.dumps(evidence,indent=2))
