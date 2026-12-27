"""UTC attendance exceptions. A one-off override never rewrites the base rota."""
from datetime import timedelta
from .inputs import instant,identifier,check
from .store import now
from .operations import roster,coverage

def load(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='exceptions'").fetchone():return 0,[]
    latest=db.execute('SELECT max(id) FROM exceptions').fetchone()[0] or 0
    items=[dict(r) for r in db.execute('SELECT * FROM exceptions WHERE cancels IS NULL AND id NOT IN (SELECT cancels FROM exceptions WHERE cancels IS NOT NULL) ORDER BY start')]
    return latest,items

def save(store,version,revision,actor,site='',start='',stop='',kind='',cancel=0):
    with store.session(True) as db:
        v,rows=roster(db)
        rev,items=load(db)
        check(v==version and rev==revision,'conflict')
        db.execute('CREATE TABLE IF NOT EXISTS exceptions(id INTEGER PRIMARY KEY,site TEXT,start TEXT,stop TEXT,kind TEXT,actor TEXT,stamp TEXT,cancels INTEGER UNIQUE)')
        if cancel:
            check(any(r['id']==cancel for r in items),'conflict')
            db.execute('INSERT INTO exceptions(actor,stamp,cancels) VALUES(?,?,?)',(actor,now(),cancel))
        else:
            site=identifier(site).upper()
            check(site in {r['site'].upper() for r in rows} and kind in ('off','on'),'site')
            a,b=instant(start),instant(stop)
            check(len(items)<256 and timedelta(0)<b-a<=timedelta(days=31)
                  and not (a.second or a.microsecond or b.second or b.microsecond),'interval')
            for row in items:
                check(row['site']!=site or b<=instant(row['start']) or a>=instant(row['stop']),'overlap')
            db.execute('INSERT INTO exceptions(site,start,stop,kind,actor,stamp) VALUES(?,?,?,?,?,?)',
                       (site,a.isoformat(),b.isoformat(),kind,actor,now()))
    return dict(ok=True)

def week(rows,at,items):
    midnight=instant(at).replace(hour=0,minute=0,second=0,microsecond=0)
    out=[]
    for offset in range(7):
        anchor=(midnight+timedelta(days=offset,hours=6)).isoformat()
        data=coverage(rows,anchor,items)
        out.append({k:data[k] for k in ('origin','uncovered','overlap','gaps','shared')})
    return out
