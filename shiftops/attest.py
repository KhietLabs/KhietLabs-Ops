"""Two-person supplementary evidence. Preserve the original machine assessment."""
import json,hashlib
from .inputs import check,identifier,instant,parse_json,Invalid
from .policy import VERSION

def approvals(db,sid):
    return db.execute("""SELECT s.eid,s.kind,s.reference,s.occurred,s.author,s.created,r.reviewer,r.stamp
       FROM submission s JOIN verdict r ON s.id=r.submission
       WHERE s.sid=? AND r.allowed=1""",(sid,)).fetchall()

def trail(db,sid,eid=None):
    sql="""SELECT s.id,s.eid,s.kind,s.reference,s.occurred,s.author,s.created,r.allowed,r.reviewer,r.stamp
           FROM submission s LEFT JOIN verdict r ON s.id=r.submission WHERE s.sid=?"""
    args=[sid]
    if eid is not None:sql+=' AND s.eid=?';args.append(eid)
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='verification'").fetchone():
        sql=sql.replace('s.id,s.eid','s.id,(SELECT digest FROM verification WHERE submission=s.id) AS digest,s.eid')
    return [dict(row) for row in db.execute(sql+' ORDER BY s.id DESC',args)]

def effective(db,sid,report):
    report['submitted']=db.execute('SELECT count(*) FROM submission s LEFT JOIN verdict v ON s.id=v.submission WHERE s.sid=? AND v.allowed IS NULL',(sid,)).fetchone()[0]
    evidence=approvals(db,sid)
    report['verified']=len(evidence)
    if not evidence:return
    blocks=report['gate_blocks'].copy()
    resolved={}
    for eid,kind,*_ in evidence:
        resolved.setdefault(eid,set()).add(kind)
        blocks[kind]-=1
        if blocks[kind]==0:del blocks[kind]
    for eid,kinds in resolved.items():
        row=json.loads(db.execute('SELECT body FROM item WHERE sid=? AND eid=?',(sid,eid)).fetchone()[0])
        if not row['needs'] and not set(row['gaps'])-kinds:report['gap_ids']-=1
    report['gate_blocks']=blocks
    report['eligible_for_review']=not (blocks or report['coverage_reasons'] or report['unknown_count'])
    report['exit_code']=3 if not report['eligible_for_review'] else 1 if report['unique_ids'] else 0

def check_open(info):
    check(info['policy']==VERSION and not info['child'] and not info['ack'],'locked')

def submit(store,sid,eid,kind,reference,occurred,author):
    from .store import now
    identifier(author)
    identifier(reference)
    check(len(reference)>=5 and kind in ('classification','closure','delivery'),'proof_type')
    with store.session(True) as db:
        info=store.info(db,sid)
        check_open(info)
        x=db.execute('SELECT body FROM item WHERE sid=? AND eid=?',(sid,eid)).fetchone()
        check(x,'unknown_event')
        row=json.loads(x[0])
        check(kind in row['gaps'],'proof_type')
        facts=row['facts']
        if kind=='classification':
            check(not facts.get('kind') and not facts.get('required') and not row['needs'],'reimport')
        if kind=='closure':check(not row['event'] and not row['tickets'],'reimport')
        if kind=='delivery':check(facts.get('notice_record') and not facts.get('ack'),'reimport')
        t=instant(occurred)
        check(t<=instant(info['cutoff']) and (not facts.get('opened') or t>=instant(facts['opened'])),'proof_time')
        if kind=='closure' and row.get('delta',{}).get('seen'):
            check(t>=instant(row['delta']['seen']),'proof_time')
        check(not any(r['kind']==kind and r['allowed']!=0 for r in trail(db,sid,eid)),'conflict')
        check(not db.execute('SELECT 1 FROM submission WHERE sid=? AND reference=?',(sid,reference)).fetchone(),'duplicate_reference')
        db.execute('INSERT INTO submission(sid,eid,kind,reference,occurred,author,created) VALUES(?,?,?,?,?,?,?)',
                   (sid,eid,kind,reference,occurred,author,now()))

def check_receipt(raw,row,info):
    check(isinstance(raw,str) and raw and len(raw)<=12000,'receipt_required')
    try:
        data=parse_json(raw)
    except (RecursionError,ValueError):raise Invalid('receipt_format') from None
    check(type(data) is dict and set(data)=={'version','source','scope','eid','kind','reference','occurred','outcome'},'receipt_format')
    check(type(data['version']) is int and data['version']==1 and data['scope']==info['scope'],'receipt_scope')
    identifier(data['source'])
    check(all(data[k]==row[k] for k in ('kind','reference','eid')) and
          instant(data['occurred'])==instant(row['occurred']),'receipt_mismatch')
    check(data['outcome']=={'classification':'routine','closure':'closed','delivery':'delivered'}[row['kind']],'receipt_outcome')
    return hashlib.sha256(raw.encode('utf8')).hexdigest()

def decide(store,sid,submission,allowed,reviewer,evidence='',web=False):
    from .store import now
    identifier(reviewer)
    check(type(allowed) is bool,'verdict')
    with store.session(True) as db:
        info=store.info(db,sid)
        check_open(info)
        x=db.execute('SELECT * FROM submission WHERE id=? AND sid=?',(submission,sid)).fetchone()
        check(x and x['author'].casefold()!=reviewer.casefold(),'second_person')
        if allowed and info['family']=='import':
            digest=check_receipt(evidence,x,info)
            db.execute('CREATE TABLE IF NOT EXISTS verification(submission INTEGER PRIMARY KEY, digest TEXT NOT NULL)')
            db.execute('INSERT OR IGNORE INTO verification VALUES(?,?)',(submission,digest))
        if web:
            from .teams import request_info
            request_info.set(('approved' if allowed else 'rejected',sid,x['eid']))
        cursor=db.execute('INSERT OR IGNORE INTO verdict VALUES(?,?,?,?)',(submission,allowed,reviewer,now()))
        check(cursor.rowcount==1,'conflict')
