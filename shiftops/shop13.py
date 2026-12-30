"""Local payment enrollment. No merchant credential, address input or inbound network listener."""
import os,sys,threading,time,secrets,socket,subprocess,webbrowser,json
from pathlib import Path
from fastapi import FastAPI,Request
from fastapi.responses import JSONResponse,HTMLResponse
import uvicorn
from .inputs import Invalid,check
from .online13 import Enrollment,grant

def app_for(customer,host,token):
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.state.wake=threading.Event()
    app.state.stop=threading.Event()
    app.state.issue=''
    app.state.done=False
    app.state.ready=False
    html=Path(__file__).with_name('shop13.html').read_text('utf8')
    for ext in ('css','js'):
        asset=Path(__file__).with_name('trial23.'+ext)
        if not asset.exists():asset=Path(__file__).parent.parent/'cloud'/asset.name
        html=html.replace('<!--trial'+ext+'-->',asset.read_text('utf8').replace('</script',r'<\/script'))
    @app.middleware('http')
    async def local(req:Request,call_next):
        if req.headers.get('host')!=host or req.headers.get('origin') not in (None,'http://'+host):
            return JSONResponse({},403)
        if req.url.path!='/' and not secrets.compare_digest(req.headers.get('x-enrollment','').encode(),token.encode()):
            return JSONResponse({},401)
        if req.method=='POST' and (req.headers.get('origin')!='http://'+host or req.headers.get('content-length')!='0' or req.headers.get('transfer-encoding')):
            return JSONResponse({},403)
        r=await call_next(req)
        r.headers.update({'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff',
            'Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"})
        return r
    @app.get('/')
    def page():return HTMLResponse(html)
    @app.get('/status')
    def status():return dict(customer.status(),issue=app.state.issue)
    @app.get('/links')
    def links():return dict(origin=customer.p['origin'])
    @app.post('/create')
    def create(req:Request):
        if not customer.state['accepted'] and time.time()>=customer.p['until']-3600:
            return JSONResponse({'error':'expired'},409)
        if req.headers.get('x-agreement')!='ops19-v1':return JSONResponse({'error':'agreement'},400)
        app.state.ready=True
        app.state.wake.set()
        return {'ok':True}
    @app.post('/reset-closed')
    def reset_closed():
        app.state.ready=False
        try:customer.retry_closed()
        except Invalid:return JSONResponse({'error':'closed'},409)
        app.state.issue=''
        return {'ok':True}
    @app.post('/refresh')
    def refresh():
        app.state.wake.set()
        return {'ok':True}
    def sync():
        delay=0
        while not app.state.stop.is_set():
            app.state.wake.wait(delay)
            app.state.wake.clear()
            if app.state.stop.is_set():break
            try:
                create=app.state.ready
                app.state.ready=False
                state=customer.tick(create=create)
                app.state.issue=''
                if state['status']=='active':
                    app.state.done=True
                    return
                delay=15 if state['status'] not in ('new','review','closed') else 90
            except Exception as e:
                app.state.issue=str(e) if isinstance(e,Invalid) else 'offline'
                delay=min(120,max(15,delay*2))
            if app.state.stop.wait(1):return
    app.state.worker=threading.Thread(target=sync,daemon=True)
    return app

def enroll(folder,customer,show,stop=None):
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1',0))
        host='127.0.0.1:'+str(sock.getsockname()[1])
        token=secrets.token_hex(24)
        app=app_for(customer,host,token)
        server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',log_level='error',access_log=False,ws='none',proxy_headers=False,limit_concurrency=12))
        def ready():
            while not app.state.stop.wait(.05):
                if server.started:break
            if app.state.stop.is_set():return
            link=folder/'MUA-KHIETLABS.html'
            link.write_text('<meta name="referrer" content="no-referrer"><meta http-equiv="refresh" content="0;url=http://'+host+'/#'+token+'">','utf8')
            print('http://'+host,flush=True)
            if show:webbrowser.open(link.resolve().as_uri())
            while not app.state.stop.wait(.4):
                if stop and stop.is_set():
                    server.should_exit=True
                    return
                if app.state.done:
                    if not app.state.stop.wait(4):server.should_exit=True
                    return
        app.state.worker.start()
        threading.Thread(target=ready,daemon=True).start()
        try:server.run(sockets=[sock])
        finally:
            app.state.stop.set()
            app.state.wake.set()
            app.state.worker.join(20)
    return app.state.done

def main():
    import msvcrt
    packaged=os.environ.pop('KH_STORE_LOCAL',None) if '--host23' in sys.argv else None
    folder=Path(packaged) if packaged else Path('local')
    if packaged:
        packages=Path(os.environ['LOCALAPPDATA'])/'Packages'
        check(folder.is_absolute() and folder.parent.name=='LocalState' and folder.name=='KhietLabs'
              and folder.resolve().parent.parent.parent==packages.resolve(),'store_path')
    folder.mkdir(parents=True,exist_ok=True)
    show='--no-browser' not in sys.argv
    stop=None
    if '--host23' in sys.argv:
        stop=threading.Event()
        start=time.time_ns()
        def monitor():
            request=folder/f'stop-{os.getpid()}.flag'
            while not stop.wait(.35):
                try:
                    if request.stat().st_mtime_ns>=start:
                        stop.set()
                        return
                except OSError:pass
        threading.Thread(target=monitor,daemon=True).start()
    with (folder/'purchase.lck').open('a+b') as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        profile=json.loads(Path('store.json').read_bytes())
        customer=Enrollment(folder,profile)
        if not customer.state['receipt']:
            if not enroll(folder,customer,show,stop) or (stop and stop.is_set()):return
        elif not customer.state['ack']:
            threading.Thread(target=customer.ack,daemon=True).start()
        grant(customer.path)
        from .guard18 import run
        run(customer.path,folder/'business.db','--desk-tls' in sys.argv,not show,stop=stop)
if __name__=='__main__':
    try:main()
    except Exception:sys.exit('Không thể mở KhietLabs. Kiểm tra gói đã ký, quyền Windows hoặc phiên đang chạy. Không thanh toán lại.')
