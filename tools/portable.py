from look import *
import statistics,psutil
root=s/'Thử gói sạch'/'KhietLabs Shift Review'
exe=root/'runtime/python.exe'
ext=s/'zoom-test'
ext.mkdir(exist_ok=True)
(ext/'manifest.json').write_text(json.dumps(dict(name='Local layout check',manifest_version=3,version='1.0',background=dict(service_worker='zoom.js'))))
(ext/'zoom.js').write_text("chrome.runtime.onInstalled.addListener(()=>{});")
res={'errors':[],'startup_ms':[],'peak_server_before_exit_mib':[]}
with sync_playwright() as pw:
    context=pw.chromium.launch_persistent_context(s/('profile-'+str(time.time_ns())),channel=os.environ.get('SR_BROWSER','msedge'),headless=True,
        args=['--disable-gpu','--renderer-process-limit=2',f'--disable-extensions-except={ext}',f'--load-extension={ext}'], viewport=dict(width=1440,height=900))
    try:
        for n in range(3):
            page=context.new_page()
            page.on('pageerror',lambda err:res['errors'].append(str(err)[:120]))
            page.on('console',lambda x:res['errors'].append(x.text[:150]) if x.type=='error' else None)
            proc,u,t=start(None,[exe,'-B','-m','shiftops.server','--no-browser'],root)
            try:
                page.goto(u)
                page.wait_for_selector('#raw',timeout=10000)
                page.evaluate('document.fonts.ready')
                res['startup_ms'].append(round((time.perf_counter()-t)*1000,2))
                res['peak_server_before_exit_mib'].append(round(psutil.Process(proc.pid).memory_info().peak_wset/2**20,2))
                print(res,flush=True)
                if n==2:
                    snap(page,'portable')
                    res['median_ms']=statistics.median(res['startup_ms'])
                    (e/'portable.json').write_text(json.dumps(res,indent=2))
                    worker=context.service_workers[0] if context.service_workers else context.wait_for_event('serviceworker',timeout=3500)
                    zoom=worker.evaluate("""async()=>{const [tab]=await chrome.tabs.query({active:true,lastFocusedWindow:true});await chrome.tabs.setZoom(tab.id,1.25);return await chrome.tabs.getZoom(tab.id)}""")
                    page.wait_for_timeout(350)
                    res['zoom']=zoom
                    res['viewport']=page.evaluate('[innerWidth,innerHeight,devicePixelRatio]')
                    res['layout']=page.evaluate("""()=>({wide:document.documentElement.scrollWidth-innerWidth,clipped:[...document.querySelectorAll('header,main,footer,.row,.panel,.sheet,button:not(.point)')].filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+2).map(x=>x.className)})""")
                    page.click('#decide')
                    page.wait_for_timeout(280)
                    res['drawer']=page.evaluate("document.querySelector('.panel').getBoundingClientRect().right<=innerWidth")
                    page.keyboard.press('Escape')
                    page.wait_for_timeout(220)
                    assert res['drawer'] and res['layout']==dict(wide=0,clipped=[])
                    print(res)
                    snap(page,'native-zoom')
                    assert zoom==1.25 and res['viewport'][0]==1152
                    (e/'portable.json').write_text(json.dumps(res,indent=2))
            finally:
                proc.terminate();proc.wait()
                page.close()
    finally:context.close()
