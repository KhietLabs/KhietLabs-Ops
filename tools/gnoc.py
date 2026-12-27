"""Two local, isolated Windows installations exchange a briefing without a network share."""
from look import *
from playwright.sync_api import expect
import secrets
portable='--portable' in sys.argv
root=s/'Thử gói sạch'/'KhietLabs Shift Review' if portable else p
apps=[]
result=dict(portable=portable,layout={},checks=[],errors=[])
def check(k):
    result['checks'].append(k)
    print(k,flush=True)
def create():
    db=s/('station-'+str(time.time_ns())+'.db')
    pr,u,_=start(None,[root/'runtime/python.exe' if portable else sys.executable,'-B','-m','shiftops.server','--no-browser','--store',db],root)
    apps.append(pr)
    a=b.new_page(viewport=dict(width=1366,height=780),reduced_motion='reduce')
    a.on('pageerror',lambda error:result['errors'].append(str(error)[:140]))
    a.set_default_timeout(9500)
    a.goto(u)
    a.wait_for_selector('#eid')
    return a
def layout(a,k):
    for w,h in [(1366,768),(1536,864),(1093,650),(800,720),(390,850),(360,760)]:
        a.set_viewport_size(dict(width=w,height=h))
        a.mouse.move(2,1)
        a.evaluate('document.fonts.ready')
        a.wait_for_timeout(140)
        verdict=a.evaluate("""()=>({page:document.documentElement.scrollWidth-innerWidth, clipped:[...document.querySelectorAll('.bar.line,.opsContent,.ops6,.opsNumbers,.scheduleBox,.schedRow,.workGrid,.opsNav,.pair6,.mail6,.relayActions,.app>header')].filter(el=>el.clientWidth&&el.scrollWidth>el.clientWidth+2).map(el=>el.className)})""")
        if verdict['clipped'] or verdict['page']:print(k,w,verdict,flush=True)
        result['layout'][k+str(w)]=verdict
        if w in (1366,390,1536):snap(a,k+'-'+str(w))
    a.set_viewport_size(dict(width=1366,height=780))
def enroll(a,name):
    a.click('#team');a.click('#newTeam')
    for k,v in [('team','noc-'+name.lower()),('name','shift-lead'),('password',secrets.token_urlsafe(22))]:
        a.fill('#access [name='+k+']',v)
    a.click('#access .primary')
    expect(a.locator('#team')).to_contain_text('shift-lead',timeout=15000)
    a.click('#gnoc')
    a.click('#ops-relay')
    a.fill('#stationForm input',name)
    a.click('#stationForm button')
    a.click('#peerAdmin')
    pub=a.inner_text('.pub6')
    assert len(pub)==64
    return pub
def pair(a,peer,pub):
    a.fill('#trustForm [name=site]',peer)
    a.fill('#trustForm [name=pub]',pub)
    a.click('#trustForm button')
    a.wait_for_selector('.setupStation summary')
    a.click('#peerAdmin')
    expect(a.locator('#issuePacket')).to_be_enabled()
def take(a,button):
    with a.expect_download() as dl:a.click(button)
    return dict(name='demo.klh',mimeType='application/octet-stream',buffer=dl.value.path().read_bytes())
def receive(a,packet):a.locator('input[accept=".klh"]').set_input_files(packet)
def run():
    global a
    a=create()
    a.click('#gnoc')
    a.wait_for_selector('.schedRow')
    layout(a,'gnoc')
    a.click('button[aria-label="+1h"]')
    a.wait_for_selector('.opsMeta:has-text("15:00")')
    a.click('#plan')
    a.locator('.editRows input').nth(1).fill('Asia/Singapore')
    a.click('#saveRoster')
    a.wait_for_selector('.city:has-text("Singapore")')
    a.reload()
    a.wait_for_selector('.city:has-text("Singapore")')
    check('rota persists local IANA zone, navigate by UTC')
    a.click('#ops-tickets')
    a.wait_for_selector('.bars6')
    assert '141.712' in a.inner_text('.opsNumbers')
    layout(a,'tickets')
    a.locator('.workGrid select').last.select_option('21')
    expect(a.locator('.bars6 button')).to_have_count(21)
    a.locator('.workGrid select').first.select_option('urgent')
    a.locator('.bars6 button').nth(3).click()
    a.click('#theme');snap(a,'queue-light')
    a.click('#theme')
    if '--zip' in sys.argv:
        a.locator('input[accept=".csv,.zip"]').set_input_files(Path(sys.argv[sys.argv.index('--zip')+1]))
        a.wait_for_selector('.opsMeta:has-text("CSV")',timeout=55000)
        a.wait_for_selector('.bars6',timeout=10000)
        assert '24.918' in a.inner_text('.opsNumbers')
        check('real archived ServiceNow log, 141712 rows and 24918 cases')
    a.click('#ops-triage');a.click('#lab6')
    expect(a.locator('.pair6')).to_have_count(3)
    layout(a,'soc-links')
    a.locator('.pair6').first.locator('.opsToolbar button').first.click()
    a.wait_for_selector('.pair6:has-text("demo")')
    a.reload()
    a.wait_for_selector('.pair6:has-text("Tách biệt") b:has-text("Tách biệt")')
    a.locator('.pair6 .link').first.click()
    a.wait_for_selector('#eid:has-text("AUTH")')
    check('SOC sample, manual conclusion persists and opens source records')
    c=create()
    x=enroll(a,'HAN')
    y=enroll(c,'TYO')
    pair(a,'TYO',y)
    pair(c,'HAN',x)
    packet=take(a,'#issuePacket')
    assert b'shift-lead' not in packet['buffer'] and b'desk-a' not in packet['buffer']
    receive(c,packet)
    c.wait_for_selector('#returnReceipt')
    snap(c,'receiving')
    receive(c,packet);c.wait_for_selector('[role=alert]:has-text("replayed")')
    reply=take(c,'#returnReceipt')
    receive(a,reply)
    a.wait_for_selector('#ack6')
    layout(a,'signed')
    check('two processes, two vaults, encrypted briefing, duplicate blocked, signed return receipt')
    assert not result['errors']
    assert all(not v['page'] and not v['clipped'] for v in result['layout'].values())
with sync_playwright() as pw:
    b=browser(pw)
    try:run()
    except Exception:
        if 'a' in globals():snap(a,'failed-ops')
        raise
    finally:
        b.close()
        for pr in apps:pr.terminate();pr.wait()
        (e/('relay-portable.json' if portable else 'relay.json')).write_text(json.dumps(result,indent=2))
