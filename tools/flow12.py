"""Edge acceptance: existing paid receipt via HTTPS and a new isolated customer process.
The optional simulated flow never opens a provider URL or uses actual secrets."""
import os,sys,time,json,socket,threading,secrets,subprocess,base64,logging
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from look import browser,snap,sync_playwright,start,s,e,p
from dispatch12 import Channels,provision,server,sign,sales,protect,SigningKey
from shiftops import publisher,business,factors,billing,teams
from playwright.sync_api import expect
logging.disable(logging.CRITICAL)
historical='--historical' in sys.argv
portable='--portable' in sys.argv
label='delivered' if historical else 'simulated'
if portable:label+='-portable'
lab=s/('trial12-'+secrets.token_hex(6))
lab.mkdir()
store=lab/'customer'
store.mkdir()
home=lab/'broker'
grant=lab/'organization.json'
root=p.parents[1]
evidence=dict(historical=historical,portable=portable,external_payment=False,widths={},errors=[],steps=[])
def step(v):
    evidence['steps'].append(v)
    print(v,flush=True)
def capture(page,state):
    for width in [1440,1024,768,390,320]:
        page.set_viewport_size(dict(width=width,height=945))
        page.mouse.move(0,0)
        page.evaluate('document.fonts.ready')
        page.locator('.delivery12').scroll_into_view_if_needed()
        page.wait_for_timeout(140)
        clipped=page.evaluate("""()=>[...document.querySelectorAll('html,body, .control10,.delivery12,.delivery12>div,.delivery12 button,.delivery12 a,.steps12>div,.terms12,.admin10,.stats9,.billing10,.intro12 h2')].filter(x=>x.clientWidth&&x.scrollWidth>x.clientWidth+2).map(x=>x.className||x.tagName)""")
        evidence['widths'][state+str(width)]=clipped
        if width in (1440,390):
            if width==1440:page.evaluate("scrollTo(0,0)")
            snap(page,label+'-'+state+'-'+str(width))
    page.set_viewport_size(dict(width=1440,height=945))
def run(page,invite,provider,code,merchant):
    page.set_default_timeout(17000)
    page.on('pageerror',lambda exc:evidence['errors'].append(type(exc).__name__))
    page.route('https://**/*',lambda r:r.abort())
    page.goto((store/'MO-KHIETLABS.html').as_uri())
    pwd=secrets.token_urlsafe(25)
    page.fill('input[name=name]','ops-admin')
    for field in ('password','confirm'):page.fill('input[name='+field+']',pwd)
    page.click('#enter9')
    page.click('#seed9')
    seed=page.inner_text('code.secret')
    page.fill('input[name=password]',pwd)
    page.fill('input[name=otp]',factors.code(base64.b32decode(seed),int(time.time())//30))
    page.click('#enter9')
    page.click('#done9')
    page.click('#admin10')
    page.wait_for_selector('#pair12')
    step('isolated admin with MFA')
    page.set_input_files('#invite12',str(invite))
    page.click('#confirm12')
    if not historical:
        page.click('#plan12')
        step('customer requested a catalog quote')
    page.wait_for_selector('#review12')
    if not historical:
        with provider.db() as db:code=db.execute('SELECT code FROM jobs').fetchone()[0]
    capture(page,'quote')
    page.click('#review12')
    page.click('#confirm12')
    if not historical:
        page.wait_for_selector('#pay12',timeout=32000)
        expect(page.locator('#pay12')).to_have_attribute('href',billing.URL+merchant.link)
        capture(page,'pending')
        assert merchant.creates==1
        merchant.mode='paid'
        with provider.db() as db:db.execute('UPDATE jobs SET due=0 WHERE code=?',(code,))
        provider.wake.set()
        page.click('#refresh12')
        step('approved checkout, isolated payment simulation')
    page.wait_for_selector('.delivery12[data-phase=active]',timeout=37000)
    page.wait_for_selector('#receipt-'+str(code))
    capture(page,'active')
    page.click('#theme')
    page.click('#language')
    page.wait_for_selector('.delivery12[data-phase=active]')
    snap(page,label+'-english')
    for _ in range(60):
        with provider.db() as db:row=db.execute('SELECT stage,ack FROM jobs WHERE code=?',(code,)).fetchone()
        if row['ack']:break
        time.sleep(.1)
    assert row['stage']=='paid' and row['ack']
    step('signed receipt over pinned TLS, activation and delivery acknowledgement')
    assert not evidence['errors']
    assert not any(evidence['widths'].values()),evidence['widths']

def exercise():
    with ExitStack() as stack:
        merchant=None
        if historical:
            # The signed P11 fixture is private. No payOS connection or change to the seller ledger.
            src=sales.STORE/'acceptance-4511295'
            grant.write_bytes((src/'organization.json').read_bytes())
            key=SigningKey(protect(sales.ISSUER.read_bytes(),True))
            receipt=json.loads((sales.STORE/'chung-tu'/'4511295-receipt.json').read_bytes())
            ledger=sales.LEDGER
        else:
            assert not portable
            from tests.test_p12 import Gateway
            merchant=Gateway()
            key=SigningKey.generate()
            stack.enter_context(patch.object(publisher,'PUBLIC',bytes(key.verify_key).hex()))
            data=dict(customer='KhietLabs • Mô phỏng',team='demo12',serial=secrets.token_hex(16),seats=1,expires=None,edition='business')
            grant.write_bytes(business.canonical(dict(grant=data,signature=key.sign(business.canonical(data)).signature.hex())))
            ledger=lab/'orders.db'
        base=business.entitlement(grant)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            provision(home,'127.0.0.1',sock.getsockname()[1])
        provider=Channels(home,key,ledger,lab/'out')
        invite=provider.invite(base)
        if historical:
            code=provider.quote(invite.stem,None,None,None,None,receipt)
        else:
            provider.plan(invite.stem,2000,1,0,'https://example.invalid/')
            code=None
            threading.Thread(target=provider.run,args=(merchant,),daemon=True).start()
        service=server(provider)
        thread=threading.Thread(target=service.run,daemon=True)
        thread.start()
        proc=None
        app=None
        try:
            for _ in range(150):
                if service.started:break
                time.sleep(.04)
            assert service.started
            if historical:
                app_root=root/'private'/p.name/'KhietLabs Shift Review' if portable else p
                exe=app_root/'runtime/python.exe' if portable else sys.executable
                proc,url,_=start(None,[exe,'-B','-m','shiftops.server','--no-browser','--business',grant,'--store',store/'business.db'],app_root)
                for _ in range(100):
                    if (store/'MO-KHIETLABS.html').is_file():break
                    time.sleep(.03)
            else:
                import uvicorn
                from shiftops.server import make_app
                sock=stack.enter_context(socket.socket())
                sock.bind(('127.0.0.1',0))
                host='127.0.0.1:'+str(sock.getsockname()[1])
                office=business.Office(grant,store/'business.db')
                app=make_app(store/'business.db',host,office)
                office.link_to('http://'+host)
                app.state.delivery.start()
                srv=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',access_log=False,log_level='error',ws='none'))
                ui=threading.Thread(target=srv.run,kwargs=dict(sockets=[sock]),daemon=True)
                ui.start()
            with sync_playwright() as pw:
                b=browser(pw)
                try:run(b.new_page(viewport=dict(width=1440,height=945),reduced_motion='reduce'),invite,provider,code,merchant)
                finally:b.close()
        finally:
            if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=10)
            if app:
                srv.should_exit=True
                ui.join(5)
                app.state.delivery.stop()
                for v in app.state.teams.open.values():v.close()
            provider.stop.set()
            provider.wake.set()
            service.should_exit=True
            thread.join(5)
        check_office=business.Office(grant,store/'business.db')
        mgr=teams.Teams(store/'business.db',check_office)
        check_office.attach(mgr)
        try:
            assert check_office.grant['seats']==2 and check_office.ready
            db=mgr.open[base['team']].conn
            if not historical:code=db.execute('SELECT code FROM billing10').fetchone()[0]
            saved=billing.receipt(db,code)
            assert db.execute('select count(*) from billing10').fetchone()[0]==1
            if historical:assert saved==receipt
            step('cold reopen: exactly one receipt, two seats')
        finally:
            for v in mgr.open.values():v.close()
        evidence['result']='pass'
try:exercise()
finally:(e/('flow-'+label+'.json')).write_text(json.dumps(evidence,indent=2))
