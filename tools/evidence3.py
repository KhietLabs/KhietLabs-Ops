"""Post-prediction analysis. No oracle or evaluation path is imported by the application."""
import os,sys,json,hashlib,csv,math,statistics
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shiftops.scenarios import payload
from shiftops import policy
from shiftops.core import review
e=Path(os.environ['SR_EVIDENCE'])
def read(file):return json.loads((e/(file+'.json')).read_bytes())
def write(file,data):(e/(file+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
def sha(data):return hashlib.sha256(data).hexdigest()
def metrics(pred,truth):
    tp,fp,fn,tn=[sum(a==x and b==y for a,b in zip(pred,truth,strict=True)) for x,y in [(1,1),(1,0),(0,1),(0,0)]]
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=tp/(tp+fp),recall=tp/(tp+fn),f1=2*tp/(2*tp+fp+fn))
def same(x,a,y,b):return x==y and a.get('actor')==b.get('actor') and a.get('kind')==b.get('kind')=='login'
def baseline(x,a,y,b):return same(x,a,y,b) and a['service']==b['service'] and policy.distance(a,b)<=300
def strict(x,a,y,b):return policy.related(a,b,x,y)
def broad(x,a,y,b):return same(x,a,y,b) and (a['service']==b['service'] or {a['service'],b['service']}=={'vpn','sso'}) and policy.distance(a,b)<=900
def buckets(ps,ys):
    counts=defaultdict(Counter)
    for (x,a,y,b),label in zip(ps,ys):
        key=(x==y,a['actor']==b['actor'],a['service'],b['service'],int(policy.distance(a,b)))
        counts[key]['positive' if label else 'negative']+=1
    return [dict(keys=list(k),**v) for k,v in counts.items()]
for name in ('holdout','blind'):
    old=name=='holdout'
    ps=[['one',a,'one',b] for a,b in read('holdout/pair-inputs')] if old else read('blind/pairs')
    ys=read('holdout/pair-oracle') if old else [r['same'] for r in read('blind/links')]
    groups=buckets(ps,ys)
    target=dict(buckets=groups,ceiling_without_FP=sum(k.get('positive',0) for k in groups if not k.get('negative')))
    for fn in (baseline,strict,broad):
        pred=[bool(fn(*p)) for p in ps]
        target[fn.__name__]=dict(**metrics(pred,ys),cross_org_fp=sum(t and p[0]!=p[2] for p,t in zip(ps,pred)))
        if not old and fn!=broad:assert pred==read('blind/'+('p2' if fn==baseline else 'p3')+'-first')['pairs']
    write(name+'-soc',target)
    print(name,{k:v for k,v in target.items() if k!='buckets'})
    labels=read(name+('/oracle' if old else '/labels'))
    by={}
    for version in ('p2','p3'):
        for mode in ('no_journal','with_journal'):
            data=read(name+'/'+version+('' if old else '-first'))[mode]
            if old:data=[[ok,gap,empty] for _,gap,ok,empty in data['pred']]
            counts=defaultdict(Counter)
            for i,((ok,gap,empty,*_),y) in enumerate(zip(data,labels,strict=True)):
                for k in [str(y['family']),'all']:
                    counts[k].update(dict(cases=1,unsafe=int(ok and y['block']),unknown=int(gap),valid=int(not y['block']),allowed_valid=int(ok and not y['block']),blocked_valid=int(not ok and not y['block']),lost=int(empty and y['carry'])))
            by[version+'-'+mode]=counts
    write(name+'-gate',by)
labels=read('holdout/oracle')
x=read('holdout/p2-reproduced')
assert x==read('holdout/p2')
a={i for i,r in enumerate(x['no_journal']['pred']) if r[2] and labels[i]['block']}
b={i for i,r in enumerate(x['with_journal']['pred']) if r[1]}
with (e/'causes.csv').open('w',encoding='utf-8-sig',newline='') as f:
    out=csv.writer(f)
    out.writerow(['index0','id','họ','cho nhận sai khi chỉ hai nguồn','chưa kết luận dù có nhật ký','lý do','mong đợi'])
    for i in sorted(a|b):
        k=labels[i]['family']
        out.writerow([i,read('holdout/inputs')[i]['id'],k,int(i in a),int(i in b),{3:'Mất nguồn, việc cũ biến mất',5:'Thiếu sổ gửi hoặc biên nhận',7:'Biên nhận trễ hạn'}[k],'Chưa cho hoàn tất'])
assert (len(a),len(b),len(a&b))==(24,24,12)
def world(at):
    f={'kind':'carrier','opened':'2026-12-14T13:40:00Z','notice_due':'2026-12-14T13:55:00Z','ack':'2026-12-14T13:'+at+':00Z'}
    parts,cfg=payload('site',[('427','0')],[('427','A1','open','desk','2026-12-14T14:20:00Z')],{'427':f},'2026-12-14T14:00:00Z')
    def summary(r):return {key:r[key] for key in ('reasons','gate_blocks','exit_code','evidence_complete')}
    return dict(config=cfg,inputs=[p.decode() for p in parts[:3]],hashes=list(map(sha,parts[:3])),journal=f,without=summary(review(*parts[:3],**cfg)),actual=summary(review(*parts,**cfg)))
ontime,late=world('54'),world('58')
for key in ('config','inputs','hashes','without'):assert ontime[key]==late[key]
assert ontime['actual']['exit_code']==0 and late['actual']['exit_code']==1
write('indistinguishable',[ontime,late])
