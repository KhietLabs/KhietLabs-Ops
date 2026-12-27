"""Append-only snapshot lineage. Decisions, drafts and group controls are separate."""
import json,hashlib,sqlite3
from collections import Counter
from .inputs import check,identifier,instant,Invalid
from .policy import VERSION,related

MIGRATE="""
CREATE TABLE IF NOT EXISTS cut(sid INTEGER PRIMARY KEY, stream TEXT NOT NULL, prior INTEGER, stamp TEXT NOT NULL, arrived TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS sequence ON cut(stream,stamp DESC,sid DESC);
CREATE TABLE IF NOT EXISTS draft(sid INTEGER,eid TEXT,rev INTEGER,ver INTEGER,body TEXT,stamp TEXT,PRIMARY KEY(sid,eid,rev));
CREATE TABLE IF NOT EXISTS grouping(sid INTEGER,eid TEXT,isolated INTEGER,stamp TEXT);
CREATE INDEX IF NOT EXISTS groups_by_shift ON grouping(sid,eid);
CREATE TRIGGER IF NOT EXISTS fixed_item BEFORE UPDATE ON item BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS fixed_meta BEFORE UPDATE OF meta,signature,parent ON shift BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS fixed_cut BEFORE UPDATE ON cut BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TABLE IF NOT EXISTS responsibility(sid INTEGER PRIMARY KEY,owner TEXT NOT NULL,due TEXT NOT NULL,reason TEXT NOT NULL,stamp TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS fixed_assignment BEFORE UPDATE ON responsibility BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TABLE IF NOT EXISTS submission(id INTEGER PRIMARY KEY,sid INTEGER,eid TEXT,kind TEXT,reference TEXT,occurred TEXT,author TEXT,created TEXT, UNIQUE(sid,reference));
CREATE INDEX IF NOT EXISTS on_submission ON submission(sid,eid);
CREATE TABLE IF NOT EXISTS verdict(submission INTEGER PRIMARY KEY,allowed INTEGER,reviewer TEXT,stamp TEXT);
CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY,actor TEXT,action TEXT,sid INTEGER,eid TEXT,stamp TEXT);
CREATE TRIGGER IF NOT EXISTS fixed_submission BEFORE UPDATE ON submission BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS fixed_verdict BEFORE UPDATE ON verdict BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS fixed_activity BEFORE UPDATE ON activity BEGIN SELECT RAISE(ABORT,'immutable'); END;
PRAGMA user_version=4;
"""
def upgrade(path,db,ddl):
    version=db.execute('pragma user_version').fetchone()[0]
    check(version<=4,'future_database')
    if version==4:return
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='shift'").fetchone():
        from pathlib import Path
        from uuid import uuid4
        backup=Path(str(path)+'.before-p4-'+uuid4().hex+'.bak')
        target=sqlite3.connect(backup)
        try:db.backup(target)
        finally:target.close()
    db.executescript('BEGIN IMMEDIATE;'+ddl+MIGRATE+'COMMIT;')

def stream_key(org,family,config):
    parts=[org,family,config.get('scope'),config.get('adapter','zabbix'),config.get('event_source'),config.get('ticket_source'),config.get('filter_id'),bool(config.get('replay'))]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest() if all(parts[:-1]) else None

def alive(row):
    return bool((row.get('event') and not row['event']['closed']) or
        any(t['state']=='open' for t in row['tickets']) or
        (row.get('facts',{}).get('prior') and 'carry_closed' not in row['proof']))

def active_owner(row):
    return next((t['owner'] for t in row['tickets'] if t['state']=='open'),None)

def previous_cases(db,prior):
    # Avoid deserializing every complete event, proof, journal and issue list.
    # Fall back to the full record for multiple tickets or absence across cuts.
    sql="""SELECT eid,json_extract(body,'$.event.closed'),json_extract(body,'$.tickets[0].state'),
                  json_extract(body,'$.tickets[0].owner'),
                  CASE WHEN json_extract(body,'$.tickets[1].state') IS NOT NULL
                       OR json_extract(body,'$.event.closed') IS NULL THEN body END
           FROM item WHERE sid=? ORDER BY pos"""
    for eid,closed,state,owner,body in db.execute(sql,(prior[0],)):
        if body is not None:
            old=json.loads(body)
            if alive(old):
                seen=prior[1] if old['event'] or old['tickets'] else old.get('delta',{}).get('seen')
                yield eid,active_owner(old),seen
        elif not closed or state=='open':
            yield eid,owner if state=='open' else None,prior[1]

def link(db,report,rows,stream,org,arrived):
    prior=db.execute('SELECT sid,stamp FROM cut WHERE stream=? ORDER BY stamp DESC,sid DESC LIMIT 1',(stream,)).fetchone() if stream else None
    if prior:check(instant(prior[1])<=instant(report['cutoff']),'older_snapshot')
    if prior and instant(prior[1])==instant(report['cutoff']):
        # Alternative exports at the same cutoff are revisions, never two shifts.
        prior=db.execute('SELECT sid,stamp FROM cut WHERE stream=? AND stamp<? ORDER BY stamp DESC,sid DESC LIMIT 1',(stream,report['cutoff'])).fetchone()
    report.update(org=org,previous=prior[0] if prior else None,previous_at=prior[1] if prior else None,arrived=arrived)
    if not prior:return
    byid={r['id']:r for r in rows}
    changed=Counter()
    recompute=False
    for eid,old_owner,seen in previous_cases(db,prior):
        item=byid.get(eid)
        if item is None:
            item=dict(id=eid,event=None,tickets=[],facts={},issues=[],reasons=[],needs=[],proof=[],status='clear')
            rows.append(item)
        if item['event'] is None and not item['tickets'] and 'carry_closed' not in item['proof']:
            recompute=True
            if 'closure' not in item.setdefault('gaps',[]):
                item['gaps'].append('closure')
                b=report.setdefault('gate_blocks',{})
                b['closure']=b.get('closure',0)+1
            item['facts']['prior']=True
            if report['coverage_reasons']:
                if 'prior_missing' not in item['needs']:item['needs'].append('prior_missing')
                if not item['reasons']:item['status']='verify'
            elif 'carry_missing' not in item['reasons']:
                item['reasons'].append('carry_missing')
                item['issues'].append(dict(ticket=None,reason='carry_missing'))
                item['status']='action'
        state='absent' if not item['event'] and not item['tickets'] else 'changed' if old_owner!=active_owner(item) else 'continued'
        if 'carry_closed' in item['proof'] or (item['event'] and item['event']['closed'] and not alive(item)):state='closed'
        changed[state]+=1
        item['delta']=dict(state=state,at=prior[1],owner=old_owner,seen=seen)
    if not recompute:
        report['changes']=dict(changed)
        return
    rows.sort(key=lambda r: ['action','verify','clear'].index(r['status']))
    counts=Counter(i['reason'] for row in rows for i in row['issues'])
    unknown=sum(bool(row['needs']) for row in rows)
    complete=not (unknown or report['coverage_reasons'] or report.get('gate_blocks'))
    report.update(changes=dict(changed),total_ids=len(rows),reasons=dict(counts),reason_count=sum(counts.values()),
        unique_ids=sum(bool(row['reasons']) for row in rows),unknown_count=unknown,
        gap_ids=sum(bool(r['needs'] or r.get('gaps')) for r in rows),eligible_for_review=complete,evidence_complete=complete,exit_code=3 if not complete else 1 if counts else 0)
def series(db,sid,eid):
    out=[]
    while sid and len(out)<30:
        r=db.execute('SELECT s.meta,c.prior,i.body,s.created FROM shift s LEFT JOIN cut c ON s.id=c.sid LEFT JOIN item i ON s.id=i.sid AND i.eid=? WHERE s.id=?',(eid,sid)).fetchone()
        if not r:break
        m=json.loads(r[0])
        if r[2]:
            data=json.loads(r[2])
            ticket=next((t for t in data['tickets'] if t['state']=='open'),{})
            out.append(dict(sid=sid,cutoff=m['cutoff'],arrival=m.get('arrived',r[3]),complete=not m['coverage_reasons'],
                present=bool(data['event']),ticket=ticket.get('ticket_id'),owner=ticket.get('owner'),
                counts=[v['count'] for v in m['coverage'].values()],scope=m['scope'],state=data['status']))
        sid=r[1] or m.get('previous')
    return out

def peers(db,sid,eid,facts):
    if facts.get('kind')!='login' or not facts.get('actor'):return [],False
    split={row[0] for row in db.execute('SELECT eid FROM grouping WHERE sid=? GROUP BY eid HAVING sum(isolated)>0',(sid,))}
    if eid in split:return [],True
    peers=[]
    for x in db.execute("SELECT eid,body FROM item WHERE sid=? AND eid<>? AND json_extract(body,'$.facts.actor')=?",(sid,eid,facts['actor'])):
        if x[0] not in split and related(facts,json.loads(x[1])['facts']):peers.append(x[0])
    return peers,eid in split
def getdraft(db,sid,eid,rev):
    x=db.execute('SELECT ver,body,stamp FROM draft WHERE sid=? AND eid=? AND rev=?',(sid,eid,rev)).fetchone()
    return dict(version=x[0],values=json.loads(x[1]),time=x[2]) if x else None
