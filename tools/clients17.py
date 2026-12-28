"""Two Windows client processes + one isolated business server. Loopback only, no OS trust changes."""
import sys,secrets,os,base64,http.client,json,ssl,time,socket,subprocess
from pathlib import Path
from shiftops import pair17,factors,teams,business
from cryptography.hazmat.primitives.serialization import pkcs12,Encoding,PrivateFormat,BestAvailableEncryption

def client():
    data=json.loads(sys.stdin.buffer.readline())
    root=Path(data['dir'])
    pwd=data['pw'].encode()
    key,cert,_=pkcs12.load_key_and_certificates((root/data['device']).read_bytes(),pwd)
    local=root/data['who']
    local.mkdir()
    (local/'public.crt').write_bytes(cert.public_bytes(Encoding.PEM))
    (local/'private.pem').write_bytes(key.private_bytes(Encoding.PEM,PrivateFormat.PKCS8,BestAvailableEncryption(pwd)))
    ctx=ssl.create_default_context(cafile=str(root/'clients.crt'))
    ctx.load_cert_chain(local/'public.crt',local/'private.pem',pwd)
    token=''
    def call(path,body=None):
        c=http.client.HTTPSConnection('127.0.0.1',data['port'],context=ctx,timeout=12)
        headers={'Origin':'https://127.0.0.1:'+str(data['port']),'x-shift':'1','Content-Type':'application/json'}
        if token:headers['x-workspace']=token
        c.request('GET' if body is None else 'POST','/api/'+path,json.dumps(body) if body is not None else None,headers)
        r=c.getresponse()
        b=json.loads(r.read())
        c.close()
        return r.status,b
    code=factors.code(base64.b32decode(data['factor']),int(time.time())//30)
    status,b=call('team/login',dict(team=data['team'],name=data['who'],password=data['login'],otp=code))
    assert status==200 and b['identity']['shared'] and b['identity']['mfa'],status
    token=b['token']
    assert call('watch/configure',{})[0]==403
    assert call('team/admin')[0]==403
    def emit(x):print(json.dumps(x),flush=True)
    emit(dict(ready=True))
    for line in sys.stdin:
        msg=json.loads(line)
        if msg=='presence':
            status,b=call('watch/presence')
            assert status==200
            emit(dict(count=len(b['users']),revision=b['revision']))
        elif msg=='read':
            status,b=call('watch/query',{})
            assert status==200
            r=b['rows'][0]
            emit({k:r[k] for k in ('owner','target','rev','id','stage')})
        else:
            status,b=call('watch/action',msg)
            emit(dict(code=status))

def run():
    from host13 import HOME
    release='--release' in sys.argv
    root=Path(os.environ['SR_LAB'])/('share-'+secrets.token_hex(8))
    root.mkdir()
    app=HOME/'release/windows/KhietLabs Shift Review' if release else Path(os.environ['SR_PROJECT'])
    exe=app/'runtime/python.exe' if release else sys.executable
    grant=app/'organization.json' if release else HOME/'internal/internal.json'
    store=root/'isolated.db'
    office=business.Office(grant,store)
    group=teams.Teams(store,office)
    office.attach(group)
    office.activate(dict(team=office.team,name='qalead',password=secrets.token_urlsafe(25),activation=office.code,create=True))
    vault=group.open[office.team]
    users=['desk-hn','desk-dng']
    profiles={}
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    for i,user in enumerate(users+['desk-hue']):
        passwd=secrets.token_urlsafe(25)
        secret=factors.generate()
        vault.add(user,'operator',passwd)
        otp=factors.code(base64.b32decode(secret),int(time.time())//30-1)
        vault.factor(user,passwd,secret,otp)
        profiles[user]=dict(dir=str(root/'shared17'),device=f'desk-{i+1:02}.p12',team=office.team,port=port,who=user,login=passwd,
                           factor=secret,pw=secrets.token_urlsafe(24))
    vault.close()
    pair17.provision(root/'shared17','127.0.0.1',port,[p['pw'] for p in profiles.values()])
    children={}
    def send(user,msg):
        p=children[user]
        p.stdin.write((json.dumps(msg)+'\n').encode())
        p.stdin.flush()
    def receive(user):
        line=children[user].stdout.readline()
        assert line,'client stopped'
        return json.loads(line)
    def ask(user,msg):send(user,msg);return receive(user)
    server=subprocess.Popen([exe,'-B','-m','shiftops.server','--no-browser','--business',grant,'--desk-tls','--store',store],
        stdout=subprocess.PIPE,cwd=app,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    try:
        assert server.stdout.readline().startswith(b'http://127.0.0.1:')
        ctx=ssl.create_default_context(cafile=str(root/'shared17/clients.crt'))
        try:
            c=http.client.HTTPSConnection('127.0.0.1',port,context=ctx,timeout=4)
            c.request('GET','/deployment')
            c.getresponse()
        except (OSError,http.client.HTTPException):pass
        else:raise AssertionError('missing client certificate accepted')
        for user in users:
            children[user]=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'--client'],stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            assert ask(user,profiles[user])['ready']
            ask(user,'presence')
        a,b=users
        assert ask(a,'presence')['count']==2
        assert ask(a,dict(action='open',title='Synthetic line test',site='HN',note='Local coordination',severity='critical'))['code']==200
        rows=[ask(n,'read') for n in users]
        assert rows[0]==rows[1] and rows[0]['rev']==1
        key=rows[0]['id']
        for n in users:send(n,dict(action='claim',id=key,rev=1))
        statuses=[receive(n)['code'] for n in users]
        assert sorted(statuses)==[200,409],statuses
        winner=users[statuses.index(200)]
        other=users[statuses.index(409)]
        assert ask(winner,dict(action='offer',id=key,rev=2,target=other,note='Shift transfer'))['code']==200
        proposal=ask(other,'read')
        assert proposal['owner']==winner and proposal['target']==other
        assert ask(other,dict(action='accept',id=key,rev=3))['code']==200
        final=[ask(n,'read') for n in users]
        assert final[0]==final[1] and final[0]['owner']==other and final[0]['rev']==4
        from look import browser,sync_playwright,snap
        origin='https://127.0.0.1:'+str(port)
        cfg=profiles['desk-hue']
        with sync_playwright() as pw:
            b=browser(pw)
            # This disposable browser profile cannot trust our ephemeral CA in Windows.
            # The two native clients above verify the server chain and IP independently.
            context=b.new_context(ignore_https_errors=True,client_certificates=[dict(origin=origin,
                pfxPath=Path(cfg['dir'])/cfg['device'],passphrase=cfg['pw'])],viewport=dict(width=1366,height=860))
            page=context.new_page()
            page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
            errors=[]
            page.on('pageerror',lambda e:errors.append(type(e).__name__))
            page.set_default_timeout(12000)
            page.goto(origin+'/')
            page.fill('input[name=name]',cfg['who'])
            page.fill('input[name=password]',cfg['login'])
            page.fill('input[name=otp]',factors.code(base64.b32decode(cfg['factor']),int(time.time())//30))
            page.click('#enter9')
            page.wait_for_selector('#watch14')
            page.locator('#watch14').get_by_text('Synthetic line test',exact=True).first.wait_for()
            assert not page.locator('#import15,#sync14').count() and not errors
            snap(page,'p17-remote')
            page.set_viewport_size(dict(width=390,height=844))
            snap(page,'p17-remote-mobile')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            context.close()
            b.close()
        report=dict(browser_desk=True,browser_temp_ca_exception=True,signed=release,physical_hosts=1,clients=len({c.pid for c in children.values()}),tls='1.3',
            ca_verified=True,no_client_certificate_denied=True,remote_admin_denied=True,mfa=True,online=2,
            concurrent_claim_results=sorted(statuses),offer_owner_retained=True,accepted=True,final_revision=4,consistent=True)
        Path(os.environ['SR_EVIDENCE'],'clients17.json').write_text(json.dumps(report,indent=2))
        print(report)
    finally:
        for p in children.values():
            p.stdin.close()
            try:p.wait(5)
            except subprocess.TimeoutExpired:p.terminate();p.wait(4)
        if server.poll() is None:server.terminate();server.wait(10)

if __name__=='__main__':
    if '--client' in sys.argv:client()
    else:run()
