"""Paired local ingestion without browser polling. Execute in an isolated scratch directory."""
import os,pathlib,subprocess,sys,json,time,statistics,math
s=pathlib.Path(os.environ['SR_LAB'])
e=pathlib.Path(os.environ['SR_EVIDENCE'])
if len(sys.argv)>1:
    root=pathlib.Path(os.environ['KL_BASE' if sys.argv[1]=='P6' else 'SR_PROJECT'])
    sys.path[:0]=[str(root),str(root/'tools')]
    from measure import dataset
    from shiftops.store import Store
    from shiftops.demo import CONFIG
    payload=dataset(10000)+[None]
    data=[]
    for x in range(6):
        db=Store(s/('isotest'+str(time.time_ns())+'.db'))
        start=time.perf_counter_ns()
        sid=db.ingest('test','import',payload,dict(CONFIG),'lab')
        page=db.page(sid)
        assert page['count']==10000
        if x:data.append(round((time.perf_counter_ns()-start)/1e6,2))
    print(json.dumps(data))
else:
    values={k:[] for k in ('P6','P7')}
    for k in ['P6','P7','P7','P6','P7','P6','P6','P7']:
        values[k].extend(json.loads(subprocess.check_output([sys.executable,'-B',__file__,k])))
    result={k:dict(n=len(v),median=round(statistics.median(v),2),p95=sorted(v)[math.ceil(len(v)*.95)-1],samples=v) for k,v in values.items()}
    print(result)
    (e/'engine.json').write_text(json.dumps(result,indent=2))
