"""Measure real form submission to the second browser frame after fresh record details."""
from look import *
import math,statistics

def roundtrip(a,url):
    a.goto(url)
    a.wait_for_selector('#raw')
    values=[]
    for j in range(6):
        a.click('#actions')
        a.click('#import')
        fields=dict(scope='lab',name='frame'+str(j),observed='2026-12-14T14:00:00Z',
                    ticket_time='2026-12-14T14:00:00Z',event_source='monitor.lab',ticket_source='register.lab',
                    filter_id='handover.v1',org='team')
        for k,v in fields.items():a.fill('dialog [name='+k+']',v)
        for k,v in dict(source='events.json',register='tickets.csv',receipt='receipt.json').items():
            a.set_input_files('dialog [name='+k+']',s/'10000'/v)
        a.click('dialog [type=checkbox]')
        a.fill('dialog [name=replay]',f'2026-12-14T14:00:{j:02}Z')
        latency=a.evaluate("""async name=>{
            const raf=()=>new Promise(r=>requestAnimationFrame(r))
            const t=performance.now()
            document.querySelector('dialog button.primary[type=submit]').click()
            while(document.querySelector('dialog')||!document.querySelector('#raw')||
               !document.querySelector('#shift')?.innerText.includes(name)||
               !document.querySelector('.pager')?.innerText.includes('10000')){
              if(performance.now()-t>16000)throw Error('frame timeout')
              await raf()
            }
            await raf()
            return +(performance.now()-t).toFixed(2)
        }""",fields['name'])
        if j:values.append(latency)
    return values

if __name__=='__main__':
    samples={'P7':[],'P8':[]}
    with sync_playwright() as pw:
        b=browser(pw)
        try:
            for n in ('P7','P8','P8','P7'):
                pr,url,_=start(s/('frames-'+str(time.time_ns())+'.db'),cwd=Path(os.environ['KL_BASE']) if n=='P7' else p)
                a=b.new_page(viewport=dict(width=1366,height=768))
                try:
                    data=roundtrip(a,url)
                    print(n,data,flush=True)
                    samples[n].extend(data)
                finally:
                    a.close()
                    pr.terminate();pr.wait()
        finally:b.close()
    result={n:dict(samples=v,p50=statistics.median(v),p95=sorted(v)[math.ceil(len(v)*.95)-1]) for n,v in samples.items()}
    (e/'frames.json').write_text(json.dumps(result,indent=2))
    print(result)
