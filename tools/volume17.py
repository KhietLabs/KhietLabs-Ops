"""Integration test with isolated local API servers. Only read the first two loopback profiles."""
import json,time,os
from pathlib import Path
from tests.test_p16 import Operations
from shiftops.reader16 import endpoint
from shiftops import watch15
from bench14 import metric
from shiftops.server import WatchQuery
from shiftops.teams import viewer

if __name__=='__main__':
    trial=Operations()
    trial.setUp()
    try:
        trial.create()
        trial.addCleanup(trial.app.state.links16.stop)
        root=Path(os.environ['SR_LAB'])/'lab'
        profiles=json.loads((root/'qa-private.json').read_bytes())[:2]
        assert [p['kind'] for p in profiles]==['zabbix','wazuh']
        report=dict(synthetic=True,loopback=True,measured=[],repeat=[],expected=14101)
        for x,n in zip(profiles,(2051,12050)):
            assert endpoint(x['kind'],x['url'])[0]=='127.0.0.1'
            start=time.perf_counter()
            data=trial.post('watch/configure',**x,save=True).json()
            rec=dict(kind=x['kind'],count=data['received'],added=data['add'],pages=data['pages'],fetch_ms=data['ms'],
                     total_ms=round((time.perf_counter()-start)*1000))
            print(rec,flush=True)
            assert rec['count']==rec['added']==n
            report['measured'].append(rec)
            second=trial.post('watch/control',id=data['id'],action='pull',rev=1).json()
            assert second['ok'] and second['changes']==0
            report['repeat'].append(dict(kind=x['kind'],received=second['received'],changes=second['changes']))
        t=time.perf_counter()
        first=trial.post('watch/query').json()
        report['cold_api_ms']=round((time.perf_counter()-t)*1000)
        assert first['total']==report['expected']
        report['metrics']=first['metrics']
        report['actual_count']=first['total']
        assert first['metrics']['clusters']==892
        assert first['metrics']['grouped']==14100
        principal=viewer.set(dict(name='admin',team='trial',role='admin',mfa=True))
        try:
            result=lambda:watch15.page(trial.teams.open['trial'],WatchQuery())
            report['hot_query_json']=metric(lambda:json.dumps(result()),30)
        finally:viewer.reset(principal)
        data=trial.c.get('/api/watch/clusters').json()
        assert len(data['rows'])==20
        r=data['rows'][0]
        assert trial.post('watch/query',cluster=r['cluster']).json()['total']==r['n']
        report['ok']=True
        Path(os.environ['SR_EVIDENCE'],'volume17.json').write_text(json.dumps(report,indent=2))
        print(report)
    finally:trial.doCleanups()
