"""Exercise catch-up, interrupted scroll, atomic watermark and group claim. Fake transport, real vault."""
import json,os,time,secrets
from pathlib import Path
from datetime import datetime
from unittest.mock import patch
from shiftops import reader16 as reader
from tests.test_p16 import Operations
from shiftops.inputs import Invalid

class Replay:
    def __init__(self):
        self.base=int(time.time())-3540
        self.fault=False
        self.cleared=0
        self.range=range(52000)
    def post(self,profile,query,mode='start'):
        if mode=='clear':
            assert query['scroll_id']==['test-scroll']
            self.cleared+=1
            return {}
        if mode=='start':
            bounds=query['query']['bool']['filter'][0]['range']['timestamp']
            def num(k):
                return min(52000,max(0,int(datetime.fromisoformat(bounds[k]).timestamp()-self.base)*16))
            self.range=range(num('gte'),num('lt'))
            self.position=0
        else:
            assert mode=='next' and query['scroll_id']=='test-scroll'
            if self.fault:raise Invalid('source_timeout')
        rows=[]
        for i in self.range[self.position:self.position+500]:
            rows.append(dict(_id=str(i+1),_source=dict(id=str(i+1),timestamp=reader.utc(self.base+i//16),
                        rule=dict(id='1510',level=13,description='Synthetic event'),agent=dict(name='demo-'+str(i//16)))))
        self.position+=len(rows)
        return dict(_scroll_id='test-scroll',timed_out=False,_shards=dict(total=1,successful=1,failed=0),
               hits=dict(total=dict(value=len(self.range),relation='eq'),hits=rows))

if __name__=='__main__':
    trial=Operations()
    trial.setUp()
    try:
        trial.create()
        trial.addCleanup(trial.app.state.links16.stop)
        trial.cfg={'secret':secrets.token_hex(24)}
        replay=Replay()
        out=dict(transport='synthetic response pages',expected=52000)
        with patch.object(reader,'post',side_effect=replay.post):
            now=time.perf_counter()
            a=trial.post('watch/configure',kind='wazuh',site='LAB',url='https://example.invalid',user='test',
                         secret=trial.cfg['secret'],period=300,save=True).json()
            out['first_added']=a['add']
            assert a['backlog'] and 0<a['add']<52000
            print(out,flush=True)
            mark=trial.links()[0]
            def pull():return trial.post('watch/control',action='pull',id=a['id'],rev=1).json()
            replay.fault=True
            assert pull()['issue']=='source_timeout'
            after=trial.links()[0]
            assert after['seen']==mark['seen'] and after['backlog']
            out['cursor_retained_after_timeout']=True
            replay.fault=False
            b=pull()
            assert b['ok'] and a['add']+b['changes']==52000
            out.update(second_added=b['changes'],overlap_skipped=b['received']-b['changes'],cleared=replay.cleared)
            assert not trial.links()[0]['backlog']
            out['import_with_failure_ms']=round(1000*(time.perf_counter()-now))
        start=time.perf_counter()
        first=trial.post('watch/query').json()
        assert first['total']==52000
        out['first_api_ms']=round((time.perf_counter()-start)*1000)
        out['metrics']=first['metrics']
        x=trial.c.get('/api/watch/clusters').json()['rows'][0]
        start=time.perf_counter()
        trial.post('watch/group-claim',cluster=x['cluster'],count=x['n'],rev=x['rev'],note='Điều phối thử')
        out['group_claim_ms']=round((time.perf_counter()-start)*1000)
        start=time.perf_counter()
        updated=trial.post('watch/query').json()
        out['read_after_claim_ms']=round((time.perf_counter()-start)*1000)
        assert updated['counts']['mine']==x['n']==16
        from bench14 import metric
        out['warm_end_to_end_40_rows']=metric(lambda:trial.post('watch/query'),30)
        t=time.perf_counter()
        performance=trial.c.get('/api/watch/performance?days=1').json()
        assert performance['total']['total']==52000
        out['sla_report_ms']=round((time.perf_counter()-t)*1000)
        out.update(ok=True,verified_open=updated['total'],verified_claimed=x['n'])
        Path(os.environ['SR_EVIDENCE'],'stress17.json').write_text(json.dumps(out,indent=2))
        print(out)
    finally:trial.doCleanups()
