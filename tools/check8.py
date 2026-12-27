"""Desktop and mobile checks for P8. Use scratch vaults and test data only."""
from look import *
from playwright.sync_api import expect
import secrets,base64
sys.path.insert(0,str(p))
from shiftops import factors,continuity
portable='--portable' in sys.argv
root=s/'Thử gói sạch'/'KhietLabs Shift Review' if portable else p
result={'layout':{},'errors':[],'flow':[],'portable':portable}
def layout(a,k):
    for w,h in [(1366,768),(1536,864),(1152,670),(980,720),(800,740),(390,844),(360,780)]:
        a.set_viewport_size(dict(width=w,height=h))
        a.mouse.move(1,1)
        a.evaluate('document.fonts.ready')
        a.wait_for_timeout(170)
        r=a.evaluate("""()=>({page:document.documentElement.scrollWidth-innerWidth,overflow:[...document.querySelectorAll('.grid8,.signal8,.fleet8,.head8,.hist8,.panel8,.event8,.node8,.change8,.summary8,.bar.line,.ops6,.opsContent,.opsNav,.desk7,.caseLine7,.week7,.weekRow7,.tabs7,.key7,.schedRow,.opsToolbar,.find7,.caseDetail7,.modal,.fields7,.opsTitle,.app>header')].filter(v=>v.clientWidth>0&&v.scrollWidth>v.clientWidth+2).map(v=>v.className)})""")
        if r['page'] or r['overflow']:print(k,w,r)
        result['layout'][k+str(w)]=r
        if w in (390,1366,1536):snap(a,k+'-'+str(w))
    a.set_viewport_size(dict(width=1366,height=780))
def check(name):
    result['flow'].append(name)
    print(name,flush=True)

def run(a):
    a.goto(url+'/#fleet')
    expect(a.locator('button.node8 .online')).to_have_count(3,timeout=16000)
    a.click('#edit8')
    a.check('input[value=readonly]')
    snap(a,'change8')
    a.click('#apply8')
    expect(a.locator('button.node8').first).to_contain_text('Đã nhận · v2',timeout=15000)
    a.locator('button.node8').nth(1).click()
    expect(a.locator('.panel8 h2')).to_have_text('TYO')
    layout(a,'fleet')
    a.click('#language');a.click('#theme')
    snap(a,'fleet-en')
    check('3 TLS clients, policy v2 acknowledged, site details, English')
    a.click('#ops-signals')
    a.wait_for_selector('.hist8')
    snap(a,'signals-en')
    a.click('#theme');a.click('#language')
    layout(a,'signals')
    a.keyboard.press('Control+k')
    assert a.evaluate("document.activeElement.matches('.alias8')")
    a.keyboard.type('A0001')
    expect(a.locator('.event8')).to_have_count(1)
    a.click('.event8')
    snap(a,'evidence8')
    a.keyboard.press('Escape')
    a.fill('.alias8','')
    a.locator('.hist8 button').first.click()
    a.click('.summary8 button:last-child')
    check('search, evidence and histogram navigation')
    a.click('#team');a.click('#newTeam')
    pwd=secrets.token_urlsafe(23)
    for k,v in [('team','lab'),('name','lead-a'),('password',pwd)]:
        a.fill('#access [name='+k+']',v)
    a.click('#access .primary')
    expect(a.locator('#team')).to_contain_text('lead-a',timeout=15000)
    a.goto(url+'/#signals')
    if not a.locator('#upload8').count():
        a.click('#gnoc');a.click('#ops-signals')
    a.click('#upload8')
    a.select_option('#file8 select[name=kind]','entra')
    records=[dict(id=str(i),userId='A',ipAddress='test',createdDateTime=f'2026-01-01T00:0{i}:00Z',status=dict(errorCode=int(i!=5))) for i in range(6)]
    f=s/('entra-'+str(time.time_ns())+'.json')
    f.write_text(json.dumps(dict(value=records)))
    a.set_input_files('#file8 [name=file]',f)
    a.click('#file8 .primary')
    a.click('#save8')
    a.wait_for_selector('#save8',state='hidden')
    expect(a.locator('.event8')).to_have_count(1)
    a.click('.event8')
    a.fill('#decision8 [name=ref]','OPS-456')
    snap(a,'review8')
    a.click('#decision8 .primary')
    a.wait_for_selector('dialog',state='hidden')
    a.click('#signalRuns')
    a.click('dialog .choice')
    a.wait_for_selector('dialog',state='hidden')
    a.click('.event8')
    expect(a.locator('dialog .ok')).to_contain_text('OPS-456')
    expect(a.locator('#decision8')).to_have_count(0)
    check('team import, encrypted summary, review, ticket, readback')
    assert not result['errors']
    assert all(not r['page'] and not r['overflow'] for r in result['layout'].values())
with sync_playwright() as pw:
    b=browser(pw)
    pr,url,_=start(None,[root/'runtime/python.exe' if portable else sys.executable,'-B','-m','shiftops.server','--no-browser','--lab-network','--store',s/('p8-'+str(time.time_ns()))/'exercise.db'],root)
    a=b.new_page(viewport=dict(width=1366,height=780),reduced_motion='reduce')
    a.on('pageerror',lambda x:result['errors'].append(str(x)[:120]))
    a.set_default_timeout(9500)
    try:run(a)
    except Exception:
        print(a.locator('[role=alert]').all_inner_texts()[:1],flush=True)
        raise
    finally:
        b.close()
        pr.terminate();pr.wait()
        (e/('check8-portable.json' if portable else 'check8.json')).write_text(json.dumps(result,indent=2))
