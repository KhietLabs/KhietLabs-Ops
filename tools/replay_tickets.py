"""Regenerate the aggregate from the UCI #498 archive. Check it against a separate ticket-wise sweep."""
import csv,hashlib,io,itertools,json,sys,zipfile
from pathlib import Path
from collections import defaultdict
from datetime import datetime
from bisect import bisect_left
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shiftops.workload import analyze
def main(path,target):
    data=Path(path).read_bytes()
    assert hashlib.sha256(data).hexdigest()=='6294e29a311647306bfdfc85783f7df66517c197b9cd49aa5ee36ba9c525d1d6'
    rpt=analyze(data)
    grid=[x['time'] for x in rpt['cuts']]
    records=defaultdict(list)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for r in csv.DictReader(io.TextIOWrapper(z.open('incident_event_log.csv'))):
            day,time=r['sys_updated_at'].split()
            d,m,y=map(int,day.split('/'))
            hr,mi=map(int,time.split(':'))
            stamp=datetime(y,m,d,hr,mi).isoformat(timespec='minutes')
            records[r['number']].append((stamp,int(r['sys_mod_count']),r['incident_state']))
    changes=[0]*len(grid)
    for trail in records.values():
        previous=0
        for (ts,counter),events in itertools.groupby(sorted(trail),lambda r:r[:2]):
            states=set(r[2] for r in events)
            current=int(len(states)>1 or not states.issubset({'Resolved','Closed'}))
            changes[bisect_left(grid,ts)]+=current-previous
            previous=current
    expected=list(itertools.accumulate(changes))
    observed=[x['work'] for x in rpt['cuts']]
    print({k:v for k,v in rpt.items() if k!='cuts'},len(grid),grid[-1],sum(a!=b for a,b in zip(observed,expected)))
    assert len(records)==24918==rpt['tickets'] and rpt['rows']==141712 and observed==expected
    rpt['check']=dict(algorithm='per-ticket transitions / cumulative sum',points=len(grid),different=0)
    Path(target).write_text(json.dumps(rpt,separators=(',',':'))+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':main(*sys.argv[1:])
