"""Run once per build, without labels until all responses are collected."""
import hashlib,json,os,sys,time
from pathlib import Path
root=Path(os.environ['SR_EVIDENCE'])/'blind'
lab=Path(os.environ['SR_LAB'])
version=sys.argv[1]
sys.path.insert(0,os.environ['KL_BASE' if version=='p2' else 'SR_PROJECT'])
from shiftops.store import Store
from shiftops.scenarios import payload
from shiftops import policy
lock=json.loads((root/'lock.json').read_bytes())
def load(name):
    raw=(root/(name+'.json')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==lock['hashes'][name]
    return json.loads(raw)
def run(log):
    db=Store(lab/('audit-'+str(time.time_ns())+'.db'))
    results=[]
    for case in load('inputs'):
        k=case['id']
        for f in case['frames']:
            sid=db.ingest('trial','import',*payload(case['scope'],[(k,'77' if f['closed'] else '0')] if f['event'] else [],
              [(k,'T-'+k,f['state'],f['owner'],f['due'])] if f['ticket'] else [],
              {k:f['facts']} if f['facts'] and log else None,f['at'],f['source'],not f['outage']))
        page=db.page(db.next(sid))
        i=page['info']
        results.append([i['can_confirm'],not i['eligible_for_review'],not page['items'],i['pending'],i.get('can_assume')])
    return results
out=dict(no_journal=run(False),with_journal=run(True))
pairs=load('pairs')
out['pairs']=[x==y and policy.related(a,b) for x,a,y,b in pairs]
out['policy']=policy.VERSION
with (root/(version+'-first.json')).open('x') as stream:json.dump(out,stream)
labels=load('labels')
for mode in ['no_journal','with_journal']:
    scores=dict(unsafe=0,blocked_valid=0,unknown=0,valid_allowed=0,lost=0)
    for label,(ok,gap,empty,*_) in zip(labels,out[mode],strict=True):
        scores['unsafe']+=ok and label['block']
        scores['blocked_valid']+=not ok and not label['block']
        scores['valid_allowed']+=ok and not label['block']
        scores['unknown']+=gap
        scores['lost']+=empty and label['carry']
    print(mode,scores)
print('pairs',sum(p and not y['same'] for p,y in zip(out['pairs'],load('links'))),sum(not p and y['same'] for p,y in zip(out['pairs'],load('links'))))
