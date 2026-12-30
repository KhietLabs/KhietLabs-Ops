"""Windows-only tests. No network to the payment provider and no real publisher key."""
import json, secrets, os, sys, time, socket, threading, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
from nacl.signing import SigningKey
from shiftops import publisher, billing, business, delivery12
from shiftops.inputs import Invalid
from . import test_business_package
from importlib.util import find_spec

class Gateway:
    def __init__(self):
        self.payment_requests=self
        self.creates=0
        self.mode='pending'
        self.link=secrets.token_hex(16)
    def create(self,req):
        self.creates+=1
        self.request=req
        if self.mode=='timeout':raise TimeoutError
        return NS(order_code=req.order_code,amount=req.amount,currency='VND',status='PENDING',
                  checkout_url=billing.URL+self.link,payment_link_id=self.link)
    def get(self,code):
        n=self.request.amount
        obj=NS(id=self.link,order_code=code,amount=n,status='PENDING',amount_paid=0,amount_remaining=n,transactions=[])
        if self.mode=='paid':
            obj.status='PAID'
            obj.amount_paid=n
            obj.amount_remaining=0
            obj.transactions=[NS(amount=n,reference='example-'+str(code))]
        if self.mode=='cancel':obj.status='CANCELLED'
        if self.mode=='partial':obj.amount_paid=n-1
        if self.mode=='timeout':raise TimeoutError
        return obj

@unittest.skipUnless(os.name=='nt' and find_spec('payos'),'Windows publisher dependencies')
class DeliveryTests(unittest.TestCase):
    post=test_business_package.Enterprise.post
    enroll=test_business_package.Enterprise.enroll
    create=test_business_package.Enterprise.create

    def setUp(self):
        test_business_package.Enterprise.setUp(self)
        with patch.object(sys,'path',[str(Path(__file__).resolve().parents[1]/'tools'),*sys.path]):
            import dispatch12
        self.lib=dispatch12
        self.signer=SigningKey.generate()
        publisher.PUBLIC=bytes(self.signer.verify_key).hex()
        # Install a throwaway signed grant so the client can also be cold-started.
        self.grant_path=self.root/'base.json'
        base=self.office.base
        self.grant_path.write_bytes(business.canonical(dict(grant=base,signature=self.signer.sign(business.canonical(base)).signature.hex())))
        self.home=self.root/'seller'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            dispatch12.provision(self.home,'127.0.0.1',sock.getsockname()[1])
        self.s=dispatch12.Channels(self.home,self.signer,self.home/'orders.db',self.home/'exports')
        self.g=Gateway()
        invitation=self.s.invite(base)
        self.channel=invitation.stem
        self.text=invitation.read_text()
        self.d=self.app.state.delivery
        self.call=patch.object(delivery12,'transmit',side_effect=lambda cfg,p:self.s.exchange(p))
        self.call.start()
        self.addCleanup(self.call.stop)
    def job(self):
        self.code=self.s.quote(self.channel,2500,3,None,'https://example.invalid/')
    def start(self):
        self.create()
        self.job()
        self.post('team/delivery',action='pair',document=self.text)
        self.d.step()
        self.assertEqual(self.d.status()['phase'],'quote')
        self.assertEqual(self.g.creates,0)
    def approve(self):
        self.post('team/delivery',action='approve',approval=self.d.status()['approval'])
        self.d.step()
        self.s.process(self.g,self.code)
        self.d.step()
    def advance(self,mode):
        self.g.mode=mode
        with self.s.db() as db:db.execute('UPDATE jobs SET due=0 WHERE code=?',(self.code,))
        self.s.process(self.g,self.code)
        self.d.step()
    def stage(self):
        with self.s.db() as db:return db.execute('SELECT * FROM jobs WHERE code=?',(self.code,)).fetchone()
    def test_roundtrip_including_restart(self):
        self.start()
        self.approve()
        self.assertEqual(self.d.status()['phase'],'pending')
        self.assertEqual(self.office.grant['seats'],2)
        self.assertEqual(self.g.creates,1)
        self.d=delivery12.Delivery(self.office,self.app.state.network)
        self.advance('paid')
        self.assertEqual(self.office.grant['seats'],3)
        self.assertEqual(self.d.status()['phase'],'active')
        self.assertFalse(self.stage()['ack'])
        self.d=delivery12.Delivery(self.office,self.app.state.network)
        self.d.step()
        self.assertTrue(self.stage()['ack'])
        self.assertTrue(self.d.status()['acknowledged'])
        self.d.step()
        self.assertEqual(len(self.c.get('/api/team/admin').json()['orders']),1)
        self.assertEqual(self.g.creates,1)
        self.assertTrue(self.s.quote(self.channel,2800,4,None,'https://example.invalid/'))
        self.d.step()
        self.assertEqual(self.d.status()['phase'],'quote')
        self.assertEqual(self.d.status()['seats'],4)
    def test_receipt_before_first_poll(self):
        self.start()
        self.d.action('approve',approval=self.d.status()['approval'])
        self.d.step()
        self.s.process(self.g,self.code)
        self.advance('paid')
        self.assertEqual(self.office.grant['seats'],3)
    def test_crash_after_vault_commit(self):
        self.start()
        self.approve()
        with patch.object(self.d,'save',side_effect=OSError()):
            self.advance('paid')
        self.assertEqual(self.office.grant['seats'],3)
        self.d=delivery12.Delivery(self.office,self.app.state.network)
        self.d.step()
        self.d.step()
        self.assertTrue(self.stage()['ack'])
    def test_signed_invite_and_device(self):
        self.start()
        doc=json.loads(self.text)
        self.assertNotIn(doc['data']['token'].encode(),self.d.path.read_bytes())
        self.assertNotIn(doc['data']['token'],json.dumps(self.d.status()))
        doc['data']['host']='localhost'
        self.post('team/delivery',422,action='preview',document=json.dumps(doc))
        self.assertRaises(Invalid,self.s.exchange,dict(channel=self.channel,token=doc['data']['token'],device='3'*64,ack='',approval=''))
        self.post('team/delivery',422,action='approve',approval='4'*64)
        self.assertEqual(self.g.creates,0)
    def test_roles_and_mfa(self):
        self.assertEqual(self.c.get('/api/team/delivery').status_code,401)
        self.create(False)
        self.post('team/delivery',403,action='pair',document=self.text)
        self.enroll()
        self.teams.open['trial'].add('operator','operator',self.pwd)
        self.c.headers.update({'x-workspace':self.teams.login('trial','operator',self.pwd)['token']})
        self.enroll()
        self.post('team/delivery',403,action='pair',document=self.text)
        self.assertEqual(self.c.get('/api/team/delivery').status_code,403)
    def test_no_double_creation_after_post_timeout(self):
        self.start()
        self.g.mode='timeout'
        self.approve()
        self.s.process(self.g,self.code)
        self.assertEqual(self.stage()['stage'],'review')
        self.assertEqual(self.g.creates,1)
        self.assertEqual(self.d.status()['issue'],'review')
    def test_cancel(self):
        self.start()
        self.approve()
        self.advance('cancel')
        self.assertEqual(self.d.status()['phase'],'closed')
        self.assertEqual(self.office.grant['seats'],2)
        self.d.step()
        self.assertTrue(self.stage()['ack'])
    def test_partial_manual_review(self):
        self.start()
        self.approve()
        self.advance('partial')
        self.assertEqual(self.stage()['stage'],'review')
        self.assertEqual(self.office.grant['seats'],2)
    def test_network_retry_without_second_order(self):
        self.start()
        self.approve()
        self.advance('timeout')
        self.assertEqual(self.stage()['stage'],'running')
        self.advance('paid')
        self.assertEqual(self.office.grant['seats'],3)
        self.assertEqual(self.g.creates,1)
    def test_read_only_policy(self):
        self.start()
        self.approve()
        with patch.object(self.app.state.network,'restriction',return_value='readonly'):
            self.advance('paid')
            self.assertEqual(self.office.grant['seats'],2)
        self.d.step()
        self.assertEqual(self.office.grant['seats'],3)
    def test_reject_changed_signed_terms(self):
        self.start()
        self.approve()
        doc=self.lib.open_data(self.stage()['document'])
        doc['bill']['amount']+=1
        doc['signature']=self.signer.sign(business.canonical(doc['bill'])).signature.hex()
        self.assertRaises(Invalid,delivery12.match,doc,self.d.data['quote']['data'])
    def test_self_service_two_purchases(self):
        self.create()
        self.s.plan(self.channel,15000,2,0,'https://example.invalid/')
        self.post('team/delivery',action='pair',document=self.text)
        self.d.step()
        for seats in (4,6):
            plan=self.d.status()['catalog']
            self.assertEqual(plan['price'],15000)
            self.post('team/delivery',action='request',approval=plan['id'])
            self.d.step()
            self.assertEqual(self.d.status()['phase'],'quote')
            self.code=self.d.status()['order']
            self.assertEqual(self.d.status()['seats'],seats)
            self.assertEqual(self.g.creates,(seats-4)//2)
            self.approve()
            self.advance('paid')
            self.d.step()
            self.assertEqual(self.office.grant['seats'],seats)
            self.assertTrue(self.stage()['ack'])
        self.assertEqual(self.g.creates,2)
    def test_stale_catalog_does_not_issue(self):
        self.create()
        self.s.plan(self.channel,15000,2,0,'https://example.invalid/')
        self.d.action('pair',self.text)
        self.d.step()
        old=self.d.status()['catalog']['id']
        self.s.plan(self.channel,17000,2,0,'https://example.invalid/')
        self.d.action('request',approval=old)
        self.d.step()
        self.assertEqual(self.d.status()['catalog']['price'],17000)
        self.assertEqual(self.d.status()['phase'],'idle')
        self.assertEqual(self.g.creates,0)
    def test_revocation(self):
        self.start()
        with self.s.db() as db:db.execute('UPDATE channels SET disabled=1')
        self.d.step()
        self.assertEqual(self.d.status()['issue'],'denied')
        self.assertEqual(self.g.creates,0)
    def test_tls(self):
        self.call.stop()
        service=self.lib.server(self.s)
        thread=threading.Thread(target=service.run,daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if service.started:break
                time.sleep(.05)
            self.assertTrue(service.started)
            self.start()
            self.approve()
            self.advance('paid')
            self.d.step()
            self.assertTrue(self.stage()['ack'])
        finally:
            service.should_exit=True
            thread.join(5)
