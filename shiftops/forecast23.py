"""Consistent read of checks due over the next hour. No events, credentials or notes exported."""
from . import watch14 as watch,watch15 as desk
from .teams import viewer
from .inputs import check

def read(store):
    actor=viewer.get()
    check(actor and actor['role'] in ('operator','lead','admin'),'role')
    with store.session() as db:
        now=watch.stamp()
        people=[r[0] for r in db.execute(desk.ROSTER+'SELECT * FROM roster ORDER BY name')]
        result=dict(now=now,me=actor['name'],people=people,rows=[],total=0)
        if not watch.exists(db):return result
        desk.index(db,False)
        args=(now+3600,)
        sql='FROM desk15 WHERE due>0 AND due<=?'
        result['total']=db.execute('SELECT count(*) '+sql,args).fetchone()[0]
        rows=db.execute("""SELECT d.id,d.rev,d.owner,d.target,d.site,d.severity,d.due,d.src,
        json_extract(w.body,'$.title') AS title FROM (SELECT * """+sql+"""
        ORDER BY due,id LIMIT 2000) d JOIN watch14 w ON w.id=d.id ORDER BY d.due,d.id""",args)
        result['rows']=[dict(r) for r in rows]
        return result
