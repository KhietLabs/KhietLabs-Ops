"""Optional mTLS listener for enrolled watch operators. Administrative endpoints remain local."""
from pathlib import Path
import ipaddress,json,socket,ssl,threading,time
from .inputs import check

READ={'/api/watch/forecast','/api/watch/closeout','/api/watch/brief','/','/index.html','/deployment','/api/office','/api/watch/presence',
      '/api/watch/history','/api/watch/clusters','/api/watch/performance','/api/watch/links'}
WRITE={'/api/watch/brief','/api/team/login','/api/team/logout','/api/watch/query','/api/watch/action','/api/watch/group-claim','/api/watch/handoff'}
NETS=tuple(ipaddress.ip_network(x) for x in ('127.0.0.0/8','10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))

def permitted(method,path):
    if method=='GET':
        return path in READ or (path.startswith('/assets/') and '/' not in path[8:] and '..' not in path)
    return method=='POST' and path in WRITE

def address(data):
    ip=ipaddress.IPv4Address(data['bind'])
    port=data['port']
    check(any(ip in subnet for subnet in NETS) and type(port) is int and 1024<=port<=65535,'private_bind')
    return str(ip),port

class Listener:
    def __init__(self,app,office):
        import uvicorn
        from .teams import protect
        check(office and office.ready and not office.expired(),'setup')
        root=office.root/'shared17'
        check(root.resolve().parent==office.root.resolve() and not root.is_symlink(),'private_bind')
        def file(name):
            path=root/name
            check(path.is_file() and not path.is_symlink() and path.resolve().parent==root.resolve(),'private_bind')
            return str(path)
        host,port=address(json.loads(Path(file('address.json')).read_text(encoding='utf-8-sig')))
        from .devices18 import protocol,Registry
        app.state.devices18=Registry(root)
        opts=uvicorn.Config(app,http=protocol(),timeout_keep_alive=10,host=host,port=port,proxy_headers=False,access_log=False,
            lifespan='off',ws='none',log_level='error',limit_concurrency=24,
            ssl_certfile=file('server.crt'),ssl_keyfile=file('server.pem'),
            ssl_keyfile_password=protect(Path(file('access.klo')).read_bytes(),True).decode('ascii'),
            ssl_ca_certs=file('clients.crt'),ssl_cert_reqs=ssl.CERT_REQUIRED)
        opts.load()
        opts.ssl.minimum_version=ssl.TLSVersion.TLSv1_3
        opts.ssl.num_tickets=0
        app.state.tls_host=f'{host}:{port}'
        self.server=uvicorn.Server(opts)
        self.thread=threading.Thread(target=self.server.run,name='watch-mtls',daemon=True)
        self.thread.start()
        for _ in range(100):
            if self.server.started:return
            if not self.thread.is_alive():break
            time.sleep(.05)
        self.stop()
        raise RuntimeError('Unable to start watch mTLS endpoint')

    def stop(self):
        self.server.should_exit=True
        self.thread.join(8)
