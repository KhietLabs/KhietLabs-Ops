"""End-to-end checkout display with a disposable issuer and the SDK's simulated HTTP transport."""
import socket,base64,threading,time,json,os,secrets
from pathlib import Path
from unittest.mock import patch
import paycheck10 as case
from look import browser,snap,sync_playwright
from playwright.sync_api import expect
from shiftops import publisher,server,business,factors
from shiftops.teams import Teams
import uvicorn

local=Path(os.environ['SR_LAB'])/('merchant-ui-'+secrets.token_hex(8))
local.mkdir()
grant=local/'license.json'
grant.write_text(json.dumps(dict(grant=case.base,signature=case.key.sign(business.canonical(case.base)).signature.hex())))
with patch.object(publisher,'PUBLIC',bytes(case.key.verify_key).hex()),socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
    store=local/'business.db'
    office=business.Office(grant,store)
    sock.bind(('127.0.0.1',0))
    host='127.0.0.1:'+str(sock.getsockname()[1])
    app=server.make_app(store,host,office)
    manager=app.state.teams
    pwd=secrets.token_urlsafe(24)
    seed=factors.generate()
    def otp(offset):return factors.code(base64.b32decode(seed),int(time.time())//30+offset)
    office.activate(dict(activation=office.code,team='test',name='reviewer',password=pwd,create=True))
    v=manager.open['test']
    v.factor('reviewer',pwd,seed,otp(-1))
    manager.revoke('test','reviewer')
    token=manager.login('test','reviewer',pwd,otp=otp(0))['token']
    other=manager.login('test','reviewer',pwd,otp=otp(1))['token']
    svc=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',access_log=False,log_level='error',ws='none'))
    worker=threading.Thread(target=svc.run,kwargs={'sockets':[sock]},daemon=True)
    worker.start()
    try:
        for i in range(100):
            if svc.started:break
            time.sleep(.05)
        assert svc.started
        with sync_playwright() as pw:
            b=browser(pw)
            a=b.new_page(viewport=dict(width=1440,height=950),reduced_motion='reduce')
            a.set_default_timeout(7000)
            a.route('https://**/*',lambda r:r.abort())
            a.goto('http://'+host+'/#admin')
            a.evaluate('(value)=>{sessionStorage.klTeam=value}',token)
            a.reload()
            a.wait_for_selector('#bill10')
            a.click('.session10 button')
            a.click('dialog .primary')
            expect(a.locator('.session10')).to_have_count(1)
            assert other not in manager.sessions
            def upload(doc):
                a.set_input_files('.billing10 input',dict(name='document.json',mimeType='application/json',buffer=json.dumps(doc).encode()))
            upload(case.offer)
            a.wait_for_selector('#accept11')
            snap(a,'review11')
            a.click('#accept11')
            expect(a.locator('.offer10 a')).to_have_attribute('href',case.billing.URL+case.link)
            assert office.grant['seats']==1
            for w in (1440,390):
                a.set_viewport_size(dict(width=w,height=950))
                a.locator('.offer10').scroll_into_view_if_needed()
                snap(a,'payos-test-'+str(w))
                assert not a.evaluate("()=>[...document.querySelectorAll('.office9,.billing10,.offer10,.offer10 a')].some(e=>e.scrollWidth>e.clientWidth+2)")
            a.set_viewport_size(dict(width=1440,height=950))
            upload(case.receipt)
            a.click('#accept11')
            expect(a.locator('.offer10')).to_have_count(0)
            expect(a.locator('.billing10')).to_contain_text('Đã trả')
            assert office.grant['seats']==3
            with a.expect_download() as download:a.click('#receipt-'+str(case.code))
            assert json.loads(download.value.path().read_bytes())==case.receipt
            snap(a,'receipt-test-1440')
            b.close()
        print('session terminated, offer and signed receipt applied · isolated exercise')
        (Path(os.environ['SR_EVIDENCE'])/'checkout10.json').write_text(json.dumps(
            dict(issuer='temporary',test_only=True,checkout_opened=False,widths=[1440,390],revoked=True,seats=[1,3])))
    finally:
        svc.should_exit=True
        worker.join(8)
        v.close()
