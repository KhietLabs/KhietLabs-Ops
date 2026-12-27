from pathlib import Path
import os,math,statistics,json

root=Path(os.environ['SR_EVIDENCE'])
out={}
def measure(rows):
    select=[v for x in rows for v in x['select_ms']['samples']]
    seek=[v for x in rows for v in x['seek_ms']['samples']]
    records=[v for row in rows for v in row['import10k']]
    def summary(x):
        return [round(statistics.median(x),3),sorted(x)[math.ceil(.95*len(x))-1]]
    return dict(select=summary(select),seek=summary(seek),**{k:summary([r[k] for r in records]) for k in records[0]},n_import=len(records),n_actions=len(select))
for kind in ['P2','P3']:
    rows=[json.loads(f.read_bytes()) for f in sorted(root.glob(kind+'-measure[0-9].json'))]
    out[kind]=dict(all=measure(rows),rounds=[measure([r]) for r in rows],actions=rows[0]['actions'])
    print(kind,out[kind]['all'],[r['select'] for r in out[kind]['rounds']])
(root/'performance.json').write_text(json.dumps(out,indent=2))
