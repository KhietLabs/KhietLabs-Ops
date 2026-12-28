"""Timed local workload. No outside sockets or real users. Test one short round before a sustained run."""
from pathlib import Path
import os,time,sys,json,math,socket,ssl,secrets,base64,subprocess,threading,http.client,ctypes,collections
from contextlib import contextmanager
from cryptography.hazmat.primitives.serialization import pkcs12,Encoding,PrivateFormat,BestAvailableEncryption
from shiftops import business,teams,pair17,factors,watch14
from host13 import HOME
e=Path(os.environ['SR_EVIDENCE'])
s=Path(os.environ['SR_LAB'])
p=Path(os.environ['SR_PROJECT'])

def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        return sock.getsockname()[1]

class Client:
    def __init__(self,root,i,pwd,tlsport):
        folder=root/'shared17'
        key,cert,_=pkcs12.load_key_and_certificates((folder/f'desk-{i:02}.p12').read_bytes(),pwd.encode())
        pem=root/f'test-{i}.pem'
        pem.write_bytes(cert.public_bytes(Encoding.PEM)+key.private_bytes(Encoding.PEM,PrivateFormat.PKCS8,BestAvailableEncryption(pwd.encode())))
        self.ctx=ssl.create_default_context(cafile=str(folder/'clients.crt'))
        self.ctx.load_cert_chain(pem,password=pwd)
        self.port=tlsport
        self.authority=tlsport
        self.token=''
        self.conn=None
    def disconnect(self):
        if self.conn:self.conn.close()
        self.conn=None
    def api(self,route,body=None,status=200):
        if self.conn is None:self.conn=http.client.HTTPSConnection('127.0.0.1',self.port,context=self.ctx,timeout=10)
        headers={'Host':'127.0.0.1:'+str(self.authority),'Origin':'https://127.0.0.1:'+str(self.authority),'x-shift':'1','Content-Type':'application/json'}
        if self.token:headers['x-workspace']=self.token
        try:
            self.conn.request('GET' if body is None else 'POST','/api/'+route,None if body is None else json.dumps(body),headers)
            r=self.conn.getresponse()
            data=json.loads(r.read())
            if status!=r.status:raise ValueError((route,r.status,data.get('error')))
            return data
        except BaseException:
            self.disconnect()
            raise
    def login(self,profile):
        team,user,pwd,seed=profile
        otp=factors.code(base64.b32decode(seed),int(time.time())//30)
        result=self.api('team/login',dict(team=team,name=user,password=pwd,otp=otp))
        self.token=result['token']
        assert result['identity']['shared'] and result['identity']['device']

def prepare(count=10000,release=False):
    root=s/('run18-'+secrets.token_hex(9))
    root.mkdir()
    app=HOME/'release/windows/KhietLabs Shift Review' if release else p
    grant=app/'organization.json' if release else HOME/'internal/internal.json'
    store=root/'business.db'
    office=business.Office(grant,store)
    group=teams.Teams(store,office)
    office.attach(group)
    profiles=[(office.team,u,secrets.token_urlsafe(24),factors.generate()) for u in ('director','station-a','station-b','station-c')]
    office.activate(dict(team=office.team,name=profiles[0][1],password=profiles[0][2],activation=office.code,create=True))
    vault=group.open[office.team]
    for i,(_,user,pwd,seed) in enumerate(profiles):
        if i:vault.add(user,'operator',pwd)
        vault.factor(user,pwd,seed,factors.code(base64.b32decode(seed),int(time.time())//30-1))
    with vault.session(True) as db:
        watch14.schema(db)
        for i in range(count):
            ts=int(time.time())-i%2000
            watch14.ingest(db,dict(id='lab-'+str(i),source='zabbix',site='HN',severity='major',trigger=str(1+i//10),
               title='Tuyến truyền số liệu '+str(i//10),start=ts,updated=ts,status='investigating',ref=str(1+i),services=['HN'],url=''))
    vault.close()
    tlsport=port()
    passphrases=[secrets.token_urlsafe(24) for _ in range(3)]
    pair17.provision(root/'shared17','127.0.0.1',tlsport,passphrases)
    clients=[Client(root,i+1,x,tlsport) for i,x in enumerate(passphrases)]
    cmd=[str(app/'runtime/python.exe') if release else sys.executable,'-B','-m','shiftops.server','--no-browser','--business',str(grant),'--desk-tls','--store',str(store)]
    return root,app,cmd,profiles,clients

def launch(cmd,app):
    proc=subprocess.Popen(cmd,cwd=app,stdout=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    url=proc.stdout.readline().decode().strip()
    if not url.startswith('http://127.0.0.1:'):
        if proc.poll() is None:proc.terminate()
        raise RuntimeError('startup')
    return proc,url

def ram(proc):
    class Memory(ctypes.Structure):
        _fields_=[('cb',ctypes.c_ulong),('faults',ctypes.c_ulong),('peak',ctypes.c_size_t),('rss',ctypes.c_size_t),('rest',ctypes.c_size_t*8)]
    v=Memory()
    v.cb=ctypes.sizeof(v)
    if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(proc._handle)),ctypes.byref(v),v.cb):
        return round(v.rss/1048576,1)

def metric(ns):
    vals=sorted(ns)
    return dict(n=len(vals),**{q:round(vals[math.ceil(len(vals)*f)-1],2) for q,f in [('p50',.5),('p95',.95),('p99',.99),('max',1)]}) if vals else dict(n=0)

def run(duration,release=False,dense=False):
    assert 1<=duration<=86400
    frequency=4 if dense else 1
    root,app,cmd,profiles,clients=prepare(release=release)
    proc,url=launch(cmd,app)
    report=dict(seconds_requested=duration,initial=10000,clients=3,tls=True,synthetic=True,signed=release,windows=[])
    report.update(target_rps=frequency*3,write_every_s=5,timer='perf_counter',reauth=0)
    ticks=collections.defaultdict(list)
    errors=collections.Counter()
    mutex=threading.Lock()
    try:
        for c,pr in zip(clients,profiles[1:]):c.login(pr)
        assert clients[0].api('watch/query',{})['total']==10000
        start=time.monotonic()
        def work(i,c):
            seq=0
            refresh=1200
            while (elapsed:=time.monotonic()-start)<duration:
                kind='open' if i==0 and seq%(5*frequency)==0 else 'presence' if seq%4==1 else 'query'
                before=time.perf_counter()
                try:
                    if elapsed>=refresh:
                        c.api('team/logout',{})
                        c.token=''
                        c.login(profiles[i+1])
                        refresh=elapsed+1200
                        with mutex:report['reauth']+=1
                    if kind=='open':c.api('watch/action',dict(action='open',title='Kiểm tra ca '+str(seq),note='Synthetic workload',site='DNG',severity='major'))
                    elif kind=='presence':c.api('watch/presence')
                    else:assert len(c.api('watch/query',dict(page=1+seq%20))['rows'])==40
                    with mutex:ticks[kind].append((elapsed,1000*(time.perf_counter()-before)))
                except Exception as ex:
                    with mutex:errors[kind+'_'+type(ex).__name__]+=1
                seq+=1
                time.sleep(max(0,min(duration-(time.monotonic()-start),start+seq/frequency-time.monotonic())))
        threads=[threading.Thread(target=work,args=(i,c)) for i,c in enumerate(clients)]
        for th in threads:th.start()
        while any(t.is_alive() for t in threads):
            for th in threads:th.join(timeout=1)
            sec=round(time.monotonic()-start)
            if not report['windows'] or sec-report['windows'][-1]['s']>=30:
                with mutex:
                    report['windows'].append(dict(s=sec,rss_mib=ram(proc),queries=metric([v for x,v in ticks['query'] if x>sec-30]),writes=len(ticks['open']),failures=sum(errors.values())))
                (e/('progress18-'+str(duration)+'s.json')).write_text(json.dumps(report,indent=2))
        elapsed=time.monotonic()-start
        final=clients[2].api('watch/query',{})['total']
        report.update(elapsed_s=round(elapsed,2),ms={k:metric([v for _,v in items]) for k,items in ticks.items()},
                      errors=dict(errors),final=final,ok=not errors and final==10000+len(ticks['open']) and elapsed>=duration and len(ticks['open'])>=duration//5 and sum(map(len,ticks.values()))>=duration*frequency*3*.98)
        output=e/('soak18-'+str(duration)+'s.json')
        output.write_text(json.dumps(report,indent=2))
        print(report['ms'],report['ok'])
        assert report['ok']
    finally:
        for c in clients:c.disconnect()
        if proc.poll() is None:proc.terminate();proc.wait(15)

if __name__=='__main__':run(int(sys.argv[1]),'--release' in sys.argv,'--dense' in sys.argv)
