"""Fixed read operations only. No redirects, URL credentials, proxies or raw payload logging."""
import base64,http.client,ipaddress,json,re,socket,ssl,time
from datetime import datetime,timezone
from urllib.parse import urlsplit
from .inputs import Invalid,check,parse_json
from . import import15

INDEX={'wazuh':'/wazuh-alerts-4.x-*/_search','wcs':'/wazuh-findings-v5-*/_search'}
WINDOW=3600
PAGE=500
LIMIT=50000
WINDOW_BUDGET=45
def endpoint(kind,raw):
    check(isinstance(raw,str) and 8<len(raw)<=300 and all(32<ord(c)<127 for c in raw)
          and raw.startswith('https://') and not any(c in raw for c in '\\?#%@'),'source_address')
    try:
        url=urlsplit(raw)
        host=url.hostname
        port=url.port or 443
        check(host and not url.netloc.endswith(':') and url.port!=0,'source_address')
    except ValueError:raise Invalid('source_address') from None
    try:
        ipaddress.ip_address(host)
    except ValueError:
        check(len(host)<=253 and all(re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',k)
            for k in host.split('.')),'source_address')
    if kind=='zabbix':
        check(re.fullmatch(r'(?:/[a-zA-Z0-9_-]+){0,5}/api_jsonrpc\.php',url.path),'source_address')
        path=url.path
    else:
        check(kind in INDEX and url.path in ('','/'),'source_address')
        path=INDEX[kind]
    return host,port,path

def permitted(ip):
    a=ipaddress.ip_address(ip.split('%')[0])
    if a.version==6 and a.ipv4_mapped:a=a.ipv4_mapped
    return not(a.is_unspecified or a.is_link_local or a.is_multicast or a.is_reserved and not a.is_loopback
               or str(a) in ('100.100.100.200','168.63.129.16'))

def credentials(profile):
    token=profile['secret']
    check(1<=len(token)<=4096 and not any(ord(c)<32 or ord(c)==127 for c in token),'source_auth')
    if profile['kind']=='zabbix':
        check(re.fullmatch('[a-zA-Z0-9._~-]{16,512}',token),'source_auth')
        return 'Bearer '+token
    user=profile['user']
    check(re.fullmatch('[a-zA-Z0-9@_.-]{1,120}',user),'source_auth')
    return 'Basic '+base64.b64encode((user+':'+token).encode()).decode()

def post(profile,body,mode='initial'):
    host,port,path=endpoint(profile['kind'],profile['url'])
    method='POST'
    if profile['kind']!='zabbix':
        if mode=='initial':path+='?scroll=60s'
        else:
            path='/_search/scroll'
            if mode=='clear':method='DELETE'
    auth=credentials(profile)
    ca=profile.get('ca','').strip()
    if ca:
        check(len(ca)<=16384 and re.fullmatch(r'-----BEGIN CERTIFICATE-----[a-zA-Z0-9+/=\s]+-----END CERTIFICATE-----',ca),'source_ca')
    conn=None
    try:
        ctx=ssl.create_default_context(cadata=ca or None)
        ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        # Connect to the checked address exactly once, preserving host and SNI.
        answers=socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)
        check(answers and all(permitted(x[4][0]) for x in answers),'source_address')
        started=time.monotonic()
        conn=http.client.HTTPSConnection(host,port,timeout=7,context=ctx)
        for family,kind,protocol,_,address in answers[:3]:
            sock=socket.socket(family,kind,protocol)
            try:
                sock.settimeout(5)
                sock.connect(address)
                conn.sock=ctx.wrap_socket(sock,server_hostname=host)
                break
            except ssl.SSLError:
                sock.close()
                raise
            except OSError:
                sock.close()
                if time.monotonic()-started>9:break
        check(conn.sock,'source_offline')
        conn.request(method,path,body=json.dumps(body,separators=(',',':')).encode(),
            headers={'Content-Type':'application/json','Accept':'application/json','Authorization':auth,
                     'User-Agent':'KhietLabs-Ops/17','Connection':'close'})
        r=conn.getresponse()
        check(r.status not in (401,403),'source_denied')
        check(r.status!=429,'source_limit')
        check(r.status==200,'source_http')
        size=6*1024*1024
        check((r.length is None or r.length<=size) and not r.getheader('Content-Encoding'),'source_size')
        buf=bytearray()
        while True:
            check(time.monotonic()-started<20,'source_offline')
            piece=r.read1(65536)
            if not piece:break
            buf.extend(piece)
            check(len(buf)<=size,'source_size')
        check(r.length in (None,0),'source_incomplete')
        result=parse_json(buf.decode('utf8'))
        check(type(result) is dict,'source_format')
        return result
    except Invalid:raise
    except ssl.SSLError:raise Invalid('source_tls') from None
    except (http.client.HTTPException,OSError):raise Invalid('source_offline') from None
    except (ValueError,TypeError,RecursionError):raise Invalid('source_format') from None
    finally:
        if conn:conn.close()

def utc(t):
    return datetime.fromtimestamp(t,timezone.utc).isoformat()

class Batch(list):
    """One complete window. Never persist an opaque server scroll ID."""
    pages=0
    more=False

def bounded(begin,page):
    check(time.monotonic()-begin<WINDOW_BUDGET,'source_timeout')
    check(page<=LIMIT//PAGE+1,'source_size')

def zpages(profile,site,begin):
    buf=Batch()
    params=dict(output=['eventid','objectid','name','severity','clock','r_eventid','r_clock'],
                recent=True,sortfield='eventid',sortorder='DESC',limit=PAGE)
    last=None
    while True:
        bounded(begin,buf.pages)
        result=post(profile,dict(jsonrpc='2.0',id=16,method='problem.get',params=dict(params)))
        check('error' not in result,'source_rpc')
        check(result.get('id')==16 and result.get('jsonrpc')=='2.0','source_format')
        rows=result.get('result')
        check(type(rows) is list and len(rows)<=PAGE,'source_incomplete')
        check(len(buf)+len(rows)<=LIMIT,'source_size')
        buf.pages+=1
        for row in rows:
            item=import15.zabbix(row,site)
            key=int(item['ref'])
            check(last is None or key<last,'source_incomplete')
            last=key
            buf.append(item)
        if len(rows)<PAGE or last==1:return buf
        params['eventid_till']=str(last-1)

def wpages(profile,site,start,end,begin):
    wcs=profile['kind']=='wcs'
    field='@timestamp' if wcs else 'timestamp'
    fields=[field,'id','event.id','wazuh.rule.id','wazuh.rule.level','wazuh.rule.name','host.name'] if wcs else [
        field,'id','rule.id','rule.level','rule.description','agent.name']
    gate={'terms':{'wazuh.rule.level':['high','critical']}} if wcs else {'range':{'rule.level':{'gte':10}}}
    q={'size':PAGE,'_source':fields,'track_total_hits':True,'timeout':'8s',
       'query':{'bool':{'filter':[{'range':{field:{'gte':utc(start),'lt':utc(end)}}},gate]}},
       'sort':['_doc']}
    buf=Batch()
    expected=None
    cursor=''
    ids=set()
    try:
        while True:
            bounded(begin,buf.pages)
            result=post(profile,dict(scroll='60s',scroll_id=cursor),'next') if cursor else post(profile,q)
            buf.pages+=1
            value=result.get('_scroll_id')
            if value is not None:
                check(isinstance(value,str) and 0<len(value)<=262144 and value!='_all','source_incomplete')
                cursor=value
            shards=result.get('_shards')
            check(result.get('timed_out') is False and not result.get('terminated_early')
                  and type(shards) is dict and type(shards.get('total')) is int and shards['total']>0
                  and shards.get('successful')==shards['total'] and shards.get('failed')==0,'source_incomplete')
            hits=result.get('hits',{})
            total=hits.get('total',{})
            check(total.get('relation')=='eq' and type(total.get('value')) is int,'source_incomplete')
            if expected is None:expected=total['value']
            check(total['value']==expected and expected>=0,'source_incomplete')
            check(expected<=LIMIT,'source_size')
            rows=hits.get('hits')
            check(type(rows) is list and len(rows)<=min(PAGE,expected-len(buf)),'source_incomplete')
            for row in rows:
                check(type(row) is dict and type(row.get('_source')) is dict,'source_format')
                r=row['_source'] if not wcs and row['_source'].get('id') else row
                item=import15.wazuh(r,site)
                check(start<=item['start']<end and item['severity'] in ('critical','major'),'source_incomplete')
                check(item['id'] not in ids,'watch_collision')
                ids.add(item['id'])
                buf.append(item)
            if len(buf)==expected:return buf
            check(cursor and rows,'source_incomplete')
    finally:
        if cursor:
            # Clear exactly the scroll context returned for this request. It expires independently.
            try:post(profile,dict(scroll_id=[cursor]),'clear')
            except Exception:pass

def read(profile,previous=0):
    now=int(time.time())
    site=profile['site']
    begin=time.monotonic()
    if profile['kind']=='zabbix':return zpages(profile,site,begin),now
    check(0<=previous<=now,'source_clock')
    start=previous-300 if previous else now-WINDOW
    end=now
    while True:
        try:
            records=wpages(profile,site,start,end,begin)
            records.more=end<now
            return records,end
        except Invalid as exc:
            # Bound bursts without advancing beyond the last fully validated window.
            if str(exc)!='source_size' or end-max(start,previous)<=1:raise
            end=(max(start,previous)+end)//2
