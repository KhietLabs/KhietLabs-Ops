"""Pinned transport for the control plane and opt-in encrypted backups."""
from __future__ import annotations

import hashlib
import ipaddress
import math
import re
import secrets
import ssl
import threading
import time
from http.client import HTTPSConnection
from .inputs import check, parse_json, Invalid
from .store import dump


def pin(value):
    check(isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value),'cert_pin')
    return value


def endpoint(cfg):
    host,port=cfg['host'],cfg['port']
    addr=ipaddress.ip_address(host)
    check(addr.version==4 and str(addr)==host and any(addr in ipaddress.ip_network(cidr) for cidr in
          ('127.0.0.0/8','10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','100.64.0.0/10')),'route')
    check(type(port) is int and 1<=port<=65535,'port')
    return host,port,pin(cfg['pin'])


def exchange(route,context,path,body,timeout,headers=None):
    host,port,expected=route
    conn=HTTPSConnection(host,port,context=context,timeout=timeout)
    try:
        conn.connect()
        if expected:
            actual=hashlib.sha256(conn.sock.getpeercert(True)).hexdigest()
            check(secrets.compare_digest(actual,expected),'server_pin')
        if headers:conn.request('POST',path,body,headers)
        else:conn.request('POST',path,dump(body).encode(),{'Content-Type':'application/json'})
        reply=conn.getresponse()
        check(reply.status==200,'rejected')
        data=reply.read(4097)
        check(len(data)<=4096,'reply_size')
        value=parse_json(data.decode())
        check(type(value) is dict,'invalid_reply')
        return value
    finally:
        conn.close()


class Routes:
    """Only transport loss permits fallback. Authentication failures latch until primary recovery."""
    def __init__(self,main,reserve=None,timeout=4):
        self.main,self.reserve=main,reserve
        check(type(timeout) in (float,int) and .25<=timeout<=8,'timeout')
        self.timeout=timeout
        self.path=None
        self.switches=self.misses=self.failures=0
        self.series=[]
        self.allowed=False
        self.started=time.time()
        self.reports=0
        self.monitor=False
        self.reason=''

    def request(self,agent,body):
        start=time.monotonic()
        tick=time.perf_counter()
        path='primary'
        try:
            try:
                data=exchange(self.main,agent.context,'/v1/pulse',body,self.timeout)
            except ssl.SSLError:
                raise
            except OSError:
                self.misses+=1
                if not (self.reserve and self.allowed):raise
                path='standby'
                data=exchange(self.reserve,agent.context,'/v1/pulse',body,self.timeout)
            check(data.get('seq')==agent.seq and data.get('site')==agent.name,'invalid_reply')
            lease=data.get('lease')
            check(type(lease) is int and 0<=lease<=agent.interval*3 and
                  (path=='standby' or lease==agent.interval*3),'invalid_reply')
            version,mode=data.get('version'),data.get('mode')
            check(type(version) is int and 1<=version<2**53 and version>=agent.version and
                  mode in ('readonly','mfa','local') and
                  (version!=agent.version or mode==agent.mode),'older_policy')
            elapsed=time.perf_counter()-tick
            if path=='standby' and elapsed>=lease:data['lease']=lease=0
            check(lease==0 or elapsed<lease,'late_reply')
        except Exception as err:
            with agent.lock:
                self.failures+=1
                if isinstance(err,ssl.SSLError) or not isinstance(err,OSError):
                    agent.until=0
                    self.allowed=False
                    self.reason='trust' if isinstance(err,ssl.SSLError) or str(err)=='server_pin' else 'policy'
                else:self.reason='transport'
                agent.error=self.reason
            raise
        with agent.lock:
            if self.path and self.path!=path:self.switches+=1
            self.path=path
            self.allowed=True
            self.monitor=lease==0
            self.reports+=1
            self.reason=''
            self.series=(self.series+[round(elapsed*1000,1)])[-120:]
        return data,start

    def report(self):
        series=self.series
        def p(q):
            if series:return sorted(series)[math.ceil(len(series)*q)-1]
        return dict(path=self.path,monitor=self.monitor,since=int(self.started),reports=self.reports,standby=bool(self.reserve),switches=self.switches,misses=self.misses,
                    failures=self.failures,ms=series[-1] if series else None,p50=p(.5),p95=p(.95),
                    samples=len(series),series=series[-30:],error=self.reason)


def topology(hub):
    peers=sorted((name,row['pin']) for name,row in hub.states.items())
    return hashlib.sha256(dump([hub.interval,peers]).encode()).hexdigest()


def policies(hub):
    return {name:[s['version'],s['mode']] for name,s in hub.states.items()}


def bind(hub,role):
    if not hub.vault:return
    with hub.vault.session() as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='wan_role'").fetchone():
            check(db.execute('SELECT role FROM wan_role').fetchone()[0]==role,'fixed_role')
            return
    with hub.vault.session(True) as db:
        db.execute('CREATE TABLE wan_role(role TEXT PRIMARY KEY)')
        db.execute('INSERT INTO wan_role VALUES(?)',(role,))


class Replica:
    def __init__(self,hub,identity):
        self.hub=hub
        self.identity=pin(identity)
        check(all(x['pin']!=identity for x in hub.states.values()),'mirror_identity')
        self.group=topology(hub)
        self.last=self.deadline=self.stamp=0
        bind(hub,'standby')
        hub.replica=self

    def accept(self,peer,data):
        check(self.identity==peer and type(data) is dict and set(data)=={'group','stamp','rules'}
              and data['group']==self.group,'mirror')
        hub=self.hub
        with hub.lock:
            stamp=data['stamp']
            check(type(stamp) is int and stamp>self.stamp and abs(time.time()*1000-stamp)<=5000,'mirror_clock')
            rules=data['rules']
            check(type(rules) is dict and rules.keys()==hub.states.keys(),'mirror_sites')
            updates=[]
            for name,rule in rules.items():
                check(type(rule) is list and len(rule)==2,'mirror_rule')
                version,mode=rule
                row=hub.states[name]
                check(type(version) is int and row['version']<=version<2**53 and
                      mode in ('mfa','readonly','local','blocked'),'mirror_version')
                if version==row['version']:
                    check(mode==row['mode'],'mirror_conflict')
                else:updates.append((name,version,mode))
            if updates:hub.apply_replica(updates)
            self.last=time.monotonic()
            self.stamp=stamp
            self.deadline=self.last+max(0,hub.interval*6-max(0,time.time()-stamp/1000))
            return dict(stamp=stamp,group=self.group)

    def report(self):
        remaining=max(0,int(self.deadline-time.monotonic()))
        return dict(role='standby',ready=remaining>0,remaining=remaining,
                    age=int(time.monotonic()-self.last) if self.last else None)


class Mirror:
    def __init__(self,hub,route,context):
        self.hub,self.route,self.context=hub,route,context
        self.group=topology(hub)
        self.event=threading.Event()
        self.stop_signal=threading.Event()
        self.last=self.failures=self.ms=0
        self.ack={}
        self.thread=threading.Thread(target=self.loop,daemon=True)
        hub.mirror=self

    def push(self):
        started=time.monotonic()
        timer=time.perf_counter()
        with self.hub.lock:
            packet=dict(stamp=time.time_ns()//1000000,group=self.group,rules=policies(self.hub))
        data=exchange(self.route,self.context,'/v1/mirror',packet,min(4,self.hub.interval))
        check(data==dict(group=self.group,stamp=packet['stamp']),'mirror_ack')
        with self.hub.lock:
            self.last=started
            self.ack=packet['rules']
            self.ms=round((time.perf_counter()-timer)*1000,1)

    def loop(self):
        while not self.stop_signal.is_set():
            self.event.clear()
            try:self.push()
            except Exception:
                with self.hub.lock:self.failures+=1
            self.event.wait(self.hub.interval)

    def stop(self):
        self.stop_signal.set()
        self.event.set()
        self.thread.join(9)

    def report(self):
        age=int(time.monotonic()-self.last) if self.last else None
        matching=self.ack==policies(self.hub)
        return dict(role='primary',ready=age is not None and age<self.hub.interval*2 and matching,
                    pending=not matching,age=age,failures=self.failures,ms=self.ms if self.last else None)
