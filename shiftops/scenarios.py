"""Fixed, explicitly synthetic shifts. No external service is contacted."""
import json
from .demo import CONFIG,datasets,make_receipt
from .inputs import COLUMNS

def payload(scope,events,tickets,facts,at,src='monitor.lab',feed=True,adapter='zabbix'):
    cfg=dict(CONFIG,scope=scope,adapter=adapter,observed=at,ticket_time=at,replay=at,event_source=src)
    ev=json.dumps(dict(jsonrpc='2.0',result=[dict(eventid=k,r_eventid=v) for k,v in events]) if adapter=='zabbix'
                  else dict(incidents=[dict(id=k,status=v) for k,v in events])).encode()
    reg=(','.join(COLUMNS)+'\n'+''.join(','.join([scope,*r])+'\n' for r in tickets)).encode()
    ctx=json.dumps(dict(version=1,scope=scope,facts=facts)).encode() if facts is not None else None
    return [ev,reg if feed else None,make_receipt(ev,reg,adapter,cfg) if feed else None,ctx],cfg

def seed(store,name):
    if name=='noc':
        for n,stamp in enumerate(['05:30','13:30']):
            ids=['107']+(['121'] if n else [])
            ds=payload('lab',[(i,'0') for i in ids],[(i,'T'+i[1:],'open','desk-a','2026-12-14T14:20:00Z') for i in ids],
                  {'121':{'opened':'2026-12-14T13:20:00Z'}} if n else {},'2026-12-14T'+stamp+':00Z')
            store.ingest('NOC-'+str(n+1),name,*ds)
    if name=='triage':
        scope='triage'
        points=[('vpn',1,'device-1','a','ref1'),('sso',8,'device-1','a',None),
                ('vpn',10,'device-2','b','ref2'),('sso',13,'device-2','b','ref2'),
                ('vpn',15,'device-3','c','ref3'),('sso',17,'device-3','c','ref4'),
                ('vpn',21,'device-4','d',None),('vpn',23,'device-4','d',None)]
        facts={}
        for n,(service,minute,device,actor,trace) in enumerate(points):
            f=dict(kind='login',actor='lab-'+actor,device_ref=device,service=service,opened=f'2026-12-14T13:{minute:02d}:00Z')
            if trace:f['trace_ref']=trace
            facts['AUTH-'+str(n+10)]=f
        return store.ingest('SOC-LAB',name,*payload(scope,[(k,'investigating') for k in facts],
            [(k,'T-'+k,'open','desk-a','2026-12-14T15:30:00Z') for k in facts],facts,
            '2026-12-14T14:00:00Z',adapter='statuspage'))
    if name=='security':
        def at(h):return '2026-12-15T'+h+':00Z'
        ids=['AUTH-63','AUTH-64','AUTH-75']
        for i,cut in enumerate(['02:00','10:00','18:00']):
            current=ids[:i+1]
            events=[(k,'investigating') for k in current]
            tickets=[(k,'SEC-'+k[-2:],'open','ops-b' if i==2 else 'ops-a',at('17:55' if j==0 else '18:15')) for j,k in enumerate(current)]
            facts={k:dict(kind='login',service='vpn',actor='anon-a' if j<2 else 'anon-c',opened=at(['01:58','02:01','17:48'][j])) for j,k in enumerate(current)}
            if i==2:
                facts[ids[0]].update(accepted='ops-b',accepted_at=at('17:40'),assignments=[
                    dict(owner=who,at=at(t),applied=at(t)) for who,t in [('ops-a','01:59'),('ops-b','17:37')]])
            sid=store.ingest('SOC-'+str(i+1),name,*payload('soc',events,tickets,facts,at(cut),feed=i!=1,adapter='statuspage'))
        return sid
    if name=='connector':
        from .feed import exercise
        return exercise(store)[0]
    if name=='noc':
        parts,cfg=datasets(name)
        journal=json.loads(parts[3])
        meta={'106':('SGN-01','MPLS','high'),'117':('HAN-02','WAN','medium'),'121':('DAD-01','Metro-E','high'),
              '111':('SGN-02','Transit','medium'),'101':('HAN-01','Voice','high'),'102':('DAD-01','IP-Core','low')}
        for k,(site,service,impact) in meta.items():
            journal['facts'].setdefault(k,{}).update(site=site,service_name=service,impact=impact)
        parts[3]=json.dumps(journal).encode()
        return store.ingest(name,name,parts,cfg)
    return store.ingest(name,name,*datasets(name))
