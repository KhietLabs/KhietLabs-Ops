"""Bounded lab-only latency and timeout exercise with actual TLS connections on loopback."""
from pathlib import Path
import json,os,sys,time,secrets
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shiftops import wan,lab,fleet

s=Path(os.environ['SR_LAB'])
e=Path(os.environ['SR_EVIDENCE'])
root=s/('delay-'+secrets.token_hex(12))
passwords=lab.provision(root,['TYO','standby','SYNC'])
def channel(n):return lab.channel(root,n,passwords[n])
def pin(n):return fleet.fingerprint(root/(n+'.crt'))
class Paused(fleet.Hub):
    delay=0
    def pulse(self,peer,body):
        time.sleep(self.delay)
        return super().pulse(peer,body)

peers={'TYO':pin('TYO')}
primary=Paused(None,peers,3)
reserve=fleet.Hub(None,peers,3)
wan.Replica(reserve,pin('SYNC'))
a=fleet.Listener(primary,('127.0.0.1',0),channel('hub'))
b=fleet.Listener(reserve,('127.0.0.1',0),channel('standby'))
main=(*a.server_address,pin('hub'))
spare=(*b.server_address,pin('standby'))
mirror=wan.Mirror(primary,spare,channel('SYNC'))
agent=fleet.Agent('TYO',*a.server_address,channel('TYO'),3)
agent.routes=wan.Routes(main,spare,.45)
counts=dict.fromkeys(fleet.COUNT,0)
try:
    mirror.push()
    samples={}
    for delay in [0,50,120,220]:
        primary.delay=delay/1000
        for i in range(8):
            assert agent.sync(counts)
        series=agent.snapshot()['wan']['series'][-8:]
        assert min(series)>=delay-3
        samples[str(delay)]=series
    primary.delay=.85
    mirror.push()
    assert agent.sync(counts)
    assert agent.routes.path=='standby' and agent.routes.misses==1
    fail=agent.snapshot()['wan']['ms']
    primary.delay=0
    assert agent.sync(counts)
    assert agent.routes.path=='primary'
    result=dict(transport='mTLS loopback, simulated response delays',ms_by_delay=samples,real_wan=False,
                timeout_ms=450,delayed_primary_ms=850,failover_ms=fail,route=agent.snapshot()['wan'])
    (e/'latency10.json').write_text(json.dumps(result,indent=2))
    print('round trips',result['route']['reports'],'timeout + standby response',fail,'ms')
finally:
    a.stop()
    b.stop()
