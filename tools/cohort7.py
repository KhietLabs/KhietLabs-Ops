"""Independent UCI 498 endpoint comparison by ticket rather than incremental totals."""
import json,hashlib,csv,zipfile,io,sys
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path
from datetime import datetime
def confirm(source):
    base=Path(__file__).resolve().parents[1]/'shiftops/fixtures'
    cuts=json.loads((base/'workload.json').read_bytes())['cuts']
    raw=Path(source).read_bytes()
    uid=hashlib.sha256(raw).hexdigest()
    assert uid=='6294e29a311647306bfdfc85783f7df66517c197b9cd49aa5ee36ba9c525d1d6'
    grid=[r['time'] for r in cuts]
    by_ticket=defaultdict(dict)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        reader=csv.DictReader(io.TextIOWrapper(archive.open('incident_event_log.csv')))
        for r in reader:
            stamp=datetime.strptime(r['sys_updated_at'],'%d/%m/%Y %H:%M').isoformat(timespec='minutes')
            by_ticket[r['number']][stamp,int(r['sys_mod_count'])]=r['incident_state'],r['assigned_to'],r['priority']
    expected=[dict(work=0,unowned=0,urgent=0,still=0,gained=0) for _ in grid]
    for trail in by_ticket.values():
        active={}
        steps=sorted(trail)
        for i,point in enumerate(steps):
            status,owner,priority=trail[point]
            if status in ('Closed','Resolved','Canceled','Cancelled'):continue
            known=status in ('New','Active') or status.startswith('Awaiting ')
            limit=bisect_left(grid,steps[i+1][0]) if i+1<len(steps) else len(grid)
            for j in range(bisect_left(grid,point[0]),limit):
                active[j]=(owner not in ('','?')) if known else None
                expected[j]['work']+=1
                expected[j]['unowned']+=int(active[j] is False)
                expected[j]['urgent']+=int(priority.split()[0] in ('1','2'))
        for j in active:
            if j+1 in active:
                expected[j]['still']+=1
                expected[j]['gained']+=int(active[j] is False and active[j+1] is True)
    pairs=[]
    for j,(actual,wanted) in enumerate(zip(cuts,expected)):
        assert all(actual[k]==wanted[k] for k in ('work','unowned','urgent'))
        if 'after8' in actual:
            assert cuts[j+1]['complete']
            assert actual['after8']==dict(still=wanted['still'],gained=wanted['gained'],out=wanted['work']-wanted['still'])
            pairs.append(actual)
    return dict(sha256=uid,cutoffs=len(cuts),pairs=len(pairs),mismatches=0,peak=max(pairs,key=lambda x:x['work']),
                summed={k:sum(x['after8'][k] for x in pairs) for k in ('gained','still','out')},
                sample=max(pairs,key=lambda x:x['after8']['gained']))
if __name__=='__main__':
    obj=confirm(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(obj,indent=2))
    print(obj)
