"""P18 local regression tests. Synthetic fixture data and no external accounts."""
import time,unittest,tempfile,json,os
from pathlib import Path
from tests import test_incident_response as old,test_control_desk as prior
from shiftops import contracts18,devices18,shared17,teams
from shiftops.inputs import Invalid

class Policy(unittest.TestCase):
    setUp=old.Response.setUp
    create=old.Response.create
    enroll=old.Response.enroll
    start=old.Response.start
    post=old.Response.post
    submit=old.Response.submit
    board=old.Response.board
    seed=old.Response.seed
    groups=old.Response.groups
    claim_group=old.Response.claim_group
    def save(self,code=200,**kw):
        body=dict(site='hn',customer='Metro',reason='Tạo hợp đồng mới',revision=0,targets=[2,12,25,70])
        body.update(kw)
        return self.post('watch/contracts',code,**body).json()
    def test_old_deadlines_stay_fixed(self):
        self.start()
        self.seed(old.event(1,180))
        self.save()
        self.seed(old.event(2,180))
        self.save(409)
        self.save(customer='Other',revision=1,targets=[4,10,20,80])
        self.seed(old.event(3,180))
        d={r['ref']:r for r in self.board()['rows']}
        self.assertEqual([d[k]['sla']['deadline']-d[k]['start'] for k in ('1','2','3')],[300,120,240])
        self.assertEqual(self.board(risk='breach')['total'],1)
        self.assertEqual(self.groups(),[])
        m=self.c.get('/api/watch/performance?customer=METRO').json()
        self.assertEqual(m['total']['breach'],1)
        self.assertEqual(m['total']['total'],1)
        self.assertEqual(m['customers'],['METRO','OTHER'])
        self.assertEqual(self.c.get('/api/watch/performance?customer=*').json()['total']['total'],1)
        self.assertEqual(len(self.c.get('/api/watch/contracts').json()['history']),2)
    def test_reset_and_aliases(self):
        self.start()
        self.save(site='Hn')
        self.seed(old.event(1,150))
        self.save(reset=True,revision=1)
        self.seed(old.event(2,150))
        self.assertEqual(self.board(risk='breach')['total'],1)
        self.assertEqual(len(self.c.get('/api/watch/contracts').json()['current']),1)
        self.assertIn('METRO / v1',self.post('watch/handoff').json()['content'])
    def test_group_custom_deadline_and_followup(self):
        self.start()
        self.save()
        self.seed(old.event(1,170),old.event(2,170))
        self.assertEqual(self.board(risk='breach')['total'],2)
        self.claim_group(self.groups()[0])
        r=self.board(risk='late')
        self.assertEqual(r['total'],2)
        for x in r['rows']:self.assertTrue(115<=x['due']-int(time.time())<=120)
    def test_recovery_preserves_customer(self):
        self.start()
        self.save()
        row=old.event(111,180)
        self.seed(row)
        self.save(revision=1,customer='Other')
        self.seed(dict(row,r_clock=str(int(time.time())-1),r_eventid='222'))
        r=self.board()['rows'][0]
        self.assertEqual(r['policy18']['customer'],'METRO')
        self.assertEqual(r['sla']['deadline'],r['start']+120)
    def test_bad_contracts(self):
        self.start()
        for entry in ([1,10,20,0],[20,1,4,5],[2,3,4],[2,3,4,10081]):
            self.save(422,targets=entry)
        self.save(422,customer='<>')
        self.assertEqual(self.c.get('/api/watch/contracts').json()['current'],[])
    def test_local_only(self):
        for url in ['contracts','devices','resilience']:
            self.assertEqual(self.c.get('/api/watch/'+url).status_code,401)
            self.assertFalse(shared17.permitted('GET','/api/watch/'+url))
            self.assertFalse(shared17.permitted('POST','/api/watch/'+url))
        self.start()
        self.assertFalse(self.c.get('/api/watch/devices').json()['enabled'])
        self.assertFalse(self.c.get('/api/watch/resilience').json()['guard']['enabled'])
    def test_unauthorized_write(self):
        for who in [dict(role='admin',mfa=True,shared=True),dict(role='operator',mfa=True),dict(role='admin',mfa=False)]:
            token=teams.viewer.set(who)
            try:self.assertRaisesRegex(Invalid,'role',contracts18.apply,None,None)
            finally:teams.viewer.reset(token)

class Device(unittest.TestCase):
    def test_missing_registry_denies(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            self.assertRaisesRegex(Invalid,'private_bind',devices18.Registry,Path(tmp)/'missing18')
    def test_expiry(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'device-test'
            root.mkdir()
            devices18.register(root,{'test':dict(name='desk-01')})
            reg=devices18.Registry(root)
            self.assertEqual(reg.identify('test'),'desk-01')
            self.assertIsNone(reg.identify('unknown'))
            reg.data['expires']=int(time.time())-1
            self.assertIsNone(reg.identify('test'))
            self.assertNotIn('test',json.dumps(reg.public()))
