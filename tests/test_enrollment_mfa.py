import base64
import json
import os
from pathlib import Path
import secrets
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from shiftops import linkkit,wan,continuity11,factors,teams,business
from shiftops.inputs import Invalid
from . import test_business_package,test_hub_sessions


class Profiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grant={'team':'trial','customer':'Test'}
        cls.kit=linkkit.generate(cls.grant,'100.90.0.5','100.90.0.6',['HN1'])
        cls.node=cls.kit['profiles'][0]
        cls.payload=base64.b64decode(cls.node['file'])
    def test_vpn_boundaries(self):
        for host in ('100.64.0.1','100.127.255.254','10.0.0.9','192.168.1.2'):
            self.assertEqual(str(linkkit.local_address(host)),host)
        for host in ('100.63.255.255','100.128.0.0','8.8.8.8','0.0.0.0','::1','not-an-ip'):
            self.assertRaises(ValueError,linkkit.local_address,host)
    def test_no_public_duplicate_or_loopback_kits(self):
        for a,b in [('127.0.0.1',''),('1.1.1.1',''),('10.0.0.1','10.0.0.1')]:
            self.assertRaises(ValueError,linkkit.generate,self.grant,a,b,['AA'])
    def test_labels(self):
        for value in [['AA','AA'],['STANDBY'],['SYNC'],['../folder'],[],['S'+str(i) for i in range(17)]]:
            self.assertRaises(Invalid,linkkit.generate,self.grant,'10.0.0.1','',value)
    def test_code_scope_and_integrity(self):
        self.assertNotIn(b'PRIVATE KEY',self.payload)
        self.assertRaises(Invalid,linkkit.unpack,self.grant,self.payload,self.kit['profiles'][1]['code'])
        self.assertRaises(Invalid,linkkit.unpack,dict(self.grant,team='other'),self.payload,self.node['code'])
        self.assertRaises(Invalid,linkkit.unpack,self.grant,self.payload[:-1],self.node['code'])
    def test_two_hosts(self):
        data=linkkit.generate(self.grant,'10.0.0.1','',['AA'])['profiles']
        self.assertEqual(len(data),2)
        doc=linkkit.unpack(self.grant,base64.b64decode(data[1]['file']),data[1]['code'])
        self.assertNotIn('standby',doc['cfg'])
        self.assertNotIn('sync.pem',doc['files'])
    @unittest.skipUnless(os.name=='nt','Windows DPAPI')
    def test_sealed_profile(self):
        with tempfile.TemporaryDirectory() as f:
            root=Path(f)
            linkkit.prepare(root,self.grant,self.payload,self.node['code'],'PRIMARY')
            path,passwords=linkkit.load(root)
            self.assertNotIn(passwords[0].encode(),(path.parent/'access.klo').read_bytes())
            self.assertIn(b'ENCRYPTED PRIVATE KEY',(path.parent/'node.pem').read_bytes())
            path.write_bytes(path.read_bytes()+b' ')
            self.assertRaisesRegex(Invalid,'kit_modified',linkkit.load,root)


@unittest.skipUnless(os.name=='nt','Windows DPAPI')
class Guard(unittest.TestCase):
    setUp=test_business_package.Enterprise.setUp
    post=test_business_package.Enterprise.post
    enroll=test_business_package.Enterprise.enroll
    create=test_business_package.Enterprise.create

    def test_rotation_during_enrollment(self):
        self.create(False)
        prior=self.c.headers['x-workspace']
        self.enroll()
        self.assertNotEqual(prior,self.c.headers['x-workspace'])
        self.assertEqual(self.c.get('/api/team/continuity',headers={'x-workspace':prior}).status_code,401)
        self.assertEqual(self.c.get('/api/team/continuity').status_code,200)
    def test_reauthentication_throttle(self):
        self.create()
        for i in range(6):
            response=self.post('team/kits',422,primary='10.0.0.1',sites=['AA'],password=self.pwd+'x')
            self.assertEqual(response.json()['error'],'rate_limited' if i==5 else 'reauth')
    def test_admin_limits(self):
        self.create()
        self.teams.open['trial'].add('lead','lead',self.pwd)
        token=self.teams.login('trial','lead',self.pwd)['token']
        self.c.headers.update({'x-workspace':token})
        self.enroll()
        self.post('team/kits',403,password=self.pwd,primary='10.0.0.1',sites=['AA'])
        self.post('team/continuity',403,password=self.pwd,action='receive')
        self.assertEqual(self.c.get('/api/team/receipt?code=1').status_code,403)
    def test_offline_rotation(self):
        from shiftops.rotate_link import replace
        self.create()
        v=self.teams.open['trial']
        params=self.office.grant,'10.9.8.7','',['HN']
        first=linkkit.generate(*params)['profiles'][0]
        second=linkkit.generate(*params)['profiles'][0]
        linkkit.prepare(self.office.root,self.office.grant,base64.b64decode(first['file']),first['code'],'PRIMARY')
        path=linkkit.load(self.root)[0]
        original=path.read_bytes()
        self.assertRaises(Invalid,replace,self.office,v,base64.b64decode(second['file']),second['code'],'HN')
        self.assertEqual(path.read_bytes(),original)
        replace(self.office,v,base64.b64decode(second['file']),second['code'],'PRIMARY')
        self.assertNotEqual(linkkit.load(self.root)[0].read_bytes(),original)
        self.assertEqual(next(self.root.glob('former-*/fleet.json')).read_bytes(),original)

    def test_recovery_requires_actual_standby(self):
        self.create()
        self.assertEqual(self.post('team/continuity',422,password=self.pwd,action='receive').json()['error'],'standby_only')
        self.assertEqual(self.post('team/continuity',422,password=self.pwd,action='enable',phrase=self.pwd).json()['error'],'backup_password')
    def test_credential_binding(self):
        self.create()
        recovery=self.app.state.network.recovery
        peer=SimpleNamespace(group='test',identity='pin1')
        recovery.network.node=SimpleNamespace(replica=peer)
        recovery.configure('receive','')
        self.assertTrue(recovery.enabled('receive'))
        peer.identity='pin2'
        self.assertFalse(recovery.enabled('receive'))
        self.assertRaises(Invalid,recovery.receive,'pin1',None,None)
    def test_block_site_credential(self):
        self.create()
        recovery=self.app.state.network.recovery
        recovery.network.node=SimpleNamespace(replica=SimpleNamespace(group='group',identity='sync'))
        recovery.configure('receive','')
        self.assertRaisesRegex(Invalid,'unauthorized',recovery.receive,'site',None,None)
    def test_backup_persists_config_without_cleartext(self):
        self.create()
        recovery=self.app.state.network.recovery
        recovery.network.node=SimpleNamespace(mirror=SimpleNamespace(group='id',route=('10.1.1.1',8743,'pin')))
        phrase=secrets.token_hex(24)
        with patch.object(recovery,'send') as send:
            recovery.configure('enable',phrase)
            send.assert_called_with(True)
        self.assertNotIn(phrase.encode(),recovery.settings.read_bytes())
        second=continuity11.Recovery(self.office,recovery.network)
        self.assertTrue(second.enabled('send'))
        self.assertEqual(second.state['passphrase'],phrase)
        second.configure('pause','')
        self.assertIsNone(second.state['passphrase'])


@unittest.skipUnless(os.name=='nt','Windows DPAPI')
class Receipts(unittest.TestCase):
    setUp=test_business_package.Enterprise.setUp
    post=test_business_package.Enterprise.post
    enroll=test_business_package.Enterprise.enroll
    create=test_business_package.Enterprise.create
    setup_order=test_hub_sessions.Accounts.setup_order
    doc=test_hub_sessions.Accounts.doc
    def test_preview_no_mutation(self):
        self.setup_order()
        preview=self.post('team/preview',document=self.doc()).json()
        self.assertEqual(preview['amount'],self.obj['amount'])
        self.assertNotIn('link',preview)
        self.assertEqual(self.c.get('/api/team/admin').json()['orders'],[])
    def test_close_pending(self):
        self.setup_order()
        self.post('team/billing',document=self.doc())
        self.post('team/billing',422,document=self.doc(kind='cancelled',amount=2))
        self.post('team/billing',document=self.doc(kind='cancelled'))
        self.post('team/billing',422,document=self.doc(kind='receipt',settled=int(time.time())))
        self.post('team/billing',document=self.doc(order=282))
        rows=self.c.get('/api/team/admin').json()['orders']
        self.assertEqual([x['status'] for x in rows],['pending','cancelled'])
        self.assertFalse(rows[1]['url'])
        self.assertEqual(self.office.grant['seats'],2)
    def test_receipt_reexport_and_replay(self):
        self.setup_order()
        doc=self.doc(kind='receipt',settled=int(time.time()))
        self.post('team/billing',document=doc)
        self.assertEqual(self.c.get('/api/team/receipt?code=281').json(),json.loads(doc))
        self.post('team/billing',422,document=doc)
