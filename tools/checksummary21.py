"""Local SQLite fixture, never calls a provider or writes to D1."""
import sqlite3,json,contextlib,io
from summary21 import report,ratio
from retail20 import PROJECT,E
def run():
    stamp=2000000000
    db=sqlite3.connect(':memory:')
    db.row_factory=sqlite3.Row
    db.executescript((PROJECT/'cloud/schema.sql').read_text('utf8'))
    query=lambda sql,args:[dict(r) for r in db.execute(sql,args)]
    with contextlib.redirect_stdout(io.StringIO()):
        empty,_=report(query,'A',stamp)
        assert all(r['total']==0 for r in empty) and '%' not in ratio(0,0)
        for i,(state,age,ack) in enumerate([('paid',1000,True),('paid',1000,False),('paid',100,False),
                    ('closed',86400,False),('review',86401,False),('pending',604801,False),('paid',2592001,True),('paid',244,True)]):
            db.execute("""INSERT INTO purchases(device,code,campaign,created,until_at,amount,seats,days,state,next_poll,agreement,settled,acknowledged)
                VALUES (?,?,?, ?,0,99000,3,30,?,0,'sample',?,?)""",(str(i),i,'B' if i==7 else 'A',stamp-age,state,stamp-age,stamp if ack else None))
        db.execute("INSERT INTO helpdesk(digest,created,message) VALUES('test',?,'sample')",(stamp-90000,))
        rows,helpdesk=report(query,'A',stamp)
        assert [r['total'] for r in rows]==[4,5,6]
        assert all((r['paid'],r['received'],r['delayed'],r['gross'])==(3,1,1,297000) for r in rows)
        assert rows[2]['waiting']==1 and rows[1]['review']==1 and helpdesk['old_help']==1
    db.close()
    (E/'summary21.json').write_text(json.dumps(dict(local=True,empty=True,windows=[1,7,30],scope=True,delayed=True,checks=True)))
    print('Summary OK')
if __name__=='__main__':run()
