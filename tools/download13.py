"""Exercise static assets and a signed download via the local Wrangler runtime."""
import os, subprocess, json, time, secrets, hashlib
import httpx
from host13 import HOME,PROJECT,check,policy
from verify_delivery import verify
from shiftops.publisher import PUBLIC
from look import sync_playwright,browser,snap,e,s

def download(home,origin):
    expected=(home/'KhietLabs-Ops-14-Windows.zip').read_bytes()
    digest=hashlib.sha256(expected).hexdigest()
    with httpx.Client(base_url=origin,trust_env=False,timeout=35,follow_redirects=False) as http:
        state=http.get('/health').json()
        check(state['configured'] and state['saleOpen'],'health')
        page=http.get('/')
        check(page.status_code==200 and digest in page.text and '__TERMS__' not in page.text,'site')
        for p in ('/store.json','/bundle0.bin','/bundle1.bin','/index.html','/schema.sql'):
            check(http.get(p).status_code==404,'direct')
        res=http.get('/download')
        check(res.status_code==200 and res.headers.get('content-type')=='application/zip','download')
        check(res.content==expected,'content')
        result=s/('download-'+secrets.token_hex(5)+'.zip')
        result.write_bytes(res.content)
        files=verify(result,PUBLIC)
        return dict(bytes=len(expected),sha256=digest,files=files,direct_assets_blocked=True)

def main(home=None):
    from seller14 import FIELDS,render,validate,Invalid
    import shutil
    if home is None:home=HOME/'pilot'
    sandbox=s/('store-test-'+secrets.token_hex(6))
    sandbox.mkdir()
    shutil.copyfile(home/'store.json',sandbox/'store.json')
    shutil.copytree(home/'deploy',sandbox/'deploy',ignore=shutil.ignore_patterns('.wrangler','node_modules'))
    fixture=dict.fromkeys(FIELDS,'Demo <script>invalid</script>')
    fixture['support']='demo@example.invalid'
    try:validate(fixture)
    except Invalid:pass
    else:raise AssertionError('reserved email')
    fixture['support']='qa@khietlabs.local'
    policy_html=render(fixture)
    assert '<script>' not in policy_html and '&lt;script&gt;' in policy_html
    (sandbox/'deploy'/'public'/'policies.html').write_text(policy_html,'utf8')
    proc=subprocess.Popen(['node.exe',str(PROJECT/'tools'/'storefront13.cjs')],cwd=sandbox/'deploy',
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for line in proc.stdout:
            if line.startswith(b'STORE '):
                port=int(line.split()[1])
                break
            print(line.decode(errors='replace')[:130])
        else:raise ValueError('worker')
        url='http://127.0.0.1:'+str(port)
        stats=download(home,url)
        with httpx.Client(base_url=url,trust_env=False) as check_http:
            response=check_http.get('/policies')
            assert response.status_code==200 and response.text.replace('\r\n','\n')==policy_html
            assert 'frame-ancestors' in response.headers['Content-Security-Policy']
            assert check_http.get('/policies.html').status_code==404
            stats['policy_page']=True
        stats['local']=True
        stats['overflow']={}
        with sync_playwright() as pw:
            b=browser(pw)
            page=b.new_page()
            page.route('https://**/*',lambda r:r.abort())
            page.goto(url)
            for w in (1440,1024,768,390,320):
                page.set_viewport_size(dict(width=w,height=900))
                overflow=page.evaluate('document.documentElement.scrollWidth-innerWidth')
                stats['overflow'][w]=overflow
                assert overflow<=0
                if w in (1440,390):snap(page,'site14-'+str(w))
            b.close()
        print(stats)
        (e/'download14.json').write_text(json.dumps(stats,indent=2))
    finally:
        proc.stdin.close()
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate()
if __name__=='__main__':main()
