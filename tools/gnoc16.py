"""Three independent site processes over mTLS with disposable test sources on loopback."""
import os,json,sys,subprocess,time,secrets,tempfile,concurrent.futures
from pathlib import Path
from shiftops import reader16,lab,fleet

def station():
    cfg=json.loads(sys.stdin.buffer.readline())
    name=cfg['name']
    ctx=lab.channel(Path(cfg['root']),name,cfg['password'])
    agent=fleet.Agent(name,'127.0.0.1',cfg['port'],ctx,2)
    counts=dict.fromkeys(fleet.COUNT,0)
    live=cfg.get('profile')
    if live:
        host=reader16.endpoint(live['kind'],live['url'])[0]
        assert host=='127.0.0.1' and live['site']==name
    rows=reader16.read(live)[0] if live else []
    print(json.dumps(dict(ready=True,received=len(rows))),flush=True)
    for cmd in sys.stdin:
        if cmd.strip()=='state':result=agent.snapshot()
        else:
            if agent.desk:
                n=len(rows)
                counts.update(opened=n,unowned=n,late=0,sources=int(bool(live)),impaired=0)
            agent.sync(counts,True)
            result=agent.snapshot()
        print(json.dumps(dict(mode=result['mode'],health=result['health'],version=result['version'])),flush=True)

def run(root,profiles):
    names=['HN','DNG','HCM']
    keys=lab.provision(root,names)
    hub=fleet.Hub(None,{n:fleet.fingerprint(root/(n+'.crt')) for n in names},interval=2,lab=True)
    listener=fleet.Listener(hub,('127.0.0.1',0),lab.channel(root,'hub',keys['hub']))
    procs={}
    stages=[]
    def send(n,cmd='beat'):
        p=procs[n]
        p.stdin.write((cmd+'\n').encode())
        p.stdin.flush()
        return json.loads(p.stdout.readline())
    def stage(label):
        state={x['site']:x for x in hub.snapshot()['sites']}
        data={n:dict(health=x['health'],policy=x['mode'],confirmed=x['applied']==x['version'],opened=x['counts']['opened']) for n,x in state.items()}
        stages.append(dict(stage=label,stations=data))
        print(label,[(n,x['health'],x['opened']) for n,x in data.items()],flush=True)
        return data
    try:
        for n in names:
            p=procs[n]=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'--station'],stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            cfg=dict(name=n,root=str(root.resolve()),port=listener.server_port,password=keys[n],profile=profiles.get(n))
            p.stdin.write((json.dumps(cfg)+'\n').encode())
            p.stdin.flush()
        initial={n:json.loads(p.stdout.readline())['received'] for n,p in procs.items()}
        for _ in range(2):
            for n in names:send(n)
        a=stage('connected')
        assert all(x['health']=='online' and x['confirmed'] and x['opened']==initial[n] for n,x in a.items())
        hub.control('DNG',1,'readonly','lab')
        assert send('DNG')['mode']=='readonly'
        send('DNG')
        assert stage('policy')['DNG']['confirmed']
        send('HCM')
        t=time.monotonic()
        for seconds in [1.5,3,4.4,6.5]:
            time.sleep(max(0,t+seconds-time.monotonic()))
            for n in ['HN','DNG']:send(n)
            if seconds==4.4:assert stage('delayed')['HCM']['health']=='late'
        lost=stage('interrupted')
        assert lost['HCM']['health']=='offline' and all(lost[n]['health']=='online' for n in ('HN','DNG'))
        assert send('HCM','state')['mode']=='readonly'
        hub.control('DNG',2,'mfa','lab')
        for n in names:send(n);send(n)
        assert all(x['health']=='online' and x['confirmed'] and x['policy']=='mfa' for x in stage('restored').values())
        return dict(ok=True,loopback=True,wan=False,processes=len({p.pid for p in procs.values()}),tls='1.3',synthetic=True,
                    actual_apis=bool(profiles),interval_s=2,expired_readonly=True,stages=stages)
    finally:
        for p in procs.values():
            p.stdin.close()
            try:p.wait(6)
            except subprocess.TimeoutExpired:p.terminate();p.wait(5)
        listener.stop()

if __name__=='__main__':
    if '--station' in sys.argv:station()
    else:
        target=Path(os.environ['SR_LAB'])
        data=json.loads((target/'lab'/'qa-private.json').read_text()) if '--lab' in sys.argv else []
        report=run(target/('gnoc-'+secrets.token_hex(6)),{x['site']:x for x in data})
        (Path(os.environ['SR_EVIDENCE'])/('gnoc16.json' if data else 'loopback16.json')).write_text(json.dumps(report,indent=2))
        print('OK')
