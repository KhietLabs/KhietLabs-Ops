"""Operator-owned follow-ups. Only fixed public status feeds, never send incident data."""
import http.client, re, ssl, time, threading, secrets, json
from concurrent.futures import ThreadPoolExecutor
from .inputs import check,instant,parse_json,Invalid
from .teams import viewer,request_info
from .store import dump

FEEDS={'github':'www.githubstatus.com','cloudflare':'www.cloudflarestatus.com'}
MINS={'critical':5,'major':15,'minor':30,'none':60}
LOCK=threading.Lock()
def stamp():return int(time.time())

def clean(value,n):
    check(type(value) is str and len(value)<=n and value.strip() and all(c.isprintable() or c in '\r\n\t' for c in value),'watch_text')
    return ' '.join(value.split())

def parse(source,raw):
    entries=parse_json(raw.decode('utf-8'))['incidents']
    check(source in FEEDS and isinstance(entries,list) and len(entries)<=100,'watch_format')
    seen=set()
    data=[]
    for e in entries:
        key=e['id']
        check(re.fullmatch('[a-z0-9]{6,40}',key) and key not in seen,'watch_id')
        seen.add(key)
        check(e['status'] in ('investigating','identified','monitoring','resolved','postmortem') and e['impact'] in MINS,'watch_state')
        created=int(instant(e['created_at']).timestamp())
        changed=int(instant(e['updated_at']).timestamp())
        check(0<created<=changed<=stamp()+900,'watch_date')
        components=sorted({clean(c['name'],180) for c in e.get('components') or []})
        data.append(dict(id=source+'-'+key,source=source,title=clean(e['name'],450),severity=e['impact'],
            status=e['status'],start=created,updated=changed,services=components[:20],
            url='https://'+FEEDS[source]+'/incidents/'+key))
    return data

def fetch(source):
    c=http.client.HTTPSConnection(FEEDS[source],timeout=9,context=ssl.create_default_context())
    try:
        c.request('GET','/api/v2/incidents.json',headers={'Accept':'application/json','User-Agent':'KhietLabs Ops/14.0 (service status reader)'})
        r=c.getresponse()
        check(r.status==200,'watch_http')
        data=r.read(2097153)
        check(len(data)<=2097152,'watch_size')
        return parse(source,data)
    finally:c.close()

def schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS watch14(id TEXT PRIMARY KEY,body TEXT NOT NULL,owner TEXT NOT NULL,target TEXT NOT NULL,due INTEGER NOT NULL,stage TEXT NOT NULL,rev INTEGER NOT NULL,first_seen INTEGER NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS log14(seq INTEGER PRIMARY KEY,id TEXT,at INTEGER,actor TEXT,action TEXT,note TEXT)')
    db.execute('CREATE INDEX IF NOT EXISTS watch_history ON log14(id,seq)')
    db.execute('CREATE TABLE IF NOT EXISTS feeds14(source TEXT PRIMARY KEY,success INTEGER,attempt INTEGER,error INTEGER,n INTEGER)')
def exists(db):return db.execute("SELECT 1 FROM sqlite_master WHERE name='watch14'").fetchone()
def log(db,key,actor,op,note=''):
    db.execute('INSERT INTO log14(id,at,actor,action,note) VALUES(?,?,?,?,?)',(key,stamp(),actor,op,note))
def ingest(db,record):
    key=record['id']
    row=db.execute('SELECT * FROM watch14 WHERE id=?',(key,)).fetchone()
    ended=record['status'] in ('resolved','postmortem')
    ts=stamp()
    from .contracts18 import select,minutes
    old=json.loads(row['body']) if row else None
    policy=old.get('policy18') if old else select(db,record)
    if policy:record=dict(record,policy18=policy)
    ttl=min(ts,record['start'])+60*minutes(record)
    if not row:
        db.execute('INSERT INTO watch14 VALUES(?,?,?,?,?,?,?,?)',(key,dump(record),'','',0 if ended else ttl,'archive' if ended else 'new',1,ts))
        log(db,key,record['source'],'detected',record['status'])
        return 'added'
    if old['updated']>=record['updated']:return 'unchanged'
    stage,due=row['stage'],row['due']
    if not ended and stage in ('archive','closed'):
        stage,due='new',ttl
    elif stage=='new':
        due=min(due,ttl)
    elif stage in ('active','escalated') and MINS[record['severity']]<MINS[old['severity']]:
        due=min(due,ts+60*MINS[record['severity']])
    db.execute('UPDATE watch14 SET body=?,stage=?,due=?,rev=rev+1 WHERE id=?',(dump(record),stage,due,key))
    log(db,key,record['source'],'source',old['status']+' → '+record['status'])
    return 'updated'

def sync(store,compact=False):
    check(LOCK.acquire(False),'analysis_busy')
    try:
        ts=stamp()
        with store.session() as db:
            if exists(db):
                latest=db.execute('SELECT max(attempt) FROM feeds14').fetchone()[0]
                check(not latest or ts-latest>=60,'watch_cooldown')
        data={}
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs={s:pool.submit(fetch,s) for s in FEEDS}
            for s,job in jobs.items():
                try:data[s]=job.result()
                except Exception:data[s]=None
        request_info.set(('watch.sync',None,None))
        with store.session(True) as db:
            schema(db)
            for s,items in data.items():
                if items is None:
                    db.execute('INSERT INTO feeds14 VALUES(?,0,?,1,0) ON CONFLICT(source) DO UPDATE SET error=1,attempt=excluded.attempt',(s,ts))
                    continue
                for item in items:ingest(db,item)
                db.execute('INSERT OR REPLACE INTO feeds14 VALUES(?,?,?,0,?)',(s,ts,ts,len(items)))
    finally:LOCK.release()
    return dict(ok=True) if compact else snapshot(store)

def snapshot(store):
    t=stamp()
    with store.session() as db:
        people=[x[0] for x in db.execute("SELECT name FROM member WHERE active=1 AND role!='viewer' ORDER BY name")]
        result=dict(people=people,rows=[],feeds=[],now=t)
        if not exists(db):return result
        result['feeds']=[dict(x) for x in db.execute('SELECT * FROM feeds14 ORDER BY source')]
        for row in db.execute("""SELECT *, (SELECT note FROM log14 WHERE id=w.id AND action IN ('note','offer','escalate','close','open','takeover','reopen') ORDER BY seq DESC LIMIT 1) AS note
              FROM watch14 w ORDER BY stage IN ('closed','archive'),due,first_seen DESC,json_extract(body,'$.updated') DESC LIMIT 1001"""):
            r=dict(row)
            body=json.loads(r.pop('body'))
            r.update(body)
            r['late']=bool(r['due'] and r['due']<=t)
            r['orphan']=bool(r['owner'] and r['owner'] not in people)
            r['absent']=bool(r['target'] and r['target'] not in people)
            result['rows'].append(r)
        result['truncated']=len(result['rows'])>1000
        result['rows']=result['rows'][:1000]
        result['rows'].sort(key=lambda r:(r['stage'] in ('archive','closed'),r['due'] or -r['updated']))
    return result

def trail(store,key):
    with store.session() as db:
        check(exists(db),'watch_missing')
        return [dict(r) for r in db.execute('SELECT at,actor,action,note FROM log14 WHERE id=? ORDER BY seq DESC LIMIT 100',(key,))]

def act(store,cmd):
    who=viewer.get()
    name=who['name']
    lead=who['role'] in ('admin','lead')
    check(lead or who['role']=='operator','role')
    op,key=cmd.action,cmd.id
    note=clean(cmd.note,420) if cmd.note else ''
    if op in ('open','note','offer','close','escalate','reopen','takeover'):check(len(note)>=4,'watch_note')
    with store.session(True) as db:
        schema(db)
        t=stamp()
        if op=='open':
            title=clean(cmd.title,150)
            check(len(title)>=4 and cmd.severity in MINS,'watch_text')
            site=clean(cmd.site,44)
            key='local-'+secrets.token_hex(10)
            ingest(db,dict(id=key,source='local',title=title,severity=cmd.severity,status='local',start=t,updated=t,services=[site],url=''))
        else:
            row=db.execute('SELECT * FROM watch14 WHERE id=?',(key,)).fetchone()
            check(row,'watch_missing')
            check(row['rev']==cmd.rev,'conflict')
            stage,owner,target,due=[row[k] for k in ('stage','owner','target','due')]
            own=owner==name
            if op=='reopen':
                check(lead and stage in ('archive','closed'),'watch_state')
                stage,owner,target,due='active',name,'',t+900
            else:
                check(stage not in ('archive','closed'),'watch_state')
                if op=='claim':
                    check(not owner,'watch_owner')
                    owner=name
                    if stage=='new':
                        stage='active'
                        from .contracts18 import minutes
                        due=t+60*minutes(json.loads(row['body']))
                elif op=='confirm':
                    check(lead and stage=='escalated' and owner,'watch_owner')
                    stage='active'
                elif op=='takeover':
                    check(lead and owner and not own,'watch_owner')
                    note=owner+' → '+name+' · '+note
                    owner,target=name,''
                elif op=='offer':
                    check(own and not target and cmd.target!=name and db.execute("SELECT 1 FROM member WHERE active=1 AND name=? AND role!='viewer'",(cmd.target,)).fetchone(),'watch_owner')
                    target=cmd.target
                    note=target+' · '+note
                elif op=='accept':
                    check(name==target,'watch_owner')
                    owner,target=name,''
                elif op=='cancel':
                    check(own and target,'watch_owner')
                    target=''
                elif op=='close':
                    check(own and not target,'watch_owner')
                    stage,due='closed',0
                elif op in ('escalate','note'):
                    check(own,'watch_owner')
                    if op=='escalate':
                        stage='escalated'
                        due=min(due,t+300)
                    else:
                        check(cmd.minutes in (5,15,30,60,120),'watch_minutes')
                        deadline=t+60*cmd.minutes
                        due=min(deadline,due) if stage=='escalated' else deadline
                        if stage!='escalated':note+=' · +'+str(cmd.minutes)+' min'
                else:raise Invalid('watch_action')
            db.execute('UPDATE watch14 SET owner=?,target=?,stage=?,due=?,rev=rev+1 WHERE id=?',(owner,target,stage,due,key))
        request_info.set(('watch.'+op,None,key))
        log(db,key,name,op,note)
    return dict(id=key)
