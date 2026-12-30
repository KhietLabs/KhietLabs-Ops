"""No payOS or cloud access. Fixtures are disposable and signed by test keys."""
import unittest, hashlib, secrets, tempfile, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
from nacl.signing import SigningKey
from shiftops import online13 as mod
from shiftops.inputs import Invalid

def sign(key, data):
    return {'data':data,'signature':key.sign(mod.canonical(data)).signature.hex()}

class Activation(unittest.TestCase):
    def setUp(self):
        root=SigningKey.generate()
        pub=patch.object(mod.publisher,'PUBLIC',bytes(root.verify_key).hex())
        pub.start()
        self.addCleanup(pub.stop)
        self.sub=SigningKey.generate()
        self.now=int(time.time())
        self.key=secrets.token_hex(32)
        self.profile=sign(root,dict(v='kl-store-13',id='a'*32,key=bytes(self.sub.verify_key).hex(),
            amount=2000,seats=2,days=3,daily=4,origin='https://shop.example.org',
            test=False,until=self.now+86400,**{'from':self.now-3600}))
        device=mod.device_hash(self.key)
        self.link='f'*32
        self.data=dict(v='kl-online-13',amount=2000,seats=2,issued=self.now,link=self.link,
            order=12345678,campaign='a'*32,device=device,
            expires=(datetime.fromtimestamp(self.now,timezone.utc).date()+timedelta(days=2)).isoformat(),
            serial=hashlib.sha256((device+'|'+self.link).encode()).hexdigest()[:32])
        self.doc=sign(self.sub,self.data)

    def test_delegation(self):
        self.assertEqual(mod.verify_grant(self.profile,self.key,self.doc)['seats'],2)
        self.profile['data']['amount']=3000
        self.assertRaises(Invalid,mod.verify_grant,self.profile,self.key,self.doc)

    def test_scope(self):
        for invalid in [dict(seats=20),dict(amount=1),dict(campaign='e'*32),dict(expires='2077-10-18'),
                        dict(serial='f'*32),dict(issued=self.now-10000),dict(order=1)]:
            with self.subTest(field=list(invalid)):
                self.assertRaises(Invalid,mod.verify_grant,self.profile,self.key,sign(self.sub,{**self.data,**invalid}))

    def test_other_installation(self):
        self.assertRaises(Invalid,mod.verify_grant,self.profile,secrets.token_hex(32),self.doc)

    def test_unknown_issuer(self):
        self.assertRaises(Invalid,mod.verify_grant,self.profile,self.key,sign(SigningKey.generate(),self.data))

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(mod,'protect',lambda d,*args:d), patch.object(mod,'send') as send:
            e=mod.Enrollment(Path(tmp),self.profile)
            self.assertEqual(e.tick()['status'],'new')
            send.assert_not_called()
            send.side_effect=TimeoutError()
            self.assertRaises(TimeoutError,e.tick,True)
            original=send.call_args.args[2]['key']
            send.side_effect=None
            send.return_value=dict(order=12345678,amount=2000,seats=2,days=3,status='pending',until=self.now+300,
                                   checkout='https://pay.payos.vn/web/'+self.link)
            e=mod.Enrollment(Path(tmp),self.profile)
            self.assertEqual(e.tick()['status'],'pending')
            self.assertEqual(send.call_args.args[2]['key'],original)
            send.return_value['checkout']='https://example.org/web/'+self.link
            self.assertRaises(Invalid,e.tick)
            self.assertEqual(send.call_args.args[1],'status')
            self.assertIsNone(e.state['receipt'])

    def test_local_access(self):
        from shiftops.shop13 import app_for
        from fastapi.testclient import TestClient
        with tempfile.TemporaryDirectory() as tmp, patch.object(mod,'protect',lambda d,*args:d):
            app=app_for(mod.Enrollment(Path(tmp),self.profile),'testserver','a'*48)
            client=TestClient(app)
            self.assertEqual(client.get('/status').status_code,401)
            auth={'x-enrollment':'a'*48,'origin':'https://example.org'}
            self.assertEqual(client.post('/create',headers=auth).status_code,403)
            auth['origin']='http://testserver'
            self.assertEqual(client.post('/create',headers=auth,content=b'abc').status_code,403)
            self.assertFalse(app.state.ready)
            self.assertEqual(client.post('/create',headers=auth).status_code,400)
            self.assertFalse(app.state.ready)
            self.assertEqual(client.post('/create',headers={**auth,'x-agreement':'ops19-v1'}).status_code,200)
            self.assertTrue(app.state.ready)
