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
            while(document.querySelector('#eid')?.innerText!=='#'+id){
              if(performance.now()-t>3000)throw Error('stale row')
              await raf()
            }
        }else{
            let el=document.querySelector('#scrub'),k=i%2?'ArrowRight':'ArrowLeft'
            el.dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true}))
            while(document.querySelector(isP2?'h1':'.crumb').innerText.indexOf(i%2?'20:55':'20:54')===-1){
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
        tasks.append(dict(case=k,verified=check,clicks=n,modal=m,keys=0,scrolls=0,confirmations=0,check=desc))
        assert check
    def visible(sel,terms):
        el=page.locator(sel).first
        rc=el.bounding_box()
        return bool(rc and rc['y']>=0 and rc['y']+rc['height']<=768 and all(k in el.inner_text() for k in terms))
    if p2:
        page.locator('.changeRow').first.click()
        step('106',visible('.excerpt',['notice_due']),1,0,'notice_due')
    else:
        step('106',visible('.traceKey',['notice_due']),0,0,'notice_due')
    terms=['20:48','20:52','desk-a','desk-b']
    if not p2:
        preview={'117':visible('#row-117 .rowProof',terms),'121':visible('#row-121 .rowProof',['bằng chứng đóng'])}
        snap(page,tag+'-glance')
    for k in ['117','121']:
        page.click('#row-'+k)
        page.wait_for_function("sel=>document.querySelector('#eid')?.innerText===sel",arg='#'+k)
        if k=='117':
            step(k,visible('.change' if p2 else '.lead',terms),1,0,'receipt and rollback')
        else:
            step(k,'bằng chứng đóng' in page.inner_text('main' if p2 else '.lead'),1,0,'no closure')
        snap(page,tag+'-task'+k)
    for row in tasks:
        row['clicks_to_read']=row['clicks'] if p2 or row['case']=='106' else int(not preview[row['case']])
    procinfo=psutil.Process(proc.pid)
    cpu=lambda:sum(procinfo.cpu_times()[:2])
    st=cpu()
    out=dict(actions=tasks,select_ms=sample(page,'select'))
    if True:
        page.click('#replay');page.wait_for_selector('#present')
        if not p2:
            for _ in range(5):page.press('#scrub','ArrowRight')
        out['seek_ms']=sample(page,'seek')
        page.click('#present')
    out['cpu_actions_s']=round(cpu()-st,3)
    out['import10k']=[]
    for j in range(int(os.environ.get('KL_N',10))):
        if not p2:page.click('#actions')
        page.click('#import')
        options=dict(scope='lab',name='batch'+str(j),observed=at,ticket_time=at,event_source='monitor.lab',ticket_source='register.lab',filter_id='handover.v1')
        options['org']='team'
        for k,v in options.items():page.fill('dialog [name='+k+']',v)
        for k,v in dict(source='events.json',register='tickets.csv',receipt='receipt.json').items():page.set_input_files('dialog [name='+k+']',s/'10000'/v)
        page.click('dialog [type=checkbox]')
        page.fill('dialog [name=replay]',f'2026-12-14T14:00:{j:02}Z')
        st=cpu();t=time.perf_counter()
        page.click('dialog button.primary[type=submit]')
        page.locator('dialog').wait_for(state='hidden',timeout=30000)
        page.wait_for_selector('#raw')
        page.wait_for_function("()=>document.querySelector('.pager')?.innerText.includes('10000')")
        out['import10k'].append(dict(ms=round((time.perf_counter()-t)*1000,2),server_cpu_s=round(cpu()-st,3),peak_mib=round(procinfo.memory_info().peak_wset/2**20,2)))
    page.locator('.pager button').last.click()
    page.wait_for_function("()=>document.querySelector('.pager')?.innerText.includes('41')")
    if True:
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
        p2=False
        for historical in ([False,True] if os.environ.get('KL_RUN')=='2' else [True,False]):
            tag='P5' if historical else 'P6'
            if len(sys.argv)>1 and tag not in sys.argv:continue
            proc,u,_=start(s/('paired'+str(time.time_ns())+'.db'),cwd=Path(os.environ['KL_BASE']) if historical else p)
            page=b.new_page(viewport=dict(width=1366,height=768))
            page.set_default_timeout(6000)
            try:
                result[tag]=x=measure(page,proc)
                (e/(tag+'-measure'+os.environ.get('KL_RUN','')+'.json')).write_text(json.dumps(x,indent=2))
                print(tag,x['actions'],x['select_ms']['p95'],x.get('seek_ms',{}).get('p95'),x['import10k'],flush=True)
            except Exception:
                snap(page,'failed-'+tag)
                raise
            finally:
                proc.terminate();proc.wait()
                page.close()
        b.close()
