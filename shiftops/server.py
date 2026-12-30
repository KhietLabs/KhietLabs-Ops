"""A single-origin local service. Bind an ephemeral IPv4 loopback socket only."""
from pathlib import Path
import csv,os,secrets,socket,webbrowser,threading,time,base64,json
from typing import Literal
from fastapi import FastAPI,Request,Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel,ConfigDict,Field
from .inputs import Invalid,check,MAX_BYTES,parse_json
from .store import Store,now
from .teams import Teams,Scoped,viewer,request_info,access,write_policy
from . import attest,factors,archive,intake
from .core import review as analyze
from .demo import datasets
from .messages import TERMS
from .export import report,markdown,pdf

class Body(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
class WatchQuery(Body):
    cluster:str=Field(default='',pattern='^(?:[a-f0-9]{32})?$')
    risk:Literal['','breach','late','delayed','critical']=''
    tab:Literal['live','urgent','mine','history','waiting','pending']='live'
    order:Literal['due','priority','new']='due'
    site:str=Field(default='',max_length=44)
    source:Literal['','local','github','cloudflare','zabbix','wazuh','auth']=''
    query:str=Field(default='',max_length=100)
    severity:Literal['','critical','major','minor','none']=''
    locate:str=Field(default='',max_length=70)
    page:int=Field(default=1,ge=1,le=1000000)

class SourceSetup(Body):
    kind:Literal['zabbix','wazuh','wcs']
    site:str=Field(min_length=1,max_length=32)
    url:str=Field(min_length=8,max_length=300)
    secret:str=Field(min_length=1,max_length=4096)
    user:str=Field(default='',max_length=120)
    ca:str=Field(default='',max_length=16384)
    period:Literal[60,300,900]=300
    save:bool=False
    rev:int=Field(default=0,ge=0)

class SourceCommand(Body):
    id:str=Field(pattern='^[a-f0-9]{24}$')
    rev:int=Field(ge=1)
    action:Literal['pull','pause','resume','revoke']

class WatchImport(Body):
    kind:Literal['zabbix','wazuh','auth']
    site:str=Field(min_length=1,max_length=44)
    run:int=Field(default=0,ge=0,le=2147483647)
    data:str=Field(default='',max_length=5592408)
    digest:str=Field(default='',max_length=64)

class Revoke18(Body):
    name:str=Field(pattern='^desk-[0-9]{2}$')
    revision:int=Field(ge=1)
    password:str=Field(min_length=12,max_length=256)

class Contract18(Body):
    site:str=Field(min_length=1,max_length=44)
    customer:str=Field(default='',max_length=48)
    reason:str=Field(min_length=4,max_length=200)
    revision:int=Field(ge=0)
    reset:bool=False
    targets:list[int]=Field(min_length=4,max_length=4)

class WebhookUpdate(Body):
    action:Literal['test','save','clear']='test'
    url:str=Field(default='',max_length=512)
    chat_id:str=Field(default='',max_length=64)
    redact:bool=True

class GroupClaim(Body):
    cluster:str=Field(pattern='^[a-f0-9]{32}$')
    rev:str=Field(pattern='^[a-f0-9]{64}$')
    note:str=Field(min_length=4,max_length=300)
    count:int=Field(ge=2,le=100)

class BriefRow21(Body):
    id:str=Field(min_length=1,max_length=70)
    rev:int=Field(ge=0,le=2**53-1)
class BriefChange21(Body):
    action:Literal['offer','accept']
    target:str=Field(default='',max_length=80)
    note:str=Field(default='',max_length=320)
    items:list[BriefRow21]=Field(min_length=1,max_length=12)
class WatchAction(Body):
    id:str=Field(default='',max_length=70)
    rev:int=0
    action:Literal['open','claim','accept','offer','cancel','note','escalate','close','takeover','reopen','confirm']
    target:str=Field(default='',max_length=80)
    note:str=Field(default='',max_length=420)
    title:str=Field(default='',max_length=150)
    site:str=Field(default='',max_length=44)
    severity:Literal['critical','major','minor','none']='minor'
    minutes:int=15

class Sensitive(Body):
    password:str=Field(min_length=12,max_length=256)
class Kit(Sensitive):
    primary:str=Field(max_length=15)
    standby:str=Field(max_length=15,default='')
    sites:list[str]=Field(min_length=1,max_length=16)
    port:int=Field(ge=1024,le=65535,default=8743)
class AcceptKit(Sensitive):
    content:str=Field(max_length=92000)
    code:str=Field(min_length=16,max_length=64)
    label:str=Field(max_length=14)
class RecoveryAction(Sensitive):
    action:Literal['receive','enable','pause','verify','copy','interval']
    interval:Literal[60,300,900]=900
    phrase:str=Field(default='',max_length=256)
class EndSessions(Body):
    id:str=Field(pattern=r'^(others|[0-9a-f]{24})$')
class Bill(Body):
    document:str=Field(min_length=1,max_length=8192)
class Draft(Body):
    eid:str
    revision:int
    version:int
    values:dict[str,str]
class Group(Body):
    eid:str
    split:bool
class FileData(Body):
    data:str
class Frame(FileData):
    at:str
class Upload(Body):
    ticket_format:Literal['csv','jira','capture']='csv'
    event_field:str='customfield_10101'
    due_field:str='customfield_10102'
    org:str='local'
    name:str
    adapter:Literal['zabbix','statuspage']
    scope:str
    observed:str|None=None
    ticket_time:str|None=None
    event_source:str|None=None
    ticket_source:str|None=None
    filter_id:str|None=None
    replay:str|None=None
    parts:list[str|None]=Field(min_length=4,max_length=4)
class Decision(Body):
    eid:str
    revision:int
    op:str
    draft_version:int|None=None
    choice:str
    due:str
    owner:str
    note:str
class Acceptance(Body):
    owner:str
class Responsibility(Acceptance):
    due:str
    reason:str
class Reset(Body):
    confirm:Literal['demo']

class Identity(Body):
    team:str
    name:str
    password:str
    create:bool=False
    activation:str=Field(default='',max_length=64)
    otp:str=Field(default='',max_length=32)
class Member(Body):
    name:str
    password:str
    role:Literal['lead','operator','viewer']
class NewRole(Body):
    name:str
    role:Literal['lead','operator','viewer']
class Factor(Body):
    password:str
    seed:str=Field(default='',max_length=32)
    otp:str=Field(max_length=32)
class Password(Body):
    current:str
    password:str
class Disable(Body):
    name:str
class Roster(Body):
    version:int
    sites:list[dict[str,str]]
class Override(Body):
    version:int
    revision:int
    site:str=''
    start:str=''
    stop:str=''
    kind:str=''
    cancel:int=0
class SignalFile(FileData):
    kind:Literal['ssh','windows','entra']
    year:int=2000
    threshold:int=5
    minutes:int=10
    digest:str=''
class SignalDecision(Body):
    run:int
    alias:str
    verdict:str
    ref:str
class PolicyChange(Body):
    site:str
    mode:str
    version:int
class Control(Body):
    enabled:bool
class Cases(Body):
    data:str
    feed:str|None=None
    digest:str=''
class CaseDecision(Body):
    run:int
    ref:str
    action:Literal['escalate','verify','monitor']
class ReviewLink(Body):
    left:str
    right:str
    decision:Literal['linked','separate']
class Station(Body):
    site:str
class Peer(Station):
    pub:str
    active:bool
class Ref(Body):
    ref:str
class Offer(Body):
    sid:int
    peer:str
class Submission(Body):
    eid:str
    kind:str
    reference:str
    occurred:str
    author:str
class Review(Body):
    evidence:str=Field(default='',max_length=12000)
    submission:int
    allowed:bool
    reviewer:str

class BuyAction(Body):
    action:Literal['preview','pair','request','approve','refresh']
    document:str=Field(default='',max_length=8192)
    approval:str=Field(default='',max_length=64)

class PortableBackup(Body):
    password:str=Field(min_length=16,max_length=256)

def make_app(path,host,office=None,extra_hosts=()):
    teams=Teams(path,office)
    if office:office.attach(teams)
    store=Scoped(None if office else Store(path),teams)
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.state.store=store
    app.state.teams=teams
    from .webhooks import Notifier
    app.state.webhooks=Notifier.from_env()
    allowed_hosts={h.strip() for h in (host,*extra_hosts) if h and h.strip()}
    from .fleet import Network
    from . import signals
    network=app.state.network=Network()
    if office:
        from .availability19 import Meter
        app.state.meter19=Meter(office,network)
        from .operations17 import Presence
        app.state.presence17=Presence(teams)
        from .links16 import Poller
        app.state.links16=Poller(office,network,teams)
        from .continuity11 import Recovery
        network.recovery=Recovery(office,network)
        from .delivery12 import Delivery
        app.state.delivery=Delivery(office,network)
    app.state.study=None
    @app.middleware('http')
    async def local(req:Request,call_next):
        shared=req.scope['scheme']=='https'
        req_host=req.headers.get('host','')
        if shared:
            address=getattr(app.state,'tls_host',None)
            valid_host=bool(address and req_host==address)
        else:
            address=req_host if req_host in allowed_hosts else host
            valid_host=req_host in allowed_hosts
        origin=('https://' if shared else 'http://')+(address or '')
        if shared:
            from .shared17 import permitted
            if not address or not office or not permitted(req.method,req.url.path):
                return JSONResponse({'error':'local_only'},403)
            device=app.state.devices18.identify(req.scope.get('client_certificate18'))
            if not device:return JSONResponse({'error':'device_unavailable'},403)
            req.state.device18=device
        if not valid_host or req.headers.get('origin') not in (None,origin):
            return JSONResponse({'error':'origin'},403)
        if req.method not in ('GET','HEAD'):
            if req.headers.get('origin')!=origin or req.headers.get('x-shift')!='1':
                return JSONResponse({'error':'origin'},403)
            size=req.headers.get('content-length','')
            cap=90*1024*1024 if req.url.path in ('/api/import','/api/import/inspect','/api/archive/analyze','/api/archive/open','/api/pilot','/api/tickets/analyze') else 24*1024*1024 if req.url.path in ('/api/cases/inspect','/api/cases/register','/api/signals/inspect','/api/signals/register') else 6*1024*1024 if req.url.path=='/api/watch/import' else 270000 if req.url.path in ('/api/team/receive','/api/team/connect') else 32768 if req.url.path=='/api/watch/configure' else 16384
            if not size.isdecimal() or len(size)>10 or int(size)>cap or req.headers.get('transfer-encoding'):
                return JSONResponse({'error':'file_size'},413)
            if req.headers.get('content-type')!='application/json':
                return JSONResponse({'error':'format'},415)
        url=req.url.path
        if office:
            if (url.startswith('/api/demo/') or url.endswith('/reset') or url in
                ('/overview.html','/api/archive','/api/archive/open','/api/archive/analyze','/api/pilot','/api/tickets')):
                return JSONResponse({'error':'disabled'},403)
            if url=='/api/team/controls' and req.method!='GET':
                return JSONResponse({'error':'mfa_policy'},403)
        token=req.headers.get('x-workspace')
        who=None
        gate=None
        if url.startswith('/api/') and url!='/api/team/login':
            if token is not None:
                try:who=teams.get(token,not office or url not in ('/api/fleet','/api/office','/api/team/admin','/api/team/continuity','/api/team/delivery','/api/watch','/api/watch/trail','/api/watch/sync','/api/watch/query','/api/watch/history','/api/watch/links','/api/watch/presence','/api/watch/clusters','/api/watch/performance') or req.headers.get('x-active')=='1')
                except Invalid:return JSONResponse({'error':'session_expired'},401)
                if bool(who.get('shared'))!=shared or (shared and who.get('device')!=req.state.device18):return JSONResponse({'error':'session_expired'},401)
                if office and not who['mfa'] and url not in ('/api/team/logout','/api/team/seed','/api/team/factor','/api/office'):
                    return JSONResponse({'error':'mfa_policy'},403)
                if not access(who['role'],req.method,url):return JSONResponse({'error':'role'},403)
                protected=(req.method!='GET' and url not in ('/api/watch/query','/api/team/logout','/api/team/password','/api/team/seed','/api/team/factor')
                           or '/export/' in url or url in ('/api/team/backup','/api/team/audit','/api/team/seal','/api/team/repeat'))
                if protected:
                    if office and office.expired() and req.method!='GET' and url not in ('/api/team/snapshot','/api/team/portable','/api/team/billing','/api/team/preview','/api/team/revoke','/api/team/delivery'):
                        return JSONResponse({'error':'license_expired'},403)
                    vault=teams.open[who['team']]
                    def gate():
                        # No teams lock while the transaction holds the vault lock.
                        current=teams.sessions.get(token)
                        tick=time.monotonic()
                        check(current and current[0] is who and tick-current[1]<=1800 and tick-current[2]<=28800,'session_expired')
                        rule=network.restriction(who,vault)
                        check(rule!='readonly','central_readonly')
                        check(who.get('mfa') or (rule!='mfa' and not vault.sensitive_mfa()),'mfa_policy')
                    restriction=await run_in_threadpool(network.restriction,who,vault)
                    if restriction=='readonly':
                        return JSONResponse({'error':'central_readonly'},403)
                    if not who.get('mfa') and (restriction=='mfa' or await run_in_threadpool(vault.sensitive_mfa)):
                        return JSONResponse({'error':'mfa_policy'},403)
            elif office or url.startswith('/api/team/'):
                return JSONResponse({'error':'login'},401)
        parts=url.split('/')
        guard=write_policy.set(gate)
        token1=viewer.set(who)
        token2=request_info.set((parts[-1],int(parts[2]) if len(parts)>2 and parts[2].isascii() and parts[2].isdigit() and len(parts[2])<18 else None,None))
        try:response=await call_next(req)
        finally:
            write_policy.reset(guard)
            viewer.reset(token1)
            request_info.reset(token2)
        response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
             'Content-Security-Policy':"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; form-action 'none'",
             'Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin'})
        return response
    @app.exception_handler(Invalid)
    async def invalid(req,exc):
        return JSONResponse({'error':str(exc)},403 if str(exc) in ("mfa_policy","central_readonly") else 409 if str(exc) in ['conflict','locked'] else 422)
    @app.exception_handler(RequestValidationError)
    async def bad(req,exc):return JSONResponse({'error':'schema'},422)
    @app.exception_handler(Exception)
    async def internal(req,exc):return JSONResponse({'error':'storage'},500)
    @app.get('/healthz')
    def health():
        if not office:return JSONResponse({'state':'standalone'})
        state=('setup' if not office.ready else 'expired' if office.expired() else
               'backup_error' if office.fault else 'readonly' if network.restriction({'team':office.team},teams.open[office.team])=='readonly' else 'ready')
        return JSONResponse({'state':state},200 if state in ('setup','ready') else 503)
    @app.get('/deployment')
    def deployment(req:Request):
        return dict(shared=req.scope['scheme']=='https',business=bool(office),setup=bool(office and not office.ready),
                    team=office.team if office else '',customer=office.grant['customer'] if office else '')
    @app.get('/api/office')
    def dashboard():
        check(office and viewer.get(),'login')
        who=viewer.get()
        if who.get('shared'):
            return dict(identity=who,license={'customer':office.grant['customer']},expired=office.expired(),
                restriction=network.restriction(who,teams.open[office.team]))
        return office.status(teams.open[office.team],who,network)
    from . import watch14,watch15,import15
    def check_watch():
        check(office and viewer.get() and viewer.get()['mfa'],'login')
    @app.get('/api/watch/presence')
    def watch_presence(req:Request):
        check_watch()
        return app.state.presence17.pulse(req.headers['x-workspace'],store)
    @app.get('/api/watch/forecast')
    def shift_forecast():
        from .forecast23 import read
        check_watch()
        return read(store)
    @app.get('/api/watch/closeout')
    def shift_summary(site:str=Query(default='',max_length=128),group:Literal['all','late','soon','missing','pending','critical']='all',page:int=Query(default=1,ge=1,le=100000)):
        from .closeout22 import read
        check_watch()
        return read(store,site,group,page)
    @app.get('/api/watch/brief')
    def brief_read(scope:Literal['inbox','send','pending','unowned']='inbox',page:int=Query(default=1,ge=1,le=100000)):
        from .brief21 import review
        check_watch()
        return review(store,scope,page)
    @app.post('/api/watch/brief')
    def brief_apply(d:BriefChange21):
        from .brief21 import apply
        check_watch()
        res=apply(store,d)
        who=viewer.get() or {}
        app.state.webhooks.notify('handoff.'+d.action,team=who.get('team',''),actor=who.get('name',''),target=d.target,count=len(d.items))
        return res
    @app.post('/api/watch/group-claim')
    def watch_take(d:GroupClaim):
        from .operations17 import take
        check_watch()
        return take(store,d)
    from .wan24 import Probe
    app.state.wan24=Probe()
    @app.get('/api/watch/wan24')
    def wan_status():
        check_watch()
        check(viewer.get()['role']=='admin' and not viewer.get().get('shared'),'role')
        return app.state.wan24.read()
    @app.post('/api/watch/wan24')
    async def wan_start(req:Request):
        check_watch()
        check(viewer.get()['role']=='admin' and not viewer.get().get('shared'),'role')
        check(await req.body()==b'{}','empty')
        return app.state.wan24.start()
    @app.get('/api/watch/webhook')
    def webhook_status():
        check_watch()
        check(viewer.get()['role']=='admin' and not viewer.get().get('shared'),'role')
        app.state.webhooks.sync_from_store(store)
        return app.state.webhooks.status()
    @app.post('/api/watch/webhook')
    def webhook_manage(d:WebhookUpdate):
        check_watch()
        who=viewer.get()
        check(who['role']=='admin' and not who.get('shared'),'role')
        app.state.webhooks.sync_from_store(store)
        if d.action=='save':
            check(bool(d.url.strip()),'webhook_url')
            request_info.set(('webhook.save',None,None))
            return app.state.webhooks.persist_to_store(store,d.url,d.chat_id,d.redact)
        if d.action=='clear':
            request_info.set(('webhook.clear',None,None))
            return app.state.webhooks.persist_to_store(store,'','',True)
        return app.state.webhooks.test_ping(who['name'],who['team'])
    @app.get('/api/watch/availability')
    def availability(days:int=Query(default=1),export:bool=False):
        check_watch()
        check(viewer.get()['role']=='admin' and not viewer.get().get('shared'),'role')
        data=app.state.meter19.read(days)
        if export:
            check(not data['stale'] and data['rows'],'stale')
            if office.license_file.name=='customer19.klo':
                from .customer19 import export_report
                return export_report(office.license_file,data)
        return data
    @app.get('/api/watch/resilience')
    def resilience_view():
        check_watch()
        check(viewer.get()['role']=='admin' and not viewer.get().get('shared'),'role')
        from .guard18 import public
        file=office.root/'replica18'/'last.klo'
        return dict(guard=public(office),latest=int(file.stat().st_mtime) if file.is_file() else None,
            fault=getattr(office,'shadow_fault',False),backup=office.latest,remote=network.recovery.status())
    @app.get('/api/watch/devices')
    def list_devices():
        check_watch()
        check(viewer.get()['role']=='admin' and not viewer.get().get('shared'),'role')
        reg=getattr(app.state,'devices18',None)
        return reg.public() if reg else dict(enabled=False,devices=[])
    @app.post('/api/watch/devices')
    def revoke_device(d:Revoke18):
        check_watch()
        reg=getattr(app.state,'devices18',None)
        check(reg and not viewer.get().get('shared'),'role')
        network.recovery.authorize(d.password,'revoke18.'+d.name)
        return reg.revoke(d,teams)
    @app.get('/api/watch/contracts')
    def read_contracts():
        from .contracts18 import listing
        check_watch()
        check(viewer.get()['role']=='admin' and not viewer.get().get('shared'),'role')
        return listing(store)
    @app.post('/api/watch/contracts')
    def update_contract(d:Contract18):
        from .contracts18 import apply
        check_watch()
        check(all(1<=n<=10080 for n in d.targets),'watch_number')
        return apply(store,d)
    @app.get('/api/watch/performance')
    def watch_performance(days:int=Query(default=1,ge=1,le=30),customer:str=Query(default='',max_length=48)):
        from .operations17 import performance
        check_watch()
        return performance(store,days,customer)
    @app.get('/api/watch/clusters')
    def watch_clusters(page:int=Query(default=1,ge=1,le=100000)):
        from .operations17 import clusters
        check_watch()
        return clusters(store,page)
    @app.get('/api/watch/links')
    def link_status():
        check_watch()
        return app.state.links16.view()
    @app.post('/api/watch/configure')
    def link_configure(d:SourceSetup):
        check_watch()
        return app.state.links16.configure(d)
    @app.post('/api/watch/control')
    def link_control(d:SourceCommand):
        check_watch()
        return app.state.links16.control(d)
    @app.post('/api/watch/query')
    def watch_query(d:WatchQuery):
        check_watch()
        return watch15.page(store,d)
    @app.get('/api/watch/history')
    def watch_history(id:str=Query(max_length=70),before:int=Query(default=0,ge=0,le=2**63-1)):
        check_watch()
        return watch15.history(store,id,before)
    @app.post('/api/watch/import')
    def watch_import(d:WatchImport):
        check_watch()
        check(analysis_lock.acquire(False),'analysis_busy')
        try:return checked(lambda:import15.process(store,d))
        finally:analysis_lock.release()
    @app.post('/api/watch/handoff')
    def watch_export(language:Literal['en','vi']='vi'):
        check_watch()
        return watch15.export(store,language=='en')
    @app.get('/api/watch')
    def watch_board():
        check_watch()
        return watch14.snapshot(store)
    @app.get('/api/watch/trail')
    def watch_trail(id:str=Query(max_length=70)):
        check_watch()
        return watch14.trail(store,id)
    @app.post('/api/watch/sync')
    def watch_sync(compact:bool=False):
        check_watch()
        return watch14.sync(store,compact)
    @app.post('/api/watch/action')
    def watch_action(d:WatchAction):
        check_watch()
        res=watch14.act(store,d)
        if d.action in ('offer','escalate','accept') or (d.action=='open' and d.severity=='critical'):
            who=viewer.get() or {}
            app.state.webhooks.notify('incident.'+d.action,team=who.get('team',''),actor=who.get('name',''),target=d.target,site=d.site,severity=d.severity,title=d.title)
        return res
    @app.get('/api/team/delivery')
    def delivery_state():
        check(office and viewer.get() and viewer.get()['mfa'],'login')
        return app.state.delivery.status()
    @app.post('/api/team/delivery')
    def delivery_action(d:BuyAction):
        check(office and viewer.get() and viewer.get()['mfa'],'login')
        if d.action=='preview':return app.state.delivery.preview(d.document)
        return app.state.delivery.action(d.action,d.document,d.approval)
    @app.get('/api/team/admin')
    def admin_view(req:Request):
        from .billing import summary
        check(office and viewer.get(),'login')
        sessions=teams.list_sessions(req.headers.get('x-workspace'))
        with store.session() as db:
            orders=summary(db)
        return dict(sessions=sessions,orders=orders,network=network.preview(viewer.get()))
    @app.get('/api/team/continuity')
    def continuity_status():
        check(office and viewer.get() and viewer.get()['mfa'],'login')
        return dict(**network.recovery.status(),network=network.preview(viewer.get()))
    @app.post('/api/team/kits')
    def create_kit(d:Kit):
        from .linkkit import generate,LOCK
        check(office and viewer.get(),'login')
        network.recovery.authorize(d.password,'network.issue')
        check(LOCK.acquire(False),'analysis_busy')
        try:
            return generate(office.grant,d.primary,d.standby,d.sites,d.port)
        except (ValueError,TypeError):raise Invalid('kit_fields') from None
        finally:LOCK.release()
    @app.post('/api/team/connect')
    def connect(d:AcceptKit):
        from .linkkit import prepare
        check(office and viewer.get() and not network.node and not store.managed(),'kit_exists')
        network.recovery.authorize(d.password,'network.install')
        try:
            packet=base64.b64decode(d.content,validate=True)
            return prepare(office.root,office.grant,packet,d.code,d.label)
        except Invalid:raise
        except Exception:raise Invalid('kit_invalid') from None
    @app.post('/api/team/continuity')
    def configure_backup(d:RecoveryAction):
        check(office and viewer.get(),'login')
        network.recovery.authorize(d.password,'recovery.'+d.action)
        check(d.action!='enable' or d.password!=d.phrase,'backup_password')
        try:return network.recovery.configure(d.action,d.phrase,d.interval)
        except Invalid:raise
        except Exception:raise Invalid('replica_failed') from None
    @app.post('/api/team/revoke')
    def end_session(d:EndSessions,req:Request):
        check(office and viewer.get(),'login')
        return teams.end_sessions(req.headers.get('x-workspace'),d.id)
    @app.get('/api/team/receipt')
    def signed_receipt(code:int=Query(ge=1,lt=2**53)):
        from .billing import receipt
        check(office and viewer.get() and viewer.get()['mfa'],'login')
        with store.session() as db:return receipt(db,code)
    @app.post('/api/team/preview')
    def payment_preview(d:Bill):
        from .billing import preview
        check(office and viewer.get() and viewer.get()['mfa'],'login')
        try:return preview(office,d.document)
        except Invalid:raise
        except (ValueError,TypeError,RecursionError,OverflowError):
            raise Invalid('bill_invalid') from None
    @app.post('/api/team/billing')
    def import_bill(d:Bill):
        from .billing import apply
        check(office and viewer.get() and viewer.get()['mfa'],'login')
        try:return apply(office,teams.open[office.team],d.document)
        except Invalid:raise
        except (ValueError,TypeError,RecursionError,OverflowError):
            raise Invalid('bill_invalid') from None
    @app.post('/api/team/snapshot')
    def snapshot():
        check(office and viewer.get(),'login')
        request_info.set(('backup.local',None,None))
        with store.session(True):pass
        try:return office.snapshot(True)
        except (OSError,ValueError):
            office.fault=True
            raise Invalid('snapshot') from None
    @app.post('/api/team/portable')
    def portable(d:PortableBackup):
        from .business import seal,sanity
        check(office and viewer.get(),'login')
        check(office.snap_lock.acquire(False),'analysis_busy')
        try:
            request_info.set(('backup.portable',None,None))
            with store.lock:
                with store.session(True):pass
                raw=store.conn.serialize()
            sanity(raw,office.team)
            return Response(seal(raw,d.password),media_type='application/octet-stream',
                            headers={'Content-Disposition':'attachment; filename="protected.klb"'})
        finally:office.snap_lock.release()
    @app.post('/api/team/login')
    def login(d:Identity,req:Request):
        shared=req.scope['scheme']=='https'
        if shared:check(not d.create and not d.activation and len(d.otp)==6 and d.otp.isdigit(),'login')
        if office and d.create:return office.activate(d.model_dump())
        if office:check(office.ready and d.team==office.team,'login')
        result=teams.login(**d.model_dump(exclude={'activation'}),shared=shared)
        if shared:result['identity']['device']=req.state.device18
        if d.create:
            from .scenarios import seed
            seed(teams.open[result['identity']['team']],'noc')
        return result
    @app.post('/api/team/logout')
    def logout(req:Request):
        with teams.lock:teams.sessions.pop(req.headers.get('x-workspace'),None)
        return {'ok':True}
    @app.post('/api/team/seed')
    def new_seed():
        return {'seed':factors.generate()}

    @app.post('/api/team/factor')
    def factor(d:Factor,req:Request):
        who=viewer.get()
        if office:check(d.seed and not who.get('mfa'),'mfa_policy')
        with teams.lock:
            key=req.headers.get('x-workspace')
            check(teams.get(key)==who,'session_expired')
            recovery=store.factor(who['name'],d.password,d.seed,d.otp)
            current=teams.sessions[key]
            teams.revoke(who['team'],who['name'])
            who.update(mfa=bool(recovery),recovered=False)
            if office:
                key=secrets.token_urlsafe(36)
                current[3]=secrets.token_hex(12)
            teams.sessions[key]=current
        return dict(recovery=recovery,token=key) if office else dict(recovery=recovery)

    @app.post('/api/team/role')
    def role(d:NewRole):
        with teams.lock:
            request_info.set(('role.'+d.role,None,d.name))
            with store.session(True) as db:
                check(db.execute("UPDATE member SET role=? WHERE name=? AND role!='admin' AND active=1",(d.role,d.name)).rowcount,'member')
            teams.revoke(viewer.get()['team'],d.name)
        return {'ok':True}

    @app.post('/api/team/password')
    def change_password(d:Password):
        who=viewer.get()
        with teams.lock:
            store.rotate(who['name'],d.current,d.password)
            teams.revoke(who['team'],who['name'])
        return {'ok':True}
    @app.get('/api/team/members')
    def members():
        with store.session() as db:
            return [dict(r) for r in db.execute('SELECT name,role,active,EXISTS(SELECT 1 FROM factor WHERE factor.name=member.name) AS mfa FROM member ORDER BY role,name')]
    @app.post('/api/team/add')
    def add_member(d:Member):
        request_info.set(('add.'+d.role,None,d.name))
        store.add(**d.model_dump())
        return {'ok':True}
    @app.post('/api/team/disable')
    def disable(d:Disable):
        request_info.set(('disable',None,d.name))
        with store.session(True) as db:
            check(db.execute("UPDATE member SET active=0 WHERE name=? AND active=1 AND role!='admin'",(d.name,)).rowcount,'member')
        teams.revoke(viewer.get()['team'],d.name)
        return {'ok':True}
    @app.get('/api/team/activity')
    def activity():
        with store.session() as db:
            return [dict(r) for r in db.execute('SELECT * FROM activity ORDER BY id DESC LIMIT 100')]
    @app.get('/api/team/audit')
    def audit():
        with store.session(True) as db:
            rows=[dict(r) for r in db.execute('SELECT id,actor,action,sid,eid,stamp FROM activity ORDER BY id')]
        return Response(json.dumps(dict(version=1,exported=now(),records=rows)).encode(),media_type='application/json',
            headers={'Content-Disposition':'attachment; filename="audit.json"'})

    @app.get('/api/team/backup')
    def backup():
        with store.lock:
            with store.session(True):pass
            return Response(store.path.read_bytes(),media_type='application/octet-stream',
                     headers={'Content-Disposition':'attachment; filename="team-backup.klo"'})
    @app.post('/api/{sid}/submit')
    def submit(sid:int,d:Submission):
        if viewer.get():d.author=viewer.get()['name']
        request_info.set(('submit',sid,d.eid))
        attest.submit(store,sid,**d.model_dump())
        return {'ok':True}
    @app.post('/api/{sid}/review')
    def approve(sid:int,d:Review):
        if viewer.get():d.reviewer=viewer.get()['name']
        attest.decide(store,sid,**d.model_dump(),web=True)
        return {'ok':True}
    @app.get('/api/{sid}/submissions')
    def submissions(sid:int):
        with store.session() as db:return attest.trail(db,sid)
    @app.get('/api/start')
    def start():
        return {'shifts':store.list(),'terms':TERMS,'identity':viewer.get()}
    @app.post('/api/demo/{name}')
    def demo(name:Literal['noc','soc','base','security','connector','triage']):
        from .scenarios import seed
        return {'id':seed(store,name)}
    def checked(fn):
        try:return fn()
        except Invalid:raise
        except (ValueError,TypeError,RecursionError,OverflowError,csv.Error,KeyError,AttributeError,IndexError):
            raise Invalid('format') from None

    from . import operations,exchange,workload,remediation,overrides,continuity
    from threading import BoundedSemaphore
    analysis_lock=BoundedSemaphore(1)
    @app.get('/api/fleet')
    def fleet():
        return network.preview(viewer.get())
    @app.post('/api/fleet/exercise')
    def drill(site:str=Query(min_length=2,max_length=14)):
        check(not office and network.lab and site in network.simulators,'role')
        proc=network.simulators[site]
        check(proc.poll() is None,'unavailable')
        proc.stdin.write(b'interrupt\n')
        proc.stdin.flush()
        return dict(seconds=15)
    @app.post('/api/fleet/control')
    def change_policy(d:PolicyChange):
        return network.policy(viewer.get(),d.site,d.version,d.mode)
    @app.get('/api/signals')
    def simulation():
        if office:
            runs=signals.recent(store)
            return dict(**signals.recent(store,runs[0]['id']),origin='vault') if runs else dict(origin='empty')
        if app.state.study is not None and not viewer.get():
            return dict(**app.state.study,origin='research')
        return dict(**signals.sample(),origin='sample')
    def inspect_logs(d):
        check(analysis_lock.acquire(False),'analysis_busy')
        try:
            return checked(lambda:signals.analyze(intake.decode(d.data),d.kind,d.year,d.threshold,d.minutes))
        finally:analysis_lock.release()
    @app.post('/api/signals/inspect')
    def validate_logs(d:SignalFile):
        return dict(**inspect_logs(d),origin='file')
    @app.post('/api/signals/register')
    def save_logs(d:SignalFile):
        who=viewer.get()
        check(who,'team_required')
        result=inspect_logs(d)
        check(d.digest==result['digest'],'conflict')
        request_info.set(('signals.save',None,d.digest[:16]))
        return signals.persist(store,result,who['name'],who['team'])
    @app.get('/api/signals/runs')
    def auth_runs():
        check(viewer.get(),'team_required')
        return signals.recent(store)
    @app.get('/api/signals/runs/{run}')
    def auth_report(run:int):
        check(viewer.get() and run>0,'team_required')
        return dict(**signals.recent(store,run),origin='vault')
    @app.post('/api/signals/decide')
    def classify(d:SignalDecision):
        who=viewer.get()
        check(who,'team_required')
        request_info.set(('signals.review',None,str(d.run)+'/'+d.alias))
        return signals.decide(store,d.run,d.alias,d.verdict,d.ref,who['name'])
    @app.get('/api/team/controls')
    def controls():
        return dict(enabled=True if office else store.sensitive_mfa())
    @app.post('/api/team/controls')
    def control(d:Control):
        request_info.set(('mfa.enforced' if d.enabled else 'mfa.optional',None,None))
        return store.secure(d.enabled)
    @app.get('/api/team/seal')
    def signed_log():
        check(viewer.get().get('mfa'),'otp_required')
        return continuity.seal(store)

    @app.get('/api/cases')
    def cases():
        if office:
            runs=remediation.ledger(store)
            return remediation.retrieve(store,runs[0]['id']) if runs else dict(empty=True)
        return remediation.inspect()
    def parse_cases(d):
        check(analysis_lock.acquire(False),'analysis_busy')
        try:return checked(lambda:remediation.inspect(intake.decode(d.data),intake.decode(d.feed) if d.feed is not None else None))
        finally:analysis_lock.release()
    @app.post('/api/cases/inspect')
    def examine(d:Cases):return parse_cases(d)
    @app.post('/api/cases/register')
    def register(d:Cases):
        who=viewer.get()
        check(who,'team_required')
        result=parse_cases(d)
        if office:check(not result['template'],'template')
        check(result['digest']==d.digest,'conflict')
        request_info.set(('cases.register',None,result['digest'][:16]))
        return remediation.register(store,result,who)
    @app.get('/api/cases/runs')
    def runs():
        check(viewer.get(),'team_required')
        return remediation.ledger(store)
    @app.get('/api/cases/runs/{run}')
    def retrieve(run:int):
        check(viewer.get(),'team_required')
        return remediation.retrieve(store,run)
    @app.post('/api/cases/decide')
    def decide(d:CaseDecision):
        who=viewer.get()
        check(who,'team_required')
        request_info.set(('cases.'+d.action,None,str(d.run)+'/'+d.ref))
        return remediation.decide(store,d.run,d.ref,d.action,who['name'])
    @app.post('/api/exceptions')
    def exception(d:Override):
        return overrides.save(store,actor=(viewer.get() or {}).get('name','demo'),**d.model_dump())

    @app.get('/api/tickets')
    def ticket_sample():
        return json.loads((Path(__file__).parent/'fixtures/workload.json').read_bytes())
    @app.post('/api/tickets/analyze')
    def ticket_replay(d:FileData):
        check(analysis_lock.acquire(False),'analysis_busy')
        try:return checked(lambda:workload.analyze(intake.decode(d.data)))
        finally:analysis_lock.release()

    @app.get('/api/{sid}/triage')
    def security(sid:int):
        return operations.assess(store,sid)
    @app.post('/api/{sid}/triage')
    def review_pair(sid:int,d:ReviewLink):
        user=viewer.get()
        request_info.set(('pair.'+d.decision,sid,d.left))
        return operations.adjudicate(store,sid,d.left,d.right,d.decision,user['name'] if user else 'demo')
    @app.get('/api/{sid}/rota')
    def roster(sid:int,delta:int=Query(0,ge=-10080,le=10080),live:bool=False,week:bool=False):
        with store.session() as db:
            info=store.info(db,sid)
            version,rows=operations.roster(db)
            if office and version==0:return dict(empty=True,version=0)
            revision,items=overrides.load(db)
        from datetime import datetime,timedelta,timezone
        from .inputs import instant
        at=datetime.now(timezone.utc) if live else instant(info['cutoff'])
        check(1902<=at.year<=9997,'schedule_time')
        point=(at+timedelta(minutes=delta)).isoformat()
        return dict(version=version,revision=revision,exceptions=items,week=overrides.week(rows,point,items) if week else [],
                    **operations.coverage(rows,point,items))
    @app.post('/api/rota')
    def save_roster(d:Roster):
        return operations.save_roster(store,d.sites,d.version)
    @app.get('/api/team/relay')
    def relay():
        return exchange.snapshot(store)
    @app.post('/api/team/station')
    def configure(d:Station):
        return exchange.init(store,d.site)
    @app.post('/api/team/trust')
    def trust(d:Peer):
        return exchange.trust(store,**d.model_dump())
    @app.post('/api/team/offer')
    def issue(d:Offer):
        request_info.set(('relay.issue',d.sid,d.peer))
        return exchange.issue(store,d.sid,d.peer,viewer.get()['name'])
    @app.post('/api/team/receive')
    def receive(d:FileData):
        return exchange.receive(store,d.data)
    @app.post('/api/team/confirm')
    def confirm(d:Ref):
        return exchange.accept(store,d.ref,viewer.get()['name'])
    @app.post('/api/team/repeat')
    def repeat(d:Ref):
        return exchange.repeat(store,d.ref)

    @app.get('/api/archive')
    def public_summary():
        return json.loads((Path(__file__).parent/'fixtures/trends.json').read_bytes())

    @app.post('/api/archive/analyze')
    def explore(d:FileData):
        return checked(lambda:archive.summarize(archive.history(intake.decode(d.data))))

    @app.post('/api/pilot')
    def pilot(d:FileData):
        return checked(lambda:intake.pilot(intake.decode(d.data)))

    @app.post('/api/archive/open')
    def frame(d:Frame):
        items,settings=checked(lambda:archive.snapshot(archive.history(intake.decode(d.data)),d.at))
        user=viewer.get()
        return {'id':store.ingest('Statuspage-ICT','import',items,settings,user['team'] if user else 'local')}

    def prepare(data):
        if office:check(not data.replay,'simulation')
        parts=[intake.decode(x) if x is not None else None for x in data.parts]
        if viewer.get():
            data.org=data.org.lower()
            check(data.org==viewer.get()['team'],'team_scope')
        if data.ticket_format=='capture':
            from .capture import unpack
            check(viewer.get() and parts[0] and all(x is None for x in parts[1:]),'capture_profile')
            return unpack(parts[0],data.org)
        if data.ticket_format=='jira':
            check(parts[1] and data.ticket_time,'jira_time')
            parts[1]=intake.jira(parts[1],data.scope,data.ticket_time,data.event_field,data.due_field)
        settings=data.model_dump(exclude={'parts','name','org','ticket_format','event_field','due_field'})
        return parts,settings

    @app.post('/api/import/inspect')
    def preview(data:Upload):
        def work():
            parts,settings=prepare(data)
            meta=analyze(*parts,**settings)
            return {k:meta[k] for k in ('coverage_reasons','total_ids','unique_ids','gate_blocks','eligible_for_review')}
        return checked(work)

    @app.post('/api/import')
    def upload(data:Upload):
        def work():
            parts,settings=prepare(data)
            return {'id':store.ingest(data.name,'import',parts,settings,data.org)}
        return checked(work)

    @app.get('/api/{sid}/items')
    def items(sid:int,state:Literal['','open','action','clear','verify','pending','gaps']='',q:str=Query('',max_length=128),offset:int=Query(0,ge=0)):
        return store.page(sid,state,q,offset)
    @app.get('/api/{sid}/item')
    def item(sid:int,eid:str,offset:int=Query(0,ge=0)):
        return store.detail(sid,eid,offset)
    @app.post('/api/{sid}/draft')
    def draft(sid:int,d:Draft):
        request_info.set(('draft',sid,d.eid))
        return store.draft(sid,**d.model_dump())
    @app.post('/api/{sid}/group')
    def group(sid:int,d:Group):
        request_info.set(('group',sid,d.eid))
        store.group(sid,d.eid,d.split)
        return {'ok':True}
    @app.post('/api/{sid}/save')
    def save(sid:int,d:Decision):
        request_info.set(('save',sid,d.eid))
        store.save(sid,d.eid,d.op,d.revision,d.model_dump(exclude={'eid','op','revision','draft_version'}),d.draft_version)
        return {'saved':True}
    @app.post('/api/{sid}/next')
    def next_shift(sid:int):
        return {'id':store.next(sid)}
    @app.post('/api/{sid}/assume')
    def assume(sid:int,d:Responsibility):
        if viewer.get():d.owner=viewer.get()['name']
        store.assume(sid,**d.model_dump())
        return {'saved':True}
    @app.get('/api/{sid}/brief')
    def brief(sid:int):
        return store.brief(sid)
    @app.post('/api/{sid}/accept')
    def accept(sid:int,d:Acceptance):
        store.accept(sid,viewer.get()['name'] if viewer.get() else d.owner)
        return {'saved':True}
    @app.post('/api/{sid}/reset')
    def reset(sid:int,d:Reset):
        name=store.reset(sid)
        return demo(name)
    @app.get('/api/{sid}/export/{fmt}')
    def export(sid:int,fmt:Literal['pdf','md'],lang:Literal['en','vi']='vi',private:bool=False):
        if viewer.get() and private and viewer.get()['role']!='admin':
            return JSONResponse({'error':'role'},403)
        request_info.set(('export.'+fmt+('.private' if private else '.redacted'),sid,None))
        with store.session(bool(viewer.get())) as db:
            info=store.info(db,sid)
            lines=report(db,info,lang=='en',private)
        data=pdf(lines,lang=='en') if fmt=='pdf' else markdown(lines)
        return Response(data,media_type='application/pdf' if fmt=='pdf' else 'text/markdown',
                        headers={'Content-Disposition':f'attachment; filename="Shift-{sid}-{lang}.{"private." if private else ""}{fmt}"'})
    app.mount('/',StaticFiles(directory=Path(__file__).parent/'static',html=True))
    return app

def launch():
    import uvicorn
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--no-browser',action='store_true')
    p.add_argument('--store',type=Path,default=Path.cwd()/'local'/'shifts.db')
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--fleet',type=Path)
    modes.add_argument('--lab-network',action='store_true')
    p.add_argument('--desk-tls',action='store_true')
    p.add_argument('--study',type=Path)
    p.add_argument('--business',type=Path)
    p.add_argument('--port',type=int,default=int(os.environ.get('KHIETLABS_PORT','0')))
    p.add_argument('--bind',default=os.environ.get('KHIETLABS_BIND','127.0.0.1'))
    p.add_argument('--public-host',default=os.environ.get('KHIETLABS_PUBLIC_HOST',''))
    opts=p.parse_args()
    if opts.business and (opts.study or opts.lab_network):p.error('business mode excludes exercises')
    if opts.study and not opts.lab_network:p.error('study requires the isolated exercise')
    opts.store.parent.mkdir(parents=True,exist_ok=True)
    bind_ip=opts.bind.strip()
    extra_hosts=tuple(x.strip() for x in opts.public_host.split(',') if x.strip())
    if bind_ip!='127.0.0.1' and not extra_hosts:
        p.error('--public-host (or KHIETLABS_PUBLIC_HOST) is required when binding outside 127.0.0.1')
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
        sock.bind((bind_ip,opts.port))
        actual_port=sock.getsockname()[1]
        host=(extra_hosts[0] if bind_ip=='0.0.0.0' and extra_hosts else f'{bind_ip}:{actual_port}')
        all_hosts=(f'127.0.0.1:{actual_port}',f'localhost:{actual_port}',*extra_hosts) if extra_hosts else ()
        office=None
        if opts.business:
            from .business import Office
            office=Office(opts.business,opts.store)
            office.lock_installation()
        app=make_app(opts.store,host,office,extra_hosts=all_hosts)
        network=app.state.network
        if office and (office.root/'link11').exists():
            from .linkkit import load
            check(not opts.fleet,'kit_conflict')
            config_path,passwords=load(office.root)
            network.configure(config_path,app.state.teams,passwords)
            del passwords
        elif opts.fleet:network.configure(opts.fleet,app.state.teams)
        shared=None
        if opts.desk_tls:
            from .shared17 import Listener
            shared=Listener(app,office)
        if office:network.recovery.start()
        if office:
            office.start()
            app.state.delivery.start()
            app.state.links16.start()
        if opts.lab_network:
            if opts.study:
                from .signals import analyze
                import hashlib
                source=opts.study.read_bytes()
                check(hashlib.sha256(source).hexdigest()=='296610a35773f58b7c295e5407fc5ccdf48beb3c544fc14a6309addf904a2712','study')
                app.state.study=analyze(source,'ssh')
            from .lab import exercise
            exercise(network,opts.store.parent)
        config=uvicorn.Config(app,host=bind_ip,port=actual_port,
                              access_log=False,log_level='error',proxy_headers=False,ws='none',limit_concurrency=24)
        server=uvicorn.Server(config)
        def ready():
            for _ in range(200):
                if server.started:
                    url='http://'+host
                    if office:
                        from .guard18 import health
                        app.state.meter19.probe=lambda:health(sock.getsockname()[1])
                        app.state.meter19.start()
                    dest=office.link_to(url) if office else url+('/#fleet' if opts.lab_network else '')
                    print(url,flush=True)
                    if not opts.no_browser:webbrowser.open(office.link.resolve().as_uri() if office else dest)
                    return
                time.sleep(.05)
        threading.Thread(target=ready,daemon=True).start()
        try:server.run(sockets=[sock])
        finally:
            if shared:shared.stop()
            if office:
                app.state.meter19.stop()
                app.state.links16.stop()
                app.state.delivery.stop()
            network.stop()
            if office:office.stop()
if __name__=='__main__':launch()
