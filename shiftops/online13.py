"""Verify the publisher policy, delegated license and device binding before activation."""
from __future__ import annotations
import hashlib, json, os, re, secrets, threading, time, http.client, ssl
from datetime import datetime, timezone, timedelta
from pathlib import Path
from nacl.signing import VerifyKey
from . import publisher
from .business import canonical,validate
from .inputs import check,Invalid,parse_json
from .teams import protect

def signed(doc,public,version):
    try:
        check(type(doc) is dict and set(doc)=={'data','signature'},'document')
        obj=doc['data']
        VerifyKey(bytes.fromhex(public)).verify(canonical(obj),bytes.fromhex(doc['signature']))
        check(obj['v']==version,'version')
        return obj
    except Exception:raise Invalid('signature') from None

def policy(document):
    p=signed(document,publisher.PUBLIC,'kl-store-13')
    check(set(p)=={'v','id','key','amount','seats','days','daily','until','from','origin','test'},'format')
    check(re.fullmatch('[a-f0-9]{32}',p['id']) and re.fullmatch('[a-f0-9]{64}',p['key']),'issuer')
    check(0<p['seats']<=10000 and 1<=p['days']<=366 and 0<p['amount']<10**12 and p['from']<p['until'],'limits')
    check((p['test'] is True and re.fullmatch(r'http://127\.0\.0\.1:[0-9]{4,5}',p['origin'])) or
          (p['test'] is False and re.fullmatch(r'https://[a-z0-9.-]+\.[a-z]{2,}',p['origin'])),'origin')
    return p

def device_hash(key):
    check(re.fullmatch('[a-f0-9]{64}',key),'station')
    return hashlib.sha256(key.encode('ascii')).hexdigest()

def verify_grant(profile,key,document):
    p=policy(profile)
    obj=signed(document,p['key'],'kl-online-13')
    check(set(obj)=={'v','device','order','link','amount','issued','expires','seats','campaign','serial'},'format')
    check(obj['device']==device_hash(key) and obj['campaign']==p['id'],'station')
    check(obj['seats']==p['seats'] and obj['amount']==p['amount'] and p['from']<=obj['issued']<=p['until']+86400,'limits')
    check(type(obj['order']) is int and 10000000<=obj['order']<=99999999 and re.fullmatch('[a-f0-9]{32}',obj['link']),'order')
    check(obj['serial']==hashlib.sha256((obj['device']+'|'+obj['link']).encode()).hexdigest()[:32],'serial')
    stamp=datetime.fromtimestamp(obj['issued'],timezone.utc).date()
    check(obj['expires']==(stamp+timedelta(days=p['days']-1)).isoformat(),'expiry')
    return validate(dict(edition='business',customer='KhietLabs #'+str(obj['order']),team='kl-'+str(obj['order']),
                         seats=p['seats'],serial=obj['serial'],expires=obj['expires']))

def load(path):
    return parse_json(protect(path.read_bytes(),True).decode())

def persist(path,data):
    temp=path.with_suffix('.'+secrets.token_hex(8)+'.part')
    with temp.open('xb') as handle:
        handle.write(protect(canonical(data)))
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp,path)

def grant(path):
    data=load(path)
    return verify_grant(data['profile'],data['key'],data['receipt'])

def send(p,op,body):
    if p['test']:
        c=http.client.HTTPConnection(p['origin'][7:],timeout=15)
    else:
        ctx=ssl.create_default_context()
        ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        c=http.client.HTTPSConnection(p['origin'][8:],timeout=15,context=ctx)
    try:
        c.request('POST','/v1/'+op,canonical(body),{'Content-Type':'application/json'})
        response=c.getresponse()
        data=response.read(16385)
        check(len(data)<=16384,'size')
        out=parse_json(data.decode())
        if response.status!=200:
            raise Invalid({403:'paused',404:'unknown',409:'changed',429:'limit'}.get(response.status,'offline'))
        return out
    finally:c.close()

class Enrollment:
    def __init__(self,folder,profile):
        self.path=folder/'license13.klo'
        self.lock=threading.Lock()
        folder.mkdir(parents=True,exist_ok=True)
        self.profile=profile
        self.p=policy(profile)
        self.view=dict(status='new')
        if not self.path.exists():
            persist(self.path,dict(key=secrets.token_hex(32),profile=profile,receipt=None,accepted=False,ack=False))
        self.state=load(self.path)
        check(self.state['profile']==profile,'wrong_profile')
        if self.state['receipt']:
            g=grant(self.path)
            self.view=dict(status='active',expires=g['expires'],order=self.state['receipt']['data']['order'])
        elif self.state['accepted']:self.view=dict(status='creating')

    def status(self):
        p=self.p
        return dict(self.view,amount=p['amount'],seats=p['seats'],days=p['days'],test=p['test'],ack=self.state['ack'])

    def retry_closed(self):
        with self.lock:
            check(self.view.get('status')=='closed' and not self.state['receipt'],'closed')
            state=dict(key=secrets.token_hex(32),profile=self.profile,receipt=None,accepted=False,ack=False)
            persist(self.path,state)
            self.state=state
            self.view=dict(status='new')

    def tick(self,create=False):
        with self.lock:
            state=self.state
            if state['receipt']:
                if not state['ack']:self.ack()
                return self.status()
            if create and not state['accepted']:
                check(self.p['from']<=time.time()<=self.p['until']-3600,'changed')
                state=dict(state,accepted=True)
                persist(self.path,state)
                self.state=state
            if not state['accepted']:return self.status()
            body=dict(key=state['key'],amount=self.p['amount'],campaign=self.p['id'],agreement='ops19-v1')
            # If the create response was lost, the same device key always resolves the same order.
            op='status' if state.get('order') else 'create'
            result=send(self.p,op,body)
            code=result['order']
            check(type(code) is int and state.get('order',code)==code and result['amount']==self.p['amount'] and
                  result['seats']==self.p['seats'] and result['days']==self.p['days'],'order')
            if 'order' not in state:
                state=dict(state,order=code)
                persist(self.path,state)
                self.state=state
            stage=result['status']
            view=dict(order=code,status=stage)
            check(stage in ('creating','pending','closed','review','paid'),'state')
            if stage=='pending' and result.get('checkout') and result['until']>time.time():
                check(re.fullmatch('https://pay[.]payos[.]vn/web/[a-f0-9]{32}',result['checkout']),'link')
                check(state.get('checkout',result['checkout'])==result['checkout'],'link')
                if 'checkout' not in state:
                    state=dict(state,checkout=result['checkout'])
                    persist(self.path,state)
                    self.state=state
                view.update(checkout=result['checkout'],until=result['until'])
            if stage=='paid':
                receipt=result['receipt']
                g=verify_grant(self.profile,state['key'],receipt)
                check(receipt['data']['order']==code and (not state.get('checkout') or
                      state['checkout'].endswith('/'+receipt['data']['link'])),'order')
                state=dict(state,receipt=receipt)
                persist(self.path,state)
                check(grant(self.path)==g,'persist')
                self.state=state
                view.update(status='active',expires=g['expires'])
                self.view=view
                self.ack()
            self.view=view
            return self.status()

    def ack(self):
        try:
            response=send(self.p,'ack',dict(key=self.state['key'],order=self.state['order']))
            check(response.get('acknowledged') is True,'ack')
            state=dict(self.state,ack=True)
            persist(self.path,state)
            self.state=state
        except Exception:pass
