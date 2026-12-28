"""KhietLabs-only synthetic storefront and scheduled observer. No real checkout credentials."""
from pathlib import Path
import secrets, json, time, os, sys, base64, logging, statistics, re, shutil, math
from datetime import datetime,timezone,timedelta
import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PrivateFormat,NoEncryption
from host13 import HOME,PROJECT,persist,load,check
from oauth13 import auth,Invalid
from cloud13 import run,secret
ROOT=HOME/'external'
EVIDENCE=Path(os.environ['SR_EVIDENCE'])
SOURCE=PROJECT/'cloud'
LIVE='https://khietlabs-4ba6198eb5.khietlabs.workers.dev'
ICT=timezone(timedelta(hours=7))

def bootstrap():
    ROOT.mkdir(exist_ok=True,parents=True)
    f=ROOT/'synthetic.klo'
    if not f.exists():
        key=Ed25519PrivateKey.generate()
        t=int(time.time())
        values=dict(id=secrets.token_hex(16),amount=2000,days=3,seats=2,daily=400,until=t+366*86400,
                    key=key.public_key().public_bytes_raw().hex(),**{'from':t-300})
        persist(f,dict(profile=values,secret=secrets.token_hex(32),suffix=secrets.token_hex(5),
            key=base64.b64encode(key.private_bytes(Encoding.DER,PrivateFormat.PKCS8,NoEncryption())).decode()))
    return load(f)

def make_simulator():
    code=(SOURCE/'worker.mjs').read_text('utf8').split('export default {')[0]
    check(code.count('await fetch(api')==1 and code.count('now()+8,code')==1,'template')
    code=code.replace('await fetch(api','await simulator(api').replace('now()+8,code','now(),code')
    code=code.replace('throttle.used>5','throttle.used>80')
    code+= (SOURCE/'simulator.mjs').read_text('utf8')
    check('await fetch(api' not in code and "CLIENT_ID:'fixture'" in code,'disabled')
    return code

class Monitor:
    def __init__(self):
        self.cfg=bootstrap()
        account,key=auth()
        self.base='https://api.cloudflare.com/client/v4/accounts/'+account
        self.client=httpx.Client(timeout=30,headers={'Authorization':'Bearer '+key},trust_env=False,follow_redirects=False)
        self.env=dict(CLOUDFLARE_ACCOUNT_ID=account,CLOUDFLARE_API_TOKEN=key)
        self.sub=self.client.get(self.base+'/workers/subdomain').json()['result']['subdomain']
        check(self.sub=='khietlabs','wrong_namespace')
        self.prefix='kl14-'+self.cfg['suffix']
        self.dbid=(ROOT/'database.txt').read_text().strip() if (ROOT/'database.txt').exists() else None
    def url(self,kind):
        return 'https://'+self.prefix+'-'+kind+'.'+self.sub+'.workers.dev'
    def database(self):
        if not self.dbid:
            r=self.client.post(self.base+'/d1/database',json={'name':self.prefix+'-quality'})
            r.raise_for_status()
            self.dbid=r.json()['result']['uuid']
            (ROOT/'database.txt').write_text(self.dbid)
        check(re.fullmatch('[a-f0-9-]{36}',self.dbid),'db')
        for filename in ['schema.sql','observer.sql']:
            for sql in (SOURCE/filename).read_text().split(';'):
                if sql.strip():self.query(sql)
    def query(self,sql,params=()):
        check(self.dbid,'not_deployed')
        r=self.client.post(self.base+'/d1/database/'+self.dbid+'/query',json=dict(sql=sql,params=params))
        r.raise_for_status()
        x=r.json()['result'][0]
        check(x['success'],'d1')
        return x['results']
    def deploy(self,kind):
        name=self.prefix+'-'+kind
        path=ROOT/kind
        path.mkdir(exist_ok=True)
        s=self.cfg
        cfg=dict(name=name,main='main.mjs',compatibility_date='2026-01-10',workers_dev=True,preview_urls=False,
            observability=dict(enabled=False),d1_databases=[dict(binding='DB',database_name=self.prefix+'-quality',database_id=self.dbid)])
        if kind=='shop':
            code=make_simulator()
            cfg['vars']=dict(PROFILE=json.dumps(dict(data=s['profile'])))
            keys=dict(LICENSE_KEY=s['key'])
        else:
            code=(SOURCE/'observer.mjs').read_text('utf8')
            code+='\nconst phoneHTML='+json.dumps((SOURCE/'phone.html').read_text('utf8'))
            code+='\nconst phoneJS='+json.dumps((SOURCE/'phone.js').read_text('utf8'))+'\n'
            cfg['compatibility_flags']=['global_fetch_strictly_public']
            cfg['triggers']=dict(crons=['*/5 * * * *'])
            cfg['vars']=dict(LIVE=LIVE,SHOP=self.url('shop'),CAMPAIGN=s['profile']['id'],VERIFY=s['profile']['key'])
            keys={}
        (path/'main.mjs').write_text(code,'utf8')
        (path/'wrangler.jsonc').write_text(json.dumps(cfg,indent=2))
        run(path,['deploy','--dry-run'])
        run(path,['deploy'],self.env)
        keys['PROBE']=s['secret']
        for k,v in keys.items():secret(self.client,self.base,name,k,v)
        print(name,'deployed',flush=True)
    def probe(self):
        with httpx.Client(timeout=45,trust_env=False,follow_redirects=False) as c:
            check(c.get(self.url('shop')+'/').status_code==404,'exposure')
            r=c.post(self.url('observer')+'/check',headers={'x-probe':self.cfg['secret']},content=b'')
            if r.status_code!=200:raise Invalid('probe_http_'+str(r.status_code))
            print(r.json(),flush=True)
    def report(self):
        t=int(time.time()//300)
        rows=self.query("SELECT kind,slot,started,stage,synthetic,live,elapsed,colo,calls FROM samples WHERE (kind='schedule' AND slot>=?) OR (kind='manual' AND started>=?) ORDER BY started DESC LIMIT 2000",[t-288,(t-288)*300000])
        # Select the newest 288 slots only when the current one has actually been sampled.
        end=t if any(r['kind']=='schedule' and r['slot']==t for r in rows) else t-1
        rows=[r for r in rows if r['kind']!='schedule' or end-287<=r['slot']<=end]
        scheduled=[r for r in rows if r['kind']=='schedule']
        elapsed=sorted(r['elapsed'] for r in scheduled if r['synthetic'] and r['elapsed'] is not None)
        complete=sum(bool(r['synthetic'] and r['live']) for r in scheduled)
        slots={r['slot'] for r in scheduled if r['synthetic'] and r['live']}
        q=dict(tested_at=datetime.now(ICT).isoformat(),period_minutes=5,scheduled_samples=len(scheduled),
            complete=complete,end_slot=end,full_24h=all(end-i in slots for i in range(288)),
            p95_ms=elapsed[math.ceil(.95*len(elapsed))-1] if elapsed else None,
            simulated_gateway=True,real_health=LIVE+'/health',manual_samples=len(rows)-len(scheduled))
        print(q)
        for r in rows[:2]:print(r['kind'],r['stage'],r['synthetic'],r['live'],r['elapsed'])
        (EVIDENCE/'external14.json').write_text(json.dumps(dict(summary=q,samples=rows),indent=2))
if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    try:
        m=Monitor()
        if sys.argv[1]=='deploy':
            m.database()
            m.deploy('shop')
            m.deploy('observer')
        if sys.argv[1] in ('deploy','probe'):m.probe()
        m.report()
    except Invalid as e:raise SystemExit('P14 · '+str(e))
    except Exception as e:
        import traceback
        print(type(e).__name__,[(r.name,r.lineno) for r in traceback.extract_tb(e.__traceback__)][-4:])
        sys.exit(1)
