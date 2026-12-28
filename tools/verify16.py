"""Verify the live local HTTPS lab, persistence, automatic reads and privacy."""
import json,os,secrets,time
from pathlib import Path
from tests.test_p16 import Operations
from shiftops import reader16
from shiftops.inputs import Invalid

def run():
    lab=Path(os.environ['SR_LAB'])/'lab'
    profiles=json.loads((lab/'qa-private.json').read_bytes())
    report=dict(private_lab=True,synthetic_events=True,reads=[],polls=[],controlled_errors=[])
    case=Operations()
    case.setUp()
    try:
        case.create()
        manager=case.app.state.links16
        case.addCleanup(manager.stop)
        case.cfg=profiles[0]
        for x in profiles:
            assert reader16.endpoint(x['kind'],x['url'])[0]=='127.0.0.1'
            result=case.post('watch/configure',**x,save=True).json()
            report['reads'].append(dict(site=x['site'],kind=x['kind'],received=result['received'],added=result['add'],ms=result['ms']))
        assert case.post('watch/query').json()['total']==4
        for target,expected in [(dict(profiles[0],ca=''),'source_tls'),(dict(profiles[1],secret=secrets.token_urlsafe(32)),'source_denied')]:
            try:reader16.read(target)
            except Invalid as e:
                assert str(e)==expected
                report['controlled_errors'].append(str(e))
            else:raise AssertionError('request should fail')
        assert all(x['secret'].encode() not in case.c.get('/api/watch/links').content for x in profiles)
        original={x['id']:x['seen'] for x in case.links()}
        assert len(original)==3
        manager.start()
        print('Waiting one real 60 s interval',flush=True)
        stop=time.monotonic()+86
        while time.monotonic()<stop:
            rows=case.links()
            if all(x['seen']>original[x['id']] for x in rows):break
            time.sleep(2)
        for x in rows:
            sec=x['seen']-original[x['id']]
            assert 60<=sec<90 and x['status']=='online' and x['changes']==0
            report['polls'].append(dict(site=x['site'],after_s=sec,status=x['status'],changes=x['changes'],ms=x['latency']))
        report['after']=case.post('watch/query').json()['total']
        assert report['after']==4
        report['ok']=True
        print(report)
        Path(os.environ['SR_EVIDENCE'],'direct16.json').write_text(json.dumps(report,indent=2))
    finally:case.doCleanups()

if __name__=='__main__':run()
