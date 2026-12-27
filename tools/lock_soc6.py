"""Generate counterexamples before testing a rule. Not independent operational ground truth."""
from pathlib import Path
import json,random,hashlib,sys
from datetime import datetime,timezone,timedelta
def run(folder):
    root=Path(folder)
    rng=random.Random(635712)
    rows=[]
    for i in range(1200):
        # Label from latent identity. Same workstation is not proof of session continuity.
        positive=i%2==0
        shared=i%5==0
        start=datetime(2026,5,12,tzinfo=timezone.utc)+timedelta(seconds=rng.randint(0,8000))
        a=dict(kind='login',service='vpn',actor='a'+str(i),device_ref='d'+str(i),trace_ref='t'+str(i),opened=start.isoformat())
        b=dict(a,service='sso',opened=(start+timedelta(seconds=rng.randint(10,1200))).isoformat())
        if not positive:
            b['trace_ref']='other'
            if not shared:b['device_ref']='different'
        if rng.random()<.52:b.pop('trace_ref')
        if rng.random()<.12:b.pop('device_ref')
        rows.append([['group',a,'group',b],positive])
    rng.shuffle(rows)
    raw=json.dumps(rows,separators=(',',':')).encode()
    (root/'soc6.json').write_bytes(raw)
    (root/'soc6.sha256').write_text(hashlib.sha256(raw).hexdigest())
if __name__=='__main__':run(sys.argv[1])
