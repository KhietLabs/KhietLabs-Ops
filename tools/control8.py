"""Four separate vaults and servers, real mTLS, synthetic counts. No corporate network."""
from look import *
import socket,base64,secrets,urllib.request as net,urllib.error as err
sys.path.insert(0,str(p))
from shiftops import fleet,factors,lab,business
from shiftops.teams import Teams
portable='--portable' in sys.argv
enterprise='--business' in sys.argv
root=s/('review9' if enterprise else 'Thử gói sạch')/'KhietLabs Shift Review' if portable else p
grant=root/'organization.json' if portable else e/'KhietLabs-Business.json'
team=business.entitlement(grant)['team'] if enterprise else 'ops'
workers={}
exe=root/'runtime/python.exe' if portable else sys.executable
out=s/('mesh'+str(time.time_ns()))
cert=out/'cert'
sites=['HAN','TYO','LON']
passwords=lab.provision(cert,sites)
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0))
    port=sock.getsockname()[1]
runs={}
urls={}
log=[]
auth={}
otp=factors.generate()
pwd=secrets.token_urlsafe(25)
def record(label):
    log.append(label)
    print(label,flush=True)
def init(k):
    store=out/k/'business.db'
    obj=Teams(store,business.Office(grant,store) if enterprise else None)
    obj.login(team,'manager',pwd,True)
    v=obj.open[team]
    v.add('worker','operator',pwd)
    if k=='hub':
        v.factor('manager',pwd,otp,factors.code(base64.b32decode(otp),int(time.time())//30-1))
    v.close()
    cfg=dict(team=team,port=port,host='127.0.0.1',interval=1,ca='cert/ca.crt',cert='cert/'+k+'.crt',key='cert/'+k+'.pem')
    if k=='hub':cfg.update(role='hub',peers={n:fleet.fingerprint(cert/(n+'.crt')) for n in sites})
    else:cfg.update(role='agent',site=k)
    (out/(k+'.json')).write_text(json.dumps(cfg))
def launch(k,standalone=False):
    cmd=[exe,'-B','-m','shiftops.server','--no-browser','--store',out/k/'business.db']
    if enterprise:cmd.extend(['--business',grant])
    if not standalone:cmd.extend(['--fleet',out/(k+'.json')])
    runs[k]=proc=subprocess.Popen(cmd,cwd=root,env={**os.environ,'KL_TLS_PASSWORD':passwords[k]},stdout=subprocess.PIPE)
    urls[k]=proc.stdout.readline().decode().strip()
    assert urls[k].startswith('http://127.0.0.1:')
def stop(k):
    proc=runs.pop(k)
    proc.terminate()
    proc.wait(8)
http=net.build_opener(net.ProxyHandler({}))
def api(k,path='fleet',data=None,status=200,who='worker'):
    url=urls[k]
    headers={'Origin':url,'X-Shift':'1','Content-Type':'application/json'}
    if (k,who) in auth and path!='team/login':headers['X-Workspace']=auth[k,who]
    req=net.Request(url+'/api/'+path,None if data is None else json.dumps(data).encode(),headers)
    try:resp=http.open(req,timeout=8)
    except err.HTTPError as ex:resp=ex
    with resp:
        value=json.loads(resp.read())
        assert resp.status==status,(k,path,resp.status,value.get('error'))
        return value
def login(k,who='worker',offset=0):
    token=factors.code(base64.b32decode(otp),int(time.time())//30+offset) if who=='manager' else ''
    if enterprise and who=='worker' and k in workers:
        token=factors.code(base64.b32decode(workers[k]),int(time.time())//30+1)
    auth[k,who]=api(k,'team/login',dict(name=who,team=team,password=pwd,otp=token))['token']
def wait(k,**expect):
    until=time.monotonic()+14
    while time.monotonic()<until:
        r=next(r for r in api('hub',who='manager')['sites'] if r['site']==k)
        if all(r.get(i)==v for i,v in expect.items()):return r
        time.sleep(.12)
    raise AssertionError((k,expect,r))
def setmode(k,v,mode,code=200,who='manager'):
    return api('hub','fleet/control',dict(site=k,version=v,mode=mode),code,who)
def write_check(k,status=200):
    if not enterprise:return api(k,'demo/noc',{},status)
    data=dict(kind='entra',data=base64.b64encode(json.dumps(dict(value=[
        dict(id='1',createdDateTime='2026-01-01T00:00:00Z',status=dict(errorCode=0))])).encode()).decode())
    return api(k,'signals/inspect',data,status)
def blocked(k,reason):
    assert write_check(k,403)['error']==reason
def enroll(k):
    workers[k]=api(k,'team/seed',{})['seed']
    new=api(k,'team/factor',dict(password=pwd,seed=workers[k],otp=factors.code(base64.b32decode(workers[k]),int(time.time())//30)))
    auth[k,'worker']=new['token']
    assert api(k,'office')['identity']['mfa']
try:
    for k in ['hub']+sites:init(k)
    for k in ['hub']+sites:launch(k)
    login('hub','manager')
    login('hub')
    if enterprise:enroll('hub')
    for k in sites:
        login(k)
        assert wait(k,applied=1,health='online')['counts']['users']==2
        blocked(k,'mfa_policy')
    record('3 separate vaults reporting, MFA enforced on all')
    assert api('hub')['kind']=='locked'
    setmode('HAN',1,'local',403,'worker')
    setmode('HAN',1,'local')
    setmode('HAN',1,'readonly',409)
    wait('HAN',applied=2)
    if enterprise:enroll('HAN')
    write_check('HAN')
    from measure import dataset
    encode=lambda b:base64.b64encode(b).decode()
    tick='2026-12-14T14:00:00Z'
    files=dataset(25)
    if enterprise:
        from datetime import datetime,timezone
        from shiftops.demo import make_receipt
        tick=datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        files[2]=make_receipt(*files[:2],config=dict(scope='lab',observed=tick,ticket_time=tick,event_source='monitor.lab',
                                ticket_source='register.lab',filter_id='handover.v1'))
    api('HAN','import',dict(name='example',adapter='zabbix',scope='lab',org=team,observed=tick,ticket_time=tick,replay=None if enterprise else tick,
        event_source='monitor.lab',ticket_source='register.lab',filter_id='handover.v1',
        parts=[encode(x) for x in files]+[None]))
    source=dict(kind='entra',data=encode(json.dumps(dict(value=[
        dict(id=str(i),userId='source-identity',ipAddress='client-alias',createdDateTime=f'2026-01-01T00:0{i}:00Z',
             status=dict(errorCode=int(i!=5))) for i in range(6)])).encode()))
    source['digest']=api('HAN','signals/inspect',source)['digest']
    api('HAN','signals/register',source)
    until=time.monotonic()+10
    while True:
        state=wait('HAN',applied=2)
        if state['counts']['flags']==1:break
        assert time.monotonic()<until
        time.sleep(.12)
    assert state['counts']['pending']==25 and state['counts']['reports']==1 and state['demo']==(not enterprise)
    assert 'source-identity' not in json.dumps(state)
    record('station shift and SOC imports -> 25 pending, 1 review at hub, source identifiers absent')
    blocked('TYO','mfa_policy')
    if enterprise:
        enroll('TYO')
        enroll('LON')
    record('admin + MFA, operator denied, stale version rejected, per-site enforcement')
    setmode('HAN',2,'readonly')
    wait('HAN',applied=3)
    blocked('HAN','central_readonly')
    setmode('TYO',1,'blocked')
    setmode('LON',1,'local')
    wait('LON',applied=2)
    blocked('TYO','central_readonly')
    write_check('LON')
    record('read-only, revoked site and independent writable site')
    stop('hub')
    time.sleep(3.4)
    blocked('LON','central_readonly')
    record('hub loss -> lease expired -> fail closed')
    launch('hub')
    login('hub','manager',1)
    wait('LON',applied=2)
    wait('HAN',applied=3,mode='readonly')
    wait('TYO',health='blocked')
    write_check('LON')
    assert len(api('hub',who='manager')['history'])==4
    record('persistent policies, history and reconnection')
    stop('LON')
    launch('LON',True)
    login('LON')
    blocked('LON','central_readonly')
    record('managed vault remains read-only without agent configuration')
    (e/(('business-' if enterprise else '')+('control-portable.json' if portable else 'control.json'))).write_text(json.dumps(dict(flow=log,portable=portable,stations=3,transport='TLS1.3 mTLS loopback'),indent=2))
finally:
    for k in list(runs):stop(k)
