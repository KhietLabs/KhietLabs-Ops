"""Evaluate the unchanged baseline in separate interpreter. No oracle passed to Store."""
import sys,os,hashlib,json,sqlite3,time
from pathlib import Path
E=Path(os.environ['SR_EVIDENCE'])/'holdout'
S=Path(os.environ['SR_LAB'])
P1=sys.argv[1]=='p1'
sys.path.insert(0,os.environ['KL_BASE' if P1 else 'SR_PROJECT'])
from shiftops.store import Store
from shiftops.demo import datasets
from shiftops.core import review
sys.path.append(os.environ['SR_PROJECT']+'/shiftops')
import importlib.util
spec=importlib.util.spec_from_file_location('shiftops.factories',Path(os.environ['SR_PROJECT'])/'shiftops/scenarios.py')
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
lock=json.loads((E/'lock.json').read_bytes())
def load(k):
    raw=(E/(k+'.json')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==lock[k]
    return json.loads(raw)
def test(with_log):
    data=load('inputs')
    db=Store(S/(str(time.time_ns())+'.db'))
    pred=[]
    for case in data:
        key=case['id']
        for m in case['frames']:
            events=[(key,'77' if m['closed'] else '0')] if m['event'] else []
            tickets=[(key,'N-'+key,'closed' if m['closed'] else 'open',m['owner'],m['due'])] if m['ticket'] else []
            facts={key:m['facts']} if m['facts'] and with_log else None
            sid=db.ingest('audit','import',*mod.payload(case['scope'],events,tickets,facts,m['at'],m['source'],not m['outage']))
        info=db.page(sid)
        child=db.next(sid)
        allowed=db.page(child)['info']['can_confirm']
        pred.append((bool(info['info']['unique_ids']),not info['info']['eligible_for_review'],allowed,not info['items']))
    truth=load('oracle')
    counts={k:0 for k in ['tp','fp','fn','tn','unknown','positive_unknown','lost','unsafe','blocked_valid']}
    errors=[]
    for n,((flag,unknown,ok,gone),label) in enumerate(zip(pred,truth)):
        pos=label['action']
        counts[['tn','fn','fp','tp'][int(pos)+2*int(flag)]]+=1
        counts['unknown']+=unknown
        counts['positive_unknown']+=pos and unknown
        counts['lost']+=gone and label['carry']
        counts['unsafe']+=ok and label['block']
        counts['blocked_valid']+=not ok and not label['block']
        if pos!=flag:errors.append(n)
    print(counts,flush=True)
    return dict(counts=counts,errors=errors,pred=pred)
out=dict(no_journal=test(False),with_journal=test(True))
for label in ('base','noc'):
    parts,config=datasets(label)
    r=review(*parts,**config)
    out[label]=sorted(set(i['event'] for i in r['findings']))
    assert out[label]==json.loads((E/'baseline21.json').read_bytes())[label]['flagged']
if not P1:
    from shiftops.policy import related
    pairs=[related(*x) for x in load('pair-inputs')]
    labels=load('pair-oracle')
    out['pairs']=dict(false_merge=sum(p and not y for p,y in zip(pairs,labels)),false_split=sum(y and not p for p,y in zip(pairs,labels)),same=sum(labels),total=len(pairs))
    print(out['pairs'])
with (E/(sys.argv[1]+'.json')).open('x') as f:json.dump(out,f)
