"""Correlate existing, pseudonymous remediation cases, tickets and acceptance records."""
import hashlib,re,json
from datetime import date,datetime,timezone
from pathlib import Path
from .inputs import identifier,instant,check,parse_json,Invalid
from .store import dump,now

ROOT=Path(__file__).parent/'fixtures'
CVE=re.compile(r'CVE-[0-9]{4}-[0-9]{4,12}')

def day(value):
    check(type(value) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',value),'date')
    try:return date.fromisoformat(value)
    except ValueError:raise Invalid('date') from None

def project(raw):
    check(len(raw)<=12*1024**2,'file_size')
    src=parse_json(raw.decode('utf-8-sig'))
    table={}
    stamp=instant(src['dateReleased'])
    check(stamp<=datetime.now(timezone.utc) and 1<=src['count']==len(src['vulnerabilities'])<=30000,'catalog')
    for row in src['vulnerabilities']:
        ref=row['cveID']
        check(CVE.fullmatch(ref) and ref not in table,'catalog_key')
        added,due=row['dateAdded'],row['dueDate']
        check(day(added)<=stamp.date() and day(added)<=day(due),'catalog_date')
        table[ref]=[added,due]
    return dict(released=stamp.isoformat(),version=identifier(src['catalogVersion']),
                sha256=hashlib.sha256(raw).hexdigest(),entries=table)

def shape(record,keys):
    check(type(record) is dict and set(record)==set(keys.split()),'case_fields')

def code(v):
    check(len(identifier(v))<=32,'case_id')
    return v

def evaluate(doc,catalog):
    shape(doc,'org at cases tickets receipts')
    code(doc['org'])
    at=instant(doc['at'])
    check(at<=datetime.now(timezone.utc),'case_future')
    for name in ('cases','tickets','receipts'):
        check(type(doc[name]) is list and len(doc[name])<=5000,'case_limit')
    check(doc['cases'],'case_limit')
    cases={}
    tickets={}
    receipts={}
    for row in doc['cases']:
        shape(row,'id site cve due')
        key=code(row['id'])
        code(row['site'])
        check(key not in cases and type(row['cve']) is str and CVE.fullmatch(row['cve']),'case_key')
        instant(row['due'])
        cases[key]=row
    linked=set()
    for row in doc['tickets']:
        shape(row,'id case owner assigned state')
        key=code(row['id'])
        check(code(row['case']) in cases and key not in linked and row['case'] not in tickets,'ticket_link')
        check(row['state'] in ('open','closed') and instant(row['assigned'])<=at,'ticket_time')
        if row['owner']!='':code(row['owner'])
        linked.add(key)
        tickets[row['case']]=row
    for row in doc['receipts']:
        shape(row,'ticket by at')
        key=code(row['ticket'])
        check(key in linked and key not in receipts and instant(row['at'])<=at,'receipt_link')
        code(row['by'])
        receipts[key]=row
    rows=[]
    for key,case in cases.items():
        hit=catalog['entries'].get(case['cve'])
        if hit and day(hit[0])>at.date():hit=None
        ticket=tickets.get(key)
        ack=receipts.get(ticket['id']) if ticket else None
        if not ticket:status='missing'
        elif ticket['state']=='closed':status='closed'
        elif not ticket['owner']:status='unassigned'
        elif not ack:status='waiting'
        elif ack['by']!=ticket['owner'] or instant(ack['at'])<instant(ticket['assigned']):status='mismatch'
        else:status='matched'
        rows.append(dict(**case,ticket=ticket,receipt=ack,status=status,kev=hit,
                         late=instant(case['due'])<=at))
    rows.sort(key=lambda r:(r['status']=='matched',not r['late'],not r['kev'],instant(r['due']),r['id']))
    meta={k:v for k,v in catalog.items() if k!='entries'}
    meta.update(count=len(catalog['entries']))
    return dict(org=doc['org'],at=doc['at'],catalog=meta,rows=rows,
                digest=hashlib.sha256(dump([doc,catalog['sha256']]).encode()).hexdigest())

def inspect(raw=None,feed=None):
    bundled=json.loads((ROOT/'kev.json').read_bytes())
    catalog=project(feed) if feed else bundled
    check(instant(catalog['released'])>=instant(bundled['released']),'catalog_old')
    doc=parse_json((raw or (ROOT/'cases.json').read_bytes()).decode('utf-8-sig'))
    result=evaluate(doc,catalog)
    template=json.loads((ROOT/'cases.json').read_bytes())
    demo=all(doc[k]==template[k] for k in ('cases','tickets','receipts'))
    return dict(**result,custom=bool(feed),sample=raw is None,template=demo)

def ledger(store):
    with store.session() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='case_runs'").fetchone():return []
        return [dict(r) for r in db.execute('SELECT id,stamp,actor,digest,cutoff FROM case_runs ORDER BY id DESC LIMIT 50')]

def retrieve(store,k):
    with store.session() as db:
        check(db.execute("SELECT 1 FROM sqlite_master WHERE name='case_runs'").fetchone(),'case_missing')
        item=db.execute('SELECT body FROM case_runs WHERE id=?',(k,)).fetchone()
        check(item,'case_missing')
        result=json.loads(item[0])
        decisions={key:dict(actor=a,action=b,stamp=c) for key,a,b,c in db.execute(
            'SELECT ref,actor,action,stamp FROM case_actions WHERE run=?',(k,))}
        return dict(**result,run=k,actions=decisions)

def register(store,result,who):
    check(result['org']==who['team'] and not result['sample'],'team_scope')
    with store.session(True) as db:
        db.execute('CREATE TABLE IF NOT EXISTS case_runs(id INTEGER PRIMARY KEY,stamp TEXT,actor TEXT,digest TEXT UNIQUE,cutoff TEXT,body TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS case_actions(run INTEGER,ref TEXT,actor TEXT,action TEXT,stamp TEXT,PRIMARY KEY(run,ref))')
        latest=db.execute('SELECT cutoff FROM case_runs ORDER BY id DESC LIMIT 1').fetchone()
        check(not latest or instant(latest[0])<=instant(result['at']),'older_snapshot')
        cursor=db.execute('INSERT OR IGNORE INTO case_runs(stamp,actor,digest,cutoff,body) VALUES(?,?,?,?,?)',
                          (now(),who['name'],result['digest'],result['at'],dump(result)))
        check(cursor.rowcount,'conflict')
        return dict(run=cursor.lastrowid)

def decide(store,run,ref,action,actor):
    check(action in ('escalate','verify','monitor'),'case_decision')
    snapshot=retrieve(store,run)
    row=next((r for r in snapshot['rows'] if r['id']==ref),None)
    check(row and (action!='monitor' or row['status']=='matched' and not row['late']),'case_decision')
    with store.session(True) as db:
        check(db.execute('SELECT max(id) FROM case_runs').fetchone()[0]==run,'locked')
        check(db.execute('INSERT OR IGNORE INTO case_actions VALUES(?,?,?,?,?)',(run,ref,actor,action,now())).rowcount,'conflict')
    return dict(ok=True)
