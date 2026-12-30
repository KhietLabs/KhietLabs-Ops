"""KhietLabs tools. Only GETs to the approved store, no customer data."""
from hashlib import sha256
import sys,json
from urllib.parse import urlparse,parse_qs
from look import browser,sync_playwright,e,snap
from retail20 import SHOP,PROJECT,ASSETS,keyfile
routes={'/ban-giao-ca-noc-zabbix':'noc24.html','/ban-giao-ca-soc-wazuh':'soc24.html','/kiem-tra-wan':'wan24.html'}
def main(remote):
    origin=keyfile()[1]['origin']
    assert origin=='https://khietlabs-ops.khietlabs.workers.dev'
    base=SHOP/'deploy/public'
    prefix='public-' if remote else ''
    files=[*routes.values(),'guide24.js','guide24.css']
    policy=next(s.split('"')[1] for s in (PROJECT/'cloud/worker.mjs').read_text('utf8').splitlines() if "font-src 'self'" in s and "connect-src 'self'" in s)
    errors=[];layout={};calls=[];results=[];nonces=set()
    stale=False
    with sync_playwright() as pw:
        ui=browser(pw)
        page=ui.new_page(locale='vi-VN',reduced_motion='reduce')
        page.set_extra_http_headers({'X-KhietLabs-Check':'22'})
        page.set_default_timeout(18000)
        page.on('pageerror',lambda err:errors.append(type(err).__name__))
        page.on('console',lambda v:errors.append(v.text[:105]) if v.type=='error' else None)
        def intercept(route):
            req=route.request; u=urlparse(req.url); path=u.path
            name=routes.get(path,path[1:])
            allowed=['guide24.css','guide24.js','mark.svg',*[v for v in ASSETS if v.endswith('.woff2')]]
            if req.method!='GET' or not req.url.startswith(origin+'/') or (path not in routes and name not in allowed and path!='/wan24/ping'):
                errors.append('unexpected_request')
                return route.abort()
            calls.append(path)
            if path=='/wan24/ping':
                nonce=parse_qs(u.query)['nonce'][0]
                assert len(nonce)==32 and nonce not in nonces
                nonces.add(nonce)
                if remote:return route.continue_()
                return route.fulfill(json=dict(nonce='stale' if stale else nonce,service='KhietLabs-WAN-24',edge='TST'),headers={'Cache-Control':'no-store'})
            if remote:return route.continue_()
            kind={'js':'text/javascript','css':'text/css','woff2':'font/woff2','svg':'image/svg+xml','html':'text/html'}[name.split('.')[-1]]
            route.fulfill(path=base/name,content_type=kind,headers={'Content-Security-Policy':csp} if path in routes else {})
        page.route('**/*',intercept)
        for path,name in routes.items():
            wan=name=='wan24.html'
            csp=policy if wan else policy.replace("connect-src 'self'","connect-src 'none'")
            for w in ([1440,390] if remote else [1440,768,390,320]):
                page.set_viewport_size(dict(width=w,height=980 if w>=760 else 860))
                page.goto('about:blank')
                r=page.goto(origin+path)
                assert r.status==200 and r.headers['content-security-policy']==csp
                page.evaluate('document.fonts.ready')
                key=('webWan24' if wan else name.split('.')[0])+'-'+str(w)
                if wan:
                    stale=not remote and w==320
                    if w in (1440,320):
                        page.click('#measure')
                        page.wait_for_selector('#download:enabled',timeout=47000)
                        with page.expect_download() as dl:page.click('#download')
                        report=json.loads(dl.value.path().read_bytes())
                        assert report['attempts']==6 and report['ok']==(0 if stale else 6),report
                        results.append(report)
                else:
                    count=len(calls)
                    page.fill('#owner','')
                    assert page.is_disabled('#txt')
                    page.fill('#owner','<b>Linh</b>')
                    assert page.locator('#output b').count()==0 and '<b>Linh</b>' in page.inner_text('#output')
                    page.fill('#owner','Linh')
                    page.select_option('#minutes','15')
                    boxes=page.locator('.checks input')
                    assert boxes.count()==4
                    for item in boxes.all():item.check()
                    assert 'Đã rà soát' in page.inner_text('#progress')
                    with page.expect_download() as dl:page.click('#txt')
                    txt=dl.value.path().read_text('utf-8-sig')
                    assert 'Linh' in txt and 'ICT' in txt and '□' not in txt and all(v.endswith('.woff2') or v=='/mark.svg' for v in calls[count:]),(calls[count:],len(txt))
                    boxes.last.uncheck()
                    assert '□' in page.inner_text('#output')
                page.evaluate('window.scrollTo(0,0)')
                layout[key]=page.evaluate("Math.max(0,document.documentElement.scrollWidth-innerWidth,...[...document.querySelectorAll('main,.paper,.edit,.workspace')].map(x=>x.scrollWidth-x.clientWidth))")
                if w in (1440,390):snap(page,prefix+key)
                print(key,layout[key],flush=True)
        ui.close()
    assert not errors and max(layout.values())<=1,(errors[:4],layout)
    proof=dict(ok=True,public=remote,layout=layout,stale_rejected=(len(results)==2 and results[1]['failed']==6) if not remote else None,results=results,orders=0,
               hashes={f:sha256((base/f).read_bytes()).hexdigest() for f in files})
    (e/(prefix+'guide24.json')).write_text(json.dumps(proof,indent=2))
if __name__=='__main__':main('--remote' in sys.argv)
