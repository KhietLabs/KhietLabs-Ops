import os,secrets,unittest,tempfile,json,sqlite3
from pathlib import Path
from shiftops.inputs import Invalid
from shiftops.scenarios import seed,payload
from shiftops import policy,attest
from shiftops.store import Store
from shiftops.teams import Teams,access
from shiftops.export import report

class Supplement(unittest.TestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.db=Store(Path(root.name)/'local.db')
        self.sid=seed(self.db,'noc')

    def send(self,code='DOC-001',at='2026-12-14T13:49:00Z'):
        attest.submit(self.db,self.sid,'106','delivery',code,at,'operator')

    def test_pending_blocks_and_two_person_enforced(self):
        self.send()
        with self.assertRaisesRegex(Invalid,'pending_review'):self.db.next(self.sid)
        with self.assertRaisesRegex(Invalid,'second_person'):attest.decide(self.db,self.sid,1,True,'Operator')
        with self.assertRaisesRegex(Invalid,'conflict'):self.send('DOC-002')
        info=self.db.page(self.sid)['info']
        self.assertEqual(info['submitted'],1)
        self.assertIn('delivery',info['gate_blocks'])

    def test_rejection_retry_and_parent(self):
        self.send()
        attest.decide(self.db,self.sid,1,False,'lead')
        with self.assertRaisesRegex(Invalid,'duplicate_reference'):self.send()
        self.send('DOC-002')
        attest.decide(self.db,self.sid,2,True,'lead')
        with self.assertRaisesRegex(Invalid,'conflict'):attest.decide(self.db,self.sid,2,False,'lead')
        child=self.db.next(self.sid)
        with self.assertRaisesRegex(Invalid,'locked'):self.send('DOC-003')
        info=self.db.page(child)['info']
        self.assertEqual(info['verified'],1)
        self.assertNotIn('delivery',info['gate_blocks'])
        self.assertFalse(info['can_confirm'])
        d=self.db.detail(child,'106')
        self.assertNotIn('ack',d['facts'])
        self.assertEqual([v['allowed'] for v in d['submissions']],[1,0])
        self.assertNotIn('106',[v['id'] for v in self.db.page(child,'gaps')['items']])
        with self.db.session() as c:
            self.assertNotIn('DOC-002',str(report(c,info,False)))
            self.assertIn('DOC-002',str(report(c,info,True,True)))

    def test_proof_window(self):
        for at in ['2026-12-14T13:40:00Z','2026-12-14T14:01:00Z']:
            with self.assertRaisesRegex(Invalid,'proof_time'):self.send(at=at)
        with self.assertRaisesRegex(Invalid,'proof_type'):
            attest.submit(self.db,self.sid,'106','closure','DOC-003','2026-12-14T13:55:00Z','aa')

    def test_receipt_late_does_not_wipe_finding(self):
        before=self.db.detail(self.sid,'106')
        self.send(at='2026-12-14T13:58:00Z')
        attest.decide(self.db,self.sid,1,True,'second')
        after=self.db.detail(self.sid,'106')
        self.assertEqual(before['reasons'],after['reasons'])
        self.assertTrue(after['reasons'])
        self.assertEqual(before['facts'],after['facts'])
        with self.assertRaises(sqlite3.DatabaseError):
            with self.db.session(True) as db:db.execute('UPDATE verdict SET allowed=0')

    def test_complete_requires_verified_classification(self):
        at='2026-12-14T14:00:00Z'
        sid=self.db.ingest('one','import',*payload('lab',[('1','0')],[('1','T1','open','aa','2026-12-14T14:10:00Z')],None,at))
        self.assertFalse(self.db.page(sid)['info']['evidence_complete'])
        attest.submit(self.db,sid,'1','classification','REF-123',at,'operator')
        attest.decide(self.db,sid,1,True,'lead',json.dumps(dict(version=1,source='log',scope='lab',eid='1',kind='classification',reference='REF-123',occurred=at,outcome='routine')))
        child=self.db.next(sid)
        self.assertTrue(self.db.page(child)['info']['can_confirm'])
        self.db.accept(child,'lead')
        self.assertTrue(self.db.page(child)['info']['ack'])

class Scope(unittest.TestCase):
    def test_direct_links(self):
        f=dict(kind='login',actor='aa',opened='2026-12-14T13:01:00Z',service='vpn',trace_ref='req-1',device_ref='term')
        b=dict(f,service='sso',opened='2026-12-14T13:16:00Z')
        self.assertEqual(policy.relationship(f,b,'one','one'),'trace_ref')
        self.assertFalse(policy.related(f,b,'one','two'))
        for changes in [dict(device_ref='diff'),dict(trace_ref='diff'),dict(opened='2026-12-14T13:16:01Z')]:
            self.assertFalse(policy.related(f,dict(b,**changes)))

    def test_permissions(self):
        for role in ['viewer','operator']:
            self.assertFalse(access(role,'GET','/api/2/export/pdf'))
            for path in ['review','accept','assume','next','reset']:
                self.assertFalse(access(role,'POST','/api/2/'+path))
        self.assertFalse(access('lead','GET','/api/team/backup'))
        self.assertFalse(access('viewer','POST','/api/3/submit'))
        self.assertTrue(access('operator','POST','/api/3/submit'))
        self.assertTrue(access('lead','POST','/api/3/review'))

    @unittest.skipUnless(os.name=='nt','DPAPI')
    def test_packed_and_previous_vaults(self):
        from shiftops.teams import protect,encode_database,decode_database
        raw=b'SQLite format 3\x00'+b'case-1234'*1500
        packed=encode_database(raw)
        self.assertLess(len(packed),len(raw))
        self.assertEqual(decode_database(packed),raw)
        self.assertEqual(decode_database(protect(raw)),raw)
        with self.assertRaisesRegex(Invalid,'vault_locked'):decode_database(protect(b'unknown'))

    @unittest.skipUnless(os.name=='nt','DPAPI')
    def test_reopen_expiry_isolation_and_rollback(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder)/'store.db'
            mgr=Teams(base)
            pw=secrets.token_urlsafe(24)
            try:
                token=mgr.login('west','ops',pw,True)['token']
                vault=mgr.open['west']
                sid=seed(vault,'noc')
                vault.add('test-user','operator',pw)
                self.assertNotIn(b'SQLite format',vault.path.read_bytes())
                self.assertNotIn(b'test-user',vault.path.read_bytes())
                self.assertNotIn(pw.encode(),vault.path.read_bytes())
                with self.assertRaisesRegex(Invalid,'login'):mgr.login('east','ops',pw)
                mgr.sessions[token][1]-=2000
                with self.assertRaisesRegex(Invalid,'session_expired'):mgr.get(token)
                mgr.open.pop('west').close()
                login=mgr.login('west','test-user',pw)
                self.assertEqual(login['identity']['role'],'operator')
                self.assertEqual(mgr.open['west'].page(sid)['info']['pending'],11)
                with self.assertRaisesRegex(Invalid,'member_exists'):mgr.open['west'].add('test-user','lead',pw)
                self.assertEqual(mgr.open['west'].detail(sid,'106')['id'],'106')
                vault=mgr.open['west']
                restored=Teams(Path(folder)/'copy.db')
                restored.root.mkdir()
                (restored.root/'team-west.klo').write_bytes(vault.path.read_bytes())
                try:
                    restored.login('west','ops',pw)
                    self.assertEqual(restored.open['west'].page(sid)['info']['pending'],11)
                finally:
                    for store in restored.open.values():store.close()
                mgr.revoke('west','test-user')
                with self.assertRaisesRegex(Invalid,'session_expired'):mgr.get(login['token'])
            finally:
                for store in mgr.open.values():store.close()
