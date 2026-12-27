"""Real browser test against an isolated, disposable P5 database. Public sample optional."""
from look import *
from playwright.sync_api import expect
import base64,secrets,hashlib,hmac,struct
portable='--portable' in sys.argv
root=s/'Thử gói sạch'/'KhietLabs Shift Review' if portable else p
pr,url,_=start(None,[root/'runtime/python.exe' if portable else sys.executable,'-B','-m','shiftops.server','--no-browser','--store',s/('rehearse-'+str(time.time_ns())+'.db')],root)
results=dict(layout={},errors=[],checks=[],portable=portable)
def mark(v):
    results['checks'].append(v)
    print(v,flush=True)
def measure(key,w,h):
    a.set_viewport_size(dict(width=w,height=h))
    a.wait_for_timeout(280)
    data=a.evaluate("""()=>({wide:document.documentElement.scrollWidth-innerWidth,
       overflow:[...document.querySelectorAll('.analysis,.case,.stage,.stage>.bar,.lead,header,.sheet,.analyticsGrid,.qualityPanel,.trendPanel,.modal,.desk')].filter(el=>el.clientWidth&&el.scrollWidth>el.clientWidth+2).map(el=>el.className||el.tagName),
       wrapped:[...document.querySelectorAll('.plot .rule time')].some(el=>el.clientHeight>23),
       cta:document.querySelector('#investigate')?.getBoundingClientRect().bottom})""")
    results['layout'][key]=data
    a.mouse.move(1,1)
    snap(a,key)
    if data['overflow'] or data['wide'] or data['wrapped']:print('LAYOUT',key,data)
def click(k):a.locator(k).first.click()
def fill(k,v):a.fill(k,v)
def esc():a.keyboard.press('Escape')
def load(file,kind):
    a.locator('input[accept=".'+kind+'"]').first.set_input_files(file)
def content(name,mime,data):
    return dict(name=name,mimeType=mime,buffer=data.encode())
def launch():
    a.goto(url)
    a.wait_for_selector('#eid')
    a.evaluate('document.fonts.ready')
    for w,h in [(1366,768),(1536,864),(1920,960)]:
        measure('ops-'+str(w),w,h)
    click('#row-117');expect(a.locator('#eid')).to_have_text('#117')
    for w,h in [(1908,915),(1526,732),(1366,768),(1152,720),(1024,768),(880,700),(801,620),(390,844),(360,800)]:
        measure('ticket-'+str(w),w,h)
    a.set_viewport_size(dict(width=1440,height=900))
    click('#gapOnly');expect(a.locator('#filter')).to_have_value('gaps')
    click('#gapOnly');expect(a.locator('#filter')).to_have_value('')
    click('#analytics')
    a.wait_for_selector('.histBars button')
    expect(a.locator('.histBars button')).to_have_count(48)
    assert '338' in a.inner_text('.analyticsStats')
    for w,h in [(1440,900),(1366,768),(1093,614),(801,680),(390,844),(360,780)]:
        measure('trends-'+str(w),w,h)
    a.set_viewport_size(dict(width=1440,height=900))
    a.select_option('.trendPanel select','updates')
    a.locator('.trendPanel .switch5 button').first.click()
    expect(a.locator('.histBars button')).to_have_count(7)
    click('#theme');click('#language')
    snap(a,'light-en')
    click('#language');click('#theme')
    mark('real aggregate, shift filters, range selection, language and themes')
    if len(sys.argv)>1 and '--archive' in sys.argv:
        f=Path(sys.argv[sys.argv.index('--archive')+1])
        load(f,'json')
        a.wait_for_selector('.openArchive')
        a.locator('.cutline:has(.warn) .openArchive').first.click()
        a.wait_for_selector('#raw')
        a.wait_for_function("()=>document.querySelector('#coverage')?.innerText.includes('1/2')")
        assert 'SP' in a.inner_text('#eid')
        snap(a,'archive-review')
        click('#handoff')
        assert '1/2' in a.inner_text('dialog')
        snap(a,'archive-blocked')
        esc()
        mark('source file, anonymized frame, single source gate')
    click('#analytics');a.wait_for_selector('#openStudy')
    click('#openStudy')
    header=(p/'examples/pilot.csv').read_text().strip()
    csv=header+'\nx1,1,n1,wan,20,5,14,2,3,1,0,0,\nx1,2,n1,wan,20,5,10,1,1,1,0,0,\n'
    load(content('pilot.csv','text/csv',csv),'csv')
    a.wait_for_selector('.pilottable')
    assert '4' in a.inner_text('.pilot5 h2:last-of-type')
    mark('matched pilot with synthetic observations')
    click('#room')
    click('.nav-import')
    for name,val in [('org','lab'),('name','local-check'),('scope','lab'),('observed','2026-12-14T14:00:00Z'),('ticket_time','2026-12-14T14:00:00Z')]:
        fill('dialog [name='+name+']',val)
    a.select_option('#ticketFormat','jira')
    source=dict(jsonrpc='2.0',result=[dict(eventid='311',r_eventid='0')])
    jira=dict(issues=[dict(id='55',key='NOC-88',fields=dict(status=dict(statusCategory=dict(key='new')),assignee=dict(accountId='op-c'),updated='2026-12-14T13:40:00.000+0000',customfield_10101='311',customfield_10102='2026-12-14T14:30:00Z'))],isLast=True)
    for name,obj in [('source',source),('register',jira)]:a.locator('[name='+name+']').set_input_files(content(name+'.json','application/json',json.dumps(obj)))
    a.check('dialog [type=checkbox]')
    fill('dialog [name=replay]','2026-12-14T14:00:00Z')
    click('#inspectInput')
    a.wait_for_selector('#inspectResult')
    snap(a,'preview-jira')
    click('dialog .primary')
    expect(a.locator('#eid')).to_have_text('#311')
    assert 'NOC-88' in a.inner_text('.sheet')
    mark('Jira Cloud native JSON plus Zabbix, preview then ingest')
    click('#team');click('#newTeam')
    pwd=secrets.token_urlsafe(28)
    for k,v in [('name','operator'),('team','local-team'),('password',pwd)]:fill('#access [name='+k+']',v)
    click('#access .primary')
    expect(a.locator('#team')).to_contain_text('operator',timeout=10000)
    click('#team')
    click('#securityFactor summary')
    click('#beginOtp')
    seed=a.inner_text('.secret')
    def fresh(step):
        h=hmac.new(base64.b32decode(seed),struct.pack('>Q',step),hashlib.sha1).digest()
        i=h[-1]&15
        return '%06d'%((struct.unpack('>I',h[i:i+4])[0]&0x7fffffff)%1000000)
    fill('#factor [name=password]',pwd)
    step=int(time.time())//30
    fill('#factor [name=otp]',fresh(step-1));click('#factor button')
    a.wait_for_selector('#securityFactor .link')
    click('#securityFactor .link')
    click('#logout');a.wait_for_selector('#team:not(:has(span))')
    click('#team')
    for k,v in [('name','operator'),('team','local-team'),('password',pwd)]:fill('#access [name='+k+']',v)
    click('#access .primary')
    a.wait_for_selector('#access .error')
    fill('#access [name=otp]',fresh(int(time.time())//30))
    click('#access .primary')
    expect(a.locator('#team')).to_contain_text('operator',timeout=10000)
    click('#team')
    a.wait_for_selector('dialog .log .ok')
    snap(a,'account-secured')
    mark('MFA enrollment, login blocked without OTP, real time-code login')
    esc()
    sys.path.insert(0,str(root))
    from shiftops import capture
    profile=json.loads((root/'examples/sources.json').read_bytes())
    profile['team']='local-team'
    def transport(kind,q):
        if kind=='jira':return jira
        return dict(source,id=q['id'],result=source['result'] if q['id']==1 else [])
    protected,count=capture.seal(capture.collect(profile,transport))
    assert count==1
    click('.nav-import')
    fill('dialog [name=name]','shift-sealed')
    a.select_option('#captureMode','sealed')
    a.locator('[name=sealed]').set_input_files(dict(name='read.klc',mimeType='application/octet-stream',buffer=protected))
    click('#inspectInput')
    a.wait_for_selector('#inspectResult')
    assert a.inner_text('#inspectResult').count('Thiếu biên nhận')==2
    snap(a,'capture-team')
    click('dialog .primary')
    expect(a.locator('#eid')).to_have_text('#311')
    mark('synthetic upstream pages, DPAPI capture, team preview and import with two missing receipt flags')
with sync_playwright() as pw:
    try:
        b=browser(pw)
        a=b.new_page(viewport=dict(width=1440,height=900),reduced_motion='reduce')
        a.set_default_timeout(4800)
        a.on('pageerror',lambda x:results['errors'].append(str(x)))
        launch()
        assert not results['errors']
        assert all(not row['overflow'] and not row['wide'] and not row['wrapped'] for row in results['layout'].values())
        b.close()
    finally:
        pr.terminate();pr.wait()
        (e/('portable5.json' if portable else 'e2e5.json')).write_text(json.dumps(results,indent=2))
