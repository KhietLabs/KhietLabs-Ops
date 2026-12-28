"""Test the encrypted local data path on generated rows. No network or real accounts."""
import os, math, json, time, secrets
from pathlib import Path
from shiftops import teams, watch14 as w

def metric(fn,n):
    timings=[]
    for _ in range(n):
        t=time.perf_counter()
        fn()
        timings.append((time.perf_counter()-t)*1000)
    timings.sort()
    return dict(n=n,p50_ms=round(timings[n//2],2),p95_ms=round(timings[math.ceil(n*.95)-1],2))

def run():
    stats=[]
    for total in (1000,10000):
        file=Path(os.environ['SR_LAB'])/('bench14-'+secrets.token_hex(6)+'.klo')
        store=teams.Vault(file,create=True)
        try:
            with store.session(True) as db:
                w.schema(db)
                db.execute("INSERT INTO member(name,role) VALUES('qa','operator')")
                for i in range(total):
                    w.ingest(db,dict(id=f'qa-{i}',source='local',title=f'Demo incident {i}',severity='major',
                        status='local' if i<100 else 'resolved',services=['ISP'],url='',updated=w.stamp()-i,start=w.stamp()-i))
            def read():
                snap=w.snapshot(store)
                assert len(snap['rows'])==1000 and snap['truncated']==(total>1000)
                assert sum(r['stage']=='new' for r in snap['rows'])==100
                json.dumps(snap,ensure_ascii=False).encode()
            def write():
                with store.session(True) as db:
                    w.log(db,'qa-1','qa','note','Synthetic progress update')
                    db.execute("UPDATE watch14 SET rev=rev+1 WHERE id='qa-1'")
            read()
            stats.append(dict(total=total,active=100,returned=1000,snapshot_and_json=metric(read,40),
                encrypted_note_and_fsync=metric(write,20),bytes=file.stat().st_size))
        finally:store.close()
        other=teams.Vault(file)
        try:
            assert len(w.trail(other,'qa-1'))==21
        finally:other.close()
    print(stats)
    (Path(os.environ['SR_EVIDENCE'])/'bench14.json').write_text(json.dumps(dict(synthetic=True,network=False,
        mode='Windows Vault / single process / warm data / no rendering',reopen=True,datasets=stats),indent=2))
if __name__=='__main__':run()
