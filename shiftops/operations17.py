"""Derived incident response clock, evidence groups and shift presence. No automatic closure."""
import hashlib,json,threading,time,unicodedata
from . import watch14 as w,contracts18 as contracts
from .inputs import check
from .teams import viewer,request_info

def normalized(value):
    return ' '.join(unicodedata.normalize('NFKC',value or '').casefold().split())

def correlation(site,body):
    event=json.loads(body)
    # Exact matches only. Retain device numbers and address literals.
    if not site:return ''
    if event['source']=='zabbix' and event.get('trigger') and event['trigger']!='0':
        key=['trigger',event['trigger']]
    elif event['source']=='wazuh' and event.get('asset'):
        key=['rule',event['rule'],normalized(event['asset'])]
    else:
        label=normalized(event['title'])
        if len(label)<8:return ''
        key=['title',label]
    return json.dumps([normalized(site),*key,event.get('policy18',{}).get('revision',0)],ensure_ascii=False)

def rebuild(db):
    # Derived data stays in temp_store=MEMORY alongside desk15. Rebuild only on incident writes.
    db.execute("""CREATE TEMP TABLE IF NOT EXISTS signals17(
        id TEXT PRIMARY KEY,started INTEGER,target_at INTEGER,ack INTEGER,cluster TEXT DEFAULT '')""")
    db.execute('CREATE INDEX IF NOT EXISTS temp.members17 ON signals17(cluster)')
    db.execute('DELETE FROM signals17')
    db.execute("""INSERT INTO signals17(id,started,target_at,ack)
        SELECT d.id,json_extract(w.body,'$.start'),min(d.first_seen,json_extract(w.body,'$.start'))+
          coalesce(60*json_extract(w.body,'$.policy18.minutes'),CASE d.severity WHEN 'critical' THEN 300 WHEN 'major' THEN 900 WHEN 'minor' THEN 1800 ELSE 3600 END),
          (SELECT at FROM log14 l WHERE l.id=d.id AND action IN ('claim','accept','takeover') ORDER BY seq LIMIT 1)
        FROM desk15 d JOIN watch14 w ON d.id=w.id WHERE d.due>0""")
    db.execute("""UPDATE desk15 SET due=min(due,(SELECT target_at FROM signals17 WHERE id=desk15.id))
                  WHERE due>0 AND owner='' AND stage='new'""")
    db.execute("""CREATE TEMP TABLE IF NOT EXISTS group17(
        cluster TEXT PRIMARY KEY,reason TEXT,n INTEGER,first INTEGER,last INTEGER,
        root TEXT,free INTEGER,earliest INTEGER,priority INTEGER)""")
    db.execute('DELETE FROM group17')
    groups={}
    for r in db.execute("""SELECT d.id,d.site,d.owner,d.severity,d.due,s.started,w.body
       FROM signals17 s JOIN desk15 d USING(id) JOIN watch14 w USING(id) ORDER BY s.started,d.id"""):
        k=correlation(r['site'],r['body'])
        if not k:continue
        batches=groups.setdefault(k,[])
        if not batches or r['started']-batches[-1][0]['started']>600:batches.append([])
        batches[-1].append(r)
    for k,batches in groups.items():
        for rows in batches:
            if len(rows)<2:continue
            root=min(rows,key=lambda r:(w.MINS[r['severity']],r['due'],r['id']))
            cluster=hashlib.sha256(json.dumps([r['id'] for r in rows]).encode()).hexdigest()[:32]
            db.execute('INSERT INTO group17 VALUES(?,?,?,?,?,?,?,?,?)',
                (cluster,json.loads(k)[1],len(rows),rows[0]['started'],rows[-1]['started'],
                 root['id'],sum(not x['owner'] for x in rows),min(r['due'] for r in rows),w.MINS[root['severity']]))
            db.executemany('UPDATE signals17 SET cluster=? WHERE id=?',[(cluster,r['id']) for r in rows])

def refresh(db):
    """Changes in assignment, notes and next check do not change group membership."""
    db.execute("""UPDATE desk15 SET (rev,owner,target,stage,due,searchable)=(
        SELECT rev,owner,target,stage,due,NULL FROM watch14 WHERE id=desk15.id)
        WHERE id IN pending17""")
    db.execute("""UPDATE signals17 SET ack=(SELECT at FROM log14 l WHERE l.id=signals17.id
        AND action IN ('claim','accept','takeover') ORDER BY seq LIMIT 1)
        WHERE id IN pending17 AND ack IS NULL""")
    db.execute("""UPDATE group17 SET (free,earliest)=(SELECT count(*) FILTER(WHERE owner=''),min(due)
        FROM signals17 s JOIN desk15 d USING(id) WHERE s.cluster=group17.cluster),
        root=(SELECT d.id FROM signals17 s JOIN desk15 d USING(id) WHERE s.cluster=group17.cluster
              ORDER BY CASE d.severity WHEN 'critical' THEN 1 WHEN 'major' THEN 2 WHEN 'minor' THEN 3 ELSE 4 END,d.due,d.id LIMIT 1)
        WHERE cluster IN (SELECT cluster FROM signals17 WHERE id IN pending17)""")

def clock17(r,t,ack):
    start,seen=r['start'],r['first_seen']
    due=min(start,seen)+contracts.minutes(r)*60
    r['sla']=dict(origin=start,seen=seen,ack=ack,deadline=due,lag=max(0,seen-start),
        skew=max(0,start-seen),duration=max(0,(ack or t)-min(start,seen)),
        state='late' if ack and ack>due else 'met' if ack else 'inactive' if not r['due'] or r['stage']!='new'
            else 'breach' if t>=due else 'waiting')
    if r['stage']=='new' and not r['owner'] and r['due']:
        r['due']=min(r['due'],due)
        r['late']=r['due']<=t

def augment(db,rows,t):
    for r in rows:
        info=db.execute("""SELECT s.ack,s.cluster,g.n,g.reason,g.first,g.last FROM signals17 s
            LEFT JOIN group17 g USING(cluster) WHERE s.id=?""",(r['id'],)).fetchone()
        if info:
            if info['cluster']:r['group']=dict(info)
            ack=info['ack']
        else:
            first=db.execute("SELECT at FROM log14 WHERE id=? AND action IN ('claim','accept','takeover') ORDER BY seq LIMIT 1",(r['id'],)).fetchone()
            ack=first[0] if first else None
        clock17(r,t,ack)

def summary(db,t):
    counts=dict(db.execute("""SELECT count(*) FILTER(WHERE s.ack IS NULL AND d.stage='new' AND s.target_at<=?) breached,
        count(*) FILTER(WHERE s.ack>s.target_at) lateClaim,
        count(*) FILTER(WHERE s.ack<=s.target_at) onTime,
        count(*) FILTER(WHERE d.first_seen-s.started>=60) delayed,
        count(*) FILTER(WHERE s.started>d.first_seen) skew,
        count(*) FILTER(WHERE d.owner='' AND d.due<=?) dueSoon,
        count(*) FILTER(WHERE d.severity='critical') p1
        FROM signals17 s JOIN desk15 d USING(id)""",(t,t+120)).fetchone())
    counts.update(dict(db.execute("SELECT count(*) clusters,coalesce(sum(n),0) grouped FROM group17").fetchone()))
    return counts

def clusters(store,page):
    from .watch15 import index
    with store.session() as db:
        if not w.exists(db):return dict(rows=[],total=0,page=1)
        index(db,False)
        total=db.execute("SELECT count(*) FROM group17").fetchone()[0]
        page=max(1,min(page,(total+19)//20))
        rows=[dict(x) for x in db.execute("""SELECT g.*,d.site,d.severity,json_extract(w.body,'$.title') title
            FROM group17 g JOIN desk15 d ON d.id=g.root JOIN watch14 w ON w.id=g.root
            ORDER BY priority,earliest,cluster LIMIT 20 OFFSET ?""",((page-1)*20,))]
        for row in rows:
            if row['free']==row['n'] and row['n']<=100 and row['reason']!='title':
                row['rev']=signature(members(db,row['cluster']))
        return dict(rows=rows,total=total,page=page)

def members(db,key):
    return db.execute("""SELECT d.id,d.rev,d.stage,d.owner,d.severity,s.target_at-min(s.started,d.first_seen) allowance FROM signals17 s JOIN desk15 d USING(id)
                       WHERE s.cluster=? ORDER BY d.id""",(key,)).fetchall()

def signature(rows):
    return hashlib.sha256(json.dumps([(x['id'],x['rev']) for x in rows]).encode()).hexdigest()

def take(store,d):
    from .watch15 import index
    who=viewer.get()
    check(who['role'] in ('admin','lead','operator') and who['mfa'],'role')
    note=w.clean(d.note,300)
    check(len(note)>=4,'watch_note')
    request_info.set(('watch.group_claim',None,d.cluster))
    with store.session(True) as db:
        check(w.exists(db),'conflict')
        index(db,False)
        row=db.execute('SELECT * FROM group17 WHERE cluster=?',(d.cluster,)).fetchone()
        check(row and 2<=row['n']<=100 and row['reason']!='title' and row['free']==row['n'],'conflict')
        items=members(db,d.cluster)
        check(signature(items)==d.rev and len(items)==d.count,'conflict')
        t=w.stamp()
        for item in items:
            check(item['stage']=='new' and not item['owner'],'conflict')
            result=db.execute("""UPDATE watch14 SET owner=?,stage='active',due=?,rev=rev+1
                WHERE id=? AND rev=? AND stage='new' AND owner=''""",
                (who['name'],t+item['allowance'],item['id'],item['rev']))
            check(result.rowcount==1,'conflict')
            w.log(db,item['id'],who['name'],'claim',note+' · '+d.cluster[:8])
    return dict(ok=True,count=len(items))

def performance(store,days,customer=''):
    """First response for records received within the period, including subsequently closed records."""
    from .watch15 import index
    t=w.stamp()
    def metrics():
        return dict(met=0,late=0,breach=0,waiting=0,delayed=0,arrival=0,queue=[],duration=[])
    def finish(row):
        for key in ('queue','duration'):
            values=sorted(row.pop(key))
            row[key+'95']=values[(95*len(values)-1)//100] if values else None
        decided=row['met']+row['late']+row['breach']
        row['rate']=round(100*row['met']/decided,1) if decided else None
        row['total']=decided+row['waiting']
        return row
    total=metrics()
    sites={}
    customers=set()
    excluded=0
    with store.session() as db:
        if w.exists(db):
            index(db,False)
            query="""SELECT d.site,d.stage,d.severity,d.first_seen,json_extract(w.body,'$.policy18.customer') customer,
                json_extract(w.body,'$.policy18.minutes') response,
                coalesce(s.started,json_extract(w.body,'$.start')) started,
                CASE WHEN s.id IS NOT NULL THEN s.ack ELSE (SELECT at FROM log14 l WHERE l.id=d.id
                    AND action IN ('claim','accept','takeover') ORDER BY seq LIMIT 1) END ack
                FROM desk15 d JOIN watch14 w USING(id) LEFT JOIN signals17 s USING(id)
                WHERE d.first_seen BETWEEN ? AND ?"""
            for r in db.execute(query,(t-days*86400,t)):
                if r['customer']:customers.add(r['customer'])
                if customer and (r['customer'] or '*')!=customer:continue
                seen,ack=r['first_seen'],r['ack']
                if ack is None and r['stage']!='new':
                    excluded+=1
                    continue
                start=min(r['started'],seen)
                deadline=start+(r['response'] or w.MINS[r['severity']])*60
                state=('met' if ack<=deadline else 'late') if ack else 'breach' if deadline<=t else 'waiting'
                k=r['site']
                if k not in sites:sites[k]=metrics()
                for group in (total,sites[k]):
                    group[state]+=1
                    group['delayed']+=int(seen-start>=60)
                    group['arrival']+=int(seen>deadline)
                    if ack:
                        group['queue'].append(max(0,ack-seen))
                        group['duration'].append(max(0,ack-start))
    rows=[dict(site=site,**finish(m)) for site,m in sites.items()]
    rows.sort(key=lambda x:(-x['breach']-x['late'],-x['total'],x['site']))
    return dict(total=finish(total),sites=rows,customers=sorted(customers),customer=customer,excluded=excluded,days=days,now=t)

class Presence:
    def __init__(self,teams):
        self.teams=teams
        self.mutex=threading.Lock()
        self.last={}
    def pulse(self,token,store):
        who=viewer.get()
        now=time.monotonic()
        with self.mutex:
            self.last[token]=now
            with self.teams.lock:
                entries=[(k,v[0]) for k,v in self.teams.sessions.items()
                    if now-self.last.get(k,-100)<15 and now-v[1]<1800 and now-v[2]<28800
                    and v[0].get('mfa') and v[0]['team']==who['team']]
            self.last={k:v for k,v in self.last.items() if now-v<15}
        with store.session() as db:
            rev=db.execute('SELECT coalesce(max(seq),0) FROM log14').fetchone()[0] if w.exists(db) else 0
            valid=set(r[0] for r in db.execute('SELECT name FROM member WHERE active=1'))
        return dict(revision=rev,users=sorted({v['name'] for k,v in entries if v['name'] in valid}),
                    sessions=sum(v['name'] in valid for k,v in entries),now=w.stamp())
