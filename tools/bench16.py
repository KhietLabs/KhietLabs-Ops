"""Compare P15 to P16 on the same page and the same vault with interleaved source activity."""
import json,os,secrets,statistics,time,subprocess,types,math
from pathlib import Path
from shiftops import watch15,watch14 as w,teams,links16
from shiftops.server import WatchQuery

def baseline():
    source=subprocess.check_output(['git','show','3ce7677:shiftops/watch15.py'],cwd=Path(__file__).resolve().parents[1])
    mod=types.ModuleType('shiftops.baseline15')
    mod.__package__='shiftops'
    exec(compile(source,'baseline15.py','exec'),mod.__dict__)
    return mod

def bench(n):
    root=Path(os.environ['SR_LAB'])
    store=teams.Vault(root/('bench16-'+secrets.token_hex(6)+'.klo'),create=True)
    try:
        with store.session(True) as db:
            w.schema(db)
            links16.schema(db)
            db.execute("INSERT INTO member(name,role) VALUES('operator','operator')")
            now=w.stamp()
            for i in range(n):
                w.ingest(db,dict(id='sample-'+str(i),source='local',title='Đường truyền dữ liệu '+str(i),
                   severity='major',status='local' if i<100 else 'resolved',services=['HN' if i%2 else 'DNG'],
                   url='',updated=now-i,start=now-i))
        token=teams.viewer.set(dict(name='operator',role='operator'))
        try:
            pages=WatchQuery()
            old=baseline()
            metrics={}
            results=[]
            for name,mod in [('p15',old),('p16',watch15)]:
                def read():
                    return json.dumps(mod.page(store,pages),ensure_ascii=False).encode()
                first=json.loads(read())
                assert first['total']==100 and len(first['rows'])==40
                results.append([r['id'] for r in first['rows']])
                stats={}
                for active in [False,True]:
                    durations=[]
                    for i in range(30):
                        if active:
                            with store.session() as db:
                                db.execute("INSERT INTO readings16(source,stamp,latency,total,changes,error) VALUES('p16',?,12,3,0,'')",(now+i,))
                        start=time.perf_counter()
                        data=read()
                        durations.append((time.perf_counter()-start)*1000)
                    durations.sort()
                    stats['after_poll' if active else 'warm']=dict(n=len(durations),p50=round(statistics.median(durations),2),p95=round(durations[math.ceil(.95*len(durations))-1],2))
                metrics[name]=stats
            assert results[0]==results[1]
            return dict(rows=n,open=100,returned=40,identical_page=True,ms=metrics)
        finally:teams.viewer.reset(token)
    finally:store.close()

if __name__=='__main__':
    result=[bench(n) for n in [1000,10000]]
    print(result)
    Path(os.environ['SR_EVIDENCE'],'perf16.json').write_text(json.dumps(result,indent=2))
