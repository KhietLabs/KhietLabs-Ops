"""Offline authentication review. Keep only counts, relative times and file-scoped aliases."""
from collections import Counter,defaultdict,deque
from datetime import datetime,timedelta,timezone
from pathlib import Path
import hashlib,io,json,re,tarfile,zlib
from .inputs import Invalid,check,instant,parse_json
from .store import dump,now

MAX=96*1024*1024
PREFIX=re.compile(rb'^([A-Z][a-z]{2}) +(\d{1,2}) (\d\d):(\d\d):(\d\d) [^ ]+ sshd\[\d+\]: (.*)$')
AUTH=re.compile(rb'^(Failed|Accepted) \S+ for (?:invalid user )?(\S+) from (\S+)')
MONTH={k.encode():i for i,k in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),1)}
FORMATS=('ssh','entra','windows')

def unwrap(raw):
    check(0<len(raw)<=16*1024*1024,'file_size')
    if not raw.startswith(b'\x1f\x8b'):return raw
    try:
        codec=zlib.decompressobj(16+zlib.MAX_WBITS)
        stream=codec.decompress(raw,MAX+1)
        check(codec.eof and not codec.unused_data and len(stream)<=MAX,'archive_size')
        if stream[257:262]==b'ustar' or stream[0:100].split(b'\0',1)[0].endswith(b'.log'):
            with tarfile.open(fileobj=io.BytesIO(stream),mode='r:') as z:
                members=[z.next()]
                check(members[0] is not None and z.next() is None,"archive")
                check(len(members)==1 and members[0].isfile() and not members[0].sparse and 0<members[0].size<=MAX,'archive')
                return z.extractfile(members[0]).read()
        return stream
    except (tarfile.TarError,EOFError,ValueError,zlib.error,OSError):raise Invalid('archive') from None

def ssh(raw,year,c):
    check(type(year) is int and 1970<=year<=2099,'year')
    last_month=0
    days={}
    for i,line in enumerate(io.BytesIO(raw)):
        check(i<1000000 and len(line)<=8192,'log_size')
        c['rows']+=1
        m=PREFIX.match(line)
        if not m:
            c['malformed']+=1
            continue
        msg=m[6]
        month=MONTH.get(m[1],0)
        if month==1 and last_month==12:year+=1
        day=(year,month,m[2])
        try:
            if day not in days:
                days[day]=int(datetime(year,month,int(m[2]),tzinfo=timezone.utc).timestamp())
            h,mi,sec=int(m[3]),int(m[4]),int(m[5])
            if h>23 or mi>59 or sec>59:raise ValueError
        except ValueError:
            c['malformed']+=1
            continue
        last_month=month
        if not msg.startswith((b'Failed ',b'Accepted ')):
            c['other']+=1
            continue
        outcome=msg.startswith(b'Accepted ')
        auth=AUTH.match(msg)
        if auth and len(auth[2])<=200 and len(auth[3])<=128:
            pair=(auth[2],auth[3])
        else:
            c['unlinked']+=1
            pair=None
        yield days[day]+h*3600+mi*60+sec,i,outcome,pair

def records(raw,kind,c):
    data=parse_json(raw.decode('utf-8-sig'))
    if kind=='entra':
        check(type(data) is dict and 'value' in data,'entra')
        c['partial']=int(bool(data.get('@odata.nextLink')))
        data=data['value']
    check(type(data) is list and 1<=len(data)<=150000,'log_size')
    seen=set()
    for i,r in enumerate(data):
        check(type(r) is dict,'event')
        c['rows']+=1
        if kind=='entra':
            account,source,stamp=r.get('userId'),r.get('ipAddress'),r.get('createdDateTime')
            key=r.get('id')
            state=r['status']['errorCode']
            check(type(state) is int and state>=0,'error_code')
            success=state==0
        else:
            typ=r['EventID']
            if typ not in (4624,4625,'4624','4625'):
                c['other']+=1
                continue
            key=r['Id']
            account,source,stamp=r.get('TargetUserName'),r.get('IpAddress'),r['TimeCreated']
            domain=r.get('TargetDomainName')
            if not domain or domain=='-':account=None
            elif account:account=(domain,account)
            success=typ in (4624,'4624')
        check(type(key) is str and 0<len(key)<=200 and key not in seen,'event_id')
        seen.add(key)
        check(isinstance(stamp,str) and len(stamp)<=42,'timestamp_format')
        values=(*account,source) if isinstance(account,tuple) else (account,source)
        if all(type(v) is str and 0<len(v)<=200 and v.strip()==v and v not in ('-','00000000-0000-0000-0000-000000000000') for v in values):
            pair=tuple(values)
        else:
            c['unlinked']+=1
            pair=None
        yield instant(stamp).timestamp(),i,success,pair

def analyze(raw,kind,year=2000,threshold=5,minutes=10):
    check(kind in FORMATS and type(threshold) is int and 2<=threshold<=50 and
          type(minutes) is int and 1<=minutes<=60,'signal_rules')
    c=Counter({k:0 for k in ('rows','success','failed','other','malformed','unlinked','partial','out_of_order','omitted')})
    source=unwrap(raw)
    check(b'\0' not in source,'format')
    rows=[]
    for r in (ssh(source,year,c) if kind=='ssh' else records(source,kind,c)):
        if rows and rows[-1][0]>r[0]:c['out_of_order']+=1
        check(len(rows)<350000,'log_size')
        rows.append(r)
    check(rows,'empty_log')
    if c['out_of_order']:rows.sort()
    origin,end=rows[0][0],rows[-1][0]
    check(end-origin<=366*86400,'log_span')
    step=next(n for n in [60,300,900,3600,21600,86400] if (end-origin)/n<=1500)
    base=int(origin//step)*step
    bins=defaultdict(lambda:[0,0,0])
    pending={}
    events=[]
    flagged=0
    # Threshold for display only. It does not establish an incident.
    for stamp,idx,success,pair in rows:
        slot=bins[int((stamp-base)//step)]
        slot[int(success)]+=1
        c['success' if success else 'failed']+=1
        if pair is None:continue
        if success:
            prior=pending.pop(pair,None)
            if not prior:continue
            while prior and stamp-prior[0][0]>minutes*60:prior.popleft()
            while prior and prior[-1][0]==stamp:prior.pop()
            if len(prior)>=threshold:
                flagged+=1
                slot[2]+=1
                if len(events)<500:
                    events.append(dict(id='A%04d'%flagged,at=stamp,first=prior[0][0],firstRow=prior[0][1]+1,row=idx+1,n=len(prior),reason='after'))
                else:c['omitted']+=1
        else:
            prior=pending.get(pair)
            if prior is None:prior=pending[pair]=deque()
            while prior and stamp-prior[0][0]>minutes*60:prior.popleft()
            prior.append((stamp,idx))
    chains=flagged
    for i,slot in sorted(bins.items()):
        if slot[0]>=1000:
            flagged+=1
            slot[2]+=1
            if len(events)<500:
                events.append(dict(id='V%04d'%(flagged-chains),at=base+i*step,first=base+i*step,n=slot[0],reason='volume'))
            else:c['omitted']+=1
    events.sort(key=lambda e:(e['reason']!='after',-e['n'],e['at']))
    n=int((end-base)//step)+1
    series=[bins[i] for i in range(n)]
    check(c['rows']==len(rows)+c['malformed']+c['other'],'count')
    digest=hashlib.sha256(source).hexdigest()
    return dict(kind=kind,year=year if kind=='ssh' else None,threshold=threshold,minutes=minutes,
                digest=digest,stats=dict(c),start=origin,end=end,base=base,step=step,series=series,
                flagged=flagged,chains=chains,events=events,peak=max(range(n),key=lambda i:series[i][0]))

def sample():
    source=[]
    for i in range(96):
        at=datetime(2026,12,14,tzinfo=timezone.utc)+timedelta(minutes=15*i)
        for j in range(1+(i*13%9)+(32 if i in (16,52,53,54,76) else 0)):
            source.append(dict(id=str(len(source)),userId='alias-'+str(i),ipAddress='lab',createdDateTime=(at+timedelta(seconds=5*j)).isoformat(),status=dict(errorCode=1)))
        if i%3==2 or i in (16,52,53,76):
            source.append(dict(id=str(len(source)),userId='alias-'+str(i),ipAddress='lab',createdDateTime=(at+timedelta(minutes=5)).isoformat(),status=dict(errorCode=0)))
    return analyze(dump(dict(value=source)).encode(),'entra')

def persist(store,r,actor,org):
    check(not r['stats']['partial'] and not r['stats']['malformed'] and not r['stats']['omitted'],'incomplete')
    with store.session(True) as db:
        db.execute('CREATE TABLE IF NOT EXISTS auth_runs(id INTEGER PRIMARY KEY, fingerprint TEXT UNIQUE,body TEXT,actor TEXT,stamp TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS auth_reviews(run INTEGER,alias TEXT,verdict TEXT,ref TEXT,actor TEXT,stamp TEXT,PRIMARY KEY(run,alias))')
        code=dump([org,r['digest'],r['year'],r['kind'],r['threshold'],r['minutes']])
        cur=db.execute('INSERT OR IGNORE INTO auth_runs(fingerprint,body,actor,stamp) VALUES(?,?,?,?)',(code,dump(r),actor,now()))
        check(cur.rowcount,'conflict')
        return dict(run=cur.lastrowid)

def recent(store,run=0):
    with store.session() as db:
        exists=db.execute("SELECT 1 FROM sqlite_master WHERE name='auth_runs'").fetchone()
        if not run:
            return [dict(r) for r in db.execute('SELECT id,actor,stamp FROM auth_runs ORDER BY id DESC LIMIT 50')] if exists else []
        check(exists,'run')
        r=db.execute('SELECT body FROM auth_runs WHERE id=?',(run,)).fetchone()
        check(r,'run')
        reviews={x['alias']:dict(x) for x in db.execute('SELECT * FROM auth_reviews WHERE run=?',(run,))}
        return dict(**json.loads(r[0]),run=run,reviews=reviews)

def decide(store,run,alias,verdict,ref,actor):
    check(verdict in ('investigate','expected','uncertain') and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{1,39}',ref),'decision')
    r=recent(store,run)
    check(any(e['id']==alias for e in r['events']),'alias')
    with store.session(True) as db:
        check(db.execute('INSERT OR IGNORE INTO auth_reviews VALUES(?,?,?,?,?,?)',
            (run,alias,verdict,ref,actor,now())).rowcount,'conflict')
    return dict(ok=True)
