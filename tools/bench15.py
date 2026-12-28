"""Repeatable P14 vs P15 read benchmark on the same encrypted Windows test vault."""
import json,os,secrets
from pathlib import Path
from bench14 import metric
from shiftops import teams,watch14 as w,watch15 as desk
from shiftops.server import WatchQuery

def measure(n):
    folder=Path(os.environ['SR_LAB'])
    store=teams.Vault(folder/('perf15-'+secrets.token_hex(7)+'.klo'),create=True)
    try:
        with store.session(True) as db:
            w.schema(db)
            db.execute("INSERT INTO member(name,role) VALUES('operator','operator')")
            t=w.stamp()
            for i in range(n):
                w.ingest(db,dict(id='qa-'+str(i),source='local',title='Đường truyền dữ liệu '+str(i),
                    severity='major',status='local' if i<100 else 'resolved',services=['HN' if i%2 else 'DNG'],
                    url='',updated=t-i,start=t-i))
        token=teams.viewer.set(dict(name='operator',role='operator'))
        try:
            first=WatchQuery()
            history=WatchQuery(tab='history')
            search=WatchQuery(tab='history',query='duong truyen '+str(n-1))
            before=lambda:json.dumps(w.snapshot(store),ensure_ascii=False).encode()
            read=lambda f=first:json.dumps(desk.page(store,f),ensure_ascii=False).encode()
            cold=metric(read,1)['p50_ms']
            assert json.loads(read())['total']==100
            assert json.loads(read(history))['total']==n-100
            first_search=metric(lambda:read(search),1)['p50_ms']
            assert json.loads(read(search))['total']==1
            result=dict(rows=n,active=100,p14_bytes=len(before()),p15_bytes=len(read()),
                first_page_ms=cold,first_search_ms=first_search,
                p14_warm=metric(before,30),p15_warm=metric(read,30),
                p15_history=metric(lambda:read(history),15),p15_search=metric(lambda:read(search),10))
            print(result,flush=True)
            return result
        finally:teams.viewer.reset(token)
    finally:store.close()
if __name__=='__main__':
    results=[measure(n) for n in [1000,10000]]
    Path(os.environ['SR_EVIDENCE'],'perf15.json').write_text(json.dumps(dict(
        method='Windows Vault, synthetic, same data / first 1000 vs 40 rows / SQLite and JSON, no browser or network',
        results=results),indent=2))
