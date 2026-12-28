"""Read a complete shift by ownership. Batch changes use one vault transaction."""
from . import watch14 as watch,watch15 as desk
from .inputs import check
from .teams import viewer,request_info

SCOPES={'inbox':'target=:me','send':"owner=:me AND target=''",
        'pending':"owner=:me AND target<>''",'unowned':"owner='' OR owner NOT IN roster"}

def review(store,scope,page):
    me=viewer.get()['name']
    check(scope in SCOPES and 1<=page<=100000,'scope')
    stamp=watch.stamp()
    with store.session() as db:
        people=[r[0] for r in db.execute(desk.ROSTER+'SELECT * FROM roster ORDER BY name') if r[0]!=me]
        out=dict(now=stamp,people=people,scope=scope,rows=[],counts=dict.fromkeys(SCOPES,0),page=1,pages=1,late=0)
        if not watch.exists(db):return out
        desk.index(db,False)
        args=dict(me=me,now=stamp)
        columns=','.join('count(*) FILTER(WHERE '+v+') AS '+k for k,v in SCOPES.items())
        out['counts']=dict(db.execute(desk.ROSTER+'SELECT '+columns+' FROM desk15 WHERE due>0',args).fetchone())
        source=desk.ROSTER+'SELECT * FROM desk15 WHERE due>0 AND ('+SCOPES[scope]+')'
        out['late']=db.execute('SELECT count(*) FROM ('+source+') WHERE due<=:now',args).fetchone()[0]
        out['pages']=max(1,(out['counts'][scope]+11)//12)
        out['page']=min(out['pages'],page)
        sql="""SELECT d.id,d.rev,d.due,d.owner,d.target,d.severity,d.site,d.stage,
            json_extract(w.body,'$.title') AS title,"""+desk.NOTE+""" AS note
            FROM ("""+source+""" ORDER BY due,id LIMIT 12 OFFSET :offset) d JOIN watch14 w ON w.id=d.id
            ORDER BY d.due,d.id"""
        out['rows']=[dict(x) for x in db.execute(sql,dict(args,offset=12*(out['page']-1)))]
        return out

def apply(store,cmd):
    actor=viewer.get()
    me=actor['name']
    check(actor['role'] in ('operator','lead','admin'),'role')
    offer=cmd.action=='offer'
    check(1<=len(cmd.items)<=12 and len({x.id for x in cmd.items})==len(cmd.items),'watch_state')
    note=watch.clean(cmd.note,320) if offer else ''
    check(not offer or len(note)>=4,'watch_note')
    check(offer or (not cmd.target and not cmd.note and cmd.action=='accept'),'watch_state')
    with store.session(True) as db:
        check(watch.exists(db),'watch_missing')
        if offer:
            check(cmd.target!=me and db.execute("SELECT 1 FROM member WHERE name=? AND active=1 AND role!='viewer'",
                (cmd.target,)).fetchone(),'watch_owner')
        for item in cmd.items:
            row=db.execute('SELECT * FROM watch14 WHERE id=?',(item.id,)).fetchone()
            check(row and row['rev']==item.rev and row['due']>0 and row['stage'] not in ('closed','archive'),'conflict')
            if offer:check(row['owner']==me and not row['target'],'watch_owner')
            else:check(row['target']==me,'watch_owner')
        request_info.set(('watch.batch.'+cmd.action,None,cmd.items[0].id))
        for item in cmd.items:
            db.execute('UPDATE watch14 SET owner=?,target=?,rev=rev+1 WHERE id=?',
                       (me,cmd.target if offer else '',item.id))
            watch.log(db,item.id,me,cmd.action,cmd.target+' · '+note if offer else '')
    return dict(count=len(cmd.items))
