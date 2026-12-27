from pathlib import Path
import json,sys,hashlib,os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shiftops.operations import lead
from shiftops.policy import relationship
def stats(pairs,labels):
    def score(rule):
        results=[bool(rule(a,b,x,y)) for x,a,y,b in pairs]
        assert len(results)==len(labels)
        return dict(TP=sum(r and t for r,t in zip(results,labels)),FN=sum(not r and t for r,t in zip(results,labels)),
                    FP=sum(r and not t for r,t in zip(results,labels)),TN=sum(not r and not t for r,t in zip(results,labels)))
    return dict(direct=score(relationship),including_manual_queue=score(lead))
root=Path(os.environ['SR_EVIDENCE'])
def read(f):return json.loads((root/f).read_bytes())
assert hashlib.sha256((root/'soc6.json').read_bytes()).hexdigest()=='f0710e6a5263b34fe9bb42de6d3528e7a9443ad4a69a171c5955e5c17700d229'
p,y=zip(*read('soc6.json'))
out=dict(stress=stats(p,y),locked=stats(read('v4-pairs.json'),read('v4-truth.json')))
print(out)
(root/'triage.json').write_text(json.dumps(out,indent=2))
