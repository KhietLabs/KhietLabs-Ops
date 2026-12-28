"""Outbound-only delivery. The customer never holds merchant or license signing credentials."""
from __future__ import annotations
import hashlib, http.client, os, re, secrets, ssl, threading, time
from datetime import datetime, timezone
from nacl.signing import VerifyKey
from . import billing, publisher
from .business import canonical, validate
from .inputs import Invalid, check, parse_json
from .teams import protect, request_info, write_policy

PATH='/v1/delivery'
FIELDS=('order','amount','seats','expires','until','paid')
TERMINAL=('active','closed')

def digest(data):
    return hashlib.sha256(canonical(data)).hexdigest()

def verify(raw,kind):
    try:
        check(type(raw) is dict and set(raw)=={'data','signature'},'format')
        obj=raw['data']
        VerifyKey(bytes.fromhex(publisher.PUBLIC)).verify(canonical(obj),bytes.fromhex(raw['signature']))
        check(obj['v']==kind,'version')
        return obj
    except Exception:raise Invalid('channel_signature') from None

def enrollment(text,office):
    try:
        doc=parse_json(text)
        cfg=verify(doc,'kl-channel-1')
        check(cfg['base']==office.base['serial'] and cfg['team']==office.team,'channel_scope')
        check(re.fullmatch('[a-zA-Z0-9.-]{1,253}',cfg['host']) and 1<=cfg['port']<=65535,'endpoint')
        check(re.fullmatch('[0-9a-f]{64}',cfg['token']) and re.fullmatch('[0-9a-f]{32}',cfg['channel']),'channel')
        check(time.time()<cfg['until'],'channel_expired')
        return doc
    except Invalid:raise
    except Exception:raise Invalid('channel_invalid') from None

def transmit(cfg,payload):
    # Only the certificate in the independently signed invitation is trusted.
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_3
    ctx.load_verify_locations(cadata=cfg['cert'])
    conn=http.client.HTTPSConnection(cfg['host'],cfg['port'],context=ctx,timeout=7)
    try:
        conn.connect()
        check(conn.sock.getpeercert(True)==ssl.PEM_cert_to_DER_cert(cfg['cert']),'certificate')
        conn.request('POST',PATH,body=canonical(payload),headers={'Content-Type':'application/json'})
        res=conn.getresponse()
        if res.status in (401,403):raise Invalid('channel_denied')
        check(res.status==200,'unreachable')
        data=res.read(16385)
        check(len(data)<=16384,'response_size')
        return parse_json(data.decode())
    finally:conn.close()

def terms(quote,cfg,base):
    q=verify(quote,'kl-quote-1')
    check(q['channel']==cfg['channel'] and q['previous']==base['serial'],'quote_scope')
    check(type(q['order']) is int and 0<q['order']<2**53 and type(q['amount']) is int and
          0<q['amount']<10**12 and type(q['until']) is int and type(q['paid']) is bool,'quote')
    proposed=validate(dict(base,seats=q['seats'],expires=q['expires'],serial='1'*32 if base['serial']!='1'*32 else '2'*32))
    billing.upgrade(base,dict(previous=q['previous'],grant=proposed))
    return q

def match(doc,q):
    bill=billing.verify(doc)
    check(all(bill[k]==q[k] for k in ('order','amount','previous')) and
          all(bill['grant'][k]==q[k] for k in ('seats','expires')),'quote_mismatch')
    return bill

class Delivery:
    def __init__(self,office,network):
        self.office=office
        self.network=network
        self.path=office.root/'delivery12.klo'
        self.lock=threading.RLock()
        self.wake=threading.Event()
        self.stop_event=threading.Event()
        self.thread=None
        self.data=None
        self.error=''
        self.next_request=0
        self.checked=None
        self.busy=False
        if self.path.exists():
            try:
                item=parse_json(protect(self.path.read_bytes(),True).decode())
                cfg=verify(item['invitation'],'kl-channel-1')
                check(cfg['base']==office.base['serial'] and cfg['team']==office.team,'channel_scope')
                self.data=item
            except Exception:self.error='local_config'

    def save(self,item):
        tmp=self.path.with_suffix('.saving')
        encrypted=protect(canonical(item))
        with tmp.open('wb') as f:
            f.write(encrypted)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,self.path)
        self.data=item

    def preview(self,text):
        cfg=enrollment(text,self.office)['data']
        return dict(team=cfg['team'],host=cfg['host'],port=cfg['port'],until=cfg['until'])

    def writable(self):
        vault=self.office.teams.open[self.office.team]
        check(self.network.restriction({'team':self.office.team,'role':'admin'},vault)!='readonly','central_readonly')
        return vault

    def action(self,op,text='',approval=''):
        with self.lock:
            if op=='refresh':
                if time.monotonic()>=self.next_request:
                    self.next_request=time.monotonic()+3
                    self.wake.set()
                return self.status()
            guard=write_policy.get()
            if guard:guard()
            self.writable()
            if op=='pair':
                doc=enrollment(text,self.office)
                if self.data:
                    old=self.data['invitation']['data']
                    check(old['channel']==doc['data']['channel'] and old['token']!=doc['data']['token'],'paired')
                    self.save(dict(self.data,invitation=doc,device=secrets.token_hex(32)))
                else:
                    check(not self.path.exists(),'local_config')
                    self.save(dict(invitation=doc,device=secrets.token_hex(32),phase='connecting',quote=None,approval='',ack=''))
            elif op=='request':
                item=self.data
                check(item and item.get('catalog') and item['catalog']['id']==approval and not item['approval'],'plan_changed')
                self.save(dict(item,request=approval))
            elif op=='approve':
                item=self.data
                check(item and item['phase']=='quote' and digest(item['quote'])==approval,'quote_changed')
                cfg=item['invitation']['data']
                q=terms(item['quote'],cfg,self.office.grant)
                check(q['until']>time.time(),'quote_expired')
                audit=request_info.set(('delivery.approved',None,str(q['order'])))
                try:
                    with self.writable().session(True) as db:
                        if billing.existing(db):
                            prior=db.execute('SELECT document FROM billing10 ORDER BY rowid DESC LIMIT 1').fetchone()
                            if prior:
                                last=billing.verify(parse_json(prior[0]))
                                check(last['kind']!='offer' or last['order']==q['order'] or last['valid_until']<=time.time(),'bill_pending')
                finally:request_info.reset(audit)
                self.save(dict(item,phase='processing',approval=approval))
            else:raise Invalid('channel_action')
            self.wake.set()
            return self.status()

    def status(self):
        with self.lock:
            item=self.data
            out=dict(phase=item['phase'] if item else 'unpaired',issue=self.error,last=self.checked,busy=self.busy)
            if item:
                out['host']=item['invitation']['data']['host']
                out['catalog']=item.get('catalog')
                out['requesting']=bool(item.get('request'))
                if item['quote']:
                    q=item['quote']['data']
                    out.update({k:q[k] for k in FIELDS})
                    out['approval']=digest(item['quote'])
                out['acknowledged']=bool(item.get('delivered'))
                if item['phase']=='pending' and item['pay_by']>time.time():
                    out.update(url=billing.URL+item['link'],payBy=item['pay_by'])
            return out

    def step(self):
        with self.lock:
            if not self.data or self.busy or not self.office.ready:return
            item=self.data
            self.busy=True
        try:
            cfg=verify(item['invitation'],'kl-channel-1')
            payload=dict(channel=cfg['channel'],token=cfg['token'],device=item['device'],
                         approval=item['approval'],ack=item['ack'],plan=item.get('request',''))
            result=transmit(cfg,payload)
            with self.lock:
                if self.data is not item:return
                self.handle(item,cfg,result)
                self.checked=int(time.time())
                self.error=''
        except Exception as exc:
            with self.lock:
                self.error=(str(exc) if isinstance(exc,Invalid) else 'certificate' if isinstance(exc,ssl.SSLError)
                            else 'unreachable' if isinstance(exc,OSError) else 'review')
        finally:
            with self.lock:self.busy=False

    def handle(self,item,cfg,result):
        if result.get('status')=='idle':
            check(not item['approval'],'review')
            updated=dict(item,catalog=result.get('catalog'),request='')
            if item['phase'] not in TERMINAL:updated.update(phase='idle',quote=None)
            else:updated.update(delivered=True)
            if updated!=item:self.save(updated)
            return
        quote=result['quote']
        if item['approval']:check(digest(quote)==item['approval'],'quote_changed')
        doc=result.get('document')
        q=verify(quote,'kl-quote-1')
        check(q['channel']==cfg['channel'],'channel_scope')
        if not item['approval']:
            terms(quote,cfg,self.office.grant)
            check(not doc,'unapproved')
            stage='quote' if q['until']>time.time() else 'expired'
            if item['quote']!=quote or item['phase']!=stage:
                self.save(dict(item,phase=stage,quote=quote,ack='',delivered=False,catalog=None,request=''))
            return
        if not doc:
            check(result['status'] in ('processing','review','expired'),'review')
            if result['status']=='review':raise Invalid('review')
            if result['status']=='expired':self.save(dict(item,phase='expired',approval=''))
            return
        obj=match(doc,q)
        phase={'receipt':'active','cancelled':'closed','offer':'pending'}[obj['kind']]
        with self.office.lock:
            vault=self.writable()
            with vault.session() as db:
                prior=None
                if billing.existing(db):
                    row=db.execute('SELECT document FROM billing10 WHERE code=?',(q['order'],)).fetchone()
                    if row:prior=parse_json(row[0])
            # Recover a crash after committing a document, before recording its acknowledgement.
            if prior!=doc:
                terms(quote,cfg,self.office.grant)
                if phase=='pending' and obj['valid_until']<=time.time():raise Invalid('review')
                if phase!='closed' or prior:
                    policy=write_policy.set(self.writable)
                    info=request_info.set(('delivery',None,None))
                    try:billing.apply(self.office,vault,canonical(doc).decode())
                    finally:
                        write_policy.reset(policy)
                        request_info.reset(info)
            if phase=='active':check(self.office.grant==obj['grant'],'bill_scope')
            if phase in TERMINAL:
                self.save(dict(item,phase=phase,ack=digest(doc),approval='',delivered=False))
                self.wake.set()
            elif item['phase']!='pending':
                self.save(dict(item,phase=phase,link=obj['link'],pay_by=obj['valid_until']))

    def start(self):
        def worker():
            delay=0
            while not self.stop_event.is_set():
                self.wake.wait(delay)
                self.wake.clear()
                if self.stop_event.is_set():break
                self.step()
                with self.lock:
                    phase=self.data and self.data['phase']
                    delay=min(180,max(10,delay*2)) if self.error else 5 if phase=='processing' else 15 if phase=='pending' else 60
        self.thread=threading.Thread(target=worker,name='license-delivery',daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.wake.set()
        if self.thread:self.thread.join(10)
