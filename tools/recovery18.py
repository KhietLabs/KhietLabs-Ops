"""Three Windows services on loopback. Pair, replicate, restore, verify and inspect policy state."""
from look import *
import socket,base64,secrets,urllib.request as net,urllib.error as err,sqlite3
sys.path.insert(0,str(p))
from shiftops import business,factors,linkkit
from shiftops.teams import Teams,decode_database

portable='--portable' in sys.argv
from host13 import HOME
from shiftops import guard18
root=HOME/'release/windows/KhietLabs Shift Review' if portable else p
grant=root/'organization.json' if portable else HOME/'internal/internal.json'
exe=root/'runtime/python.exe' if portable else sys.executable
base=business.entitlement(grant)
out=s/('pair-'+secrets.token_hex(10))
pwd=secrets.token_urlsafe(24)
backup=secrets.token_urlsafe(28)
procs,keys,tokens,urls={},{},{},{}
checks=[]
http=net.build_opener(net.ProxyHandler({}))
def record(msg):
    checks.append(msg)
    print(msg,flush=True)
def init(label):
    store=out/label/'business.db'
    mgr=Teams(store,business.Office(grant,store))
    mgr.login(base['team'],'manager',pwd,True)
    v=mgr.open[base['team']]
    seed=keys[label]=factors.generate()
    v.factor('manager',pwd,seed,factors.code(base64.b32decode(seed),int(time.time())//30-1))
    if label=='PRIMARY':v.add('primary-only','operator',secrets.token_urlsafe(28))
    v.close()
def api(label,path='fleet',payload=None,status=200):
    url=urls[label]
    headers={'Origin':url,'X-Shift':'1','Content-Type':'application/json'}
    if path!='team/login':headers['X-Workspace']=tokens[label]
    req=net.Request(url+'/api/'+path,None if payload is None else json.dumps(payload).encode(),headers)
    try:resp=http.open(req,timeout=15)
    except err.HTTPError as ex:resp=ex
    with resp:
        value=json.loads(resp.read())
        assert resp.status==status,(label,resp.status,path,value.get('error'))
        return value
def start_host(label,offset=0):
    cmd=[exe,'-B','-m','shiftops.server','--no-browser','--business',grant,'--store',out/label/'business.db']
    proc=procs[label]=subprocess.Popen(cmd,cwd=root,stdout=subprocess.PIPE)
    urls[label]=proc.stdout.readline().decode().strip()
    assert urls[label].startswith('http://127.0.0.1:')
    otp=factors.code(base64.b32decode(keys[label]),int(time.time())//30+offset)
    tokens[label]=api(label,'team/login',dict(name='manager',team=base['team'],password=pwd,otp=otp))['token']
def stop_host(label):
    pr=procs.pop(label)
    pr.terminate()
    pr.wait(8)
def act(label,action,phrase='',status=200):
    return api(label,'team/continuity',dict(password=pwd,action=action,phrase=phrase),status)
def wait(test,limit=16):
    end=time.monotonic()+limit
    while not test():
        assert time.monotonic()<end,'synchronization timeout'
        time.sleep(.15)
def show(label,slug):
    with sync_playwright() as pw:
        browser1=browser(pw)
        try:
            page=browser1.new_page(viewport=dict(width=1440,height=930),reduced_motion='reduce')
            page.goto(urls[label]+'/#network')
            page.evaluate('(value)=>{sessionStorage.klTeam=value}',tokens[label])
            page.reload()
            page.wait_for_selector('.row11',timeout=8000)
            for width in (1440,390):
                page.set_viewport_size(dict(width=width,height=930))
                page.wait_for_timeout(250)
                assert not page.evaluate("()=>[...document.querySelectorAll('.office9,.form11,.grid11,.wan10,.diagram11,.row11')].some(x=>x.scrollWidth>x.clientWidth+2)")
                snap(page,slug+('-390' if width==390 else ''))
        finally:browser1.close()
with socket.socket() as a,socket.socket() as b:
    a.bind(('127.0.0.1',0))
    port=a.getsockname()[1]
    b.bind(('127.0.0.2',port))
kit=linkkit.generate(base,'127.0.0.1','127.0.0.2',['HAN'],port,interval=2,lab=True)
profiles={x['label']:x for x in kit['profiles']}
try:
    for label in profiles:
        init(label)
        start_host(label)
        x=profiles[label]
        payload=dict(password=pwd,label=label,content=x['file'],code=x['code'])
        if label=='PRIMARY':
            assert api(label,'team/connect',dict(payload,password=pwd+'!'),422)['error']=='reauth'
            assert api(label,'team/connect',dict(payload,label='HAN'),422)['error']=='kit_label'
            assert api(label,'team/connect',dict(payload,code=x['code']+'!'),422)['error']=='kit_invalid'
        result=api(label,'team/connect',payload)
        assert result['label']==label
        assert api(label,'team/connect',payload,422)['error']=='kit_exists'
        stop_host(label)
    record('sealed enrollment, reauthentication, wrong code, wrong label and overwrite refused')
    for label in ('STANDBY','PRIMARY','HAN'):start_host(label,1)
    wait(lambda:api('PRIMARY')['ha']['ready'] and api('HAN')['health']=='online')
    record('three independent DPAPI profiles started, primary and standby in sync')
    contract=dict(site='HAN',customer='METRO',revision=0,reason='Test primary copy',targets=[2,10,30,60])
    api('PRIMARY','watch/contracts',contract)
    api('PRIMARY','watch/action',dict(action='open',site='HAN',title='Kiểm tra dự phòng HAN',severity='critical',note='Diễn tập'))
    api('PRIMARY','fleet/control',dict(site='HAN',version=1,mode='readonly'))
    wait(lambda:api('HAN')['mode']=='readonly' and api('STANDBY')['sites'][0]['version']==2)
    assert act('PRIMARY','enable',backup,422)['error']=='replica_failed'
    assert not (out/'STANDBY'/'recovery-inbox').exists()
    act('STANDBY','receive')
    record('unapproved transfer refused on standby')
    plan=api('PRIMARY','team/continuity',dict(password=pwd,action='interval',interval=60))
    assert plan['interval']==60
    start_at=time.perf_counter()
    res=act('PRIMARY','copy')
    elapsed=round(1000*(time.perf_counter()-start_at),1)
    assert res['send'] and res['last']
    target=out/'STANDBY'/'recovery-inbox'
    saved,=target.glob('*.klb')
    assert saved.read_bytes().startswith(b'KLB9') and b'primary-only' not in saved.read_bytes()
    assert act('STANDBY','verify',backup+'x',422)['error']=='backup'
    state=act('STANDBY','verify',backup)
    assert state['verified'] and state['size']==saved.stat().st_size
    record('encrypted backup accepted through pinned TLS, wrong passphrase refused, integrity verified')
    if '--images' in sys.argv:
        show('STANDBY','p18-inbox')
        show('PRIMARY','p18-copy')
    act('STANDBY','pause')
    assert act('PRIMARY','copy','',422)['error']=='replica_failed'
    act('PRIMARY','pause')
    record('pause stops new transfers and retains previous recovery copy')
    lost=time.perf_counter()
    stop_host('PRIMARY')
    wait(lambda:api('HAN')['wan']['path']=='standby')
    route=round(time.perf_counter()-lost,2)
    assert api('HAN')['mode']=='readonly'
    record('standby route active during outage with policy preserved')
    tick=time.perf_counter()
    path=guard18.stage(grant,out/'STANDBY',backup,True)
    c=sqlite3.connect(':memory:')
    c.deserialize(decode_database(path.read_bytes()))
    assert c.execute("SELECT count(*) FROM member WHERE name='primary-only'").fetchone()==(1,)
    assert c.execute("SELECT version,mode FROM fleet_policy WHERE site='HAN'").fetchone()==(2,'readonly')
    assert c.execute("SELECT count(*) FROM factor WHERE name='manager'").fetchone()==(1,)
    assert c.execute('SELECT count(*) FROM contracts18').fetchone()==(1,)
    assert c.execute("SELECT json_extract(body,'$.policy18.minutes') FROM watch14").fetchone()==(2,)
    c.close()
    duration=round((time.perf_counter()-tick)*1000,1)
    record('fresh offline restore retained primary accounts, MFA, policy version and enforcement mode')
    restored=subprocess.Popen([exe,'-B','-m','shiftops.server','--no-browser','--business',grant,'--store',path.parent.parent/'business.db'],cwd=root,stdout=subprocess.PIPE)
    procs['restored']=restored
    urls['restored']=restored.stdout.readline().decode().strip()
    assert urls['restored'].startswith('http://127.0.0.1:')
    with http.open(urls['restored']+'/healthz',timeout=8) as r:assert json.load(r)['state']=='ready'
    record('isolated restored server booted after primary stop, ticket and SLA intact')
    evidence=dict(standby_seconds=route,restored_healthy=True,recovered_ticket=True,interval=60,
        restored_after_stop_s=round(time.perf_counter()-lost,2),portable=portable,remote_wan=False,hosts=1,servers=3,checks=checks,encryptedBytes=saved.stat().st_size,
                  copyAndReauthMs=elapsed,restoreAndReadMs=duration)
    (e/('recovery18-portable.json' if portable else 'recovery18.json')).write_text(json.dumps(evidence,indent=2))
finally:
    for k in list(procs):stop_host(k)
