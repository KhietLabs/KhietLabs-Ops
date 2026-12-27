"""Independent audit of an authorized local Loghub research archive. Do not publish logs."""
import hashlib,sys,tarfile,re,time,json,collections
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shiftops.signals import analyze

def measure(src,out,report):
    data=Path(src).read_bytes()
    assert hashlib.sha256(data).hexdigest()=='296610a35773f58b7c295e5407fc5ccdf48beb3c544fc14a6309addf904a2712'
    started=time.perf_counter()
    r=analyze(data,'ssh')
    elapsed=round(time.perf_counter()-started,3)
    with tarfile.open(src,'r:gz') as t:raw=t.extractfile('SSH.log').read()
    assert hashlib.sha256(raw).hexdigest()==r['digest']
    lines=raw.splitlines()
    hourly=collections.Counter()
    pairs=collections.defaultdict(list)
    gaps=0
    pattern=re.compile(rb'^(?:invalid user )?(\S+) from (\S+)')
    times={}
    for l in lines:
        text=l.split(b']: ',1)[1]
        if not text.startswith((b'Failed ',b'Accepted ')):continue
        ts=l[:15]
        if ts not in times:
            year=b'2001' if ts.startswith(b'Jan') else b'2000'
            times[ts]=int(datetime.strptime((year+b' '+ts).decode(),'%Y %b %d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())
        stamp=times[ts]
        success=text.startswith(b'Accepted ')
        hourly[stamp//3600,success]+=1
        hit=pattern.match(text.partition(b' for ')[2])
        if hit:pairs[hit.groups()].append((stamp,success))
        else:gaps+=1
    flagged=0
    for trail in pairs.values():
        last=-1
        failed=[]
        for stamp,success in sorted(trail):
            if success:
                flagged+=int(sum(stamp-600<=t<stamp for t in failed)>=5)
                failed=[]
            else:failed.append(stamp)
    assert r['stats']['rows']==len(lines) and gaps==r['stats']['unlinked']
    assert r['step']==3600 and flagged==r['chains']
    assert all(hourly[r['base']//3600+i,b]==bucket[b] for i,bucket in enumerate(r['series']) for b in (0,1))
    assert sum(x[0]>=1000 for x in r['series'])==r['flagged']-flagged
    Path(out).write_text(json.dumps(r,separators=(',',':')))
    proof=dict(raw=r['digest'],source='Loghub SSH.tar.gz, Zenodo 8196385',stats=r['stats'],hours=len(r['series']),empty=sum(x[0]+x[1]==0 for x in r['series']),chains=flagged,
               volume=r['flagged']-flagged,top=r['series'][r['peak']][0],differences=0,parse_s=elapsed,ends_newline=raw.endswith(b'\n'))
    Path(report).write_text(json.dumps(proof,indent=2))
    print(proof)
if __name__=='__main__':measure(*sys.argv[1:])
