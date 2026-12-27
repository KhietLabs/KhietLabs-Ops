"""Read-only Zabbix 7 / Jira Cloud v3 contract rehearsal. Loopback only.
The wire model is deliberately small. No arbitrary URL, token or proxy support.
"""
import json, re, socket, sqlite3, threading, time
from collections import Counter
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import timedelta
from .inputs import Invalid, check, identifier, instant
from .scenarios import payload

JIRA='/rest/api/3/search/jql'
ZBX='/api_jsonrpc.php'
FIELDS=['updated','status','assignee','customfield_10101','customfield_10102']
CUTS=['2026-12-14T13:30:00Z','2026-12-14T14:00:00Z']

def read(port,path,data,stats,sleep=time.sleep):
    check(path in (JIRA,ZBX),'path')
    for attempt in range(3):
        conn=HTTPConnection('127.0.0.1',port,timeout=2)
        try:
            conn.request('POST',path,json.dumps(data),{'Content-Type':'application/json-rpc' if path==ZBX else 'application/json'})
            r=conn.getresponse()
            if r.status==429:
                wait=r.getheader('Retry-After','1')
                check(attempt<2 and wait.isdecimal() and int(wait)<=2,'backoff')
                stats['429']+=1
                sleep(int(wait))
                continue
            check(r.status==200,'connector_http')
            raw=r.read(1048577)
            check(len(raw)<=1048576,'page_size')
            try:val=json.loads(raw)
            except (ValueError,UnicodeError):raise Invalid('upstream_json') from None
            check(isinstance(val,dict) and 'error' not in val,'upstream')
            stats['pages_zabbix' if path==ZBX else 'pages_jira']+=1
            return val
        except (OSError,HTTPException):
            stats['disconnect']+=1
            if attempt==2:raise Invalid('offline') from None
            sleep(.02*(2**attempt))
        finally:conn.close()

def pull(db,port,at,stats):
    """Both streams advance or neither does. Keep the last complete frame."""
    db.execute('CREATE TABLE IF NOT EXISTS sync(k TEXT PRIMARY KEY, data TEXT)')
    prior=db.execute('SELECT data FROM sync WHERE k="mock"').fetchone()
    state=json.loads(prior[0]) if prior else dict(events={},issues={},last=0,since=None)
    events,issues=state['events'],state['issues']
    def batch(params):
        request=dict(jsonrpc='2.0',method='event.get',id=1,params=dict(source=0,object=0,value=1,
            output=['eventid','r_eventid'],sortfield='eventid',sortorder='ASC',**params))
        reply=read(port,ZBX,request,stats)
        check(reply.get('id')==1 and reply.get('jsonrpc')=='2.0','rpc')
        check(isinstance(reply.get('result'),list),'rpc')
        return reply['result']
    def upsert(r):
        key=r['eventid']
        check(key.isdecimal() and r['r_eventid'].isdecimal(),'id')
        if key in events:
            stats['refresh' if events[key]!=r['r_eventid'] else 'duplicate']+=1
        events[key]=r['r_eventid']
    active=[k for k,v in events.items() if v=='0']
    for i in range(0,len(active),2):
        ids=active[i:i+2]
        rows=batch(dict(eventids=ids))
        check(set(ids)=={r['eventid'] for r in rows},'scope_gap')
        for r in rows:upsert(r)
    for _ in range(100):
        rows=batch(dict(eventid_from=str(state['last']+1),limit=2))
        if not rows:break
        last=state['last']
        ids=[int(row['eventid']) for row in rows]
        check(ids==sorted(ids) and ids[0]>last and len(ids)<=2,'cursor')
        check(len({r['eventid']:r['r_eventid'] for r in rows})==len({(r['eventid'],r['r_eventid']) for r in rows}),'inconsistent')
        for r in rows:upsert(r)
        state['last']=max(int(r['eventid']) for r in rows)
        check(state['last']>last,'cursor')
    else:raise Invalid('pagination')
    jql='project = NOC'
    if state['since']:
        since=(instant(state['since'])-timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M')
        jql+=f' AND updated >= "{since}"'
    request=dict(jql=jql+' ORDER BY updated ASC, key ASC',maxResults=2,fields=FIELDS)
    tokens=set()
    for _ in range(100):
        data=read(port,JIRA,request,stats)
        check(isinstance(data.get('issues'),list),'jira_page')
        for r in data['issues']:
            k=identifier(r['id'])
            f=r['fields']
            f['updated']=re.sub(r'([+-][0-9]{2})([0-9]{2})$',r'\1:\2',f['updated'])
            updated=instant(f['updated'])
            check(updated<=instant(at),'future')
            if k in issues:
                prev=instant(issues[k]['fields']['updated'])
                if updated<=prev:
                    check(updated!=prev or r==issues[k],'inconsistent')
                    stats['duplicate']+=1
                    continue
                stats['refresh']+=1
            issues[k]=r
        if data.get('isLast') is True:
            check(not data.get('nextPageToken'),'cursor')
            break
        token=data.get('nextPageToken')
        check(isinstance(token,str) and bool(token) and token not in tokens,'cursor')
        tokens.add(token)
        request['nextPageToken']=token
    else:raise Invalid('pagination')
    tickets=[]
    for row in issues.values():
        f=row['fields']
        tickets.append((identifier(f['customfield_10101']),identifier(row['key']),
            'closed' if f['status']['statusCategory']['key']=='done' else 'open',
            identifier(f['assignee']['accountId']) if f['assignee'] else '',f['customfield_10102']))
    result=payload('contract',list(events.items()),tickets,None,at,'zabbix.demo')
    state['since']=at
    with db:db.execute("INSERT OR REPLACE INTO sync VALUES('mock',?)",(json.dumps(state),))
    return result

class Simulator(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        raw=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        server=self.server
        phase=server.phase
        take=5 if phase else 3
        if self.path==ZBX and raw.get('method')=='event.get':
            p=raw['params']
            keys=[str(i+201) for i in range(take)]
            if 'eventids' in p:keys=[k for k in keys if k in p['eventids']]
            else:keys=[k for k in keys if int(k)>=int(p['eventid_from'])][:p['limit']]
            rows=[dict(eventid=k,r_eventid='290' if phase and k=='201' else '0') for k in keys]
            result=dict(jsonrpc='2.0',id=raw['id'],result=rows)
        elif self.path==JIRA:
            if server.limit:
                server.limit=False
                self.send_response(429)
                self.send_header('Retry-After','1')
                self.end_headers()
                return
            if phase and server.fail and raw.get('nextPageToken'):
                server.fail-=1
                self.connection.shutdown(socket.SHUT_RDWR)
                self.connection.close()
                return
            keys=[201,202,202,203] if not phase else [201,203,204,205]
            if phase and 'updated >= "2026-12-14 13:28"' not in raw['jql']:return self.send_error(400)
            rows=[]
            pos=int(raw.get('nextPageToken','0'))
            for i in keys[pos:pos+2]:
                f=dict(updated=(CUTS[phase] if i!=203 else CUTS[0]).replace('Z','.000+0000'),assignee=None if i==205 else dict(accountId='ops-b' if phase and i==201 else 'ops-a'),
                    status=dict(statusCategory=dict(key='done' if phase and i==201 else 'new')),
                    customfield_10101=str(i),customfield_10102='2026-12-14T14:10:00Z')
                rows.append(dict(id=str(i+900),key='NOC-'+str(i),fields=f))
            result=dict(issues=rows,isLast=pos+2>=len(keys))
            if not result['isLast']:result['nextPageToken']=str(pos+2)
        else:return self.send_error(404)
        data=json.dumps(result).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

def exercise(store):
    stats=Counter()
    db=sqlite3.connect(':memory:')
    with ThreadingHTTPServer(('127.0.0.1',0),Simulator) as server:
        server.phase,server.limit,server.fail=0,True,3
        worker=threading.Thread(target=server.serve_forever,args=(.05,),daemon=True)
        worker.start()
        try:
            for phase,at in enumerate(CUTS):
                server.phase=phase
                try:parts,cfg=pull(db,server.server_port,at,stats)
                except Invalid as ex:
                    if str(ex)!='offline' or not phase:raise
                    check(json.loads(db.execute('SELECT data FROM sync').fetchone()[0])['since']==CUTS[0],'rollback')
                    stats['resumed']+=1
                    parts,cfg=pull(db,server.server_port,at,stats)
                sid=store.ingest('feed-'+str(phase+1),'connector',parts,cfg,connector=dict(stats))
            return sid,dict(stats)
        finally:
            db.close()
            server.shutdown()
            worker.join()
