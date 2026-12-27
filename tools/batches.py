import sys,os,json
from pathlib import Path
sys.path.insert(0,os.environ['SR_PROJECT']+'/tools')
import measure as m
if m.avail()>=1400:
    d={'status':'2 x 50k, repeated data, separate processes, no cross-batch matching, no single 100k test','each':m.evaluate(50000,4)}
    for k in ['cli_ms','core_ms']:
        v=d['each'][k]['samples']
        d[k]=m.stats([round(v[0]+v[1],2),round(v[2]+v[3],2)])
    (m.ev/'performance-batches.json').write_text(json.dumps(d,indent=2))
else:print('memory limit',m.avail())
