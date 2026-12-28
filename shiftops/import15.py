"""Preview and import a small allowlist of fields from offline site exports."""
import hashlib
import json
import re
from . import watch14 as w
from .inputs import check,instant,Invalid,parse_json
from .intake import decode
from .store import dump
from .teams import viewer,request_info

def fingerprint(value):
    return hashlib.sha256(dump(value).encode()).hexdigest()

def text(v,n=160):
    return w.clean(v,n)

def ref(v):
    check(isinstance(v,str) and re.fullmatch('[a-zA-Z0-9_:.~-]{1,96}',v),'watch_ref')
    return v

def num(v):
    check(type(v) in (str,int) and re.fullmatch('[0-9]{1,20}',str(v)),'watch_number')
    return int(v)

def event(kind,site,event_id,title,severity,at,**fields):
    check(0<at<=w.stamp()+900,'watch_date')
    return dict(id=kind+'-'+fingerprint([site,event_id])[:40],source=kind,ref=event_id,
        site=site,title=title,severity=severity,services=[site],start=at,updated=at,
        status='investigating',url='',**fields)

def zabbix(r,site):
    id=str(num(r['eventid']))
    level=num(r['severity'])
    check(id!='0' and level<=5,'watch_number')
    at=num(r['clock'])
    result=event('zabbix',site,id,text(r['name'],350),
        ('none','none','minor','minor','major','critical')[level],at,level=level)
    if r.get('objectid'):result['trigger']=str(num(r['objectid']))
    recovered=num(r.get('r_clock') or 0)
    link=num(r.get('r_eventid') or 0)
    check((not link or recovered) and (not recovered or at<=recovered<=w.stamp()+900),'watch_recovery')
    if recovered:result.update(status='resolved',updated=recovered,recovery=str(link) if link else '')
    return result

def wazuh(raw,site):
    r=raw.get('_source',raw)
    wcs='wazuh' in r and isinstance(r['wazuh'],dict) and 'rule' in r['wazuh']
    rule=r['wazuh']['rule'] if wcs else r['rule']
    label=rule.get('name') if wcs else rule.get('description')
    rule_id=ref(rule['id'])
    if wcs:
        level=rule['level']
        severity={'informational':'none','low':'none','medium':'minor','high':'major','critical':'critical'}[level]
        ts=r['@timestamp']
    else:
        level=num(rule['level'])
        check(level<=16,'watch_number')
        severity='critical' if level>=13 else 'major' if level>=10 else 'minor' if level>=7 else 'none'
        ts=r['timestamp']
    ts=re.sub(r'([+-]\d\d)(\d\d)$',r'\1:\2',ts)
    ts=re.sub(r'([.]\d{6})\d{1,3}(?=Z|[+-])',r'\1',ts)
    at=int(instant(ts).timestamp())
    key=ref(raw.get('_id') or r.get('id') or r.get('event',{}).get('id'))
    asset=r.get('host' if wcs else 'agent') or {}
    label_asset=asset.get('name') if isinstance(asset,dict) else None
    return event('wazuh',site,key,text(label,350) if label else 'Wazuh · '+rule_id,
        severity,at,level=level,rule=rule_id,asset=fingerprint([site,label_asset.strip().casefold()])[:32] if isinstance(label_asset,str) and label_asset.strip() else '')

def parse(d,site):
    raw=decode(d.data)
    check(len(raw)<=4*1024*1024,'file_size')
    body=raw.decode('utf-8-sig')
    try:doc=parse_json(body)
    except json.JSONDecodeError:
        check(d.kind=='wazuh','format')
        doc=[]
        for i,line in enumerate(body.splitlines(),1):
            if line.strip():
                check(len(doc)<2000,'watch_limit')
                try:doc.append(parse_json(line))
                except ValueError:raise Invalid('watch_line_'+str(i)) from None
    if d.kind=='zabbix':
        if isinstance(doc,dict):doc=doc['result']
        reader=zabbix
    else:
        if isinstance(doc,dict):doc=doc['hits']['hits'] if 'hits' in doc else [doc]
        reader=wazuh
    check(isinstance(doc,list) and 0<len(doc)<=2000,'watch_limit')
    result=[]
    for i,row in enumerate(doc,1):
        try:result.append(reader(row,site))
        except (KeyError,ValueError,TypeError,AttributeError,OverflowError):raise Invalid('watch_row_'+str(i)) from None
    return result,0

def from_signals(db,d,site):
    check(d.run>0 and not d.data and db.execute("SELECT 1 FROM sqlite_master WHERE name='auth_runs'").fetchone(),'watch_run')
    row=db.execute('SELECT body FROM auth_runs WHERE id=?',(d.run,)).fetchone()
    check(row,'watch_run')
    report=json.loads(row[0])
    reviewed={x[0]:x[1] for x in db.execute('SELECT alias,verdict FROM auth_reviews WHERE run=?',(d.run,))}
    result=[]
    for a in report['events']:
        verdict=reviewed.get(a['id'],'')
        if verdict=='expected':continue
        key=str(d.run)+'/'+a['id']
        after=a['reason']=='after'
        name=('Sign-in after failures' if after else 'Failure volume')+' · '+report['kind'].upper()
        record=event('auth',site,key,name,'major' if after or verdict=='investigate' else 'minor',
            int(a['at']),reason=a['reason'],attempts=a['n'],run=d.run,verdict=verdict,first=int(a['first']))
        # The same saved signal must never be attached twice under different sites.
        record['id']='auth-'+fingerprint([d.run,a['id']])[:40]
        result.append(record)
    return result,len(report['events'])-len(result)

def process(store,d):
    who=viewer.get()
    check(who['role'] in ('operator','lead','admin'),'role')
    site=text(d.site,44).upper()
    check(len(site)<=44 and all(c.isalnum() or c in ' ._-/' for c in site),'watch_site')
    if d.kind!='auth':
        check(not d.run,'format')
        records,skipped=parse(d,site)
    write=bool(d.digest)
    request_info.set(('watch.import',None,d.kind))
    with store.session(write) as db:
        if d.kind=='auth':records,skipped=from_signals(db,d,site)
        batch,preview,totals,plan=prepare(db,d.kind,site,records)
        digest=fingerprint([d.kind,site,d.run,skipped,plan])
        if write:
            check(d.digest==digest,'conflict')
            check(totals['add']+totals['archive']+totals['recover'],'watch_unchanged')
            commit(db,plan,site,who['name'])
        return dict(**totals,site=site,records=len(records)+skipped,skipped=skipped,repeats=len(records)-len(batch),
                    digest=digest,items=preview if not write else [])

def prepare(db,kind,site,records):
    exists=w.exists(db)
    batch={}
    for r in records:
        old=batch.get(r['id'])
        check(not old or old==r,'watch_collision')
        batch[r['id']]=r
    preview=[]
    totals=dict(add=0,archive=0,recover=0,unchanged=0)
    plan=[]
    for key,r in batch.items():
        old=db.execute('SELECT body,rev FROM watch14 WHERE id=?',(key,)).fetchone() if exists else None
        if old:
            prev=json.loads(old['body'])
            check((prev['start'],prev['site'])==(r['start'],site),'watch_collision')
            if kind=='zabbix' and prev['status']!='resolved' and r['status']=='resolved':
                op='recover'
            else:op='unchanged'
        else:op='archive' if r['status']=='resolved' else 'add'
        totals[op]+=1
        plan.append((r,op,old['rev'] if old else None))
        preview.append(dict(title=r['title'],ref=r['ref'],op=op,severity=r['severity'],start=r['start']))
    return batch,preview,totals,plan

def commit(db,plan,site,actor):
    w.schema(db)
    for r,op,_ in plan:
        if op=='unchanged':continue
        if op=='recover':
            old=json.loads(db.execute('SELECT body FROM watch14 WHERE id=?',(r['id'],)).fetchone()[0])
            if old.get('policy18'):r=dict(r,policy18=old['policy18'])
            # A source recovery does not close an open follow-up or change the assignee.
            db.execute('UPDATE watch14 SET body=?,rev=rev+1 WHERE id=?',(dump(r),r['id']))
            w.log(db,r['id'],actor,'recovered',r['ref'])
        else:
            w.ingest(db,r)
            w.log(db,r['id'],actor,'import',site+' · '+r['ref'])
