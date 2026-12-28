"""Real signed Windows installer with an isolated local gateway and disposable trial policy."""
import base64, hashlib, json, os, secrets, socket, subprocess, sys, time, zipfile
from pathlib import Path
from host13 import Edge, Enrollment, HOME, setup, address, issuer, load, device_hash
from pack13 import pack
from shiftops.online13 import grant
from shiftops import factors
from look import sync_playwright,browser,snap,e,s
def check():
    folder=s/('package-'+secrets.token_hex(6))
    profile=setup(folder,address(),issuer(),99000,30,3,20,2)
    stats=dict(mock=True,store=False,ok=False,widths={},network='local mock',errors=[],steps=[])
    stats['package']=pack(folder)
    from retail20 import stage
    stage(folder/'deploy','00000000-0000-0000-0000-000000000000',profile)
    dest=folder/'client'
    with zipfile.ZipFile(folder/'KhietLabs-Ops-19-Windows.zip') as z:z.extractall(dest)
    app=dest/'KhietLabs Shift Review'
    runtime=app/'runtime'/'python.exe'
    subprocess.run([runtime,'-B','-m','shiftops.verify_install'],cwd=app,check=True)
    edge=Edge(folder,profile,'mock')
    def launch():
        runner="""from shiftops import guard18,shop13
import threading,sys,time,os
end=threading.Event()
original=guard18.run
def managed(*args):
    def monitor():
        while not os.path.exists('local/qa.stop'):time.sleep(.1)
        end.set()
    threading.Thread(target=monitor,daemon=True).start()
    original(*args,stop=end)
guard18.run=managed
shop13.main()
"""
        return subprocess.Popen([runtime,'-B','-c',runner,'--no-browser'],cwd=app,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE)
    proc=launch()
    try:
        with sync_playwright() as pw:
            b=browser(pw)
            page=b.new_page(viewport=dict(width=1440,height=900))
            page.set_default_timeout(16000)
            page.route('https://**/*',lambda route:route.abort())
            page.on('pageerror',lambda exc:stats['errors'].append(type(exc).__name__))
            def capture(stage):
                for size in (1440,1024,768,390,320):
                    page.set_viewport_size(dict(width=size,height=900))
                    overflow=page.evaluate("Math.max(0,document.documentElement.scrollWidth-innerWidth)")
                    assert not overflow
                    stats['widths'][stage+str(size)]=overflow
                    if size in (1440,390):snap(page,'retail20-'+stage+'-'+str(size))
                page.set_viewport_size(dict(width=1440,height=900))
            local=app/'local'
            assert proc.stdout.readline().startswith(b'http://127.0.0.1:')
            url=profile['data']['origin']
            page.goto(url)
            page.wait_for_selector('.buy')
            capture('site')
            with page.expect_download() as evt:page.click('.buy')
            assert evt.value.path().read_bytes()==(folder/'KhietLabs-Ops-19-Windows.zip').read_bytes()
            page.goto(url+'/policies')
            assert 'ops19-v1' in page.inner_text('body')
            page.goto(url+'/support')
            capture('support')
            page.fill('#text','Test local support only')
            page.click('#send')
            page.locator('#sent').filter(has_text='Đã nhận').wait_for()
            page.click('#read')
            page.locator('#reply').filter(has_text='chưa có phản hồi').wait_for()
            stats['store']=True
            print('Tải xuống, điều khoản và hỗ trợ cục bộ đạt',flush=True)
            page.goto((local/'MUA-KHIETLABS.html').as_uri())
            page.wait_for_selector('#buy')
            capture('new')
            assert page.locator('#terms').evaluate("a=>getComputedStyle(a).backgroundColor==='rgba(0, 0, 0, 0)'")
            assert page.is_disabled('#buy') and '99.000' in page.inner_text('#price')
            page.check('#accept')
            page.click('#buy')
            page.wait_for_selector('#pay')
            assert page.locator('#pay').get_attribute('href').startswith('https://pay.payos.vn/web/')
            capture('pending')
            stats['steps'].append('signed package / quote / pending')
            print('checkout ok',flush=True)
            proc.terminate()
            proc.wait(10)
            edge.command(op='tick',mode='paid')
            proc=launch()
            assert proc.stdout.readline().startswith(b'http://127.0.0.1:')
            page.goto((local/'MUA-KHIETLABS.html').as_uri())
            page.get_by_text('Đã kích hoạt bản quyền',exact=True).wait_for()
            snap(page,'retail20-active-1440')
            for _ in range(600):
                if (local/'guard18.json').exists():break
                time.sleep(.1)
            assert (local/'guard18.json').exists()
            assert grant(local/'license13.klo')['seats']==3
            rows=edge.command(op='stats')
            assert rows['posts']==1 and rows['rows'][0]['ack']==1
            stats['steps'].append('automated fulfillment while closed / restart / activation / ack')
            print('activated',flush=True)
            page.goto((local/'MO-KHIETLABS.html').as_uri())
            pwd=secrets.token_urlsafe(24)
            page.fill('input[name=name]','adminqa')
            page.fill('input[name=password]',pwd)
            page.fill('input[name=confirm]',pwd)
            page.click('#enter9')
            page.click('#seed9')
            seed=page.inner_text('code.secret')
            page.fill('input[name=password]',pwd)
            page.fill('input[name=otp]',factors.code(base64.b32decode(seed),int(time.time())//30))
            page.click('#enter9')
            page.click('#done9')
            page.wait_for_selector('#reliability18')
            page.click('#reliability18')
            page.click('#tab18-availability')
            page.wait_for_selector('.slo19')
            snap(page,'retail20-office')
            stats['steps'].append('admin setup and MFA')
            b.close()
            assert not stats['errors']
            stats['ok']=True
    finally:
        if proc.poll() is None:
            (local/'qa.stop').touch()
            try:proc.wait(9)
            except subprocess.TimeoutExpired:proc.terminate();proc.wait(10)
        edge.close()
        (e/'windows20.json').write_text(json.dumps(stats,indent=2))
if __name__=='__main__':check()
