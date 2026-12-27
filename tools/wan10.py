"""Private five-process Business drill. All sockets are on loopback."""
from look import *
import socket,secrets,base64,urllib.request as net,urllib.error as err
sys.path.insert(0,str(p))
from shiftops import lab,business,fleet,factors
from shiftops.teams import Teams
portable='--portable' in sys.argv
root=s/'review9'/'KhietLabs Shift Review' if portable else p
grant=root/'organization.json' if portable else e/'KhietLabs-Business.json'
exe=root/'runtime/python.exe' if portable else sys.executable
team=business.entitlement(grant)['team']
out=s/('drill'+str(time.time_ns()))
cert=out/'cert'
sites=['HAN','TYO','LON']
passwords=lab.provision(cert,sites+['standby','SYNC'])
def pin(k):return fleet.fingerprint(cert/(k+'.crt'))
peers={k:pin(k) for k in sites}
host='127.0.0.1'
with socket.socket() as a,socket.socket() as b:
    a.bind((host,0))
    b.bind((host,0))
    port=a.getsockname()[1]
    spare=b.getsockname()[1]
pwd=secrets.token_urlsafe(24)
tokens,procs,urls,keys={},{},{},{}
log=[]
def init(k):
    store=out/k/'business.db'
    obj=Teams(store,business.Office(grant,store))
    obj.login(team,'manager',pwd,True)
    v=obj.open[team]
    otp=keys[k]=factors.generate()
    v.factor('manager',pwd,otp,factors.code(base64.b32decode(otp),int(time.time())//30-1))
    v.close()
    cfg=dict(team=team,port=port,host=host,interval=2,ca='cert/ca.crt',cert='cert/'+k+'.crt',key='cert/'+k+'.pem')
    standby=dict(host=host,port=spare,pin=pin('standby'))
    if k=='hub':cfg.update(role='hub',peers=peers,mirror=dict(**standby,cert='cert/SYNC.crt',key='cert/SYNC.pem'))
    elif k=='standby':cfg.update(role='standby',peers=peers,mirror_pin=pin('SYNC'),port=spare)
    else:cfg.update(role='agent',site=k,pin=pin('hub'),standby=standby,timeout=.65)
    (out/(k+'.json')).write_text(json.dumps(cfg))

def start_node(k,offset=0):
    cmd=[exe,'-B','-m','shiftops.server','--no-browser','--store',out/k/'business.db','--business',grant,'--fleet',out/(k+'.json')]
    env={**os.environ,'KL_TLS_PASSWORD':passwords[k]}
    if k=='hub':env['KL_MIRROR_PASSWORD']=passwords['SYNC']
    procs[k]=pr=subprocess.Popen(cmd,cwd=root,env=env,stdout=subprocess.PIPE)
    urls[k]=pr.stdout.readline().decode().strip()
    assert urls[k].startswith('http://127.0.0.1:')
    otp=factors.code(base64.b32decode(keys[k]),int(time.time())//30+offset)
    tokens[k]=api(k,'team/login',dict(name='manager',team=team,password=pwd,otp=otp))['token']
def stop_node(k):
    proc=procs.pop(k)
    proc.terminate()
    proc.wait(8)
http=net.build_opener(net.ProxyHandler({}))
def api(k,path='fleet',data=None,status=200):
    url=urls[k]
    headers={'Origin':url,'X-Shift':'1','Content-Type':'application/json'}
    if k in tokens and path!='team/login':headers['X-Workspace']=tokens[k]
    req=net.Request(url+'/api/'+path,None if data is None else json.dumps(data).encode(),headers)
    try:resp=http.open(req,timeout=6)
    except err.HTTPError as ex:resp=ex
    with resp:
        value=json.loads(resp.read())
        assert resp.status==status,(k,path,resp.status,value.get('error'))
        return value

def until(label,test,limit=18):
    start=time.monotonic()
    while not test():
        assert time.monotonic()-start<limit,label
        time.sleep(.12)
    elapsed=round((time.monotonic()-start)*1000)
    log.append(dict(check=label,observed_ms=elapsed))
    print(label,elapsed,flush=True)
def show(k,slug):
    with sync_playwright() as pw:
        b=browser(pw)
        try:
            page=b.new_page(viewport=dict(width=1440,height=900),reduced_motion='reduce')
            page.goto(urls[k])
            page.evaluate('(value)=>{sessionStorage.klTeam=value}',tokens[k])
            page.goto(urls[k]+'/#fleet')
            page.reload()
            page.wait_for_selector('.wan10',timeout=7000)
            snap(page,slug)
            if k=='TYO':
                with page.expect_download() as result:page.click('.report10')
                exported=json.loads(result.value.path().read_bytes())
                assert exported['reports']>0 and exported['p95']>0
                assert not set(exported)&{'host','pin','port','site','token','user','cert'}
                (e/'route10.json').write_text(json.dumps(exported,indent=2))
            page.set_viewport_size(dict(width=390,height=844))
            page.wait_for_timeout(300)
            assert not page.evaluate("()=>[...document.querySelectorAll('.office9,.links9,.wan10,.wanFacts10')].some(x=>x.scrollWidth>x.clientWidth+2)")
            snap(page,slug+'-390')
        finally:b.close()
def all_on(route):
    return all((x:=api(n))['health']=='online' and x['wan']['path']==route for n in sites)
try:
    order=['standby','hub']+sites
    for k in order:init(k)
    for k in order:start_node(k)
    until('three primary connections',lambda:all_on('primary') and api('hub')['ha']['ready'])
    api('hub','fleet/control',dict(site='HAN',version=1,mode='readonly'))
    until('policy mirrored and enforced',lambda:api('hub')['ha']['ready'] and api('HAN')['mode']=='readonly' and api('hub')['sites'][0]['applied']==2)
    assert not api('standby')['canEdit']
    assert api('standby','fleet/control',dict(site='HAN',version=2,mode='local'),422)['error']=='standby'
    if '--images' in sys.argv:
        show('hub','primary10')
        show('TYO','station10')
    stop_node('hub')
    until('all three on standby',lambda:all_on('standby'))
    assert api('HAN')['mode']=='readonly'
    assert api('TYO')['mode']=='mfa'
    assert api('HAN','team/snapshot',{},403)['error']=='central_readonly'
    assert api('TYO','team/snapshot',{})['bytes']>0
    backup={k:api(k)['wan'] for k in sites}
    if '--images' in sys.argv:show('standby','standby10')
    until('isolated standby expires',lambda:all(api(k)['health']=='offline' for k in sites))
    assert api('TYO','team/snapshot',{},403)['error']=='central_readonly'
    until('continued reporting without write lease',lambda:all(r.get('monitoring') for r in api('standby')['sites']))
    start_node('hub',1)
    until('primary restored and resynchronized',lambda:all_on('primary') and api('hub')['ha']['ready'])
    assert api('HAN')['mode']=='readonly' and api('TYO')['mode']=='mfa'
    assert api('TYO','team/snapshot',{})['bytes']>0
    final={k:api(k)['wan'] for k in sites}
    assert all(d['switches']>=2 for d in final.values())
    result=dict(flow=log,transport='TLS1.3 mTLS IPv4 loopback',real_wan=False,portable=portable,
                interval_s=2,timeout_s=.65,standby=backup,restored=final)
    (e/('wan10-portable.json' if portable else 'wan10.json')).write_text(json.dumps(result,indent=2))
finally:
    for k in list(procs):stop_node(k)
