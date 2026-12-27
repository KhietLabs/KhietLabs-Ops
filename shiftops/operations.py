"""Minute-level duty coverage and non-transitive security lead triage."""
from collections import defaultdict,deque
from datetime import timedelta
import json,re
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
from .inputs import check,identifier,instant,Invalid
from .policy import relationship,distance,VERSION
from .store import now,dump

DEFAULT=[
    dict(site='HAN',zone='Asia/Ho_Chi_Minh',start='13:00',stop='22:00'),
    dict(site='TYO',zone='Asia/Tokyo',start='08:00',stop='17:00'),
    dict(site='LON',zone='Europe/London',start='08:00',stop='17:00'),
    dict(site='NYC',zone='America/New_York',start='09:00',stop='19:00')]
def roster(db):
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='rota'").fetchone():
        data=db.execute("SELECT version,body FROM rota ORDER BY version DESC LIMIT 1").fetchone()
        if data:return data[0],json.loads(data[1])
    return 0,DEFAULT

def minute(s):
    check(isinstance(s,str) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',s,re.ASCII),'schedule_time')
    return int(s[:2])*60+int(s[3:])

def zones(rows):
    check(isinstance(rows,list) and 1<=len(rows)<=16,'site_count')
    result={}
    for r in rows:
        check(type(r) is dict and set(r)=={'site','zone','start','stop'},'site')
        name=identifier(r['site']).upper()
        check(len(name)<=14 and name not in result,'site_duplicate')
        left,right=minute(r['start']),minute(r['stop'])
        check(left!=right,'schedule_time')
        check(isinstance(r['zone'],str) and re.fullmatch('[A-Za-z_0-9+-]+(?:/[A-Za-z_0-9+-]+){0,2}',r['zone']),'timezone')
        try:result[name]=ZoneInfo(r['zone']),left,right
        except (ValueError,ZoneInfoNotFoundError):raise Invalid('timezone') from None
    return result

def save_roster(store,rows,version):
    zones(rows)
    with store.session(True) as db:
        db.execute('CREATE TABLE IF NOT EXISTS rota(version INTEGER PRIMARY KEY,body TEXT,stamp TEXT)')
        check(roster(db)[0]==version,'conflict')
        from .overrides import load
        check({r['site'] for r in load(db)[1]}<={r['site'].upper() for r in rows},'override_site')
        db.execute('INSERT INTO rota VALUES(?,?,?)',(version+1,dump(rows),now()))
    return dict(version=version+1)

def coverage(rows,at,exceptions=()):
    base=instant(at).replace(second=0,microsecond=0)
    check(1901<=base.year<=9998,'schedule_time')
    origin=base-timedelta(hours=6)
    minutes=[origin+timedelta(minutes=i) for i in range(1440)]
    active=[0]*1440
    def ranges(flags):
        start=None
        for i,on in enumerate(flags+[False]):
            if on and start is None:start=i
            if start is not None and not on:
                yield [start,i]
                start=None
    result=[]
    for row,(site,(zone,left,right)) in zip(rows,zones(rows).items()):
        flags=[]
        changes={}
        for entry in exceptions:
            if entry['site']!=site:continue
            begin=max(0,int((instant(entry['start'])-origin).total_seconds()//60))
            end=min(1440,int((instant(entry['stop'])-origin).total_seconds()//60))
            changes.update(dict.fromkeys(range(begin,end),entry['kind']=='on'))
        for i,stamp in enumerate(minutes):
            local=stamp.astimezone(zone)
            m=local.hour*60+local.minute
            duty=(left<=m<right) if left<right else (m>=left or m<right)
            duty=changes.get(i,duty)
            flags.append(duty)
            active[i]+=int(duty)
        result.append(dict(**row,local=base.astimezone(zone).isoformat(),spans=list(ranges(flags)),adjusted=bool(changes),on=flags[360]))
    return dict(at=base.isoformat(),origin=origin.isoformat(),sites=result,on=active[360],
                overlap=sum(n>=2 for n in active),uncovered=active.count(0),
                gaps=list(ranges([not n for n in active])),shared=list(ranges([n>=2 for n in active])))

def lead(a,b,org_a=None,org_b=None):
    direct=relationship(a,b,org_a,org_b)
    if direct:return direct
    if org_a!=org_b or any(v.get('kind')!='login' or not v.get('opened') for v in (a,b)):return
    if not a.get('actor') or a['actor']!=b.get('actor'):return
    if not a.get('device_ref') or a['device_ref']!=b.get('device_ref'):return
    if {a.get('service'),b.get('service')}!={'vpn','sso'} or distance(a,b)>900:return
    if any(a.get(k) and b.get(k) and a[k]!=b[k] for k in ('trace_ref','session_ref')):return
    return 'device_review'

def assess(store,sid):
    with store.session() as db:
        info=store.info(db,sid)
        split={x[0] for x in db.execute('SELECT eid FROM grouping WHERE sid=? GROUP BY eid HAVING sum(isolated)>0',(sid,))}
        reviews={}
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='triage'").fetchone():
            for a,b,decision,actor,stamp in db.execute('SELECT a,b,decision,actor,stamp FROM triage WHERE sid=?',(sid,)):
                reviews[(a,b)]=dict(decision=decision,actor=actor,stamp=stamp)
        entries=[]
        for eid,raw in db.execute("SELECT eid,json_extract(body,'$.facts') FROM item WHERE sid=? AND json_extract(body,'$.facts.kind')='login'",(sid,)):
            f=json.loads(raw)
            if eid not in split and f.get('actor') and f.get('opened') and f.get('service'):
                entries.append((instant(f['opened']),eid,f))
    buckets=defaultdict(deque)
    items=[]
    comparisons=0
    limited=False
    def endpoint(k,f):return dict(id=k,at=f['opened'],service=f['service'])
    for ts,eid,f in sorted(entries):
        queue=buckets[f['actor']]
        while queue and (ts-queue[0][0]).total_seconds()>900:queue.popleft()
        for prev,other,g in reversed(queue):
            comparisons+=1
            if comparisons>150000 or len(items)>=500:
                limited=True
                break
            method=lead(g,f)
            if not method:continue
            items.append(dict(left=endpoint(other,g),right=endpoint(eid,f),reason=method,
                              matches=[k for k in ('actor','device_ref','trace_ref','session_ref') if g.get(k) and g[k]==f.get(k)],
                              seconds=(ts-prev).total_seconds(),review=reviews.get((other,eid))))
        if limited:break
        queue.append((ts,eid,f))
    items.sort(key=lambda x:(bool(x['review']),x['reason']!='device_review',x['seconds']))
    return dict(items=items,limited=limited,logins=len(entries),split=len(split),
                locked=bool(info['ack'] or info['child'] or not info['current_policy']))

def adjudicate(store,sid,a,b,decision,actor):
    check(decision in ('linked','separate') and a!=b,'triage')
    with store.session(True) as db:
        i=store.info(db,sid)
        check(i['policy']==VERSION and not i['child'] and not i['ack'],'locked')
        facts={}
        for key in (a,b):
            record=db.execute('SELECT body FROM item WHERE sid=? AND eid=?',(sid,key)).fetchone()
            check(record,'unknown_event')
            facts[key]=json.loads(record[0])['facts']
            check(not db.execute('SELECT coalesce(sum(isolated),0) FROM grouping WHERE sid=? AND eid=?',(sid,key)).fetchone()[0],'isolated')
        check(lead(facts[a],facts[b]) and (instant(facts[a]['opened']),a)<(instant(facts[b]['opened']),b),'triage')
        db.execute('CREATE TABLE IF NOT EXISTS triage(sid INTEGER,a TEXT,b TEXT,decision TEXT,actor TEXT,stamp TEXT,PRIMARY KEY(sid,a,b))')
        check(db.execute('INSERT OR IGNORE INTO triage VALUES(?,?,?,?,?,?)',(sid,a,b,decision,actor,now())).rowcount,'conflict')
    return dict(ok=True)
