import tempfile,time,unittest,json
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from shiftops import watch14 as w,teams
from shiftops.server import WatchAction
from shiftops.inputs import Invalid
from shiftops.store import Store
from tests import test_business_package as p9

class Board(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.store=Store(Path(d.name)/'qa.db')
        with self.store.session(True) as db:
            db.execute('CREATE TABLE member(name TEXT PRIMARY KEY,role TEXT,active INTEGER)')
            db.executemany('INSERT INTO member VALUES(?,?,1)',[('first','operator'),('second','operator'),('boss','lead'),('reader','viewer')])
        self.key=self.do('first','open',0,note='ISP issue',site='HAN',title='Branch connectivity',severity='critical')['id']
    def do(self,name,action,rev,**kw):
        token=teams.viewer.set(dict(name=name,role={'boss':'lead','reader':'viewer'}.get(name,'operator')))
        info=teams.request_info.set(('',None,None))
        try:return w.act(self.store,WatchAction(action=action,id=getattr(self,'key',''),rev=rev,**kw))
        finally:
            teams.viewer.reset(token)
            teams.request_info.reset(info)
    def first(self):
        return next(x for x in w.snapshot(self.store)['rows'] if x['id']==self.key)
    def test_claim_concurrent(self):
        def claim(name):
            try:self.do(name,'claim',1)
            except Invalid as exc:return str(exc)
            return 'ok'
        with ThreadPoolExecutor(max_workers=2) as p:
            self.assertCountEqual(p.map(claim,['first','second']),['ok','conflict'])
        self.assertEqual(self.first()['rev'],2)
    def test_transfer(self):
        self.do('first','claim',1)
        self.do('first','offer',2,target='second',note='check ISP')
        self.assertEqual(self.first()['owner'],'first')
        self.assertRaises(Invalid,self.do,'boss','accept',3)
        self.assertRaises(Invalid,self.do,'first','close',3,note='test')
        self.do('second','accept',3)
        self.assertEqual(self.first()['owner'],'second')
        self.assertRaises(Invalid,self.do,'first','note',4,note='test')
        self.do('second','close',4,note='ISP verified')
        self.assertRaises(Invalid,self.do,'second','reopen',5,note='test')
        self.do('boss','reopen',5,note='test')
        self.assertEqual(self.first()['owner'],'boss')
    def test_unauthorized(self):
        self.assertRaises(Invalid,self.do,'reader','claim',1)
        self.do('first','claim',1)
        for target in ['first','nobody','reader']:
            self.assertRaises(Invalid,self.do,'first','offer',2,target=target,note='review now')
        self.assertRaises(Invalid,self.do,'first','close',2,note='...')
        self.assertRaises(Invalid,self.do,'second','takeover',2,note='override')
    def test_deadline(self):
        self.do('first','claim',1)
        at=w.stamp()
        with patch.object(w,'stamp',return_value=at+400):
            self.assertTrue(self.first()['late'])
            self.do('first','escalate',2,note='ISP waiting')
            self.assertTrue(self.first()['late'])
    def test_disabled_handoff_and_escalation(self):
        self.do('first','claim',1)
        self.do('first','offer',2,target='second',note='handoff')
        with self.store.session(True) as db:db.execute("UPDATE member SET active=0 WHERE name='second'")
        self.assertTrue(self.first()['absent'])
        self.do('first','cancel',3)
        self.do('first','escalate',4,note='urgent')
        self.assertRaises(Invalid,self.do,'first','confirm',5)
        self.do('boss','confirm',5)
        self.assertEqual(self.first()['stage'],'active')
    def test_provider_history(self):
        body=dict(id='github-123456',source='github',status='investigating',title='Issue',severity='minor',services=[],start=1,updated=4,url='')
        with self.store.session(True) as db:
            w.schema(db)
            self.assertEqual(w.ingest(db,body),'added')
            self.assertEqual(w.ingest(db,body),'unchanged')
            self.assertEqual(w.ingest(db,dict(body,status='resolved',updated=6)),'updated')
            self.assertEqual(w.ingest(db,dict(body,updated=5)),'unchanged')
        rows=w.snapshot(self.store)['rows']
        self.assertEqual(len(rows),2)
        self.assertEqual(next(x for x in rows if x['source']=='github')['stage'],'new')
    def test_stale(self):
        with patch.object(w,'fetch',side_effect=OSError('offline')):
            self.assertTrue(all(f['error'] for f in w.sync(self.store)['feeds']))
            self.assertRaises(Invalid,w.sync,self.store)
        self.assertEqual(self.first()['stage'],'new')
    def test_access(self):
        for action in ('sync','action'):
            self.assertFalse(teams.access('viewer','POST','/api/watch/'+action))
        self.assertTrue(teams.access('lead','POST','/api/watch/action'))

class Office(unittest.TestCase):
    setUp=p9.Enterprise.setUp
    create=p9.Enterprise.create
    enroll=p9.Enterprise.enroll
    post=p9.Enterprise.post
    @unittest.skipUnless(__import__('os').name=='nt','Windows DPAPI')
    def test_login_action(self):
        self.assertEqual(self.c.get('/api/watch').status_code,401)
        self.create(False)
        self.assertEqual(self.c.get('/api/watch').status_code,403)
        self.enroll()
        k=self.post('watch/action',action='open',title='ISP down',site='HQ-1',note='ticket INC-14').json()['id']
        self.post('watch/action',action='claim',id=k,rev=1)
        self.post('watch/action',409,action='claim',id=k,rev=1)
        self.assertEqual(self.c.get('/api/watch').json()['rows'][0]['owner'],'admin')
        self.assertEqual(len(self.c.get('/api/watch/trail?id='+k).json()),3)
