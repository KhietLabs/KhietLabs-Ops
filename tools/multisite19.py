"""Signed customer RC: one physical host, four keys, one tenant, two logical sites."""
from customercheck19 import *
from shiftops import linkkit
from field19 import corroborate
from soak18 import port as unused_port
import socket

def run():
    archive=directory()/'KhietLabs-Ops-19-Windows-RC1.zip'
    verify(archive,c.PUBLIC)
    base=Path(os.environ['SR_LAB'])/('fleet19-'+secrets.token_hex(5))
    with zipfile.ZipFile(archive) as z:z.extractall(base/'engine')
    app=base/'engine/KhietLabs Shift Review'
    exe=app/'runtime/python.exe'
    sites=['HAN','DNG']
    roles=['PRIMARY','STANDBY',*sites]
    grants={}
    paths={}
    logins={}
    servers={}
    tokens={}
    ports={}
    previous=None
    for name in roles:
        root=base/name
        root.mkdir()
        req=c.request(root)
        doc=make_grant(req,'LAB FLEET',3,dt.datetime.now(dt.timezone.utc).date().isoformat(),
                        previous=previous,additional=previous is not None)
        grants[name]=doc
        if previous is None:previous=doc
        paths[name]=path=c.accept(root,doc)
        store=root/'business.db'
        office=b.Office(path,store)
        group=teams.Teams(store,office)
        office.attach(group)
        pwd=secrets.token_urlsafe(24)
        seed=factors.generate()
        logins[name]=(pwd,seed)
        office.activate(dict(team=office.team,name='director',password=pwd,activation=office.code,create=True))
        v=group.open[office.team]
        v.factor('director',pwd,seed,factors.code(base64.b32decode(seed),int(time.time())//30-1))
        v.close()
    with socket.socket() as sock:
        tlsport=unused_port()
        sock.bind(('127.0.0.2',tlsport))
    kit=linkkit.generate(office.grant,'127.0.0.1','127.0.0.2',sites,tlsport,interval=2,lab=True)
    from base64 import b64decode
    for item in kit['profiles']:
        name=item['label']
        linkkit.prepare(base/name,b.entitlement(paths[name]),b64decode(item['file'],validate=True),item['code'],name)
    def api(name,route='fleet',body=None):
        return call(ports[name],route,body,token=tokens[name])
    def wait(check,limit=20):
        end=time.monotonic()+limit
        while not check():
            if time.monotonic()>end:raise RuntimeError('timeout')
            time.sleep(.45)
    def launch_role(name):
        args=[exe,'-B','-m','shiftops.server','--no-browser','--business',paths[name],'--store',base/name/'business.db']
        child,url=launch(args,app)
        servers[name]=child
        ports[name]=int(url.rsplit(':',1)[1])
        pwd,seed=logins[name]
        login=dict(team=office.team,name='director',password=pwd,otp=factors.code(base64.b32decode(seed),int(time.time())//30))
        tokens[name]=call(ports[name],'team/login',login)['token']
    def stop(name):
        child=servers.pop(name)
        if child.poll() is None:child.terminate()
        child.wait(timeout=12)
        child.stdout.close()
    try:
        for role in ['STANDBY','PRIMARY',*sites]:launch_role(role)
        wait(lambda:api('PRIMARY')['ha']['ready'] and all(api(n)['health']=='online' for n in sites))
        print('Hai trạm và hai trung tâm đã đồng bộ',flush=True)
        def online():
            rows=api('PRIMARY','watch/availability')['rows']
            return len(rows)==3 and all(row['current']=='up' for row in rows)
        wait(online,45)
        entries=[]
        for name in ['PRIMARY',*sites]:
            doc=api(name,'watch/availability?days=30&export=true')
            key=grants[name]['data']['installation']
            VerifyKey(bytes.fromhex(key)).verify(doc['payload'].encode(),bytes.fromhex(doc['signature']))
            r=json.loads(doc['payload'])['report']
            assert r['scope']=='lab' and all(row['status']=='incomplete' for row in r['rows'])
            entries.append(('@hub' if name=='PRIMARY' else name,grants[name],doc))
        rejects(Invalid,corroborate,entries,int(time.time()))
        print('Đã xác minh 3 chữ ký và từ chối dùng phòng lab làm bằng chứng thực địa',flush=True)
        with sync_playwright() as pw:
            ui=browser(pw)
            page=ui.new_page()
            page.route('https://**/*',lambda route:route.abort())
            page.goto('http://127.0.0.1:'+str(ports['PRIMARY'])+'/#reliability')
            page.evaluate('value=>sessionStorage.klTeam=value',tokens['PRIMARY'])
            page.reload()
            page.click('#reliability18')
            page.click('#tab18-availability')
            page.wait_for_selector('.lane19:nth-of-type(4)',timeout=9000)
            assert page.locator('.lane19').count()==3
            for width,label in [(1440,'sites'),(390,'sites-mobile'),(320,None)]:
                page.set_viewport_size(dict(width=width,height=920))
                page.wait_for_timeout(250)
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                if label:page.screenshot(path=Path(os.environ['SR_EVIDENCE'])/('p19-'+label+'.png'),full_page=True)
            ui.close()
        tick=time.perf_counter()
        stop('PRIMARY')
        wait(lambda:all(api(n)['wan']['path']=='standby' for n in sites))
        standby=round(time.perf_counter()-tick,3)
        tick=time.perf_counter()
        launch_role('PRIMARY')
        wait(lambda:all(api(n)['wan']['path']=='primary' for n in sites))
        returned=round(time.perf_counter()-tick,3)
        result=dict(signed=True,physical_hosts=1,customer_processes=4,distinct_device_keys=4,sites=2,simulated=True,
            signed_reports=3,lab_evidence_refused=True,standby_seconds=standby,primary_seconds=returned,ok=True)
        Path(os.environ['SR_EVIDENCE'],'multisite19.json').write_text(json.dumps(result,indent=2))
        print(result)
    finally:
        for name in list(servers):stop(name)
if __name__=='__main__':run()
