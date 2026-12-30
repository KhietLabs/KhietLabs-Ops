"""SLO accounting, access scope and channel checks without customer data."""
import os,secrets,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from tests import test_incident_response as old
from shiftops import availability19 as a,shared17
from shiftops.inputs import Invalid

class Indicators(unittest.TestCase):
    def test_unknown_not_online(self):
        r=a.summarize([(1,0),(2,1),(1440,2),(-1,0)],1440,1)
        self.assertEqual((r['observed'],r['rate'],r['missing'],r['status']),(2,100,1438,'incomplete'))
        self.assertIsNone(a.summarize([],1440,1)['rate'])
    def test_budget(self):
        for days,limit in [(1,1),(7,10),(30,43)]:
            end=1440*days
            for faults in (limit,limit+1):
                r=a.summarize(((i,2 if i<faults else 1) for i in range(end)),end,days)
                self.assertEqual((r['budget'],r['coverage'],r['status']),(limit,100,'met' if faults==limit else 'breach'))
                self.assertEqual(sum(b['degraded'] for b in r['bins']),faults)
        self.assertEqual(a.summarize([(1,3),(2,3)],1440,1)['status'],'breach')
    def test_lifecycle(self):
        d=Path(os.environ.get('SR_LAB','.'))/('meter-'+secrets.token_hex(6))
        d.mkdir()
        o=NS(team='team1',root=d,ready=False,expired=lambda:False,fault=False)
        n=NS(node=None)
        m=a.Meter(o,n)
        m.sample(60)
        self.assertFalse(m.path.exists())
        o.ready=True
        m.probe=lambda:'unknown'
        m.sample(120)
        m.probe=lambda:'ready'
        m.sample(150)
        self.assertEqual(m.read(1,155)['rows'][0]['observed'],0)
        m=a.Meter(o,n)
        m.sample(181)
        r=m.read(1,240)
        self.assertEqual((r['rows'][0]['up'],r['rows'][0]['down'],r['stale']),(1,1,False))
        self.assertTrue(m.read(1,275)['stale'])
        with self.assertRaises(Invalid):m.read(3)
        o.team='another'
        m.sample(245)
        self.assertEqual(m.read(1,250)['rows'][0]['observed'],0)
    def test_sites(self):
        n=NS(node=NS(snapshot=lambda:dict(kind='hub',sites=[dict(site='N',health='late')])),
             lab=False,listener=NS(server_address=('127.0.0.1',1)))
        self.assertEqual(a.routes(n),('lab',[('N',2)]))
        n.node=NS(routes=NS(main=('10.0.0.1',90,None)),
                  snapshot=lambda:dict(kind='agent',health='online',wan=dict(path='standby'),site='S'))
        self.assertEqual(a.routes(n),('configured',[('S',1)]))
        n.node.snapshot=lambda:dict(kind='agent',health='offline',wan=dict(path='standby'),site='S')
        self.assertEqual(a.routes(n)[1][0][1],3)

class Scope(unittest.TestCase):
    setUp=old.Response.setUp
    create=old.Response.create
    enroll=old.Response.enroll
    post=old.Response.post
    start=old.Response.start
    def test_access(self):
        url='/api/watch/availability'
        self.assertFalse(shared17.permitted('GET',url))
        self.assertEqual(self.c.get(url).status_code,401)
        self.start()
        for days in [1,7,30]:
            self.assertEqual(self.c.get(url+'?days='+str(days)).json()['days'],days)
        self.assertEqual(self.c.get(url+'?days=2').status_code,422)

# Synthetic signed windows with isolated keys. Never feed this data to the release gate.
class Corroboration(unittest.TestCase):
    def setUp(self):
        from nacl.signing import SigningKey
        from unittest.mock import patch
        from shiftops import customer19,business
        from tools.field19 import corroborate
        self.verify=corroborate
        vendor=SigningKey.generate()
        mock=patch.object(customer19,'PUBLIC',vendor.verify_key.encode().hex())
        mock.start()
        self.addCleanup(mock.stop)
        self.entries=[]
        self.keys={}
        self.end=1800000000
        for role in ['@hub','HAN','TYO']:
            key=SigningKey.generate()
            self.keys[role]=key
            device=key.verify_key.encode().hex()
            grant=dict(team='b19-test',edition='business',customer='TEST',serial=secrets.token_hex(16),seats=3,expires='2099-01-01')
            data=dict(format=customer19.FORMAT,installation=device,grant=grant,version=1)
            license_doc=dict(data=data,signature=vendor.sign(business.canonical(data)).signature.hex())
            sample=a.summarize(((t,0) for t in range(43200)),43200,30)
            names=['HAN','TYO'] if role=='@hub' else [role]
            rows=[dict(sample,scope='host',name='',current='up')]+[dict(sample,scope='configured',name=n,current='up') for n in names]
            r=dict(kind='hub' if role=='@hub' else 'agent',end=self.end,stamp=self.end,days=30,goal=99.9,stale=False,scope='configured',rows=rows)
            payload=business.canonical(dict(format='khietlabs-availability-19',installation=device,revision=1,report=r))
            self.entries.append((role,license_doc,dict(payload=payload.decode(),signature=key.sign(payload).signature.hex())))
    def test_complete_does_not_authorize(self):
        r=self.verify(self.entries,self.end+120)
        self.assertFalse(r['release_authorized'] or r['physical_sites_verified'])
        self.assertEqual(r['stations'],2)
    def test_duplicate_stale_or_modified(self):
        from nacl.exceptions import BadSignatureError
        with self.assertRaises(Invalid):self.verify(self.entries+[self.entries[1]],self.end)
        with self.assertRaises(Invalid):self.verify(self.entries,self.end+86401)
        self.entries[1][-1]['payload']+=' '
        with self.assertRaises(BadSignatureError):self.verify(self.entries,self.end)
    def test_lab_or_incomplete_or_wrong_series(self):
        import json
        from shiftops.business import canonical
        role,lic,doc=self.entries[1]
        original=doc['payload']
        for change in ('lab','incomplete','tampered_count','clock'):
            d=json.loads(original)
            r=d['report']
            if change=='lab':r['scope']='lab'
            if change=='incomplete':r['rows'][0]['observed']-=1
            if change=='tampered_count':r['rows'][0]['bins'][0]['up']-=1
            if change=='clock':r['end']=r['stamp']=self.end-360
            payload=canonical(d)
            self.entries[1]=(role,lic,dict(payload=payload.decode(),signature=self.keys[role].sign(payload).signature.hex()))
            with self.assertRaises(Invalid):self.verify(self.entries,self.end)
