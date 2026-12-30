import base64,json,os,secrets,ssl,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from nacl.signing import SigningKey
from shiftops import business,billing,publisher,factors,wan,fleet,lab,teams
from shiftops.inputs import Invalid
from . import test_business_package


class Routes(unittest.TestCase):
    def setUp(self):
        self.peers={'AA':'a'*64,'BB':'b'*64}
        self.h=fleet.Hub(None,self.peers,3)
        self.rep=wan.Replica(self.h,'d'*64)
        self.packet=dict(group=self.rep.group,stamp=int(time.time()*1000),rules=wan.policies(self.h))
        self.agent=fleet.Agent('AA','127.0.0.1',1,None,3)
        self.agent.routes=wan.Routes(('127.0.0.1',1,'a'*64),('127.0.0.1',2,'d'*64))
        self.counts=dict.fromkeys(fleet.COUNT,0)
        self.answer=dict(version=1,mode='mfa',site='AA',seq=1,lease=9)
    def test_mirror_role_separation(self):
        self.assertRaises(Invalid,self.h.control,'AA',1,'blocked','actor')
        self.assertRaises(Invalid,self.rep.accept,'a'*64,self.packet)
        self.assertRaises(Invalid,wan.Replica,self.h,'b'*64)
        self.assertRaises(Invalid,self.rep.accept,'d'*64,dict(self.packet,group='f'*64))
    def test_atomic_and_monotonic(self):
        self.packet['rules']['AA']=[2,'blocked']
        self.packet['rules']['BB']=[1,'local']
        self.assertRaises(Invalid,self.rep.accept,'d'*64,self.packet)
        self.assertEqual(self.h.states['AA']['version'],1)
        self.packet['rules']['BB']=[2,'readonly']
        self.rep.accept('d'*64,self.packet)
        self.assertEqual(self.h.states['AA']['mode'],'blocked')
        self.assertRaises(Invalid,self.rep.accept,'d'*64,self.packet)
        self.packet['stamp']+=1
        self.packet['rules']['AA']=[1,'mfa']
        self.assertRaises(Invalid,self.rep.accept,'d'*64,self.packet)
    def test_mirror_freshness(self):
        self.assertRaises(Invalid,self.rep.accept,'d'*64,dict(self.packet,stamp=self.packet['stamp']-7000))
        self.rep.accept('d'*64,self.packet)
        self.rep.deadline=time.monotonic()+2.5
        msg=dict(boot='d'*32,site='AA',version=1,counts=self.counts,seq=1,time=int(time.time()),demo=False)
        self.assertEqual(self.h.pulse('a'*64,msg)['lease'],2)
        self.rep.deadline=0
        self.assertEqual(self.h.pulse('a'*64,dict(msg,seq=2))['lease'],0)
        self.assertTrue(self.h.snapshot()['sites'][0]['monitoring'])
    def test_private_endpoint(self):
        for host in ('0.0.0.0','8.8.8.8','::1','169.254.1.1','224.1.1.1','localhost'):
            self.assertRaises(ValueError,wan.endpoint,dict(host=host,port=1,pin='f'*64))
        self.assertEqual(wan.endpoint(dict(host='10.0.0.1',port=443,pin='d'*64))[1],443)
    def test_auth_failure_cannot_fallback(self):
        for err in (ssl.SSLError(),Invalid('rejected'),Invalid('server_pin')):
            self.agent.routes.allowed=True
            self.agent.until=time.monotonic()+9
            with patch.object(wan,'exchange',side_effect=[err,TimeoutError()]) as call:
                self.assertRaises(type(err),self.agent.sync,self.counts)
                self.assertEqual(self.agent.snapshot()['mode'],'readonly')
                self.assertRaises(TimeoutError,self.agent.sync,self.counts)
                self.assertEqual(call.call_count,2)
    def test_transport_failover_and_return(self):
        with patch.object(wan,'exchange',side_effect=[self.answer,TimeoutError(),dict(self.answer,seq=2,lease=3),dict(self.answer,seq=3)]):
            self.agent.sync(self.counts)
            self.agent.sync(self.counts)
            self.assertEqual(self.agent.snapshot()['wan']['path'],'standby')
            self.agent.sync(self.counts)
            self.assertEqual(self.agent.snapshot()['wan']['switches'],2)
    def test_no_standby_on_cold_start(self):
        with patch.object(wan,'exchange',side_effect=TimeoutError) as x:
            self.assertRaises(TimeoutError,self.agent.sync,self.counts)
            self.assertEqual(x.call_count,1)
    def test_older_rule_refused(self):
        with patch.object(wan,'exchange',side_effect=[dict(self.answer,version=2),TimeoutError(),dict(self.answer,seq=2)]):
            self.agent.sync(self.counts)
            self.assertRaises(Invalid,self.agent.sync,self.counts)
            self.assertEqual(self.agent.snapshot()['mode'],'readonly')
    def test_pin_before_post(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'creds'
            keys=lab.provision(root,['AA'])
            h=fleet.Hub(None,{'AA':fleet.fingerprint(root/'AA.crt')},3)
            listener=fleet.Listener(h,('127.0.0.1',0),lab.channel(root,'hub',keys['hub']))
            try:
                self.agent.context=lab.channel(root,'AA',keys['AA'])
                self.agent.routes.main=(*listener.server_address,'a'*64)
                self.assertRaisesRegex(Invalid,'server_pin',self.agent.sync,self.counts)
                self.assertFalse(h.recent)
                self.assertEqual(self.agent.snapshot()['error'],'trust')
            finally:listener.stop()


@unittest.skipUnless(os.name=='nt','Windows DPAPI')
class Accounts(unittest.TestCase):
    setUp=test_business_package.Enterprise.setUp
    post=test_business_package.Enterprise.post
    create=test_business_package.Enterprise.create
    enroll=test_business_package.Enterprise.enroll

    def test_revoke(self):
        self.create()
        other=self.teams.login('trial','admin',self.pwd,otp=factors.code(base64.b32decode(self.key),int(time.time())//30+1))['token']
        response=self.c.get('/api/team/admin')
        self.assertNotIn(other,response.text)
        rows=response.json()['sessions']
        self.assertEqual(len(rows),2)
        self.post('team/revoke',422,id=next(x['id'] for x in rows if x['current']))
        self.post('team/revoke',id=next(x['id'] for x in rows if not x['current']))
        self.assertRaises(Invalid,self.teams.get,other)
        self.assertEqual(len(self.c.get('/api/team/admin').json()['sessions']),1)

    def test_mfa_recovery_no_password_only_window(self):
        self.create()
        recovered=self.teams.login('trial','admin',self.pwd,otp=self.recovery)
        self.assertFalse(recovered['identity']['mfa'])
        self.assertRaises(Invalid,self.teams.login,'trial','admin',self.pwd)
        self.assertRaises(Invalid,self.teams.login,'trial','admin',self.pwd,otp=self.recovery)
        self.c.headers.update({'x-workspace':recovered['token']})
        self.enroll()
        self.assertEqual(self.c.get('/api/team/admin').status_code,200)

    def test_nonadmin_and_unauthorized(self):
        self.create(False)
        self.assertEqual(self.c.get('/api/team/admin').status_code,403)
        self.post('team/billing',403,document='{}')
        self.enroll()
        self.teams.open['trial'].add('worker','operator',self.pwd)
        user=self.teams.login('trial','worker',self.pwd)
        self.c.headers.update({'x-workspace':user['token']})
        self.enroll()
        self.assertEqual(self.c.get('/api/team/admin').status_code,403)
        self.post('team/revoke',403,id='others')
        self.post('team/billing',403,document='{}')

    def setup_order(self):
        self.create()
        self.signer=SigningKey.generate()
        pub=patch.object(publisher,'PUBLIC',bytes(self.signer.verify_key).hex())
        pub.start()
        self.addCleanup(pub.stop)
        base=self.office.grant
        self.obj=dict(v='kl-pay-1',kind='offer',previous=base['serial'],
                      grant=dict(base,serial=secrets.token_hex(16),seats=4),order=281,amount=10000,
                      currency='VND',link='a'*32,valid_until=int(time.time())+3600,settled=None)

    def doc(self,**changes):
        obj=dict(self.obj,**changes)
        return json.dumps(dict(bill=obj,signature=self.signer.sign(business.canonical(obj)).signature.hex()))

    def test_tamper_and_wrong_license(self):
        self.setup_order()
        for doc in [self.doc().replace('10000','10001'),self.doc(previous='e'*32),self.doc(link='https://invalid'),
                    self.doc(grant=dict(self.obj['grant'],team='other')),self.doc(valid_until=1),self.doc(currency='USD')]:
            self.post('team/billing',422,document=doc)
        self.assertEqual(self.c.get('/api/team/admin').json()['orders'],[])
        self.assertEqual(self.office.grant['seats'],2)

    def test_offer_receipt_restore_and_duplicate(self):
        self.setup_order()
        base=self.office.grant
        self.post('team/billing',document=self.doc())
        self.assertEqual(self.office.grant['seats'],2)
        self.assertEqual(self.c.get('/api/team/admin').json()['orders'][0]['url'],billing.URL+'a'*32)
        self.post('team/billing',422,document=self.doc())
        receipt=dict(kind='receipt',settled=int(time.time()))
        self.post('team/billing',422,document=self.doc(**receipt,amount=5000))
        self.post('team/billing',document=self.doc(**receipt))
        self.post('team/billing',422,document=self.doc(**receipt))
        self.assertEqual(self.office.grant['seats'],4)
        self.assertIsNone(self.c.get('/api/team/admin').json()['orders'][0]['url'])
        vault=self.teams.open['trial']
        for name in ('new1','new2'):vault.add(name,'viewer',self.pwd)
        self.assertEqual(billing.effective(vault.conn,base)['seats'],4)
        target=business.restore(vault.path,self.root/'recovered',base)
        self.assertTrue(target.is_file())

    def test_inactive_subscription_can_renew(self):
        self.setup_order()
        self.office.grant=dict(self.office.grant,expires='2000-01-01')
        self.post('team/billing',document=self.doc(kind='receipt',settled=int(time.time())))
        self.assertFalse(self.office.expired())



class Preflight(unittest.TestCase):
    def setUp(self):
        from shiftops.preflight import inspect
        self.inspect=inspect
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'tls'
        self.keys=lab.provision(self.root,['AA','SYNC','standby'])
        self.path=self.root/'fleet.json'
        self.cfg=dict(role='hub',host='127.0.0.1',port=8200,interval=2,ca='ca.crt',cert='hub.crt',key='hub.pem',
                      peers={'AA':self.pin('AA')},mirror=dict(host='127.0.0.1',port=8300,cert='SYNC.crt',key='SYNC.pem',pin=self.pin('standby')))
        env=patch.dict(os.environ,{'KL_TLS_PASSWORD':self.keys['hub'],'KL_MIRROR_PASSWORD':self.keys['SYNC']})
        env.start()
        self.addCleanup(env.stop)
    def pin(self,key):return fleet.fingerprint(self.root/(key+'.crt'))
    def test_local_only_and_expiry_warning(self):
        with patch('socket.socket',side_effect=AssertionError()):
            self.assertTrue(self.inspect(self.path,self.cfg)['warn'])
    def test_no_server_certificate_reuse(self):
        self.cfg['mirror']['pin']=self.pin('hub')
        self.assertRaises(Invalid,self.inspect,self.path,self.cfg)
    def test_require_san(self):
        self.cfg['host']='10.1.2.3'
        self.assertRaisesRegex(Invalid,'certificate_san',self.inspect,self.path,self.cfg)
    def test_no_agent_as_mirror(self):
        self.cfg['peers']['AA']=self.pin('SYNC')
        self.assertRaisesRegex(Invalid,'mirror_identity',self.inspect,self.path,self.cfg)
