"""Read one consistent snapshot. No assignment, acknowledgement or state change."""
from . import watch14 as watch,watch15 as desk
from .inputs import check

def read(store,site='',group='all',page=1):
    check(group in ('all','late','soon','missing','pending','critical') and 1<=page<=100000 and len(site)<=128,'scope')
    with store.session() as db:
        now=watch.stamp()
        result=dict(now=now,counts=dict.fromkeys(['all','late','soon','missing','pending','critical'],0),
                    rows=[],sites=[],pages=1,page=1,site=site,group=group)
        if not watch.exists(db):return result
        desk.index(db,False)
        result['sites']=[r[0] for r in db.execute("SELECT DISTINCT site FROM desk15 WHERE due>0 AND site<>'' ORDER BY site")]
        args=dict(now=now,next=now+900,site=site)
        source=desk.ROSTER+""", queue AS (
         SELECT *, due<=:now AS late, due>:now AND due<=:next AS soon,
          owner='' OR owner NOT IN roster OR (target<>'' AND target NOT IN roster) AS missing,
          target<>'' AS pending, severity='critical' AS critical
         FROM desk15 WHERE due>0 AND (:site='' OR site=:site)
        ) """
        result['counts']=dict(db.execute(source+"""SELECT count(*) AS "all",
         count(*) FILTER(WHERE late) AS late, count(*) FILTER(WHERE soon) AS soon,
         count(*) FILTER(WHERE missing) AS missing,count(*) FILTER(WHERE pending) AS pending,
         count(*) FILTER(WHERE critical) AS critical FROM queue""",args).fetchone())
        result['pages']=max(1,(result['counts'][group]+11)//12)
        result['page']=min(page,result['pages'])
        clause='1' if group=='all' else group
        # Critical outages and escalations before unattended routine issues.
        order="critical DESC,(stage='escalated') DESC,late DESC,missing DESC,due,id"
        rows=db.execute(source+"""SELECT q.id,q.site,q.owner,q.target,q.due,q.severity,q.late,q.missing,q.soon,q.stage,
            json_extract(w.body,'$.title') AS title,"""+desk.NOTE+""" AS note
            FROM (SELECT * FROM queue WHERE """+clause+' ORDER BY '+order+""" LIMIT 12 OFFSET :offset) q
            JOIN watch14 w ON w.id=q.id
            ORDER BY q.critical DESC,(q.stage='escalated') DESC,q.late DESC,q.missing DESC,q.due,q.id""",
            dict(args,offset=(result['page']-1)*12))
        result['rows']=[dict(r) for r in rows]
        return result
