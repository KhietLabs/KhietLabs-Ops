import os,tempfile,time,unittest,secrets,base64,json,hashlib
from pathlib import Path
from unittest.mock import patch
from nacl.signing import SigningKey
from fastapi.testclient import TestClient
from shiftops import factors,teams,business as biz,publisher
from shiftops.server import make_app
from shiftops.inputs import Invalid
from shiftops.signals import sample

def document(root,expire=None):
    signer=SigningKey.generate()
    grant=dict(customer='Test',team='trial',edition='business',serial=secrets.token_hex(16),seats=2,expires=expire)
    f=root/'unit.json'
    f.write_text(json.dumps(dict(grant=grant,signature=signer.sign(biz.canonical(grant)).signature.hex())))
    return f,bytes(signer.verify_key).hex()

class Licenses(unittest.TestCase):
    def test_modified_fields(self):
        with tempfile.TemporaryDirectory() as d:
            f,key=document(Path(d))
            with patch.object(publisher,'PUBLIC',key):
                self.assertEqual(biz.entitlement(f)['seats'],2)
                f.write_text(f.read_text().replace('trial','other'))
                with self.assertRaises(Invalid):biz.entitlement(f)
    def test_wrong_publisher_and_expiry(self):
        with tempfile.TemporaryDirectory() as d:
            f,key=document(Path(d),'2000-01-01')
            self.assertRaises(Invalid,biz.entitlement,f)
            with patch.object(publisher,'PUBLIC',key):
                self.assertTrue(biz.Office(f,Path(d)/'business.db').expired())
    def test_secret_box(self):
        pwd=secrets.token_hex(20)
        data=biz.seal(b'plaintext',pwd)
        self.assertNotIn(b'plaintext',data)
        self.assertEqual(biz.unseal(data,pwd),b'plaintext')
        self.assertRaises(Invalid,biz.unseal,data,pwd+'x')
        self.assertRaises(Invalid,biz.unseal,data[:-1],pwd)

@unittest.skipUnless(os.name=='nt','Windows DPAPI')
class Enterprise(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root=Path(directory.name)
        f,key=document(self.root)
        fix=patch.object(publisher,'PUBLIC',key)
        fix.start()
        self.addCleanup(fix.stop)
        self.path=self.root/'business.db'
        self.office=biz.Office(f,self.path)
        self.app=make_app(self.path,'testserver',self.office)
        self.teams=self.app.state.teams
        self.addCleanup(lambda:[v.close() for v in self.teams.open.values()])
        self.c=TestClient(self.app,headers={'origin':'http://testserver','x-shift':'1'})
        self.addCleanup(self.c.close)
        self.pwd=secrets.token_urlsafe(23)
    def post(self,url,code=200,**data):
        result=self.c.post('/api/'+url,json=data)
        self.assertEqual(result.status_code,code,(url,result.status_code,result.json().get('error') if result.status_code!=200 else ''))
        return result
    def create(self,complete=True):
        code=self.office.code
        self.office.link_to('http://testserver')
        body=self.post('team/login',team='trial',name='admin',password=self.pwd,activation=code,create=True).json()
        self.assertNotIn(code,self.office.link.read_text())
        self.c.headers.update({'x-workspace':body['token']})
        if complete:self.enroll()
    def enroll(self):
        self.key=self.post('team/seed').json()['seed']
        otp=factors.code(base64.b32decode(self.key),int(time.time())//30)
        previous=self.c.headers['x-workspace']
        result=self.post('team/factor',seed=self.key,otp=otp,password=self.pwd).json()
        self.recovery=result['recovery']
        self.assertNotIn(previous,self.teams.sessions)
        self.c.headers.update({'x-workspace':result['token']})
    def test_pre_setup(self):
        self.assertEqual(self.c.get('/api/start').status_code,401)
        self.assertEqual(self.c.get('/api/office').status_code,401)
        self.post('team/login',422,team='trial',name='admin',password=self.pwd,create=True)
        self.post('team/login',422,team='other',name='admin',password=self.pwd,create=True,activation=self.office.code)
        self.assertFalse(self.path.exists())
    def test_mandatory_enrollment(self):
        code=self.office.code
        self.create(False)
        self.assertFalse(self.c.get('/api/office').json()['identity']['mfa'])
        self.assertEqual(self.c.get('/api/start').status_code,403)
        self.post('team/login',422,team='trial',name='admin',password=self.pwd,activation=code,create=True)
        self.enroll()
        self.assertEqual(self.c.get('/api/start').json()['shifts'],[])
        self.assertIsNone(self.c.get('/api/office').json()['signals'])
        self.post('team/factor',403,seed='',password=self.pwd,otp='000000')
        self.post('team/controls',403,enabled=False)
    def test_empty_and_no_demonstrations(self):
        self.create()
        self.post('demo/noc',403)
        self.post('archive/open',403)
        self.assertEqual(self.c.get('/api/signals').json(),{'origin':'empty'})
        self.assertEqual(self.c.get('/api/cases').json(),{'empty':True})
        self.assertEqual(self.c.get('/api/office').json()['users'],1)
        self.assertFalse(self.path.exists())
    def test_limit_and_disabled_account(self):
        self.create()
        self.post('team/add',name='first',role='viewer',password=self.pwd)
        self.post('team/add',422,name='second',role='operator',password=self.pwd)
        self.post('team/disable',name='first')
        self.post('team/add',name='second',role='operator',password=self.pwd)
        self.assertEqual(self.c.get('/api/office').json()['users'],2)
    def test_restricted_when_expired(self):
        self.create()
        self.office.grant['expires']='2020-01-01'
        self.post('team/add',403,name='first',role='viewer',password=self.pwd)
        self.assertEqual(self.c.get('/api/start').status_code,200)
        self.post('team/snapshot')
    def test_automatic_and_manual_restore(self):
        self.create()
        self.office.snapshot()
        self.assertIsNone(self.office.snapshot())
        r=self.post('team/snapshot').json()
        src=next(self.office.folder.glob('*'+r['sha256'][:12]+'.klo'))
        dest=self.root/'recovered'
        file=biz.restore(src,dest,self.office.grant)
        self.assertEqual(biz.sanity(teams.decode_database(file.read_bytes()),'trial'),1)
        self.assertRaises(Invalid,biz.restore,src,dest,self.office.grant)
        self.assertRaises(Invalid,biz.restore,src,self.root/'other',dict(self.office.grant,team='other'))
        self.assertRaises(Invalid,teams.Vault,file)
    def test_encrypted_portable_restore(self):
        self.create()
        pwd=secrets.token_hex(17)
        r=self.post('team/portable',password=pwd)
        src=self.root/'copy.klb'
        src.write_bytes(r.content)
        self.assertNotIn(b'SQLite format',r.content)
        self.assertRaises(Invalid,biz.restore,src,self.root/'bad',self.office.grant,pwd+'x')
        self.assertFalse((self.root/'bad').exists())
        target=biz.restore(src,self.root/'good',self.office.grant,pwd)
        self.assertTrue(target.exists())
    def test_logout(self):
        self.create()
        self.post('team/logout')
        self.assertEqual(self.c.get('/api/office').status_code,401)
