"""Run locked synthetic scenarios against one revision per interpreter."""
import os,sys,hashlib,time,json
from pathlib import Path
tag=sys.argv[1]
assert tag in ('P4','P5')
sys.path.insert(0,os.environ['KL_BASE' if tag=='P4' else 'SR_PROJECT'])
from shiftops import policy
from shiftops.store import Store
from shiftops.scenarios import payload
e=Path(os.environ['SR_EVIDENCE'])
s=Path(os.environ['SR_LAB'])
lock=json.loads((e/'v4-lock.json').read_bytes())
def data(key):
    raw=(e/('v4-'+key+'.json')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==lock['hashes'][key]
    return json.loads(raw)
def score(keys,pred):
    labels=data(keys)
    assert len(labels)==len(pred)==240
    return {k:sum(a==x and b==y for a,b in zip(labels,pred))
            for k,x,y in [('TP',True,True),('FN',True,False),('FP',False,True),('TN',False,False)]}
def run(extra):
    db=Store(s/('bench-'+str(time.time_ns())+'.db'))
    out=[]
    for case in data('work'):
        k=case['id']
        facts={k:case['facts']} if case['facts'] else None
        frames=payload(case['scope'],[(k,'0')],[(k,'T-'+k,'open','desk-a',case['due'])],facts,case['at'])
        sid=db.ingest('test','import',*frames)
        if extra and not facts:
            from shiftops import attest
            attest.submit(db,sid,k,'classification','REF-'+k,case['at'],'ops-a')
            ref=db.detail(sid,k)['submissions'][0]['id']
            attest.decide(db,sid,ref,True,'lead-b',json.dumps(dict(version=1,source='lab',scope=case['scope'],eid=k,kind='classification',reference='REF-'+k,occurred=case['at'],outcome='routine')))
        out.append(db.page(db.next(sid))['info']['can_confirm'])
    return out
pred=dict(direct=[policy.related(a,b,x,y) for x,a,y,b in data('pairs')],confirm=run(False))
if tag=='P5':pred['confirm_with_simulated_routine_references']=run(True)
scores={k:score('truth' if k=='direct' else 'labels',v) for k,v in pred.items()}
print(tag,scores)
(e/(tag+'-audit4.json')).write_text(json.dumps(dict(tag=tag,version=policy.VERSION,scores=scores,predictions=pred),indent=2))
