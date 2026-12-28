"""Shift desk. Keep searches inside a single vault read and never page an export."""
import datetime as dt
import json
import unicodedata
from . import watch14 as w, operations17 as o
from .inputs import check
from .teams import viewer,request_info

PAGE=40
P={'critical':'P1','major':'P2','minor':'P3','none':'P4'}
SOURCES={'github':'GitHub','cloudflare':'Cloudflare','local':'KhietLabs','zabbix':'Zabbix','wazuh':'Wazuh','auth':'SOC'}
NOTE="""(SELECT note FROM log14 l WHERE l.id=w.id AND action IN
 ('note','offer','escalate','close','open','takeover','reopen','import') ORDER BY seq DESC LIMIT 1)"""
SITE="""coalesce(json_extract(body,'$.site'),case when json_extract(body,'$.source')='local'
  then json_extract(body,'$.services[0]') else '' end,'')"""
URGENT="""due>0 AND (due<=:now OR stage='escalated' OR
    (owner<>'' AND owner NOT IN roster) OR (target<>'' AND target NOT IN roster))"""
MINE="due>0 AND (owner=:user OR target=:user)"
TABS={'live':'due>0','history':'due=0','urgent':URGENT,'mine':MINE,
      'waiting':"due>0 AND owner=''",'pending':"due>0 AND target<>''"}
PRIORITY="""CASE severity WHEN 'critical' THEN 1 WHEN 'major' THEN 2
 WHEN 'minor' THEN 3 ELSE 4 END"""
ORDER={'due':'due ASC,first_seen DESC,id','priority':PRIORITY+',due,id','new':'first_seen DESC,id'}
ROSTER="WITH roster AS (SELECT name FROM member WHERE active=1 AND role!='viewer') "
def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.casefold().replace('đ','d'))
                   if unicodedata.category(c)!='Mn')

def detail(row,people,t):
    r=dict(row)
    r.update(json.loads(r.pop('body')))
    r.update(late=bool(r['due'] and r['due']<=t),orphan=bool(r['owner'] and r['owner'] not in people),
             absent=bool(r['target'] and r['target'] not in people))
    return r

def index(db,search):
    """Keep only derived values on this vault's connection. Never write an unencrypted index."""
    check(db.execute('PRAGMA temp_store').fetchone()[0]==2,'temporary_storage')
    db.execute("""CREATE TEMP TABLE IF NOT EXISTS desk15(
      id TEXT PRIMARY KEY,rev INTEGER,owner TEXT,target TEXT,stage TEXT,due INTEGER,first_seen INTEGER,
      site TEXT,src TEXT,severity TEXT,updated INTEGER,searchable TEXT)""")
    db.execute('CREATE TEMP TABLE IF NOT EXISTS mark15(version INTEGER)')
    db.execute('CREATE TEMP TABLE IF NOT EXISTS archived16(site TEXT PRIMARY KEY,n INTEGER)')
    db.execute('CREATE INDEX IF NOT EXISTS temp.desk16_due ON desk15(due,site)')
    db.execute('CREATE INDEX IF NOT EXISTS temp.desk16_history ON desk15(first_seen DESC,updated DESC,id) WHERE due=0')
    # An unrelated heartbeat or source check must not rescan the incident table.
    # These connection-local triggers roll back atomically with the corresponding row.
    for event in ('INSERT','UPDATE','DELETE'):
        db.execute(f'CREATE TEMP TRIGGER IF NOT EXISTS invalidate15_{event} AFTER {event} ON main.watch14 BEGIN DELETE FROM mark15; END')
    db.execute("CREATE TEMP TABLE IF NOT EXISTS pending17(id TEXT PRIMARY KEY)")
    db.execute("CREATE TEMP TABLE IF NOT EXISTS reset17(flag INTEGER PRIMARY KEY)")
    for event in ('INSERT','DELETE','UPDATE'):
        condition="WHEN old.body IS NOT new.body OR old.id IS NOT new.id OR old.first_seen!=new.first_seen OR old.due=0 OR new.due=0" if event=='UPDATE' else ''
        db.execute(f"""CREATE TEMP TRIGGER IF NOT EXISTS reset17_{event} AFTER {event} ON main.watch14
                 {condition} BEGIN INSERT OR IGNORE INTO reset17 VALUES(1); END""")
    db.execute("""CREATE TEMP TRIGGER IF NOT EXISTS change17 AFTER UPDATE ON main.watch14
                BEGIN INSERT OR IGNORE INTO pending17 VALUES(new.id); END""")
    cold=not db.execute("SELECT 1 FROM sqlite_temp_master WHERE name='signals17'").fetchone()
    dirty=cold or not db.execute('SELECT 1 FROM mark15').fetchone()
    if dirty and not cold and not db.execute('SELECT 1 FROM reset17').fetchone() and db.execute('SELECT 1 FROM pending17').fetchone():
        o.refresh(db)
    elif dirty:
        # All app-level owner, note, state and source changes advance the row revision.
        db.execute('DELETE FROM desk15 WHERE id NOT IN (SELECT id FROM watch14)')
        db.execute(f"""INSERT OR REPLACE INTO desk15
           SELECT w.id,w.rev,w.owner,w.target,w.stage,w.due,w.first_seen,{SITE},
             json_extract(body,'$.source'),json_extract(body,'$.severity'),json_extract(body,'$.updated'),NULL
           FROM watch14 w LEFT JOIN desk15 d ON d.id=w.id WHERE d.rev IS NOT w.rev""")
        o.rebuild(db)
        db.execute('DELETE FROM archived16')
        db.execute('INSERT INTO archived16 SELECT site,count(*) FROM desk15 WHERE due=0 GROUP BY site')
    if search and db.execute('SELECT 1 FROM desk15 WHERE searchable IS NULL LIMIT 1').fetchone():
        db.create_function('fold15',1,fold,deterministic=True)
        db.execute(f"""UPDATE desk15 SET searchable=(SELECT fold15(w.id||' '||w.owner||' '||w.target
             ||' '||json_extract(body,'$.title')||' '||json_extract(body,'$.services')||' '||src
             ||' '||coalesce(json_extract(body,'$.ref'),'')||' '||coalesce(json_extract(body,'$.rule'),'')
             ||' '||coalesce({NOTE},'')) FROM watch14 w WHERE w.id=desk15.id) WHERE searchable IS NULL""")
        dirty=True
    if dirty:
        db.execute('DELETE FROM pending17')
        db.execute('DELETE FROM reset17')
        db.execute('DELETE FROM mark15')
        db.execute('INSERT INTO mark15 VALUES(1)')

def page(store,d):
    args=dict(now=w.stamp(),user=viewer.get()['name'],site=d.site,src=d.source,severity=d.severity)
    with store.session() as db:
        people=[x[0] for x in db.execute(ROSTER+'SELECT * FROM roster ORDER BY name')]
        out=dict(now=args['now'],people=people,sites=[],rows=[],feeds=[],counts=dict.fromkeys(TABS,0),
                 total=0,page=1,size=PAGE,history=False,open=0,late=0)
        if not w.exists(db):return out
        out['feeds']=[dict(x) for x in db.execute('SELECT * FROM feeds14 ORDER BY source')]
        q=fold(d.query.strip())
        index(db,bool(q))
        # History usually dominates a shift. Re-evaluate deadlines on the open subset only.
        out['metrics']=o.summary(db,args['now'])
        out['sites']=[dict(r) for r in db.execute("""SELECT site AS name,sum(n) n,sum(late) late,
            sum(total) total,sum(critical) critical,sum(waiting) waiting,sum(pending) pending FROM (
                SELECT site,0 n,0 late,n total,0 critical,0 waiting,0 pending FROM archived16 WHERE site<>''
                UNION ALL
                SELECT site,count(*),sum(due<=:now),count(*),sum(severity='critical'),sum(owner=''),sum(target<>'')
                FROM desk15 WHERE due>0 AND site<>'' GROUP BY site)
            GROUP BY site ORDER BY late DESC,n DESC,site COLLATE NOCASE""",args)]
        where=[k+'=:'+k for k in ('site','src','severity') if args[k]]
        if d.cluster:
            args['cluster']=d.cluster
            where.append('id IN (SELECT id FROM signals17 WHERE cluster=:cluster)')
        if d.risk=='breach':
            where.append("id IN (SELECT id FROM signals17 WHERE ack IS NULL AND target_at<=:now) AND stage='new'")
        elif d.risk=='late':
            where.append('id IN (SELECT id FROM signals17 WHERE ack>target_at)')
        elif d.risk=='delayed':
            where.append('id IN (SELECT id FROM signals17 WHERE desk15.first_seen-started>=60)')
        elif d.risk=='critical':where.append("severity='critical' AND due>0")
        for i,term in enumerate(dict.fromkeys(q.split())):
            check(i<10,'search_terms')
            args['q'+str(i)]=term
            where.append('instr(searchable,:q'+str(i)+')>0')
        filters=' AND '.join(where) or '1'
        base=ROSTER+f', filtered AS (SELECT * FROM desk15 WHERE {filters}) '
        counters=','.join(f'count(*) FILTER (WHERE {expr}) AS "{k}"' for k,expr in TABS.items() if k!='history')
        out['counts']=dict(db.execute(base+'SELECT '+counters+' FROM filtered WHERE due>0',args).fetchone())
        if where:
            history=db.execute(base+'SELECT count(*) FROM filtered WHERE due=0',args).fetchone()[0]
        else:
            history=db.execute('SELECT coalesce(sum(n),0) FROM archived16').fetchone()[0]
        out['counts']['history']=history
        out['open'],out['late']=db.execute('SELECT count(*),count(*) FILTER (WHERE due<=:now) FROM desk15 WHERE due>0',args).fetchone()
        total=out['total']=out['counts'][d.tab]
        if not total:return out
        order=ORDER[d.order] if d.tab!='history' else 'first_seen DESC,updated DESC,id'
        clause=TABS[d.tab]
        n=d.page
        if d.locate:
            pos=db.execute(base+f"""SELECT n FROM (SELECT id,row_number() OVER(ORDER BY {order}) AS n
                FROM filtered WHERE {clause}) WHERE id=:key""",dict(args,key=d.locate)).fetchone()
            if pos:n=1+(pos[0]-1)//PAGE
        out['page']=min(n,1+(total-1)//PAGE)
        args.update(offset=(out['page']-1)*PAGE,size=PAGE)
        sql=base+f"""SELECT w.id,w.owner,w.target,w.stage,w.body,w.due,w.rev,w.first_seen,{NOTE} AS note
          FROM (SELECT id,row_number() OVER(ORDER BY {order}) AS pos FROM filtered
             WHERE {clause} ORDER BY {order} LIMIT :size OFFSET :offset) p
          JOIN watch14 w ON w.id=p.id ORDER BY p.pos"""
        out['rows']=[detail(r,people,args['now']) for r in db.execute(sql,args)]
        o.augment(db,out['rows'],args['now'])
        return out

def history(store,key,before=0):
    with store.session() as db:
        check(w.exists(db),'watch_missing')
        rows=[dict(r) for r in db.execute("""SELECT seq,at,actor,action,note FROM log14
           WHERE id=? AND (?=0 OR seq<?) ORDER BY seq DESC LIMIT 51""",(key,before,before))]
        return dict(rows=rows[:50],more=len(rows)>50)

def export(store,en=False):
    check(viewer.get()['role'] in ('admin','lead'),'role')
    def tr(vi,eng):return eng if en else vi
    def fmt(epoch):
        return dt.datetime.fromtimestamp(epoch,dt.timezone(dt.timedelta(hours=7))).strftime('%Y-%m-%d %H:%M')
    states={'waiting':'Chờ nhận','met':'Đúng hạn','late':'Đã nhận trễ','breach':'Quá hạn nhận','inactive':'Không áp dụng'}
    stages={'active':tr('Đang xử lý','Active'),'new':tr('Chưa nhận','New'),'escalated':tr('Chờ trưởng ca','Escalated')}
    request_info.set(('watch.export',None,None))
    t=w.stamp()
    with store.session(True) as db:
        check(w.exists(db),'watch_missing')
        valid={r[0] for r in db.execute(ROSTER+'SELECT * FROM roster')}
        lines=[]
        for row in db.execute(f"""SELECT w.*,{NOTE} AS note FROM watch14 w
                  WHERE due>0 ORDER BY due,id"""):
            r=detail(row,valid,t)
            ack=db.execute("SELECT at FROM log14 WHERE id=? AND action IN ('claim','accept','takeover') ORDER BY seq LIMIT 1",(r['id'],)).fetchone()
            o.clock17(r,t,ack[0] if ack else None)
            sla=r['sla']
            parts=[P[r['severity']],stages[r['stage']],fmt(r['due']),SOURCES.get(r['source'],r['source']),
                   ', '.join(r['services']),r['title'],r['owner'] or tr('Chưa nhận','Unassigned'),
                   '→ '+r['target']+' '+tr('(chưa nhận)','(pending)') if r['target'] else '',
                   tr('TRỄ','OVERDUE') if r['late'] else '',
                   tr('Kiểm tra tài khoản','Check accounts') if r['orphan'] or r['absent'] else '',
                   (r['policy18']['customer']+' / v'+str(r['policy18']['revision'])) if r.get('policy18') else '',
                   'SLA '+tr(states[sla['state']],sla['state'])+' · '+fmt(sla['deadline'])+' · '+tr('Trễ nguồn ','Lag ')+str(sla['lag'])+'s',
                   r['note'],r.get('ref'),r['id'],r['url']]
            lines.append(' | '.join(s for s in parts if s))
        heading=tr('Bàn giao toàn bộ ca','Full shift handoff')+' · '+fmt(t)+' ICT · '+str(len(lines))
        return dict(count=len(lines),created=t,content='\r\n'.join([heading,*lines]))
