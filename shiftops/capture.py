"""Explicit one-shot reader. The web server only imports sealed files, never makes requests."""
import base64,datetime,getpass,http.client,json,os,re,secrets,ssl,sys,warnings
from pathlib import Path
from . import intake,teams
from .core import review
from .inputs import MAX_BYTES,MAX_ROWS,check,identifier,parse_json,Invalid,read

MARKER=b'KL-CAPTURE-1\0'
ZPATH='/api_jsonrpc.php'
JPATH='/rest/api/3/search/jql'
LIMIT=100
FIELDS={'team','scope','zabbix','jira','project','hours','event_field','due_field'}
def validate(config):
    c=config
    check(type(c) is dict and set(c)==FIELDS,'profile')
    check(all(type(c[k]) is str for k in FIELDS-{'hours'}),'profile')
    check(re.fullmatch('[a-z0-9][-a-z0-9]{1,39}',c['team']),'team_id')
    identifier(c['scope'])
    for field in ('event_field','due_field'):
        check(re.fullmatch('customfield_[0-9]{1,10}',c[field]),'jira_mapping')
    check(c['event_field']!=c['due_field'],'jira_mapping')
    check(re.fullmatch('[A-Z][A-Z0-9_]{1,29}',c['project']),'project')
    check(type(c['hours']) is int and 1<=c['hours']<=168,'hours')
    label=r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
    check(re.fullmatch(label+r'\.atlassian\.net',c['jira']),'jira_host')
    check(re.fullmatch('(?:'+label+r'\.)+[a-z]{2,24}',c['zabbix']) and c['zabbix']!=c['jira'],'zabbix_host')
    return c

def post(host,path,auth,payload):
    conn=http.client.HTTPSConnection(host,443,timeout=12,context=ssl.create_default_context())
    try:
        conn.request('POST',path,json.dumps(payload).encode(),{
            'Authorization':auth,'Accept':'application/json',
            'Content-Type':'application/json-rpc' if path==ZPATH else 'application/json'})
        response=conn.getresponse()
        check(response.status==200,'service_http')
        data=response.read(2097153)
        check(len(data)<=2097152,'page_size')
        reply=parse_json(data.decode('utf8'))
        check(isinstance(reply,dict) and 'error' not in reply,'service_json')
        return reply
    finally:conn.close()

def now():return datetime.datetime.now(datetime.timezone.utc)
def collect(c,request,clock=None):
    clock=clock or now
    validate(c)
    begin=clock()
    end=int(begin.timestamp())
    last=0
    events=[]
    for i in range(1,502):
        params=dict(source=0,object=0,value=1,time_from=end-c['hours']*3600,time_till=end,
                    eventid_from=str(last+1),limit=LIMIT,sortfield='eventid',sortorder='ASC',
                    output=['eventid','r_eventid'])
        reply=request('zabbix',dict(jsonrpc='2.0',id=i,method='event.get',params=params))
        rows=reply.get('result')
        check(reply.get('id')==i and reply.get('jsonrpc')=='2.0' and type(rows) is list and len(rows)<=LIMIT,'rpc')
        if not rows:break
        for row in rows:
            check(type(row) is dict,'rpc')
            key=identifier(row.get('eventid'))
            recovery=identifier(row.get('r_eventid'))
            check(re.fullmatch('[1-9][0-9]*',key) and int(key)>last,'event_cursor')
            last=int(key)
            events.append(dict(eventid=key,r_eventid=recovery))
            check(len(events)<=MAX_ROWS,'source_rows')
    else:raise Invalid('page_count')
    event_time=clock().isoformat()
    fields=['updated','assignee','status',c['event_field'],c['due_field']]
    pages=[]
    cursor=None
    used=set()
    total=0
    for _ in range(500):
        params=dict(jql='project = "'+c['project']+'" ORDER BY key ASC',fields=fields,maxResults=LIMIT)
        if cursor:params['nextPageToken']=cursor
        entry=request('jira',params)
        rows=entry.get('issues')
        check(type(rows) is list and len(rows)<=LIMIT and not entry.get('errorMessages') and not entry.get('warningMessages'),'jira_page')
        entry['requestToken']=cursor
        total+=len(json.dumps(entry))
        check(total<=MAX_BYTES,'file_size')
        pages.append(entry)
        if entry.get('isLast') is True:break
        cursor=entry.get('nextPageToken')
        check(entry.get('isLast') is False and isinstance(cursor,str) and 0<len(cursor)<=4096 and cursor not in used,'jira_cursor')
        used.add(cursor)
    else:raise Invalid('page_count')
    ticket_time=clock()
    check(0<=(ticket_time-begin).total_seconds()<=120,'capture_window')
    a=json.dumps(dict(jsonrpc='2.0',result=events)).encode()
    b=intake.jira(json.dumps(dict(pages=pages)).encode(),c['scope'],ticket_time.isoformat(),*fields[-2:])
    frame=dict(team=c['team'],scope=c['scope'],observed=event_time,ticket_time=ticket_time.isoformat(),
               events=a.decode(),tickets=b.decode())
    return frame

def unpack(blob,team):
    check(team and blob,'team_required')
    data=teams.protect(blob,True)
    check(data.startswith(MARKER),'capture_type')
    frame=parse_json(data[len(MARKER):].decode())
    check(type(frame) is dict and frame.get('team')==team,'team_scope')
    check(set(frame)=={'events','tickets','team','scope','observed','ticket_time'} and
          all(type(v) is str for v in frame.values()),'capture_format')
    return [frame['events'].encode(),frame['tickets'].encode(),None,None],dict(
        adapter='zabbix',scope=frame['scope'],observed=frame['observed'],ticket_time=frame['ticket_time'],
        event_source='zabbix.capture',ticket_source='jira.capture')

def seal(frame):
    blob=teams.protect(MARKER+json.dumps(frame).encode())
    check(len(blob)<=MAX_BYTES,'file_size')
    parts,settings=unpack(blob,frame['team'])
    report=review(*parts,**settings)
    check(not report['eligible_for_review'],'missing_receipt')
    return blob,report['total_ids']

def main():
    root=Path(__file__).resolve().parents[1]
    check(os.name=='nt' and sys.stdin.isatty(),'windows_console')
    profile=root/'local'/'sources.json'
    c=validate(parse_json(read(profile)[0]))
    print('Zabbix',c['zabbix'],c['hours'],'h | Jira',c['jira'],c['project'],'|',c['team'],c['scope'])
    check(input('Type READ to start authorized read-only capture > ')=='READ','cancelled')
    warnings.simplefilter('error',getpass.GetPassWarning)
    z=getpass.getpass('Zabbix API token > ')
    email=getpass.getpass('Jira email > ')
    j=getpass.getpass('Jira API token > ')
    check(all(v and v.isascii() and v.isprintable() for v in [z,email,j]) and ':' not in email,'credentials')
    def request(kind,payload):
        if kind=='jira':
            auth='Basic '+base64.b64encode((email+':'+j).encode()).decode('ascii')
            return post(c[kind],JPATH,auth,payload)
        return post(c['zabbix'],ZPATH,'Bearer '+z,payload)
    blob,n=seal(collect(c,request))
    target=profile.with_name(now().strftime('review-%Y%m%d-%H%M%S-')+secrets.token_hex(4)+'.klc')
    with target.open('xb') as f:f.write(blob)
    print(target.name,n,'IDs | DRAFT ONLY - missing independent receipt')

if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as exc:
        print('Capture stopped',str(exc) if isinstance(exc,Invalid) else 'input_or_service_error')
        sys.exit(2)
