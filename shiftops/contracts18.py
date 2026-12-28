"""Per-site response targets. Stored versions are immutable. New work takes the current version."""
import json,unicodedata,re
from .inputs import check
from .teams import viewer,request_info
from . import watch14 as w

def key(value):
    return ' '.join(unicodedata.normalize('NFC',value).upper().split())

def exists(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='contracts18'").fetchone())

def latest(db,site):
    if not site or not exists(db):return None
    return db.execute('SELECT * FROM contracts18 WHERE site=? ORDER BY revision DESC LIMIT 1',(site,)).fetchone()

def select(db,record):
    site=record.get('site') or (record.get('services') or [''])[0] if record['source'] in ('zabbix','wazuh','auth','local') else ''
    row=latest(db,key(site or ''))
    if not row or not row['customer']:return None
    return dict(customer=row['customer'],revision=row['revision'],minutes=json.loads(row['targets'])[record['severity']])

def minutes(record):
    return record.get('policy18',{}).get('minutes') or w.MINS[record['severity']]

def listing(store):
    with store.session() as db:
        if not exists(db):return dict(current=[],history=[],defaults=list(w.MINS.values()))
        def show(row):
            return dict(dict(row),targets=list(json.loads(row['targets']).values()))
        rows=[show(r) for r in db.execute("""SELECT * FROM contracts18 WHERE revision IN
            (SELECT max(revision) FROM contracts18 GROUP BY site) ORDER BY site""")]
        history=[show(r) for r in db.execute('SELECT * FROM contracts18 ORDER BY revision DESC LIMIT 25')]
        return dict(current=rows,history=history,defaults=list(w.MINS.values()))

def apply(store,d):
    actor=viewer.get()
    check(actor['role']=='admin' and actor['mfa'] and not actor.get('shared'),'role')
    site=key(w.clean(d.site,44))
    check(0<len(site)<=44 and all(c.isalnum() or c in ' ._-/' for c in site),'watch_site')
    customer=key(w.clean(d.customer,48)) if not d.reset else ''
    check(d.reset or (0<len(customer)<=48 and all(c.isalnum() or c in ' ._-/&' for c in customer)),'watch_text')
    note=w.clean(d.reason,200)
    check(len(note)>=4 and list(d.targets)==sorted(d.targets),'watch_note')
    request_info.set(('sla18.change',None,site))
    with store.session(True) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS contracts18(revision INTEGER PRIMARY KEY,site TEXT,
            customer TEXT,targets TEXT,actor TEXT,stamp INTEGER,reason TEXT)""")
        db.execute("CREATE INDEX IF NOT EXISTS contract_site18 ON contracts18(site,revision)")
        old=latest(db,site)
        check((old['revision'] if old else 0)==d.revision and (not d.reset or old),'conflict')
        check(old or db.execute('SELECT count(DISTINCT site) FROM contracts18').fetchone()[0]<500,'watch_limit')
        targets=w.MINS if d.reset else dict(zip(w.MINS,d.targets))
        result=db.execute("INSERT INTO contracts18(site,customer,targets,actor,stamp,reason) VALUES(?,?,?,?,?,?)",
            (site,customer,json.dumps(targets),actor['name'],w.stamp(),note))
        return dict(ok=True,revision=result.lastrowid)
