import os,sys,subprocess,time,json
from pathlib import Path
from playwright.sync_api import sync_playwright
e=Path(os.environ['SR_EVIDENCE'])
s=Path(os.environ['SR_LAB'])
p=Path(os.environ['SR_PROJECT'])
def start(db,cmd=None,cwd=p):
    t=time.perf_counter()
    proc=subprocess.Popen(cmd or [sys.executable,'-B','-m','shiftops.server','--no-browser','--store',str(db)],cwd=cwd,stdout=subprocess.PIPE)
    u=proc.stdout.readline().decode().strip()
    assert u.startswith('http://127.0.0.1:'),u
    return proc,u,t
def snap(page,name):
    page.evaluate('document.fonts.ready')
    page.wait_for_timeout(230)
    page.screenshot(path=e/(name+'.png'))
def stats(page):
    return page.evaluate("""()=>({wide:document.documentElement.scrollWidth-innerWidth, clipped:[...document.querySelectorAll('header,nav,.app,main,aside,.sheet,.decision,.evidence,.datarow,.rowMain,.sub,.trace,.pair,.tag,.queueRow,.tick,.rowRight,button,.lead,h1')].filter(e=>e.clientWidth && e.scrollWidth>e.clientWidth+2).map(e=>e.tagName+'.'+e.className),vertical:[...document.querySelectorAll('.evidence,.decision,.sheet')].map(e=>e.scrollHeight-e.clientHeight)})""")
def browser(pw):return pw.chromium.launch(channel=os.environ.get('SR_BROWSER','msedge'),args=['--disable-gpu','--renderer-process-limit=2'])
if __name__=='__main__':
    proc,u,_=start(s/'preview.db')
    try:
        with sync_playwright() as pw:
            b=browser(pw)
            page=b.new_page(viewport={'width':1440,'height':900})
            page.on('pageerror',lambda x:print('pageerror',x))
            page.on('console',lambda x:print(x.type,x.text[:120]) if x.type=='error' else None)
            page.goto(u); page.wait_for_timeout(1250)
            for w,h,slug in [(1440,900,'before'),(1366,768,'before-short'),(390,844,'before-mobile')]:
                page.set_viewport_size({'width':w,'height':h})
                snap(page,slug);print(slug,stats(page))
            page.locator('.queueRow').first.click(timeout=3000)
            snap(page,'before-mobile-detail')
            page.set_viewport_size({'width':1440,'height':900})
            page.locator('#theme').click()
            page.locator('#language').click()
            snap(page,'before-dark')
            b.close()
    finally:
        proc.terminate();proc.wait()
