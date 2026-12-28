"""On-premise one-minute service and route indicators. Only completed UTC slots count."""
import hashlib,ipaddress,sqlite3,threading,time
from pathlib import Path
from .inputs import check

STATE=('up','standby','degraded','down')
GOAL=999

def summarize(records,end,days):
    size=days*1440
    start=end-size
    bins=[dict(up=0,down=0,standby=0,degraded=0,missing=size//24) for _ in range(24)]
    for slot,state in records:
        if not start<=slot<end:continue
        b=bins[(slot-start)*24//size]
        b[STATE[state]]+=1
        b['missing']-=1
    result={k:sum(x[k] for x in bins) for k in (*STATE,'missing')}
    observed=size-result['missing']
    good=result['up']+result['standby']
    bad=observed-good
    allowed=size*(1000-GOAL)//1000
    result.update(expected=size,observed=observed,bad=bad,budget=allowed,remaining=allowed-bad,
        rate=round(good*100/observed,3) if observed else None,coverage=round(observed*100/size,3),
        status='breach' if bad>allowed else 'incomplete' if observed<size else 'met',bins=bins)
    return result

def routes(network):
    node=network.node
    if not node:return 'local',[]
    snap=node.snapshot()
    if snap['kind']=='hub':
        ip=network.listener.server_address[0]
        mock=network.lab or snap.get('lab') or ipaddress.ip_address(ip).is_loopback
        rows=[(x['site'],0 if x['health']=='online' else 2 if x['health']=='late' else 3) for x in snap['sites']]
    else:
        route=node.routes.main
        mock=network.lab or ipaddress.ip_address(route[0]).is_loopback
        wan=snap['wan']
        rows=[(snap['site'],3 if snap['health']!='online' else 2 if wan.get('error') or wan.get('monitor') else
               1 if wan.get('path')=='standby' else 0)]
    return ('lab' if mock else 'configured'),rows

class Meter:
    def __init__(self,office,network):
        self.office=office
        self.network=network
        self.path=office.root/'availability19.sqlite'
        self.lock=threading.Lock()
        self.stop_event=threading.Event()
        self.thread=None
        self.error=False
        self.last=0
        self.state=[]
        self.scope='local'
        self.kind='host'
        self.pruned=None
        self.probe=None

    def open(self):
        check(not self.path.is_symlink() and self.path.resolve().parent==self.office.root.resolve(),'destination')
        db=sqlite3.connect(self.path,timeout=3)
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute("""CREATE TABLE IF NOT EXISTS service19(k TEXT,slot INTEGER,state INTEGER NOT NULL,
                   PRIMARY KEY(k,slot)) WITHOUT ROWID""")
        return db

    def key(self,scope,site):
        return hashlib.sha256((self.office.team+'|'+scope+'|'+site).encode()).digest()[:16]

    def sample(self,now=None):
        now=int(time.time()) if now is None else now
        slot=now//60
        office=self.office
        if not office.ready:return
        scope,peers=routes(self.network)
        status=3 if office.expired() else 2 if office.fault or getattr(office,'shadow_fault',False) else 0
        if self.probe:
            response=self.probe()
            status=max(status,0 if response=='ready' else 2 if response in ('readonly','backup_error') else 3)
        values=[('host','',status)]+[(scope,s,v) for s,v in peers]
        with self.lock:
            db=self.open()
            try:
                with db:
                    db.executemany("""INSERT INTO service19(k,slot,state) VALUES(?,?,?)
                       ON CONFLICT(k,slot) DO UPDATE SET state=max(state,excluded.state)""",
                       [(self.key(g,s),slot,v) for g,s,v in values])
                    if self.pruned!=slot//1440:
                        db.execute('DELETE FROM service19 WHERE slot<?',(slot-32*1440,))
                self.pruned=slot//1440
                self.last=now
                self.state=values
                self.scope=scope
                self.kind='host' if scope=='local' else 'hub' if self.network.listener else 'agent'
                self.error=False
            finally:db.close()

    def read(self,days,now=None):
        check(days in (1,7,30),'period')
        stamp=int(time.time()) if now is None else now
        end=stamp//60
        with self.lock:
            rows=[]
            db=self.open()
            try:
                for group,name,current in self.state:
                    points=db.execute("""SELECT slot,state FROM service19 WHERE k=? AND slot>=? AND slot<?""",
                        (self.key(group,name),end-days*1440,end))
                    rows.append(dict(name=name,scope=group,current=STATE[current],**summarize(points,end,days)))
            finally:db.close()
            return dict(days=days,end=end*60,stamp=self.last,goal=GOAL/10,scope=self.scope,kind=self.kind,
                stale=self.error or not self.last or not 0<=stamp-self.last<=90,rows=rows)

    def start(self):
        def run():
            while not self.stop_event.is_set():
                try:self.sample()
                except Exception:self.error=True
                self.stop_event.wait(30)
        self.thread=threading.Thread(target=run,name='kl-local-monitor',daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:self.thread.join(4)
