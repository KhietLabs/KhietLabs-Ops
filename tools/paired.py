"""Measure identical scripted paths against the two local builds. No benchmark of people."""
from look import *
import psutil,statistics,math
at='2026-12-14T14:00:00Z'
def sample(page,command):
    result=page.evaluate("""async ([command,isP2])=>{
    let samples=[]
    const raf=()=>new Promise(r=>requestAnimationFrame(r))
    for(let i=0;i<65;i++){
        const id=i%2?'106':'117',t=performance.now()
        if(command==='select'){
            document.getElementById('row-'+id).click()
            while(document.querySelector(isP2?'#eid':'.eyebrow .mono')?.innerText!=='#'+id){
              if(performance.now()-t>3000)throw Error('stale row')
              await raf()
            }
        }else{
            let el=document.querySelector('#scrub'),k=i%2?'ArrowRight':'ArrowLeft'
            el.dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true}))
            while(document.querySelector('h1').innerText.indexOf(i%2?'20:55':'20:54')===-1){
                if(performance.now()-t>3000)throw Error(document.querySelector('h1').innerText)
                await raf()
            }
        }
        await raf()
        if(i>=5)samples.push(+(performance.now()-t).toFixed(2))
    }
    return samples
    }""",[command,p2])
    return dict(samples=result,p50=round(statistics.median(result),2),p95=sorted(result)[math.ceil(len(result)*.95)-1])
def measure(page,proc):
    page.goto(u)
    page.wait_for_selector('#raw')
    page.evaluate("document.fonts.ready")
    tasks=[]
    def step(k,check,n,m,desc):
        tasks.append(dict(case=k,verified=check,clicks=n,modal=m,check=desc))
        assert check
    if not p2 and 'headless' not in sys.argv:
        for w,h in [(1366,768),(1440,900),(1920,1080),(2560,1080),(390,844)]:
            page.set_viewport_size(dict(width=w,height=h))
            if w==390:page.click('#row-106')
            for idx,variant in enumerate(['vi-light','en-light','en-dark','vi-dark']):
                if idx:
                    if w==390:page.keyboard.press('Escape')
                    page.click('#language' if idx in (1,3) else '#theme')
                    if w==390:page.click('#row-106')
                snap(page,f'P1-{w}-{variant}')
            if w==390:page.keyboard.press('Escape')
            page.click('#theme')
        page.set_viewport_size(dict(width=1366,height=768))
    elif p2:snap(page,'P2-paired')
    def raw(k,fields,n):
        page.click('#raw')
        page.wait_for_selector('dialog pre')
        x=page.inner_text('dialog pre')
        step(k,all(f in x for f in fields),n,1,'raw keys '+str(fields))
        page.keyboard.press('Escape')
    if p2:
        page.locator('.changeRow').first.click()
        step('106','notice_due' in page.inner_text('.excerpt'),1,0,'notice_due')
    else:raw('106',['notice_due'],1)
    page.click('#row-117')
    page.wait_for_function("sel=>document.querySelector(sel)?.innerText==='#117'",arg='#eid' if p2 else '.eyebrow .mono')
    if p2:
        text=page.inner_text('.change')
        step('117',all(k in text for k in ['20:48','20:52','desk-a','desk-b']),1,0,'receipt and rollback')
    else:
        text=page.inner_text('main')
        if all(k in text for k in ['20:48','20:52','desk-a','desk-b']):step('117',True,1,0,'visible times and owners')
        else:raw('117',['accepted_at','applied','desk-b','desk-a'],2)
    snap(page,tag+'-task117')
    page.click('#row-121')
    page.wait_for_function("sel=>document.querySelector(sel)?.innerText==='#121'",arg='#eid' if p2 else '.eyebrow .mono')
    text=page.inner_text('main')
    step('121','bằng chứng đóng' in text,1,0,'no closure')
    tasks[-1].update(previous_scope_visible='2 / 2' in text and '20:30' in text)
    snap(page,tag+'-task121')
    procinfo=psutil.Process(proc.pid)
    cpu=lambda:sum(procinfo.cpu_times()[:2])
    st=cpu()
    out=dict(actions=tasks,select_ms=sample(page,'select'))
    if p2:
        page.click('#replay');page.wait_for_selector('#present')
        out['seek_ms']=sample(page,'seek')
        page.click('#present')
    out['cpu_actions_s']=round(cpu()-st,3)
    out['import10k']=[]
    for j in range(5):
        page.click('#import')
        options=dict(scope='lab',name='batch'+str(j),observed=at,ticket_time=at,event_source='monitor.lab',ticket_source='register.lab',filter_id='handover.v1')
        if p2:options['org']='team'
        for k,v in options.items():page.fill('dialog [name='+k+']',v)
        for k,v in dict(source='events.json',register='tickets.csv',receipt='receipt.json').items():page.set_input_files('dialog [name='+k+']',s/'10000'/v)
        page.click('dialog [type=checkbox]')
        page.fill('dialog [name=replay]',f'2026-12-14T14:0{j}:00Z')
        st=cpu();t=time.perf_counter()
        page.click('dialog button[type=submit]')
        page.locator('dialog').wait_for(state='hidden',timeout=30000)
        page.wait_for_selector('#raw')
        page.wait_for_function("()=>document.querySelector('.pager')?.innerText.includes('10000')")
        out['import10k'].append(dict(ms=round((time.perf_counter()-t)*1000,2),server_cpu_s=round(cpu()-st,3),peak_mib=round(procinfo.memory_info().peak_wset/2**20,2)))
    page.locator('.pager button').last.click()
    page.wait_for_function("()=>document.querySelector('.pager')?.innerText.includes('41')")
    if p2:
        page.locator('#eid').wait_for()
        page.wait_for_timeout(200)
        current=page.inner_text('#eid')
        page.reload()
        page.wait_for_selector('#eid')
        page.wait_for_timeout(250)
        assert current==page.inner_text('#eid') and '41' in page.inner_text('.pager')
        out['page2_reload']=True
    return out

if __name__=='__main__':
    result={}
    with sync_playwright() as pw:
        b=browser(pw)
        for p2 in [False,True]:
            tag='P2' if p2 else 'P1'
            if len(sys.argv)>1 and tag not in sys.argv:continue
            proc,u,_=start(s/('paired'+str(time.time_ns())+'.db'),cwd=p if p2 else Path(os.environ['KL_BASE']))
            page=b.new_page(viewport=dict(width=1366,height=768))
            page.set_default_timeout(6000)
            try:
                result[tag]=x=measure(page,proc)
                (e/(tag+'-measure.json')).write_text(json.dumps(x,indent=2))
                print(tag,x['actions'],x['select_ms']['p95'],x.get('seek_ms',{}).get('p95'),x['import10k'],flush=True)
            except Exception:
                snap(page,'failed-'+tag)
                raise
            finally:
                proc.terminate();proc.wait()
                page.close()
        b.close()
