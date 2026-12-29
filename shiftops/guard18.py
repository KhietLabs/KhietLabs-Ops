"""Single-host, single-writer process supervision. Never takes ownership of a remote primary."""
import argparse,json,os,secrets,socket,subprocess,sys,time,webbrowser,http.client
from pathlib import Path
from .business import Office,entitlement,restore
from .continuity11 import atomic
from .inputs import check

def available():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        return s.getsockname()[1]

def health(port):
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
    try:
        conn.request('GET','/healthz')
        resp=conn.getresponse()
        return json.loads(resp.read(2048))['state']
    except Exception:return 'unknown'
    finally:conn.close()

def run(grant,store,tls=False,silent=False,spawn=subprocess.Popen,stop=None):
    import msvcrt
    root=store.parent
    root.mkdir(exist_ok=True,parents=True)
    with (root/'supervisor18.lock').open('a+b') as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        profile=Office(grant,store)
        required=root/'initialized18'
        def assert_initialized():
            if profile.path.exists() and not required.exists():atomic(required,b'initialized')
            check(not required.exists() or profile.path.exists(),'missing_vault')
        assert_initialized()
        bind=available()
        recent=[]
        count=0
        while True:
            assert_initialized()
            args=[sys.executable,'-B','-m','shiftops.server','--no-browser','--port',str(bind),
                  '--business',str(grant),'--store',str(store)]
            if tls:args.append('--desk-tls')
            child=spawn(args,stdout=subprocess.PIPE,env=dict(os.environ,KL_GUARD18=str(os.getpid())))
            try:
                first=child.stdout.readline().decode().strip()
                if first!='http://127.0.0.1:'+str(bind):
                    raise RuntimeError('Server startup failed. Check installation, vault and address.')
                def signal(state):
                    try:
                        atomic(root/'guard18.json',json.dumps(dict(state=state,restarts=count,pid=child.pid,
                             checked=int(time.time()),desk=tls)).encode())
                    except OSError:
                        print('Không ghi được trạng thái giám sát.',file=sys.stderr,flush=True)
                assert_initialized()
                signal(health(bind))
                if stop is None:print(first,flush=True)
                if not silent and count==0:webbrowser.open((root/'MO-KHIETLABS.html').resolve().as_uri())
                while child.poll() is None and not (stop and stop.is_set()):
                    try:child.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        assert_initialized()
                        signal(health(bind))
                if child.returncode==0 or (stop and stop.is_set()):return
                signal('restarting')
                now=time.monotonic()
                recent=[x for x in recent if now-x<120]
                if len(recent)>=3:
                    signal('blocked')
                    raise RuntimeError('Too many restarts. Inspect host before resuming.')
                recent.append(now)
                time.sleep(2**(len(recent)-1))
                count+=1
            finally:
                if child.poll() is None:
                    child.terminate()
                    child.wait(timeout=12)
                child.stdout.close()

def public(office):
    if not os.environ.get('KL_GUARD18'):return dict(enabled=False)
    try:
        content=json.loads((office.root/'guard18.json').read_bytes())
        if content['pid']!=os.getpid():return dict(enabled=False)
        return dict(enabled=True,**{k:content[k] for k in ('restarts','checked','state','desk')})
    except (KeyError,ValueError,OSError):return dict(enabled=False)

def stage(grant,root,phrase=None,remote=False):
    """Restore only into a new, isolated folder, without routing or starting the candidate."""
    office=Office(grant,root/'business.db')
    if remote:
        files=sorted((root/'recovery-inbox').glob('*.klb'))
        check(files and phrase,'no_backup')
        source=files[-1]
        check(source.stat().st_size<=64*1024**2,'backup_size')
        import hashlib
        check(source.stem.endswith(hashlib.sha256(source.read_bytes()).hexdigest()),'snapshot')
    else:
        source=root/'replica18'/'last.klo'
        check(source.is_file(),'no_backup')
    target=root/'restore18'/('candidate-'+str(time.time_ns()))
    return restore(source,target,entitlement(grant),phrase if remote else None)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--business',type=Path,required=True)
    parser.add_argument('--store',type=Path,required=True)
    parser.add_argument('--desk-tls',action='store_true')
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--stage',choices=['local','remote'])
    args=parser.parse_args()
    if args.stage:
        import getpass
        password=getpass.getpass('Mật khẩu bản sao tại trung tâm dự phòng > ') if args.stage=='remote' else None
        path=stage(args.business,args.store.parent,password,args.stage=='remote')
        print('Đã kiểm tra kho độc lập. Chưa chuyển quyền ghi.',path.parent.parent)
    else:run(args.business,args.store,args.desk_tls,args.no_browser)

if __name__=='__main__':main()
