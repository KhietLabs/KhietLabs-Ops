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
    profile=setup(folder,address(),issuer(),2000,3,2,10,2)
    stats=dict(widths={},network='local mock',errors=[],steps=[])
    stats['package']=pack(folder)
    dest=folder/'client'
    with zipfile.ZipFile(folder/'KhietLabs-Ops-14-Windows.zip') as z:z.extractall(dest)
    app=dest/'KhietLabs Shift Review'
    runtime=app/'runtime'/'python.exe'
    subprocess.run([runtime,'-B','-m','shiftops.verify_install'],cwd=app,check=True)
    edge=Edge(folder,profile,'mock')
    def launch():
        return subprocess.Popen([runtime,'-B','-m','shiftops.shop13','--no-browser'],cwd=app,stdout=subprocess.PIPE)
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
                    if size in (1440,390):snap(page,'shop14-'+stage+'-'+str(size))
                page.set_viewport_size(dict(width=1440,height=900))
            local=app/'local'
            assert proc.stdout.readline().startswith(b'http://127.0.0.1:')
            page.goto((local/'MUA-KHIETLABS.html').as_uri())
            page.wait_for_selector('#buy')
            assert page.locator('header small').inner_text()=='Business · 14.0'
            capture('new')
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
            snap(page,'shop14-active-1440')
            assert proc.stdout.readline().startswith(b'http://127.0.0.1:')
            assert grant(local/'license13.klo')['seats']==2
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
            page.wait_for_selector('#home9')
            from watch_ui14 import exercise
            exercise(page,stats)
            snap(page,'shop14-office')
            stats['steps'].append('admin setup and MFA')
            b.close()
            assert not stats['errors']
    finally:
        if proc.poll() is None:proc.terminate();proc.wait(10)
        edge.close()
        (e/'windows14.json').write_text(json.dumps(stats,indent=2))
    if '--download' in sys.argv:
        from cloud13 import stage
        from download13 import main
        stage(folder,'khietlabs-test','00000000-0000-0000-0000-000000000000','https://example.invalid/terms')
        main(folder)
        downloaded=json.loads((e/'download14.json').read_bytes())
        assert downloaded['sha256']==stats['package']['sha256']
if __name__=='__main__':check()
