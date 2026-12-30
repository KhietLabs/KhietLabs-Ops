import unittest,json,time,secrets,sys,tempfile,gzip,io,tarfile
from pathlib import Path
from unittest.mock import patch
from shiftops import signals as soc,fleet,lab,teams
from shiftops.inputs import Invalid

def ent(steps,**args):
    data=[dict(id=str(i),userId='user-nonpublic',ipAddress='source-private',createdDateTime=f'2026-02-01T00:{minute:02}:00Z',
               status=dict(errorCode=int(not ok))) for i,(minute,ok) in enumerate(steps)]
    return dict(value=data,**args)
seq=[(i,False) for i in range(5)]+[(10,True)]
def check(data):return soc.analyze(json.dumps(data).encode(),'entra')
class Signals(unittest.TestCase):
    def test_minute_boundary_privacy_and_row_locators(self):
        result=check(ent(seq))
        self.assertEqual(result['chains'],1)
        self.assertEqual(result['events'][0]['firstRow'],1)
        self.assertEqual(result['events'][0]['row'],6)
        self.assertNotIn('user-nonpublic',json.dumps(result))
        self.assertNotIn('source-private',json.dumps(result))
    def test_order(self):
        r=check(ent(seq[::-1]))
        self.assertEqual(r['stats']['out_of_order'],5)
        self.assertEqual(r['events'][0]['row'],1)
    def test_simultaneous_does_not_establish_sequence(self):
        self.assertFalse(check(ent(seq[:-1]+[(4,True)]))['events'])
    def test_old_and_already_consumed(self):
        self.assertFalse(check(ent(seq[:-1]+[(11,True)]))['events'])
        self.assertEqual(check(ent(seq+[(11,True)]))['chains'],1)
    def test_absent_source(self):
        for val in (None,'','   ','-','00000000-0000-0000-0000-000000000000'):
            d=ent(seq)
            for row in d['value']:row['userId']=val
            self.assertEqual(check(d)['stats']['unlinked'],6)
            self.assertFalse(check(d)['events'])
    def test_distinct_source(self):
        d=ent(seq)
        d['value'][0]['ipAddress']='other'
        self.assertFalse(check(d)['events'])
    def test_partial(self):
        r=check(ent(seq,**{'@odata.nextLink':'partial'}))
        self.assertRaises(Invalid,soc.persist,None,r,'user','team')
    def test_duplicate(self):
        d=ent(seq)
        d['value'].append(d['value'][0])
        self.assertRaises(Invalid,check,d)
    def test_windows(self):
        d=[dict(Id=str(i),TimeCreated=r['createdDateTime'],EventID=4624 if i==5 else 4625,
                TargetUserName='A',TargetDomainName='LAB',IpAddress='source') for i,r in enumerate(ent(seq)['value'])]
        self.assertEqual(soc.analyze(json.dumps(d).encode(),'windows')['chains'],1)
        d[0]['TargetDomainName']='REMOTE'
        self.assertFalse(soc.analyze(json.dumps(d).encode(),'windows')['events'])
    def test_year_rollover(self):
        a=b'Dec 31 23:59:34 server sshd[1]: Failed password for person from src\n'
        b=b'Jan  1 00:00:12 server sshd[2]: Accepted password for person from src'
        r=soc.analyze(gzip.compress(a*5+b),'ssh')
        self.assertEqual(r['chains'],1)
        self.assertEqual(r['end']-r['start'],38)
    def test_archive_requires_one_normal_file(self):
        for link in (False,True):
            b=io.BytesIO()
            with tarfile.open(fileobj=b,mode='w:gz') as f:
                info=tarfile.TarInfo('data.log')
                if link:info.type=tarfile.SYMTYPE
                else:
                    info.size=4
                    f.addfile(info,io.BytesIO(b'test'))
                f.addfile(info,io.BytesIO(b'test'))
            self.assertRaises(Invalid,soc.unwrap,b.getvalue())
        self.assertRaises(Invalid,soc.unwrap,gzip.compress(b'd')+gzip.compress(b'x'))
    def test_volume_and_flag_limit(self):
        r=check(ent([(1,False)]*1000))
        self.assertEqual((r['flagged'],r['chains']),(1,0))
        data=ent(seq*501)
        for i,x in enumerate(data['value']):x['userId']=str(i//6)
        r=check(data)
        self.assertTrue(r['stats']['omitted'])
        self.assertRaises(Invalid,soc.persist,None,r,'user','team')

class Fleet(unittest.TestCase):
    def setUp(self):
        self.h=fleet.Hub(None,{'H1':'b'*64})
        self.msg=dict(boot='1'*32,site='H1',seq=1,time=int(time.time()),version=0,counts=dict.fromkeys(fleet.COUNT,0),demo=True)
    def send(self):return self.h.pulse('b'*64,self.msg)
    def test_refuse_unknown_fields(self):
        self.msg['counts']['email']=0
        self.assertRaises(Invalid,self.send)
    def test_refuse_bad_clock(self):
        self.msg['time']-=90
        self.assertRaises(Invalid,self.send)
    def test_proof_of_site(self):
        self.assertRaises(Invalid,self.h.pulse,'c'*64,self.msg)
        self.assertRaises(Invalid,fleet.Hub,None,{'AA':'b'*64,'BB':'b'*64})
    def test_replayed_and_blocked(self):
        self.assertEqual(self.send()['mode'],'mfa')
        self.assertRaises(Invalid,self.send)
        self.h.control('H1',1,'blocked','admin')
        self.msg['seq']=2
        self.assertRaises(Invalid,self.send)
    def test_timeout(self):
        with patch('shiftops.fleet.time.monotonic',return_value=1):self.send()
        for t,status in [(2,'online'),(31,'late'),(46,'offline')]:
            with patch('shiftops.fleet.time.monotonic',return_value=t):
                self.assertEqual(self.h.snapshot()['sites'][0]['health'],status)
    def test_central_permissions(self):
        n=fleet.Network()
        n.team='ops'
        n.node=self.h
        for role,mfa,team in [('admin',False,'ops'),('admin',True,'other'),('lead',True,'ops'),('operator',True,'ops')]:
            user=dict(role=role,mfa=mfa,team=team,name='actor')
            self.assertRaises(Invalid,n.policy,user,'H1',1,'local')
        self.assertFalse(teams.access('operator','POST','/api/signals/decide'))
        self.assertFalse(teams.access('viewer','POST','/api/signals/register'))
    def test_tls_peer_binding(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'keys'
            keys=lab.provision(p,['AA','BB'])
            cfg=lambda n:lab.channel(p,n,keys[n])
            h=fleet.Hub(None,{'AA':fleet.fingerprint(p/'AA.crt')})
            listener=fleet.Listener(h,('127.0.0.1',0),cfg('hub'))
            try:
                bad=fleet.Agent('AA',*listener.server_address,cfg('BB'),15)
                self.assertRaises(Invalid,bad.sync,self.msg['counts'])
                self.assertEqual(h.denied,1)
                good=fleet.Agent('AA',*listener.server_address,cfg('AA'),15)
                self.assertTrue(good.sync(self.msg['counts']))
                self.assertEqual(good.version,1)
            finally:listener.stop()

@unittest.skipUnless(sys.platform=='win32','Windows vault')
class Persistence(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'team.klo'
        self.v=teams.Vault(self.path,True)
        self.addCleanup(lambda:self.v.close())
        self.r=check(ent(seq))
        self.run_id=soc.persist(self.v,self.r,'lead','unit')['run']
    def test_one_review_only_and_telemetry(self):
        f=lambda:soc.decide(self.v,self.run_id,'A0001','expected','LAB-4','lead')
        self.assertTrue(f())
        self.assertRaises(Invalid,f)
        self.assertRaises(Invalid,soc.persist,self.v,self.r,'lead','unit')
        self.assertEqual(fleet.totals(self.v)[0]['reviewed'],1)
    def test_failed_file_replace_recovers_both_copies(self):
        old=self.path.read_bytes()
        with patch('shiftops.teams.os.replace',side_effect=OSError):
            self.assertRaises(OSError,soc.decide,self.v,self.run_id,'A0001','expected','LAB-4','lead')
        self.assertEqual(old,self.path.read_bytes())
        self.assertFalse(soc.recent(self.v,self.run_id)['reviews'])
        self.v.close()
        self.v=teams.Vault(self.path)
        self.assertFalse(soc.recent(self.v,self.run_id)['reviews'])
    def test_policy_change_before_commit(self):
        def deny():raise Invalid('central_readonly')
        token=teams.write_policy.set(deny)
        try:
            self.assertRaises(Invalid,soc.decide,self.v,self.run_id,'A0001','expected','LAB-4','lead')
        finally:teams.write_policy.reset(token)
        self.assertFalse(soc.recent(self.v,self.run_id)['reviews'])
    def test_managed_defaults_closed(self):
        fleet.Agent('H1','127.0.0.1',1000,None,1,self.v)
        self.assertEqual(fleet.Network().restriction({'team':'unit'},self.v),'readonly')
