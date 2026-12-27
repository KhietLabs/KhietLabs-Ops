import base64,copy,json,os,secrets,tempfile,time,unittest
from pathlib import Path
from shiftops import remediation as soc,workload,continuity,exchange,factors,overrides,operations
from shiftops.inputs import Invalid,instant
from shiftops.store import Store
from shiftops.teams import access
from shiftops.server import make_app
from fastapi.testclient import TestClient

class Cases(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads((soc.ROOT/'cases.json').read_bytes())
        self.raw=lambda:json.dumps(self.doc).encode()
        self.parse=lambda:soc.inspect(self.raw())
    def test_reference(self):
        sample=soc.inspect()
        self.assertEqual(sample['catalog']['count'],1867)
        self.assertEqual(len(sample['rows']),10)
        self.assertEqual(sum(bool(x['kev']) for x in sample['rows']),6)
        self.assertTrue(sample['sample'])
    def test_states(self):
        self.assertEqual({r['status'] for r in self.parse()['rows']},{'missing','unassigned','closed','waiting','mismatch','matched'})
    def test_receipt_order(self):
        self.doc['receipts'][0]['by']=self.doc['tickets'][0]['owner']
        self.doc['receipts'][0]['at']='2026-12-24T11:59:59Z'
        self.assertEqual(self.parse()['rows'][0]['status'],'mismatch')
        self.doc['receipts'][0]['at']=self.doc['tickets'][0]['assigned']
        r=next(r for r in self.parse()['rows'] if r['id']=='SOC-418')
        self.assertEqual(r['status'],'matched')
    def test_keys(self):
        for k in ('cases','tickets','receipts'):
            self.doc[k].append(self.doc[k][0])
            with self.assertRaises(Invalid):self.parse()
            self.doc[k].pop()
    def test_closed_input(self):
        self.doc['tickets'][0]['extra']='not allowed'
        with self.assertRaisesRegex(Invalid,'case_fields'):self.parse()
    def test_missing_link(self):
        self.doc['tickets'][0]['case']='other'
        with self.assertRaisesRegex(Invalid,'ticket_link'):self.parse()
    def test_future(self):
        self.doc['receipts'][0]['at']='2026-12-24T14:00:01Z'
        with self.assertRaisesRegex(Invalid,'receipt_link'):self.parse()
    def test_boundary(self):
        self.doc['cases'][0]['due']='2026-12-24T21:00:00+07:00'
        self.assertEqual(sum(x['late'] for x in self.parse()['rows']),3)
    def test_case_id(self):
        self.doc['cases'][0]['site']='=bad'
        with self.assertRaises(Invalid):self.parse()
    def test_size(self):
        self.doc['receipts']=[{}]*5001
        with self.assertRaisesRegex(Invalid,'case_limit'):self.parse()
    def test_catalog_date(self):
        self.doc['cases'][0]['cve']='CVE-2026-11111'
        result=soc.evaluate(self.doc,dict(sha256='test',entries={'CVE-2026-11111':['2026-12-25','2027-01-31']}))
        self.assertFalse(next(r for r in result['rows'] if r['id']=='SOC-418')['kev'])
    def test_duplicate_json(self):
        with self.assertRaisesRegex(Invalid,'duplicate_json_key'):soc.inspect(b'{"a":0,"a":1}')
    def test_modified_catalog(self):
        d=dict(dateReleased='2026-12-23T09:00:00Z',count=2,vulnerabilities=[])
        with self.assertRaises(Invalid):soc.project(json.dumps(d).encode())
    def test_order_independent_labels(self):
        first=self.parse()['rows']
        for k in ('cases','tickets','receipts'):self.doc[k].reverse()
        self.assertEqual(first,self.parse()['rows'])
    def test_roles(self):
        for role in ['operator','lead','viewer']:
            self.assertFalse(access(role,'GET','/api/team/seal'))
            self.assertFalse(access(role,'POST','/api/team/controls'))
            self.assertEqual(access(role,'POST','/api/cases/decide'),role=='lead')
            self.assertEqual(access(role,'POST','/api/exceptions'),role=='lead')
            self.assertEqual(access(role,'POST','/api/cases/register'),role!='viewer')

class Storage(unittest.TestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.store=Store(Path(root.name)/'test.db')
        self.user=dict(name='worker',team='lab')
        self.result=soc.inspect((soc.ROOT/'cases.json').read_bytes())
    def run_case(self):
        return soc.register(self.store,self.result,self.user)['run']
    def test_dedup(self):
        self.run_case()
        with self.assertRaisesRegex(Invalid,'conflict'):self.run_case()
        self.assertEqual(len(soc.ledger(self.store)),1)
    def test_scope(self):
        self.user['team']='east'
        with self.assertRaisesRegex(Invalid,'team_scope'):self.run_case()
    def test_no_sample(self):
        with self.assertRaisesRegex(Invalid,'team_scope'):soc.register(self.store,soc.inspect(),self.user)
    def test_monitor(self):
        with self.assertRaisesRegex(Invalid,'case_decision'):soc.decide(self.store,self.run_case(),'SOC-418','monitor','lead')
    def test_register(self):
        k=self.run_case()
        soc.decide(self.store,k,'SOC-418','escalate','ops')
        with self.assertRaisesRegex(Invalid,'conflict'):soc.decide(self.store,k,'SOC-418','verify','ops')
        self.assertEqual(soc.retrieve(self.store,k)['actions']['SOC-418']['action'],'escalate')
    def test_closed_run(self):
        k=self.run_case()
        self.result.update(digest='next')
        self.run_case()
        with self.assertRaisesRegex(Invalid,'locked'):soc.decide(self.store,k,'SOC-418','verify','ops')
    def test_rollback(self):
        self.run_case()
        self.result.update(digest='older',at='2026-01-01T00:00:00Z')
        with self.assertRaisesRegex(Invalid,'older_snapshot'):self.run_case()
    def apply(self,rev=0,kind='off',stop='2026-12-15T00:00:00Z'):
        return overrides.save(self.store,0,rev,'lead','NYC','2026-12-14T14:00:00Z',stop,kind)
    def current(self):
        with self.store.session() as db:return overrides.load(db)
    def test_coverage(self):
        self.apply()
        r=operations.coverage(operations.DEFAULT,'2026-12-14T17:00:00Z',self.current()[1])
        self.assertEqual((r['on'],r['uncovered']),(0,360))
        self.assertEqual(r['gaps'],[[360,720]])
    def test_week(self):
        self.apply(stop='2026-12-17T17:00:00Z')
        out=overrides.week(operations.DEFAULT,'2026-12-14T17:00:00Z',self.current()[1])
        self.assertEqual([d['uncovered'] for d in out],[360,360,360,0,0,0,0])
    def test_overlap(self):
        self.apply()
        with self.assertRaisesRegex(Invalid,'overlap'):self.apply(1,'on')
    def test_undo(self):
        self.apply()
        overrides.save(self.store,0,1,'lead',cancel=1)
        self.assertEqual(self.current(),(2,[]))
        with self.assertRaisesRegex(Invalid,'conflict'):overrides.save(self.store,0,2,'lead',cancel=1)
    def test_extra(self):
        self.apply(kind='on',stop='2026-12-15T01:00:00Z')
        result=operations.coverage(operations.DEFAULT,'2026-12-15T00:00:00Z',self.current()[1])
        self.assertTrue(result['sites'][3]['on'])
    def test_unsupported_site_change(self):
        self.apply()
        with self.assertRaisesRegex(Invalid,'override_site'):operations.save_roster(self.store,operations.DEFAULT[:-1],0)
    def test_stale(self):
        self.apply()
        with self.assertRaisesRegex(Invalid,'conflict'):self.apply()
    def test_minutes(self):
        for t in ['2026-12-14T14:00:00Z','2026-12-14T14:01:02Z','2027-02-15T12:00:00Z']:
            with self.assertRaisesRegex(Invalid,'interval'):self.apply(stop=t)
    def test_log(self):
        pub=exchange.init(self.store,'HAN')['pub']
        prev=continuity.seal(self.store)
        with self.store.session(True) as db:db.execute("INSERT INTO activity(actor,action) VALUES('x','test')")
        current=continuity.seal(self.store)
        self.assertEqual(len(continuity.verify(current,pub,prev)['records']),1)
        with self.assertRaises(Invalid):continuity.verify(current,pub,current)
        with self.assertRaises(Invalid):continuity.verify(prev,pub,current)
        current['body']['records'][0]['actor']='y'
        with self.assertRaises(Invalid):continuity.verify(current,pub)
    def test_bad_key(self):
        exchange.init(self.store,'HAN')
        with self.assertRaises(Invalid):continuity.verify(continuity.seal(self.store),'00'*32)
    def test_gap(self):
        exchange.init(self.store,'HAN')
        with self.store.session(True) as db:db.execute("INSERT INTO activity(id,actor) VALUES(2,'a')")
        with self.assertRaisesRegex(Invalid,'audit_gap'):continuity.seal(self.store)

class Endpoints(unittest.TestCase):
    def test_cohorts(self):
        out=json.loads((soc.ROOT/'workload.json').read_bytes())['cuts']
        self.assertEqual(len([r for r in out if r.get('after8')]),1065)
        self.assertEqual(max(out,key=lambda r:r['work'])['after8']['still'],1846)
        for r in out[:-2]:
            self.assertEqual(r['after8']['still']+r['after8']['out'],r['work'])
            self.assertLessEqual(r['after8']['gained'],r['unowned'])
    def test_partial(self):
        data=','.join(workload.FIELDS)+'\nA,New,1/2/2026 05:00,0,a,?,1,0,0\nA,Active,1/2/2026 16:00,1,b,x,1,0,0\nA,Closed,1/2/2026 17:12,2,b,x,1,0,0\n'
        cuts=workload.analyze(data.encode())['cuts']
        self.assertEqual(cuts[0]['after8'],dict(still=1,gained=1,out=0))
        self.assertFalse(any('after8' in row for row in cuts[1:]))
    @unittest.skipUnless(os.name=='nt','DPAPI')
    def test_admin_policy(self):
        with tempfile.TemporaryDirectory() as d:
            app=make_app(Path(d)/'test.db','testserver')
            hdr={'origin':'http://testserver','x-shift':'1'}
            with TestClient(app,headers=hdr) as c:
                p=secrets.token_urlsafe(24)
                def post(k,**data):return c.post('/api/team/'+k,json=data)
                def logged(name,create=False):
                    reply=post('login',team='lab',name=name,password=p,create=create)
                    self.assertEqual(reply.status_code,200)
                    c.headers['x-workspace']=reply.json()['token']
                self.assertEqual(c.get('/api/team/seal').status_code,401)
                logged('admin-a',True)
                pub=post('station',site='HAN').json()['pub']
                self.assertEqual(c.get('/api/team/seal').status_code,422)
                self.assertEqual(post('controls',enabled=True).status_code,422)
                seed=factors.generate()
                self.assertEqual(post('factor',password=p,seed=seed,otp=factors.code(base64.b32decode(seed),int(time.time())//30)).status_code,200)
                self.assertEqual(post('controls',enabled=True).status_code,200)
                one=c.get('/api/team/seal').json()
                self.assertEqual(post('add',name='lead-b',role='lead',password=p).status_code,200)
                two=c.get('/api/team/seal').json()
                self.assertTrue(continuity.verify(two,pub,one))
                logged('lead-b')
                self.assertEqual(post('station',site='LON').status_code,403)
                self.assertEqual(c.post('/api/cases/decide',json={}).json()['error'],'mfa_policy')
                self.assertEqual(c.get('/api/cases').status_code,200)
                app.state.teams.open['lab'].close()
