"""Seller-only service. The only inbound endpoint handles pre-authorized customer channels."""
import argparse, datetime as dt, hashlib, hmac, ipaddress, json, logging, os, re, secrets, sqlite3
import sys, threading, time
from contextlib import closing, contextmanager
from pathlib import Path
import httpx, uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from nacl.signing import SigningKey
import sales11 as sales
from shiftops import billing, publisher
from shiftops.business import canonical, validate
from shiftops.inputs import check, parse_json, Invalid
from shiftops.teams import protect
from shiftops.delivery12 import PATH, digest, match, terms, verify

HOME=sales.ROOT/'P12-Publisher'
def now():return int(time.time())
def hashed(x):return hashlib.sha256(x.encode('ascii')).hexdigest()
def seal(x):return protect(canonical(x))
def open_data(x):
    if isinstance(x,Path):x=x.read_bytes()
    return parse_json(protect(x,True).decode())
def sign(key,obj):return dict(data=obj,signature=key.sign(canonical(obj)).signature.hex())
def write_new(path,data):
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

def provision(home,host,port):
    """One explicit endpoint. Creation does not start listening or change firewall rules."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes,serialization as ser
    from cryptography.hazmat.primitives.asymmetric import ec
    ip=ipaddress.IPv4Address(host)
    check(any(ip in ipaddress.ip_network(net) for net in ('127.0.0.1/32','10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','100.64.0.0/10')) and
          1024<=port<=65535,'private_endpoint')
    home.mkdir(parents=True,exist_ok=True)
    key=ec.generate_private_key(ec.SECP256R1())
    subject=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'KhietLabs Delivery')])
    t=dt.datetime.now(dt.timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(t-dt.timedelta(minutes=5))
          .not_valid_after(t+dt.timedelta(days=365)).add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip)]),False)
          .add_extension(x509.BasicConstraints(ca=False,path_length=None),True)
          .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]),False)
          .sign(key,hashes.SHA256()))
    secret=secrets.token_hex(32)
    write_new(home/'server.pem',key.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.BestAvailableEncryption(secret.encode())))
    write_new(home/'server.crt',cert.public_bytes(ser.Encoding.PEM))
    write_new(home/'endpoint.klo',seal(dict(host=host,port=port,password=secret)))

class Channels:
    def __init__(self,home,key,ledger,exports):
        self.home,self.key,self.ledger,self.exports=home,key,ledger,exports
        check(bytes(key.verify_key).hex()==publisher.PUBLIC,'publisher')
        self.endpoint=open_data(home/'endpoint.klo')
        self.cert=(home/'server.crt').read_text('ascii')
        self.wake=threading.Event()
        self.stop=threading.Event()
        with self.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS channels(
               id TEXT PRIMARY KEY, token TEXT NOT NULL, device TEXT, join_by INTEGER,
               base BLOB NOT NULL, disabled INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS jobs(
               code INTEGER PRIMARY KEY, channel TEXT NOT NULL, base TEXT NOT NULL,
               stage TEXT NOT NULL, quote BLOB NOT NULL, document BLOB, redirect TEXT,
               due INTEGER DEFAULT 0, attempts INTEGER DEFAULT 0, ack INTEGER, changed INTEGER);
            CREATE UNIQUE INDEX IF NOT EXISTS one_job ON jobs(channel) WHERE ack IS NULL;
            CREATE UNIQUE INDEX IF NOT EXISTS one_base ON jobs(base) WHERE ack IS NULL;
            CREATE TABLE IF NOT EXISTS plans(channel TEXT PRIMARY KEY, policy BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS events(code INTEGER, stage TEXT, stamp INTEGER);
            """)

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.home/'channels.db',timeout=5)) as con:
            con.row_factory=sqlite3.Row
            con.execute('PRAGMA synchronous=FULL')
            with con:yield con

    def invite(self,base):
        check(validate(base)['edition']=='business','edition')
        channel=secrets.token_hex(16)
        token=secrets.token_hex(32)
        until=now()+7*86400
        cfg=dict(v='kl-channel-1',channel=channel,base=base['serial'],team=base['team'],
                 token=token,until=until,cert=self.cert,host=self.endpoint['host'],port=self.endpoint['port'])
        path=self.home/(channel+'.klpay')
        with self.db() as db:
            db.execute('INSERT INTO channels(id,token,join_by,base) VALUES(?,?,?,?)',
                       (channel,hashed(token),until,seal(base)))
            write_new(path,canonical(sign(self.key,cfg)))
        return path

    def plan(self,channel,amount,extra,days,redirect):
        check(0<amount<10**12 and 0<=extra<10000 and 0<=days<=3650 and (extra or days),'price')
        check(re.fullmatch(r'https://[a-z0-9.-]+\.[a-z]{2,}/[a-zA-Z0-9_/-]*',redirect),'return_url')
        with self.db() as db:
            ch=db.execute('SELECT base FROM channels WHERE id=? AND NOT disabled',(channel,)).fetchone()
            check(ch,'channel')
            base=open_data(ch[0])
            check(base['seats']+extra<=10000 and (not days or base['expires']),'terms')
            policy=dict(amount=amount,extra=extra,days=days,redirect=redirect)
            db.execute('INSERT OR REPLACE INTO plans VALUES(?,?)',(channel,seal(policy)))

    def catalog(self,db,channel,base):
        row=db.execute('SELECT policy FROM plans WHERE channel=?',(channel,)).fetchone()
        if not row or not row[0]:return None
        plan=open_data(row[0])
        if base['seats']+plan['extra']>10000 or (plan['days'] and not base['expires']):return None
        return dict(price=plan['amount'],extra=plan['extra'],days=plan['days'],id=digest([base['serial'],plan]))

    def self_serve(self,channel,plan_id):
        with self.db() as db:
            row=db.execute('SELECT base,policy FROM channels JOIN plans ON channel=id WHERE id=? AND NOT disabled',(channel,)).fetchone()
            if not row or not row[1]:return
            base=open_data(row[0])
            plan=open_data(row[1])
            if digest([base['serial'],plan])!=plan_id:return
            expires=base['expires']
            if plan['days']:
                start=max(dt.date.fromisoformat(expires),dt.datetime.now(dt.timezone.utc).date())
                expires=(start+dt.timedelta(days=plan['days'])).isoformat()
        self.quote(channel,plan['amount'],base['seats']+plan['extra'],expires,plan['redirect'],plan_id=plan_id)

    def quote(self,channel,amount,seats,expires,redirect,existing=None,plan_id=None):
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            ch=db.execute('SELECT * FROM channels WHERE id=? AND NOT disabled',(channel,)).fetchone()
            check(ch,'channel')
            base=open_data(ch['base'])
            if plan_id:
                catalog=self.catalog(db,channel,base)
                check(catalog and catalog['id']==plan_id,'plan_changed')
            stamp=now()
            paid=existing is not None
            if paid:
                bill=billing.verify(existing)
                check(bill['kind']=='receipt','receipt')
                billing.upgrade(base,bill)
                amount,seats,expires,code=bill['amount'],bill['grant']['seats'],bill['grant']['expires'],bill['order']
                with closing(sqlite3.connect(self.ledger.as_uri()+'?mode=ro',uri=True)) as ld:
                    row=ld.execute("SELECT bill FROM orders WHERE code=? AND stage='PAID'",(code,)).fetchone()
                    check(row and open_data(row[0])==existing,'ledger')
            else:
                check(re.fullmatch(r'https://[a-z0-9.-]+\.[a-z]{2,}/[a-zA-Z0-9_/-]*',redirect),'return_url')
                expires=expires or base['expires']
                check(not expires or expires>dt.datetime.now(dt.timezone.utc).date().isoformat(),'expires')
                if self.ledger.exists():
                    with closing(sqlite3.connect(self.ledger.as_uri()+'?mode=ro',uri=True)) as ld:
                        check(not ld.execute("SELECT 1 FROM orders WHERE base=? AND stage NOT IN ('CANCELLED','EXPIRED')",(base['serial'],)).fetchone(),'already_ordered')
                code=secrets.randbelow(9000000)+1000000
                if self.ledger.exists():
                    with closing(sqlite3.connect(self.ledger.as_uri()+'?mode=ro',uri=True)) as ld:
                        check(not ld.execute('SELECT 1 FROM orders WHERE code=?',(code,)).fetchone(),'retry_code')
            until=stamp+7*86400
            if expires:
                cutoff=int(dt.datetime.fromisoformat(expires+'T00:00:00+00:00').timestamp())
                until=min(until,cutoff+(86400 if paid else 0)-1)
            check(until>stamp,'expires')
            signed=sign(self.key,dict(v='kl-quote-1',channel=channel,order=code,amount=amount,seats=seats,
                        expires=expires,until=until,paid=paid,previous=base['serial']))
            terms(signed,{'channel':channel},base)
            db.execute("INSERT INTO jobs(code,channel,base,stage,quote,document,redirect,changed) VALUES(?,?,?,'quoted',?,?,?,?)",
                       (code,channel,base['serial'],seal(signed),seal(existing) if paid else None,redirect,stamp))
            db.execute("INSERT INTO events VALUES(?,'quoted',?)",(code,stamp))
            return code

    def exchange(self,msg):
        check(type(msg) is dict and set(msg)-{'plan'}=={'channel','token','device','ack','approval'},'denied')
        for k,v in msg.items():
            if k in ('approval','ack','plan') and v=='':continue
            check(type(v) is str and re.fullmatch('[0-9a-f]{32}' if k=='channel' else '[0-9a-f]{64}',v),'denied')
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            channel=msg['channel']
            ch=db.execute('SELECT * FROM channels WHERE id=? AND NOT disabled',(channel,)).fetchone()
            check(ch and hmac.compare_digest(ch['token'],hashed(msg['token'])),'denied')
            device=hashed(msg['device'])
            if not ch['device']:
                check(now()<=ch['join_by'],'denied')
                db.execute('UPDATE channels SET device=? WHERE id=?',(device,channel))
            else:check(hmac.compare_digest(ch['device'],device),'denied')
            row=db.execute('SELECT * FROM jobs WHERE channel=? AND ack IS NULL',(channel,)).fetchone()
            if not row:
                base=open_data(ch['base'])
                catalog=self.catalog(db,channel,base)
                if catalog and msg.get('plan')==catalog['id']:
                    db.commit()
                    try:self.self_serve(channel,catalog['id'])
                    except sqlite3.IntegrityError:pass
                    return self.exchange(dict(msg,plan=''))
                return dict(status='idle',catalog=catalog)
            code,stage=row['code'],row['stage']
            quote=open_data(row['quote'])
            q=terms(quote,{'channel':channel},open_data(ch['base']))
            check(q['order']==code,'scope')
            if stage=='quoted':
                if now()>=q['until']:
                    db.execute("UPDATE jobs SET stage='expired',ack=?,changed=? WHERE code=?",(now(),now(),code))
                    db.execute("INSERT INTO events VALUES(?,'expired',?)",(code,now()))
                    return dict(status='expired',quote=quote)
                if not msg['approval']:return dict(status='quote',quote=quote)
                check(hmac.compare_digest(msg['approval'],digest(quote)),'denied')
                stage='paid' if q['paid'] else 'queued'
                db.execute('UPDATE jobs SET stage=?,changed=? WHERE code=?',(stage,now(),code))
                db.execute("INSERT INTO events VALUES(?,'approved',?)",(code,now()))
                self.wake.set()
            if stage in ('paid','closed','pending'):
                doc=open_data(row['document'])
                bill=match(doc,q)
                check(bill['kind']=={'paid':'receipt','pending':'offer','closed':'cancelled'}[stage],'state')
                if stage!='pending' and hmac.compare_digest(msg['ack'],digest(doc)):
                    if stage=='paid':
                        new=billing.upgrade(open_data(ch['base']),bill)
                        db.execute('UPDATE channels SET base=? WHERE id=?',(seal(new),channel))
                    db.execute('UPDATE jobs SET ack=?,changed=? WHERE code=?',(now(),now(),code))
                    db.execute("INSERT INTO events VALUES(?,'acknowledged',?)",(code,now()))
                    return dict(status='idle',catalog=self.catalog(db,channel,new if stage=='paid' else open_data(ch['base'])))
                check(hmac.compare_digest(msg['approval'],digest(quote)),'denied')
                return dict(status=stage,quote=quote,document=doc)
            return dict(status='review' if stage=='review' else 'processing',quote=quote)

    def process(self,sdk,code):
        # Release the queue lock before any provider I/O. Merchant reserves the code before POST.
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute("""SELECT jobs.*,channels.base AS grant_data FROM jobs JOIN channels ON
                channels.id=jobs.channel WHERE code=? AND stage IN ('queued','pending','running')
                AND ack IS NULL AND due<=?""",(code,now())).fetchone()
            if not row:return
            db.execute("UPDATE jobs SET stage='running',due=?,changed=? WHERE code=?",(now()+90,now(),code))
        stage='review'
        doc=None
        delay=0
        attempts=row['attempts']+1
        merchant=None
        try:
            base=open_data(row['grant_data'])
            q=terms(open_data(row['quote']),{'channel':row['channel']},base)
            check(q['order']==code and not q['paid'],'order')
            merchant=sales.Merchant(self.ledger,self.key,sdk,secure=True)
            found=merchant.db.execute('SELECT * FROM orders WHERE code=?',(code,)).fetchone()
            if not found:
                check(row['stage']!='pending' and not row['document'] and q['until']>now(),'missing')
                doc=merchant.create(base,code,q['amount'],q['seats'],q['expires'],row['redirect'])
            else:
                check(found['base']==base['serial'] and found['stage']!='CREATING','uncertain')
                match(open_data(found['bill']),q)
                doc=merchant.reconcile(code)
            obj=match(doc,q)
            billing.upgrade(base,obj)
            sales.export(self.exports,doc)
            stage={'offer':'pending','cancelled':'closed','receipt':'paid'}[obj['kind']]
            delay=30 if stage=='pending' else 0
            attempts=0
        except Exception as e:
            doc=None
            # An ambiguous POST is never sent again. Retry only safe GET failures.
            from payos._core.exceptions import APIError, InvalidSignatureError, ConnectionError as NetworkError, ConnectionTimeoutError
            retry=isinstance(e,(httpx.TransportError,TimeoutError,ConnectionError,NetworkError,ConnectionTimeoutError)) or (
                isinstance(e,APIError) and (getattr(e,'status_code',None) or 0) in (408,429,500,502,503,504))
            if merchant and retry and not isinstance(e,InvalidSignatureError):
                prior=merchant.db.execute('SELECT stage FROM orders WHERE code=?',(code,)).fetchone()
                if prior and prior[0]=='PENDING':
                    stage='running'
                    delay=min(600,15*2**min(5,attempts))
        finally:
            if merchant:merchant.db.close()
        with self.db() as db:
            db.execute('UPDATE jobs SET stage=?,document=coalesce(?,document),changed=?,attempts=?,due=? WHERE code=?',
                       (stage,seal(doc) if doc else None,now(),attempts,now()+delay,code))
            if row['stage']!=stage:db.execute('INSERT INTO events VALUES(?,?,?)',(code,stage,now()))

    def run(self,sdk):
        while not self.stop.is_set():
            self.wake.clear()
            try:
                with self.db() as db:
                    due=db.execute("""SELECT code FROM jobs WHERE ack IS NULL AND stage IN ('running','queued','pending')
                        AND due<=? ORDER BY due,code LIMIT 20""",(now(),)).fetchall()
                for row in due:
                    if self.stop.is_set():break
                    self.process(sdk,row['code'])
                    self.stop.wait(.45)
            except Exception:print('Lỗi hàng chờ. Kiểm tra sổ đối soát.',flush=True)
            self.wake.wait(3)

def app_for(service):
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    @app.post(PATH)
    async def send(req:Request):
        headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}
        try:
            size=req.headers.get('content-length','')
            check(req.url.scheme=='https' and 'origin' not in req.headers and 'transfer-encoding' not in req.headers and
                  req.headers.get('content-type')=='application/json' and size.isdigit() and 0<int(size)<=1024,'request')
            msg=parse_json((await req.body()).decode())
            result=await run_in_threadpool(service.exchange,msg)
            return JSONResponse(result,headers=headers)
        except (Invalid,ValueError,TypeError):return JSONResponse({},403,headers=headers)
        except Exception:return JSONResponse({},503,headers=headers)
    return app

def server(service):
    ep=service.endpoint
    return uvicorn.Server(uvicorn.Config(app_for(service),host=ep['host'],port=ep['port'],
        ssl_certfile=str(service.home/'server.crt'),ssl_keyfile=str(service.home/'server.pem'),
        ssl_keyfile_password=ep['password'],access_log=False,log_level='error',proxy_headers=False,
        ws='none',limit_concurrency=32,timeout_keep_alive=3,server_header=False))

def main():
    parser=argparse.ArgumentParser(description='KhietLabs • Phân phối bản quyền P12')
    commands=parser.add_subparsers(dest='op',required=True)
    init=commands.add_parser('init')
    init.add_argument('--host',default='127.0.0.1')
    init.add_argument('--port',type=int,default=8843)
    invite=commands.add_parser('invite')
    invite.add_argument('organization',type=Path)
    for name in ('quote','deliver','disable','rotate'):
        op=commands.add_parser(name)
        op.add_argument('channel')
        if name=='quote':
            op.add_argument('--amount',type=int,required=True)
            op.add_argument('--seats',type=int,required=True)
            op.add_argument('--expires')
            op.add_argument('--return-url',required=True)
        if name=='deliver':op.add_argument('receipt',type=Path)
    plan=commands.add_parser('plan')
    plan.add_argument('channel')
    plan.add_argument('--amount',type=int,required=True)
    plan.add_argument('--extra',type=int,default=0)
    plan.add_argument('--days',type=int,default=0)
    plan.add_argument('--return-url',required=True)
    commands.add_parser('pause-plan').add_argument('channel')
    commands.add_parser('status')
    commands.add_parser('recheck').add_argument('code',type=int)
    commands.add_parser('serve').add_argument('--live',action='store_true')
    a=parser.parse_args()
    logging.disable(logging.CRITICAL)
    if a.op=='init':
        provision(HOME,a.host,a.port)
        print('Đã tạo cấu hình HTTPS',a.host,a.port)
        return
    key=SigningKey(protect(sales.ISSUER.read_bytes(),True))
    service=Channels(HOME,key,sales.LEDGER,sales.STORE/'chung-tu')
    if a.op=='status':
        with service.db() as db:
            for row in db.execute("""SELECT c.id, c.disabled, c.device IS NOT NULL AS paired, j.code, j.stage,
               j.attempts,j.ack FROM channels c LEFT JOIN jobs j ON c.id=j.channel ORDER BY j.changed DESC"""):
                print(dict(row))
    elif a.op=='invite':
        from shiftops.business import entitlement
        print(service.invite(entitlement(a.organization)))
    elif a.op=='plan':
        service.plan(a.channel,a.amount,a.extra,a.days,a.return_url)
        print('Đã lưu giá tự phục vụ. Chưa tạo đơn.')
    elif a.op=='pause-plan':
        with service.db() as db:db.execute("UPDATE plans SET policy=X'' WHERE channel=?",(a.channel,))
    elif a.op=='quote':
        print('Báo giá chờ khách duyệt',service.quote(a.channel,a.amount,a.seats,a.expires,a.return_url))
    elif a.op=='deliver':
        check(a.receipt.stat().st_size<=8192,'size')
        doc=parse_json(a.receipt.read_text('utf8'))
        print('Giao lại chứng từ đã đối soát',service.quote(a.channel,None,None,None,None,doc))
    elif a.op=='disable':
        with service.db() as db:
            check(db.execute('UPDATE channels SET disabled=1 WHERE id=?',(a.channel,)).rowcount,'channel')
    elif a.op=='rotate':
        with service.db() as db:
            db.execute('BEGIN IMMEDIATE')
            ch=db.execute('SELECT * FROM channels WHERE id=? AND disabled=1',(a.channel,)).fetchone()
            check(ch,'disable_first')
            previous=verify(parse_json((HOME/(a.channel+'.klpay')).read_text('utf8')),'kl-channel-1')
            token=secrets.token_hex(32)
            until=now()+604800
            cfg=dict(previous,token=token,until=until,host=service.endpoint['host'],port=service.endpoint['port'],cert=service.cert)
            new_path=HOME/(a.channel+'-'+str(now())+'.klpay')
            write_new(new_path,canonical(sign(key,cfg)))
            db.execute('UPDATE channels SET disabled=0,device=NULL,token=?,join_by=? WHERE id=?',(hashed(token),until,a.channel))
            print(new_path)
    elif a.op=='recheck':
        with closing(sqlite3.connect(sales.LEDGER.as_uri()+'?mode=ro',uri=True)) as ld:
            check(ld.execute("SELECT 1 FROM orders WHERE code=? AND stage!='CREATING'",(a.code,)).fetchone(),'manual_recovery')
        with service.db() as db:
            check(db.execute("UPDATE jobs SET stage='running',due=0 WHERE code=? AND stage='review'",(a.code,)).rowcount,'not_review')
    elif a.op=='serve':
        import msvcrt
        with (HOME/'service.lck').open('a+b') as lock:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            with httpx.Client(timeout=12,trust_env=False,follow_redirects=False) as http:
                if a.live:
                    from payos import PayOS
                    sdk=PayOS(**open_data(sales.CONFIG),base_url='https://api-merchant.payos.vn',max_retries=0,
                              timeout=12,http_client=http)
                    worker=threading.Thread(target=service.run,args=(sdk,),daemon=True)
                    worker.start()
                print('Đang phục vụ',service.endpoint['host'],service.endpoint['port'],
                      '· payOS thật' if a.live else '· Chỉ phân phối',flush=True)
                try:server(service).run()
                finally:
                    service.stop.set()
                    service.wake.set()
                    if a.live:worker.join(16)

if __name__=='__main__':
    try:main()
    except Invalid as exc:sys.exit('Kiểm tra lại • '+str(exc))
    except sqlite3.IntegrityError:sys.exit('Đã có đơn hoặc kênh đang chờ. Xem trạng thái trước khi tiếp tục.')
    except FileExistsError:sys.exit('Đã có cấu hình. Không ghi đè.')
    except Exception:sys.exit('Kiểm tra cấu hình máy bán, khóa Windows và sổ đơn trước khi tiếp tục.')
