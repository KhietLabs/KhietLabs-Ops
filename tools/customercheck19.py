"""End-to-end customer onboarding in disposable local directories. No store or bank calls."""
import json,os,time,subprocess,secrets,hashlib,base64,http.client,zipfile,datetime as dt
from pathlib import Path
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey
from channel19 import make_grant,directory
from shiftops import customer19 as c,business as b,teams,factors,guard18
from shiftops.verify_install import verify as unpacked
from shiftops.inputs import Invalid
from verify_delivery import verify
from soak18 import launch
from look import snap,browser,sync_playwright
from scan import check as clean

def rejects(expected,func,*args):
    try:func(*args)
    except expected:return
    raise AssertionError('unexpected acceptance')

def call(port,name,body=None,token='',expect=200):
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
    try:
        headers={'Origin':f'http://127.0.0.1:{port}','X-Shift':'1','X-Workspace':token,'Content-Type':'application/json'}
        conn.request('POST' if body else 'GET','/api/'+name,json.dumps(body) if body else None,headers)
        resp=conn.getresponse()
        data=json.loads(resp.read())
        assert resp.status==expect,(name,resp.status,data.get('error'))
        return data
    finally:conn.close()

def review():
    archive=directory()/'KhietLabs-Ops-19-Windows-RC1.zip'
    meta=json.loads((directory()/'metadata.json').read_bytes())
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==meta['sha256']
    count=verify(archive,c.PUBLIC)
    assert meta['files']==count
    folder=Path(os.environ['SR_LAB'])/('disposable-'+secrets.token_hex(5))
    evidence=Path(os.environ['SR_EVIDENCE'])
    apps=[]
    requests=[]
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for f in z.namelist():
            assert clean(f,z.read(f)) and not f.lower().endswith(('.klo','.klorg','.klreq','organization.json','store.json','.klb','.p12','.pem'))
        parts=json.loads(z.read('DEPENDENCIES.json'))['components']
        assert all(x['name'] and x['version'] for x in parts)
        stats={k:sum(r['ecosystem']==k for r in parts) for k in ('pypi','npm')}
        assert min(stats.values())>0
        print('Gói sạch',count,stats,flush=True)
        for letter in ('A','B','C'):
            home=folder/letter
            z.extractall(home)
            app=home/'KhietLabs Shift Review'
            apps.append(app)
            subprocess.run([app/'runtime/python.exe','-B','-m','shiftops.customer19','--no-browser'],cwd=app,check=True,timeout=55)
            assert not (app/'local/business.db.teams').exists() and not (app/'local/customer19.klo').exists()
            req=json.loads((home/'DE-NGHI.klreq').read_bytes())
            assert set(req)=={'format','installation'}
            requests.append(req)
    assert len({r['installation'] for r in requests})==3
    with sync_playwright() as pw:
        ui=browser(pw)
        page=ui.new_page()
        page.route('https://**/*',lambda route:route.abort())
        page.goto((apps[0]/'KICH-HOAT.html').as_uri())
        for w in (1440,390,320):
            page.set_viewport_size(dict(width=w,height=900))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            if w!=320:page.screenshot(path=evidence/('p19-activate'+('-mobile' if w==390 else '')+'.png'),full_page=True)
        ui.close()
    now=dt.datetime.now(dt.timezone.utc).date()
    expiry=now.isoformat()
    A,B,C=requests
    old=make_grant(A,'LAB A',3,expiry)
    second=make_grant(B,'LAB B',3,expiry)
    new=make_grant(A,'LAB A',3,(now+dt.timedelta(days=1)).isoformat(),previous=old)
    third=make_grant(C,'LAB A',3,new['data']['grant']['expires'],previous=new,additional=True)
    a=apps[0]/'local'
    rejects(Invalid,c.accept,a,second)
    changed=json.loads(b.canonical(old))
    changed['data']['grant']['seats']+=1
    rejects(BadSignatureError,c.accept,a,changed)
    path=c.accept(a,old)
    assert c.accept(a,old)==path
    rejects(Invalid,c.accept,a,make_grant(A,'LAB B',3,expiry))
    c.accept(a,new)
    rejects(Invalid,c.accept,a,old)
    assert c.current(path)['version']==2
    print('Đã xác minh giấy phép và gia hạn',flush=True)
    offices=[]
    profiles=[]
    for i,doc in enumerate((new,second,third)):
        app=apps[i]
        (app.parent/'KHIETLABS.klorg').write_bytes(b.canonical(doc))
        path=c.configure(app)
        assert path.name=='customer19.klo'
        store=app/'local/business.db'
        office=b.Office(path,store)
        group=teams.Teams(store,office)
        office.attach(group)
        offices.append(office)
        if i==2:continue
        pwd=secrets.token_urlsafe(24)
        seed=factors.generate()
        profiles.append((pwd,seed))
        office.activate(dict(team=office.team,name='director',password=pwd,activation=office.code,create=True))
        v=group.open[office.team]
        v.factor('director',pwd,seed,factors.code(base64.b32decode(seed),int(time.time())//30-1))
        v.close()
    left,right,peer=offices
    assert left.team==peer.team!=right.team
    rejects(Invalid,right.teams.vault,left.team)
    rejects(Invalid,b.restore,left.path,folder/'bad',right.grant)
    assert not (folder/'bad').exists()
    assert b.restore(left.path,folder/'same',peer.grant).is_file()
    procs=[]
    tokens=[]
    ports=[]
    try:
        for i,office in enumerate((left,right)):
            app=apps[i]
            args=[app/'runtime/python.exe','-B','-m','shiftops.server','--no-browser','--business',office.license_file,'--store',office.root/'business.db']
            child,url=launch(args,app)
            procs.append(child)
            port=int(url.rsplit(':',1)[1])
            ports.append(port)
            assert guard18.health(port)=='ready'
            pwd,seed=profiles[i]
            login=dict(team=office.team,name='director',password=pwd,otp=factors.code(base64.b32decode(seed),int(time.time())//30))
            token=call(port,'team/login',login)['token']
            tokens.append(token)
            for _ in range(20):
                if call(port,'watch/availability?days=30',token=token)['rows']:break
                time.sleep(.25)
            doc=call(port,'watch/availability?days=30&export=true',token=token)
            VerifyKey(bytes.fromhex(requests[i]['installation'])).verify(doc['payload'].encode(),bytes.fromhex(doc['signature']))
            data=json.loads(doc['payload'])
            assert data['report']['scope']=='local' and data['report']['rows'][0]['status']=='incomplete'
        for i in range(2):call(ports[i],'watch/availability',token=tokens[1-i],expect=401)
    finally:
        for child in procs:
            if child.poll() is None:child.terminate()
            child.wait(timeout=12)
            child.stdout.close()
    assert unpacked(apps[2].parent)==count
    with (apps[2]/'KICH-HOAT.html').open('ab') as f:f.write(b' test alteration')
    rejects(ValueError,unpacked,apps[2].parent)
    result=dict(ok=True,customer_files=count,components=stats,disposable_installs=3,organizations=2,
      concurrent_servers=2,physical_hosts=1,signature_verified=True,crc=True,secret_scan=True,no_embedded_grant=True,
      version_rollback_rejected=True,tamper_rejected=True,wrong_install_rejected=True,wrong_tenant_rejected=True,
      tenant_restore_rejected=True,authorized_restore=True,cross_session_rejected=True,signed_exports_verified=2,
      activated_with_totp=True,online_payments=False,activation_widths=[1440,390,320])
    (evidence/'customer19.json').write_text(json.dumps(result,indent=2))
    print(result)
if __name__=='__main__':review()
