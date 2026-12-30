"""Opt-in HTTPS measurements from a single KhietLabs host, with no customer payload."""
import http.client,json,math,re,secrets,ssl,statistics,threading,time
from .inputs import check

HOST='khietlabs-ops.khietlabs.workers.dev'
COUNT=6

def sample():
    nonce=secrets.token_hex(16)
    client=http.client.HTTPSConnection(HOST,timeout=5,context=ssl.create_default_context())
    started=time.monotonic()
    try:
        client.request('GET','/wan24/ping?nonce='+nonce,headers={'Cache-Control':'no-store','X-KhietLabs-Check':'22'})
        r=client.getresponse()
        if r.status!=200 or 'no-store' not in r.getheader('Cache-Control',''):raise ValueError()
        buf=r.read(1025)
        if len(buf)>1024:raise ValueError()
        packet=json.loads(buf)
        if (packet.get('nonce')!=nonce or packet.get('service')!='KhietLabs-WAN-24'
            or not re.fullmatch('[A-Z]{3}',packet.get('edge',''))):raise ValueError()
        ms=round((time.monotonic()-started)*1000,1)
        return dict(ms=ms,edge=packet['edge'],ok=True)
    except (ValueError,TypeError,KeyError,AttributeError):
        return dict(ok=False,error='response')
    except ssl.SSLError:return dict(ok=False,error='tls')
    except TimeoutError:return dict(ok=False,error='timeout')
    except (OSError,http.client.HTTPException):return dict(ok=False,error='network')
    finally:client.close()

def summary(rows):
    values=sorted(r['ms'] for r in rows if r['ok'])
    n=len(values)
    return dict(attempts=len(rows),ok=n,failed=len(rows)-n,median=round(statistics.median(values),1) if n else None,
                p95=values[math.ceil(n*.95)-1] if n else None,edges=sorted({r['edge'] for r in rows if r['ok']}))

class Probe:
    def __init__(self,measure=sample,interval=.65):
        self.measure,self.interval=measure,interval
        self.lock=threading.Lock()
        self.started=0
        self.active=False
        self.rows=[]
        self.previous=None
        self.next=0
    def read(self):
        with self.lock:
            return dict(v=24,host=HOST,started=self.started,running=self.active,expected=COUNT,
                        wait=max(0,math.ceil(self.next-time.monotonic())),previous=self.previous,
                        rows=list(self.rows),**summary(self.rows))
    def start(self):
        with self.lock:
            check(not self.active and time.monotonic()>=self.next,'wan_busy')
            if self.rows:self.previous=dict(started=self.started,**summary(self.rows))
            self.started=int(time.time())
            self.active=True
            self.rows=[]
            self.next=time.monotonic()+60
        threading.Thread(target=self.run,daemon=True).start()
        return self.read()
    def run(self):
        try:
            for i in range(COUNT):
                if i:time.sleep(self.interval)
                try:row=self.measure()
                except Exception:row={'ok':False,'error':'network'}
                with self.lock:self.rows.append(row)
        finally:
            with self.lock:self.active=False
