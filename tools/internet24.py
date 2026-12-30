"""Read-only, bounded HTTPS observations against the KhietLabs public service."""
import httpx, time, json, secrets, math, re, os
from pathlib import Path
from statistics import median
def run(count=36,interval=10):
    path=Path(os.environ['SR_EVIDENCE'])/'internet24.json'
    out=[]
    for _ in range(count):
        start=int(time.time())
        n=secrets.token_hex(12)
        entry=dict(at=start,ok=False)
        try:
            with httpx.Client(trust_env=False,timeout=7,follow_redirects=False) as client:
                tic=time.perf_counter()
                r=client.get('https://khietlabs-ops.khietlabs.workers.dev/health',params={'sample':n},headers={'Cache-Control':'no-store','X-KhietLabs-Check':'22'})
                ms=round(1000*(time.perf_counter()-tic),1)
                edge=r.headers.get('cf-ray','').split('-')[-1]
                ok=r.status_code==200 and r.json().get('service')=='KhietLabs' and r.json()['configured'] and 'no-store' in r.headers.get('cache-control','')
                entry.update(ms=ms,status=r.status_code,ok=ok,edge=edge if re.fullmatch('[A-Z]{3}',edge) else None)
        except Exception as exc:entry['error']=type(exc).__name__
        out.append(entry)
        values=sorted(x['ms'] for x in out if x['ok'])
        result=dict(method='GET /health',hosts=1,expected=count,observations=len(out),ok=len(values),elapsed=int(time.time())-out[0]['at'],median_ms=median(values) if values else None,p95_ms=values[math.ceil(len(values)*.95)-1] if values else None,samples=out)
        path.write_text(json.dumps(result,indent=2))
        if len(out)<count:time.sleep(interval)
    print({k:v for k,v in result.items() if k!='samples'})
if __name__=='__main__':run()
