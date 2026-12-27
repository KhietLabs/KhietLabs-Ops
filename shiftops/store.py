"""SQLite is local to the selected installation. Each command commits once."""
import sqlite3, json, hashlib
from datetime import datetime, timezone
from contextlib import contextmanager
from .inputs import check,identifier,instant
from .core import review
from .sequence import upgrade,stream_key,link,getdraft,series,peers
from .policy import VERSION
from .gate import status
from . import attest

DDL="""
CREATE TABLE IF NOT EXISTS shift(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, family TEXT, signature TEXT UNIQUE, meta TEXT, parent INTEGER UNIQUE, ack TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS item(sid INTEGER, eid TEXT, pos INTEGER, state TEXT, query TEXT, body TEXT, PRIMARY KEY(sid,eid));
CREATE INDEX IF NOT EXISTS by_state ON item(sid,state,pos);
CREATE INDEX IF NOT EXISTS by_pos ON item(sid,pos);
CREATE TABLE IF NOT EXISTS decision(sid INTEGER, eid TEXT, revision INTEGER, payload TEXT, stamp TEXT, PRIMARY KEY(sid,eid));
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, sid INTEGER, eid TEXT, stamp TEXT, payload TEXT, op TEXT UNIQUE);
"""
def dump(x):return json.dumps(x,separators=(',',':'),ensure_ascii=False,sort_keys=True)
def now():return datetime.now(timezone.utc).isoformat()
def database(path):
    db=sqlite3.connect(path,timeout=5)
    db.row_factory=sqlite3.Row
    return db

class Store:
    def __init__(self,path):
        self.path=path
        db=database(path)
        try:upgrade(path,db,DDL)
        finally:db.close()
    @contextmanager
    def session(self,write=False):
        db=database(self.path)
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally: db.close()
    def ingest(self,name,family,parts,config,org="local",connector=None):
        identifier(name)
        identifier(org)
        config=dict(config)
        config.setdefault('adapter','zabbix')
        stream=stream_key(org,family,config)
        signature=hashlib.sha256(dump([VERSION,org,family,config,[hashlib.sha256(x).hexdigest() if x is not None else None for x in parts]]).encode()).hexdigest()
        with self.session() as db:
            row=db.execute('SELECT id FROM shift WHERE signature=?',(signature,)).fetchone()
            if row:return row[0]
        meta=review(*parts,**config)
        if connector:meta['connector']=connector
        rows=meta.pop('rows')
        meta['unknown_count']=len(meta.pop('unresolved'))
        meta.pop('findings')
        # Only signatures and commands need canonical key ordering.
        encode_item=json.JSONEncoder(ensure_ascii=False,separators=(',',':')).encode
        def records():
            for i,row in enumerate(rows):
                row['alias']=f'R{i+1:05}'
                f=row['facts']
                terms=[f.get('site',''),f.get('service_name',''),f.get('service',''),f.get('impact',''),
                       row['id'],row['alias'],*row['reasons'],*row['needs'],*row['proof']]
                for ticket in row['tickets']:terms.extend([ticket['owner'],ticket['ticket_id']])
                yield (sid,row['id'],i,row['status'],' '.join(terms).lower(),encode_item(row))
        with self.session(True) as db:
            exists=db.execute('SELECT id FROM shift WHERE signature=?',(signature,)).fetchone()
            if exists:return exists[0]
            arrived=now()
            link(db,meta,rows,stream,org,arrived)
            c=db.execute('INSERT OR IGNORE INTO shift(name,family,signature,meta,created) VALUES (?,?,?,?,?)',(name,family,signature,dump(meta),now()))
            if not c.rowcount:return db.execute('SELECT id FROM shift WHERE signature=?',(signature,)).fetchone()[0]
            sid=c.lastrowid
            if stream:db.execute('INSERT INTO cut VALUES(?,?,?,?,?)',(sid,stream,meta['previous'],meta['cutoff'],arrived))
            db.executemany('INSERT INTO item VALUES(?,?,?,?,?,?)',records())
            return sid
    def list(self):
        with self.session() as db:
            return [dict(x) for x in db.execute("SELECT id,name,family,parent,created,json_extract(meta,'$.cutoff') AS cutoff,json_extract(meta,'$.org') AS org FROM shift ORDER BY id DESC")]
    @staticmethod
    def info(db,sid):
        shift=db.execute('SELECT * FROM shift WHERE id=?',(sid,)).fetchone()
        check(shift is not None,'shift_missing')
        r=json.loads(shift['meta'])
        counts=dict(db.execute('SELECT state,count(*) FROM item WHERE sid=? GROUP BY state',(sid,)))
        declared=db.execute("SELECT count(*) FROM item i JOIN decision d USING(sid,eid) WHERE sid=? AND state!='clear'",(sid,)).fetchone()[0]
        pending=counts.get('verify',0)+counts.get('action',0)-declared
        child=db.execute('SELECT id FROM shift WHERE parent=?',(sid,)).fetchone()
        r.setdefault('policy','P1')
        r.setdefault('arrived',shift['created'])
        ack=json.loads(shift['ack']) if shift['ack'] else None
        assignment=db.execute('SELECT owner,due,reason,stamp FROM responsibility WHERE sid=?',(sid,)).fetchone()
        attest.effective(db,sid,r)
        r.update(status(r,pending,bool(shift['parent']),ack,dict(assignment) if assignment else None))
        return dict(r,id=sid,name=shift['name'],family=shift['family'],parent=shift['parent'],child=child[0] if child else None,
            ack=ack,pending=pending,counts=counts)
    def page(self,sid,state='',q='',offset=0):
        with self.session() as db:
            info=self.info(db,sid)
            sql=' FROM item i LEFT JOIN decision d USING(sid,eid) WHERE i.sid=?'
            args=[sid]
            if state=='pending':sql+=" AND state!='clear' AND payload IS NULL"
            elif state=='open':sql+=" AND state!='clear'"
            elif state=='gaps':sql+=" AND (json_array_length(i.body,'$.needs')>0 OR EXISTS(SELECT 1 FROM json_each(i.body,'$.gaps') j WHERE NOT EXISTS(SELECT 1 FROM submission s JOIN verdict v ON v.submission=s.id WHERE s.sid=i.sid AND s.eid=i.eid AND s.kind=j.value AND v.allowed=1)))"
            elif state=='verify':sql+=" AND json_array_length(i.body,'$.needs')>0"
            elif state:sql+=' AND i.state=?';args.append(state)
            if q:
                sql+=" AND (instr(i.query,?)>0 OR instr(lower(json_extract(d.payload,'$.owner')),?)>0)"
                args.extend([q.lower(),q.lower()])
            count=sum(info['counts'].values()) if not state and not q else db.execute('SELECT count(*)'+sql,args).fetchone()[0]
            items=[]
            accepted={(r[0],r[1]) for r in attest.approvals(db,sid)}
            for x in db.execute('SELECT body,payload,revision'+sql+' ORDER BY i.pos LIMIT 40 OFFSET ?',args+[offset]):
                row=json.loads(x['body'])
                row['gaps']=[k for k in row.get('gaps',[]) if (row['id'],k) not in accepted]
                tickets=row.pop('tickets')
                t=next((v for v in tickets if v['state']=='open'),tickets[0] if tickets else {})
                row.update(ticket=t.get('ticket_id'),owner=t.get('owner'),due=t.get('next_check_utc'),saved=bool(x['revision']),ticket_count=len(tickets))
                row['decision']=json.loads(x['payload']) if x['payload'] else None
                if row['decision']:row['decision'].pop('note',None)
                facts=row['facts']
                if 'assignment_rollback' in row['reasons']:
                    row['transfer']=[facts['accepted'],facts['accepted_at'],max((a['applied'] for a in facts['assignments']),key=instant)]
                row['facts']={k:facts[k] for k in ['notice_due','opened','kind','prior','service','site','impact','service_name','ack'] if k in facts}
                row.pop('event')
                row.pop('issues')
                items.append(row)
            return dict(info=info,items=items,count=count)
    def brief(self,sid):
        """One register for the whole cut, independent of the queue page."""
        with self.session() as db:
            info=self.info(db,sid)
            entries=[]
            verified={(v[0],v[1]) for v in attest.approvals(db,sid)}
            for body,payload,pos in db.execute("""SELECT body,payload,pos FROM item LEFT JOIN decision USING(sid,eid)
                      WHERE sid=? AND (state!='clear' OR payload IS NOT NULL OR json_array_length(body,'$.gaps')>0
                      OR json_extract(body,'$.delta.state') IN ('absent','continued','changed'))
                      ORDER BY pos""",(sid,)):
                r=json.loads(body)
                d=json.loads(payload) if payload else {}
                active=[t for t in r['tickets'] if t['state']=='open']
                dates=[t['next_check_utc'] for t in active if t['next_check_utc']]
                f=r['facts']
                if f.get('notice_due') and not f.get('ack') and (r['id'],'delivery') not in verified:dates.append(f['notice_due'])
                if d:dates.append(d['due'])
                owners=dict.fromkeys(t['owner'] for t in active if t['owner'])
                entries.append(dict(id=r['id'],offset=pos//40*40,reasons=r['reasons'],needs=r['needs'],
                    impact=f.get('impact'),service=f.get('service_name') or f.get('service'),gaps=[k for k in r.get('gaps',[]) if (r['id'],k) not in verified],carried=bool(r.get('delta') or f.get('prior')),
                    owner=d.get('owner') or ', '.join(owners),choice=d.get('choice'),next=d.get('due'),
                    due=min(dates,key=instant) if dates else None))
            entries.sort(key=lambda x:(not x['due'],instant(x['due']) if x['due'] else None))
            return dict(info=info,entries=entries)
    def detail(self,sid,eid,offset=0):
        with self.session() as db:
            x=db.execute('SELECT body,payload,revision,pos FROM item LEFT JOIN decision USING(sid,eid) WHERE sid=? AND eid=?',(sid,eid)).fetchone()
            check(x is not None,'unknown_event')
            r=json.loads(x[0])
            count=len(r['tickets'])
            r['tickets']=r['tickets'][offset:offset+20]
            r['issues']=[i for i in r['issues'] if not i['ticket'] or i['ticket'] in {t['ticket_id'] for t in r['tickets']}]
            if 'roles' in r['facts']:
                roles=r['facts']['roles']
                r['facts']['roles']={t['ticket_id']:roles[t['ticket_id']] for t in r['tickets'] if t['ticket_id'] in roles}
            log=[dict(when=d[0],**json.loads(d[1])) for d in db.execute('SELECT stamp,payload FROM history WHERE sid=? AND eid=? ORDER BY id DESC LIMIT 50',(sid,eid))]
            links,split=peers(db,sid,eid,r['facts'])
            trail=[dict(g) for g in db.execute('SELECT isolated,stamp FROM grouping WHERE sid=? AND eid=? ORDER BY rowid DESC LIMIT 50',(sid,eid))]
            from .policy import relationship,distance
            connections=[]
            if not split:
                for peer in links[:30]:
                    facts=json.loads(db.execute('SELECT body FROM item WHERE sid=? AND eid=?',(sid,peer)).fetchone()[0])['facts']
                    connections.append(dict(id=peer,service=facts['service'],at=facts['opened'],method=relationship(r['facts'],facts),seconds=distance(r['facts'],facts)))
            return dict(r,connections=connections,submissions=attest.trail(db,sid,eid),group_history=trail,page_offset=(x[3]//40)*40,draft=getdraft(db,sid,eid,x[2] or 0),series=series(db,sid,eid),peers=links,split=split,ticket_count=count,decision=json.loads(x[1]) if x[1] else None,revision=x[2] or 0,history=log)
    def draft(self,sid,eid,revision,version,values):
        with self.session(True) as db:
            info=self.info(db,sid)
            check(not info['child'] and not info['ack'],'locked')
            row=db.execute('SELECT coalesce(revision,0) FROM item LEFT JOIN decision USING(sid,eid) WHERE sid=? AND eid=?',(sid,eid)).fetchone()
            check(row and row[0]==revision,'conflict')
            current=getdraft(db,sid,eid,revision)
            check((current['version'] if current else 0)==version,'conflict')
            check(set(values)<={'owner','choice','note','date','time'} and all(isinstance(v,str) and len(v)<=1000 for v in values.values()),'draft')
            db.execute('INSERT OR REPLACE INTO draft VALUES(?,?,?,?,?,?)',(sid,eid,revision,version+1,dump(values),now()))
            return getdraft(db,sid,eid,revision)
    def group(self,sid,eid,split):
        with self.session(True) as db:
            info=self.info(db,sid)
            check(not info['child'] and not info['ack'],'locked')
            row=db.execute('SELECT body FROM item WHERE sid=? AND eid=?',(sid,eid)).fetchone()
            check(row,'unknown_event')
            links,prior=peers(db,sid,eid,json.loads(row[0])['facts'])
            check((links or prior) and split!=prior,'conflict')
            db.execute('INSERT INTO grouping VALUES(?,?,?,?)',(sid,eid,1 if split else -1,now()))
    def save(self,sid,eid,op,revision,payload,draft_version=None):
        identifier(op)
        identifier(payload['owner'])
        check(payload['choice'] in ['handover','verify','escalate','resolved'],'choice')
        check(bool(payload['note'].strip()) and len(payload['note'])<=1000,'note')
        with self.session(True) as db:
            info=self.info(db,sid)
            check(instant(payload['due'])>instant(info['cutoff']),'due')
            prior=db.execute('SELECT sid,eid,payload FROM history WHERE op=?',(op,)).fetchone()
            if prior:
                check(tuple(prior)==(sid,eid,dump(payload)),'duplicate_op')
                return
            check(not info['ack'] and not info['child'],'locked')
            x=db.execute('SELECT revision,payload,state FROM item LEFT JOIN decision USING(sid,eid) WHERE sid=? AND eid=?',(sid,eid)).fetchone()
            check(x is not None,'unknown_event')
            check((x[0] or 0)==revision,'conflict')
            dr=getdraft(db,sid,eid,revision)
            if dr or draft_version is not None:check((dr['version'] if dr else 0)==draft_version,'conflict')
            if dr:db.execute('DELETE FROM draft WHERE sid=? AND eid=? AND rev=?',(sid,eid,revision))
            if payload['choice']=='resolved':check(info['eligible_for_review'],'incomplete')
            if x[1]==dump(payload):return
            time=now()
            db.execute('INSERT INTO history(sid,eid,stamp,payload,op) VALUES(?,?,?,?,?)',(sid,eid,time,dump(payload),op))
            db.execute('INSERT OR REPLACE INTO decision VALUES(?,?,?,?,?)',(sid,eid,revision+1,dump(payload),time))
    def next(self,sid):
        with self.session(True) as db:
            info=self.info(db,sid)
            if info['child']:return info['child']
            check(not info['submitted'],'pending_review')
            check(not info['parent'],'already_received')
            meta=db.execute('SELECT meta FROM shift WHERE id=?',(sid,)).fetchone()[0]
            child=db.execute("INSERT INTO shift(name,family,signature,meta,parent,created) VALUES(?,?,?,?,?,?)",
                 (info['name'],info['family'],f'next-{sid}',meta,sid,now())).lastrowid
            db.execute('INSERT INTO item SELECT ?,eid,pos,state,query,body FROM item WHERE sid=?',(child,sid))
            db.execute('INSERT INTO decision SELECT ?,eid,revision,payload,stamp FROM decision WHERE sid=?',(child,sid))
            db.execute("INSERT INTO history(sid,eid,stamp,payload) SELECT ?,eid,stamp,payload FROM history WHERE sid=?",(child,sid))
            db.execute('INSERT INTO grouping SELECT ?,eid,isolated,stamp FROM grouping WHERE sid=?',(child,sid))
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='triage'").fetchone():
                db.execute("INSERT INTO triage SELECT ?,a,b,decision,actor,stamp FROM triage WHERE sid=?",(child,sid))
            for v in reversed(attest.trail(db,sid)):
                new=db.execute('INSERT INTO submission(sid,eid,kind,reference,occurred,author,created) VALUES(?,?,?,?,?,?,?)',(child,*(v[k] for k in ['eid','kind','reference','occurred','author','created']))).lastrowid
                db.execute('INSERT INTO verdict VALUES(?,?,?,?)',(new,v['allowed'],v['reviewer'],v['stamp']))
                if v.get('digest'):db.execute('INSERT INTO verification VALUES(?,?)',(new,v['digest']))
            return child
    def assume(self,sid,owner,due,reason):
        identifier(owner)
        check(4<=len(reason.strip())<=500,'note')
        with self.session(True) as db:
            info=self.info(db,sid)
            check(info['can_assume'],'incomplete')
            check(instant(due)>instant(info['cutoff']),'due')
            db.execute('INSERT INTO responsibility VALUES(?,?,?,?,?)',(sid,owner,due,reason.strip(),now()))
    def accept(self,sid,owner):
        identifier(owner)
        with self.session(True) as db:
            info=self.info(db,sid)
            check(info['can_confirm'],'incomplete')
            db.execute("UPDATE shift SET ack=? WHERE id=?",(dump({'owner':owner,'at':now(),'local':True}),sid))
    def reset(self,sid):
        with self.session(True) as db:
            info=self.info(db,sid)
            check(info['family'] in ('noc','soc','base','security','connector','triage'),'import_protected')
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='verification'").fetchone():
                db.execute('DELETE FROM verification WHERE submission IN (SELECT id FROM submission WHERE sid IN (SELECT id FROM shift WHERE family=?))',(info['family'],))
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='triage'").fetchone():
                db.execute('DELETE FROM triage WHERE sid IN (SELECT id FROM shift WHERE family=?)',(info['family'],))
            db.execute('DELETE FROM verdict WHERE submission IN (SELECT id FROM submission WHERE sid IN (SELECT id FROM shift WHERE family=?))',(info['family'],))
            for table in ['submission','responsibility','draft','grouping','cut','decision','history','item']:
                db.execute('DELETE FROM '+table+' WHERE sid IN (SELECT id FROM shift WHERE family=?)',(info['family'],))
            db.execute('DELETE FROM shift WHERE family=?',(info['family'],))
            return info['family']
