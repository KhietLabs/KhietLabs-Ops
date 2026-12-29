"""Public GET and first-run only. No order requests or payment submissions."""
import hashlib,json,secrets,subprocess,time,zipfile,datetime as dt
from look import browser,sync_playwright,snap,e,s
from retail20 import keyfile,SHOP,ZIP,verify,PUBLIC
def main():
    _,p=keyfile()
    origin=p['origin']
    dest=s/('public-'+secrets.token_hex(7))
    dest.mkdir()
    archive=dest/ZIP
    errors=[]
    with sync_playwright() as pw:
        ui=browser(pw)
        page=ui.new_page(viewport=dict(width=1440,height=980))
        page.set_extra_http_headers({'X-KhietLabs-Check':'22'})
        page.set_default_timeout(60000)
        page.on('pageerror',lambda err:errors.append(type(err).__name__))
        def rule(route):
            r=route.request
            if r.method=='GET' and (r.url.startswith(origin+'/') or r.url.startswith(('file:','http://127.0.0.1:'))):route.continue_()
            else:route.abort()
        page.route('**/*',rule)
        assert page.goto(origin+'/').status==200
        page.wait_for_selector('.buy')
        page.wait_for_selector('#next:enabled')
        page.wait_for_timeout(680)
        snap(page,'public-store')
        page.set_viewport_size(dict(width=390,height=880))
        page.wait_for_timeout(230)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        snap(page,'public-mobile')
        page.set_viewport_size(dict(width=1440,height=980))
        with page.expect_download() as evt:page.click('.buy')
        evt.value.save_as(archive)
        assert archive.read_bytes()==(SHOP/ZIP).read_bytes()
        count=verify(archive,PUBLIC)
        for url,sel in [('/policies','h1'),('/support','#send')]:
            assert page.goto(origin+url).status==200
            page.wait_for_selector(sel)
        with zipfile.ZipFile(archive) as z:
            assert 'NANG-CAP-TU-19.cmd' in z.namelist() and json.loads(z.read('DEPENDENCIES.json'))['release']=='19.2.0-store'
            z.extractall(dest/'app')
        app=dest/'app/KhietLabs Shift Review'
        exe=app/'runtime/python.exe'
        subprocess.run([exe,'-B','-m','shiftops.verify_install'],cwd=app,check=True)
        child=subprocess.Popen([exe,'-B','-m','shiftops.shop13','--no-browser'],cwd=app,stdout=subprocess.PIPE)
        try:
            assert child.stdout.readline().startswith(b'http://127.0.0.1:')
            page.goto((app/'local/MUA-KHIETLABS.html').as_uri())
            page.wait_for_selector('#accept')
            assert page.is_disabled('#buy')
            assert '19.2' in page.inner_text('body')
            assert '99.000' in page.inner_text('#price') and '30' in page.inner_text('#days') and page.inner_text('#seats')=='3'
            assert page.get_attribute('#terms','href')==origin+'/policies'
            assert page.get_attribute('#support','href')==origin+'/support'
            assert page.get_attribute('#sheet22','href')==origin+'/mau-ban-giao-ca'
            assert page.inner_text('#code')=='Chưa tạo'
            snap(page,'public-install')
            assert not errors
        finally:
            if child.poll() is None:child.terminate()
            child.wait(15)
            ui.close()
    result=dict(origin=origin,verified_files=count,hash=hashlib.sha256(archive.read_bytes()).hexdigest(),
        public_download_verified=True,windows_launch=True,order_created=False,payment_attempted=False,errors=errors,
        new_sales_until_ict=dt.datetime.fromtimestamp(p['until']-3600,dt.timezone(dt.timedelta(hours=7))).isoformat())
    (e/'browser22.json').write_text(json.dumps(result,indent=2))
    print(result)
if __name__=='__main__':main()
