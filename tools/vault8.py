"""Alternating, single-machine DPAPI transactions on 10,000 synthetic records."""
import os,sys,json,subprocess,time,secrets,statistics,math
from pathlib import Path
s,e,p,old=(Path(os.environ[k]) for k in ('SR_LAB','SR_EVIDENCE','SR_PROJECT','KL_BASE'))
if len(sys.argv)>1:
    root=old if sys.argv[1]=='P7' else p
    sys.path[:0]=[str(root),str(root/'tools')]
    from measure import dataset
    from shiftops.teams import Teams,viewer
    from shiftops.demo import CONFIG
    mgr=Teams(s/('bench'+str(time.time_ns())+'.db'))
    ident=mgr.login('test','sample',secrets.token_urlsafe(22),True)['identity']
    v=mgr.open['test']
    viewer.set(ident)
    sid=v.ingest('test','import',dataset(10000)+[None],dict(CONFIG),'test')
    assert v.page(sid)['count']==10000
    samples=[]
    for i in range(13):
        start=time.perf_counter()
        r=v.draft(sid,'5',0,i,dict(owner='desk-a',note='review '+str(i)))
        elapsed=round((time.perf_counter()-start)*1000,3)
        assert r['version']==i+1 and v.detail(sid,'5')['draft']['version']==i+1
        if i>=3:samples.append(elapsed)
    print(json.dumps(dict(values=samples,size=v.path.stat().st_size)))
    v.close()
else:
    raw={k:[] for k in ('P7','P8')}
    for n in ('P7','P8','P8','P7'):
        raw[n].append(json.loads(subprocess.check_output([sys.executable,'-B',__file__,n])))
    data={}
    for n,reps in raw.items():
        series=[x for r in reps for x in r['values']]
        data[n]=dict(median=statistics.median(series),p95=sorted(series)[18],runs=reps)
    (e/'vault.json').write_text(json.dumps(data,indent=2))
    print(data)
