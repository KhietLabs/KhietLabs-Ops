"""Synthetic fixtures only. One process at a time. Run from project root."""
from pathlib import Path
import time,random,os,sys,subprocess,json,statistics,platform,gc,csv,sqlite3,hashlib
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from shiftops.demo import CONFIG,AT,make_receipt,datasets
from shiftops.core import review
from shiftops.store import Store
from shiftops.inputs import COLUMNS
import psutil
SEED=27122026
lab=Path(os.environ['SR_LAB'])
ev=Path(os.environ['SR_EVIDENCE'])
def dataset(n):
    rand=random.Random(SEED+n)
    ids=list(range(1,n+1))
    rand.shuffle(ids)
    a=json.dumps(dict(jsonrpc='2.0',result=[dict(eventid=str(k),r_eventid='0') for k in ids]),separators=(',',':')).encode()
    b=(','.join(COLUMNS)+'\n'+''.join(f'lab,{k},T{k},open,,2026-12-14T14:20:00Z\n' for k in ids)).encode()
    return [a,b,make_receipt(a,b)]
def write(n):
    path=lab/str(n)
    path.mkdir(exist_ok=True)
    ds=dataset(n)
    for data,name in zip(ds,['events.json','tickets.csv','receipt.json']):(path/name).write_bytes(data)
    return ds
def cli(n):
    path=lab/str(n)
    return [sys.executable,'-B','check_shift.py',str(path/'events.json'),'--strict','--adapter','zabbix','--scope','lab','--register',str(path/'tickets.csv'),'--receipt',str(path/'receipt.json'),'--replay-at',AT,'--observed',AT,'--ticket-time',AT,'--event-source','monitor.lab','--ticket-source','register.lab','--filter-id','handover.v1']
def stats(vals):return {'samples':vals,'median':statistics.median(vals)}
def avail():return int(psutil.virtual_memory().available/2**20)
def evaluate(n,rounds):
    ds=write(n)
    data={'n':n,'ram_available_MiB':avail(),'exit':1,'cli_ms':[],'core_ms':[],'peak_mib':[]}
    for _ in range(rounds):
        gc.collect()
        t=time.perf_counter()
        proc=subprocess.Popen(cli(n),stdout=subprocess.DEVNULL)
        ram=psutil.Process(proc.pid)
        mem=0
        while proc.poll() is None:
            try:
                r=ram.memory_info()
                mem=max(mem,getattr(r,'peak_wset',r.rss))
            except psutil.NoSuchProcess:break
            time.sleep(.01)
        assert proc.wait()==1,proc.returncode
        data['cli_ms'].append(round((time.perf_counter()-t)*1000,2))
        data['peak_mib'].append(round(mem/2**20,2))
        gc.collect()
        t=time.perf_counter()
        r=review(*ds,**CONFIG)
        data['core_ms'].append(round((time.perf_counter()-t)*1000,2))
        assert r['unique_ids']==n and r['exit_code']==1
        del r
    for k in ('cli_ms','core_ms','peak_mib'):data[k]=stats(data[k])
    print(data,flush=True)
    return data
def compare():
    import compare_handover as c
    labels={r['event_id']:r['review_at_cut']=='yes' for r in c.csv_rows('labels.csv')}
    old=json.loads(c.EVIDENCE.read_bytes())
    result={}
    for tag in ('pilot','ticket_query','paired_query','spreadsheet','base','noc'):
        needs=[]
        if tag=='spreadsheet':
            data=json.loads(subprocess.check_output([os.environ['SR_NODE'],str(BASE/'comparator/spreadsheet.mjs'),AT,'--check-recalc']))
            pred=data['ids']
        elif tag=='pilot':pred=c.pilot()['ids']
        elif tag.endswith('query'):pred=c.query(tag)['ids']
        else:
            parts,cfg=datasets(tag)
            report=review(*parts,**cfg)
            pred=sorted(set(f['event'] for f in report['findings']))
            needs=sorted(set(x['event'] for x in report['unresolved']) | (set(labels)-{x['id'] for x in report['rows']}))
        score=c.score(labels,pred)
        if tag in old['scores']:assert score==old['scores'][tag]
        score.update(recall=score['tp']/sum(labels.values()),unseen_or_unknown=needs,
                     unresolved_fraction=len(needs)/len(labels),positive_unresolved=sum(labels[k] for k in needs))
        result[tag]=score
    print('Score',[(k,v['tp'],v['fp'],v['fn'],v['tn']) for k,v in result.items()],flush=True)
    (ev/'comparison.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    if 'compare' in sys.argv:compare()
    else:
        data={'os':platform.platform(),'cpu':platform.processor(),'python':platform.python_version(),
              'sqlite':sqlite3.sqlite_version,'ram_GiB':round(psutil.virtual_memory().total/2**30,2),
              'seed':SEED,'unit':'events plus same number of tickets, all missing owner; v1 receipt, replay; CLI includes JSON serialization, stdout to null','tests':[]}
        for n in (1000,10000):data['tests'].append(evaluate(n,5))
        data['100k']={'status':'not a supported single input','max_rows':50000,'available_mib':avail()}
        (ev/'performance.json').write_text(json.dumps(data,indent=2))
        if avail()>=1400:
            data['100k']['status']='two sequential 50k batches per sample, no cross-batch matching'
            data['100k']['each']=evaluate(50000,4)
            for k in ['cli_ms','core_ms']:
                v=data['100k']['each'][k]['samples']
                data['100k'][k]=stats([v[0]+v[1],v[2]+v[3]])
            (ev/'performance.json').write_text(json.dumps(data,indent=2))

