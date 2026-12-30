"""Exercise a fresh Windows installation offline. No checkout request."""
import hashlib,json,secrets,subprocess,time,zipfile
from look import browser,sync_playwright,snap,e,s
from retail20 import keyfile,SHOP,ZIP,verify,PUBLIC
from win23 import NAME
def main():
    _,p=keyfile()
    origin=p['origin']
    setup=SHOP/NAME
    archive=SHOP/ZIP
    dest=s/('Bản mới '+secrets.token_hex(4))
    errors=[]
    count=verify(archive,PUBLIC)
    with zipfile.ZipFile(archive) as z:
        assert 'NANG-CAP-TU-19.cmd' in z.namelist() and json.loads(z.read('DEPENDENCIES.json'))['release']=='20.1.0-store'
    subprocess.run([setup,'--install-to',dest],check=True,timeout=110)
    assert subprocess.run([setup,'--install-to',dest],timeout=12).returncode==3
    subprocess.run([dest/'KhietLabs.exe','--verify'],check=True,timeout=80)
    app=dest/'KhietLabs Shift Review'
    exe=app/'runtime/python.exe'
    with sync_playwright() as pw:
        ui=browser(pw)
        page=ui.new_page(viewport=dict(width=1440,height=980))
        page.set_default_timeout(10000)
        page.on('pageerror',lambda err:errors.append(type(err).__name__))
        def rule(route):
            r=route.request
            if r.method=='GET' and r.url.startswith(('file:','http://127.0.0.1:')):route.continue_()
            else:errors.append('blocked');route.abort()
        page.route('**/*',rule)
        child=subprocess.Popen([exe,'-B','-m','shiftops.shop13','--no-browser','--host23'],cwd=app,stdout=subprocess.PIPE)
        try:
            assert child.stdout.readline().startswith(b'http://127.0.0.1:')
            page.goto((app/'local/MUA-KHIETLABS.html').as_uri())
            page.wait_for_selector('#auto23')
            assert page.is_hidden('#payment23') and page.locator('.lane23').count()==6
            snap(page,'welcome24')
            page.click('#auto23')
            assert page.inner_text('#score23 em')=='0'
            page.click('#offer23')
            page.click('#offer23')
            page.click('#purchase23')
            page.wait_for_selector('#accept')
            assert page.is_disabled('#buy') and page.inner_text('#code')=='Chưa tạo'
            assert '20.1' in page.inner_text('body')
            assert 'NANG-CAP-TU-19.cmd' in page.inner_text('#note') and 'NANG-CAP-TU-P20' not in page.content()
            assert '99.000' in page.inner_text('#price') and '30' in page.inner_text('#days') and page.inner_text('#seats')=='3'
            for key,link in [('terms','policies'),('support','support'),('sheet22','mau-ban-giao-ca')]:
                assert page.get_attribute('#'+key,'href')==origin+'/'+link
            snap(page,'plan24')
            page.click('#back23')
            page.click('#reset23')
            page.set_viewport_size(dict(width=320,height=860))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert not errors,errors
            (app/'local'/('stop-'+str(child.pid)+'.flag')).write_text('stop')
            assert child.wait(timeout=14)==0
        finally:
            ui.close()
            if child.poll() is None:child.terminate();child.wait(timeout=10)
    proof=dict(files=count,sha256=hashlib.sha256(setup.read_bytes()).hexdigest(),first_run=True,verified=True,overwrite_blocked=True,order_created=False,stopped=True)
    (e/'launch24.json').write_text(json.dumps(proof,indent=2))
    print(proof)
if __name__=='__main__':main()
