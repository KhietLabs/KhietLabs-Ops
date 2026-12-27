"""A single-origin local service. Bind an ephemeral IPv4 loopback socket only."""
from pathlib import Path
import csv,os,socket,webbrowser,threading,time,base64,json
from typing import Literal
from fastapi import FastAPI,Request,Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel,ConfigDict,Field
from .inputs import Invalid,check,MAX_BYTES,parse_json
from .store import Store
from .demo import datasets
from .messages import TERMS
from .export import report,markdown,pdf

class Body(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
class Draft(Body):
    eid:str
    revision:int
    version:int
    values:dict[str,str]
class Group(Body):
    eid:str
    split:bool
class Upload(Body):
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

def make_app(path,host):
    store=Store(path)
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.state.store=store
    @app.middleware('http')
    async def local(req:Request,call_next):
        if req.headers.get('host')!=host or (req.headers.get('origin') not in (None,'http://'+host)):
            return JSONResponse({'error':'origin'},403)
        if req.method not in ('GET','HEAD'):
            if req.headers.get('origin')!='http://'+host or req.headers.get('x-shift')!='1':
                return JSONResponse({'error':'origin'},403)
            size=req.headers.get('content-length','')
            cap=90*1024*1024 if req.url.path=='/api/import' else 16384
            if not size.isdecimal() or len(size)>10 or int(size)>cap or req.headers.get('transfer-encoding'):
                return JSONResponse({'error':'file_size'},413)
            if req.headers.get('content-type')!='application/json':
                return JSONResponse({'error':'format'},415)
        response=await call_next(req)
        response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
             'Content-Security-Policy':"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; form-action 'none'",
             'Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin'})
        return response
    @app.exception_handler(Invalid)
    async def invalid(req,exc):
        return JSONResponse({'error':str(exc)},409 if str(exc) in ['conflict','locked'] else 422)
    @app.exception_handler(RequestValidationError)
    async def bad(req,exc):return JSONResponse({'error':'schema'},422)
    @app.exception_handler(Exception)
    async def internal(req,exc):return JSONResponse({'error':'storage'},500)
    @app.get('/api/start')
    def start():
        return {'shifts':store.list(),'terms':TERMS}
    @app.post('/api/demo/{name}')
    def demo(name:Literal['noc','soc','base','security','connector']):
        from .scenarios import seed
        return {'id':seed(store,name)}
    @app.post('/api/import')
    def upload(data:Upload):
        try:
            parts=[]
            for part in data.parts:
                if part is None:parts.append(None)
                else:
                    check(0<len(part)<=(MAX_BYTES+2)//3*4,'file_size')
                    binary=base64.b64decode(part,validate=True)
                    check(len(binary)<=MAX_BYTES,'file_size')
                    parts.append(binary)
            return {'id':store.ingest(data.name,'import',parts,data.model_dump(exclude={'parts','name','org'}),data.org)}
        except Invalid:raise
        except (ValueError,TypeError,RecursionError,OverflowError,csv.Error):raise Invalid('format') from None
    @app.get('/api/{sid}/items')
    def items(sid:int,state:Literal['','open','action','clear','verify','pending','gaps']='',q:str=Query('',max_length=128),offset:int=Query(0,ge=0)):
        return store.page(sid,state,q,offset)
    @app.get('/api/{sid}/item')
    def item(sid:int,eid:str,offset:int=Query(0,ge=0)):
        return store.detail(sid,eid,offset)
    @app.post('/api/{sid}/draft')
    def draft(sid:int,d:Draft):
        return store.draft(sid,**d.model_dump())
    @app.post('/api/{sid}/group')
    def group(sid:int,d:Group):
        store.group(sid,d.eid,d.split)
        return {'ok':True}
    @app.post('/api/{sid}/save')
    def save(sid:int,d:Decision):
        store.save(sid,d.eid,d.op,d.revision,d.model_dump(exclude={'eid','op','revision','draft_version'}),d.draft_version)
        return {'saved':True}
    @app.post('/api/{sid}/next')
    def next_shift(sid:int):
        return {'id':store.next(sid)}
    @app.post('/api/{sid}/assume')
    def assume(sid:int,d:Responsibility):
        store.assume(sid,**d.model_dump())
        return {'saved':True}
    @app.get('/api/{sid}/brief')
    def brief(sid:int):
        return store.brief(sid)
    @app.post('/api/{sid}/accept')
    def accept(sid:int,d:Acceptance):
        store.accept(sid,d.owner)
        return {'saved':True}
    @app.post('/api/{sid}/reset')
    def reset(sid:int,d:Reset):
        name=store.reset(sid)
        return demo(name)
    @app.get('/api/{sid}/export/{fmt}')
    def export(sid:int,fmt:Literal['pdf','md'],lang:Literal['en','vi']='vi',private:bool=False):
        with store.session() as db:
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
    opts=p.parse_args()
    opts.store.parent.mkdir(parents=True,exist_ok=True)
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1',0))
        host='127.0.0.1:'+str(sock.getsockname()[1])
        config=uvicorn.Config(make_app(opts.store,host),host='127.0.0.1',port=sock.getsockname()[1],
                              access_log=False,log_level='error',proxy_headers=False,ws='none',limit_concurrency=24)
        server=uvicorn.Server(config)
        def ready():
            for _ in range(200):
                if server.started:
                    print('http://'+host,flush=True)
                    if not opts.no_browser:webbrowser.open('http://'+host)
                    return
                time.sleep(.05)
        threading.Thread(target=ready,daemon=True).start()
        server.run(sockets=[sock])
if __name__=='__main__':launch()
