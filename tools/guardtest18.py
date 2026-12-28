"""Verified TLS, latency and dropped link on loopback. Only controls disposable children started here."""
from soak18 import *
from shiftops import guard18
import socketserver,queue
from urllib import request

def wait(condition,timeout=25):
    limit=time.monotonic()+timeout
    while time.monotonic()<limit:
        if condition():return
        time.sleep(.1)
    raise RuntimeError('deadline')

def run(release):
    root,app,cmd,profiles,clients=prepare(800,release)
    serverport=clients[0].port
    down=threading.Event()
    class Relay(socketserver.BaseRequestHandler):
        def handle(self):
            if down.is_set():return
            try:
                with socket.create_connection(('127.0.0.1',serverport),timeout=4) as upstream:
                    def forward(a,b):
                        a.settimeout(.3)
                        while not down.is_set():
                            try:chunk=a.recv(65536)
                            except socket.timeout:continue
                            except OSError:break
                            if not chunk:break
                            time.sleep(.04)
                            try:b.sendall(chunk)
                            except OSError:break
                        try:b.shutdown(socket.SHUT_RDWR)
                        except OSError:pass
                    th=threading.Thread(target=forward,args=(upstream,self.request),daemon=True)
                    th.start()
                    forward(self.request,upstream)
                    th.join(1)
            except OSError:pass
    relay=socketserver.ThreadingTCPServer(('127.0.0.1',0),Relay)
    relay.daemon_threads=True
    threading.Thread(target=relay.serve_forever,daemon=True).start()
    stop=threading.Event()
    procs=[]
    def spawn(args,**opts):
        args[0]=cmd[0]
        child=subprocess.Popen(args,cwd=app,**opts)
        procs.append(child)
        return child
    grant=Path(cmd[cmd.index('--business')+1])
    def signal():
        try:return json.loads((root/'guard18.json').read_bytes())
        except FileNotFoundError:return {}
    worker=threading.Thread(target=guard18.run,args=(grant,root/'business.db',True,True,spawn,stop),daemon=True)
    worker.start()
    try:
        wait(lambda:signal().get('state')=='ready')
        a,b,c=clients
        a.port=relay.server_address[1]
        a.login(profiles[1])
        b.login(profiles[2])
        before=a.api('watch/query',{})['total']
        delayed=[]
        for _ in range(12):
            t=time.monotonic()
            assert a.api('watch/presence')['users']
            delayed.append(1000*(time.monotonic()-t))
        token=b.token
        b.token=a.token
        b.api('watch/query',{},401)
        b.token=token
        down.set()
        time.sleep(.6)
        try:a.api('watch/presence')
        except (OSError,http.client.HTTPException):pass
        else:raise AssertionError('link should be down')
        payload=dict(action='open',title='Sự cố thử trên WAN',severity='critical',site='LAB',note='Đối chiếu nhật ký')
        b.api('watch/action',payload)
        down.clear()
        assert a.api('watch/query',{})['total']==before+1
        a.api('watch/devices',status=403)
        localport=int((root/'MO-KHIETLABS.html').read_text(encoding='utf8').split('127.0.0.1:')[1].split('/')[0])
        def local(path,body=None,token=''):
            conn=http.client.HTTPConnection('127.0.0.1',localport,timeout=10)
            try:
                headers={'Origin':f'http://127.0.0.1:{localport}','X-Shift':'1','X-Workspace':token,'Content-Type':'application/json'}
                conn.request('POST' if body else 'GET','/api/'+path,json.dumps(body) if body else None,headers)
                resp=conn.getresponse()
                data=json.loads(resp.read())
                assert resp.status==200,(path,resp.status,data.get('error'))
                return data
            finally:conn.close()
        team,user,pwd,seed=profiles[0]
        admin=local('team/login',dict(team=team,name=user,password=pwd,otp=factors.code(base64.b32decode(seed),int(time.time())//30)))['token']
        assert len(local('watch/devices',token=admin)['devices'])==3
        local('watch/devices',dict(name='desk-01',revision=1,password=pwd),admin)
        a.api('watch/query',{},403)
        assert b.api('watch/query',{})['total']==before+1
        start=time.monotonic()
        procs[0].terminate()
        procs[0].wait(8)
        wait(lambda:signal().get('restarts')==1 and signal().get('state')=='ready')
        restore=round(time.monotonic()-start,3)
        assert signal()['pid']==procs[1].pid and guard18.health(localport)=='ready'
        a.disconnect()
        a.api('watch/presence',status=403)
        b.disconnect()
        b.api('watch/query',{},401)
        c.login(profiles[3])
        assert c.api('watch/query',{})['total']==before+1
        candidate=guard18.stage(grant,root)
        import sqlite3
        db=sqlite3.connect(':memory:')
        db.deserialize(teams.decode_database(candidate.read_bytes()))
        assert db.execute('SELECT count(*) FROM watch14').fetchone()[0]==before+1
        db.close()
        result=dict(signed=release,physical_hosts=1,loopback=True,delay_each_direction_ms=40,
            heartbeat_ms=metric(delayed),link_lost=True,other_writer_available=True,link_returned=True,
            session_bound_to_cert=True,device_revoked=True,revocation_survived_restart=True,old_token_refused=True,
            auto_restart_s=restore,same_port=True,confirmed_records=before+1,shadow_validated=True,ok=True)
        (e/('guard18-signed.json' if release else 'guard18.json')).write_text(json.dumps(result,indent=2))
        print(result)
    finally:
        stop.set()
        for c in clients:c.disconnect()
        relay.shutdown()
        relay.server_close()
        for child in procs:
            if child.poll() is None:child.terminate();child.wait(10)
        worker.join(6)
if __name__=='__main__':run('--release' in sys.argv)
