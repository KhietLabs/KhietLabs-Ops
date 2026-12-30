import json,time,unittest,ssl
from unittest.mock import patch
from shiftops import wan24,shared17,teams
from shiftops.inputs import Invalid
from tests import test_sla_contracts

class Wan(unittest.TestCase):
    setUp=test_sla_contracts.Policy.setUp
    create=test_sla_contracts.Policy.create
    enroll=test_sla_contracts.Policy.enroll
    start=test_sla_contracts.Policy.start
    post=test_sla_contracts.Policy.post
    path24='/api/watch/wan24'
    def test_limits(self):
        fake=lambda:dict(ok=True,edge='HKG',ms=15)
        probe=wan24.Probe(fake,0)
        probe.start()
        with self.assertRaises(Invalid):probe.start()
        for i in range(100):
            if not probe.read()['running']:break
            time.sleep(.01)
        self.assertEqual(probe.read()['ok'],6)
        self.assertEqual(probe.read()['p95'],15)
    def test_failed_results(self):
        self.assertIsNone(wan24.summary([dict(ok=False)])['median'])
        x=wan24.summary([dict(ok=True,ms=t,edge='SIN') for t in [8,1,7,21]]+[dict(ok=False)])
        self.assertEqual((x['p95'],x['median'],x['failed']),(21,7.5,1))
    def test_no_other_host_or_redirect(self):
        with patch('shiftops.wan24.http.client.HTTPSConnection') as http,patch('shiftops.wan24.secrets.token_hex',return_value='a'*32):
            conn=http.return_value
            r=conn.getresponse.return_value
            r.getheader.return_value='no-store'
            r.read.return_value=json.dumps(dict(nonce='a'*32,edge='SIN',service='KhietLabs-WAN-24')).encode()
            r.status=302
            self.assertFalse(wan24.sample()['ok'])
            r.status=200
            self.assertTrue(wan24.sample()['ok'])
            self.assertEqual(http.call_args.args[0],wan24.HOST)
            self.assertEqual(conn.request.call_args.args[1],'/wan24/ping?nonce='+'a'*32)
            r.read.return_value=b'{"nonce":"stale"}'
            self.assertFalse(wan24.sample()['ok'])
            r.read.return_value=b'x'*1025
            self.assertFalse(wan24.sample()['ok'])
            conn.request.side_effect=ssl.SSLError('test')
            self.assertEqual(wan24.sample()['error'],'tls')
    def test_private(self):
        for role in ('operator','viewer','lead'):
            for method in ('GET','POST'):self.assertFalse(teams.access(role,method,self.path24))
        self.assertFalse(shared17.permitted('GET',self.path24))
        self.assertFalse(shared17.permitted('POST',self.path24))
        self.assertEqual(self.c.get(self.path24).status_code,401)
    def test_admin_only_fixed_input(self):
        self.start()
        self.app.state.wan24=wan24.Probe(lambda:dict(ok=True,edge='SIN',ms=4),0)
        self.assertEqual(self.c.get(self.path24).json()['attempts'],0)
        self.post('watch/wan24',422,host='other.invalid')
        self.post('watch/wan24')
        self.post('watch/wan24',422)
        self.assertGreater(self.c.get(self.path24).json()['wait'],0)
