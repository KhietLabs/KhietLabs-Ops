"""Use temporary stores exclusively. Every case is synthetic."""
from pathlib import Path
import tempfile,unittest,json,sqlite3,shutil
from unittest.mock import patch
from shiftops.store import Store, DDL
from shiftops.inputs import Invalid
from shiftops.scenarios import seed,payload
from shiftops.policy import VERSION,related,required
from shiftops.export import report,markdown,pdf
from shiftops.feed import exercise,pull
from shiftops.demo import datasets

class P2(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir=Path(d.name)
        self.db=Store(self.dir/'điều tra.db')
    def info(self,s):
        return self.db.page(s)['info']
    def load(self,n,org='local',src='one',missing=False,outage=False):
        at=f'2026-12-14T{n:02}:00:00Z'
        events=[] if missing else [('24','0')]
        return self.db.ingest('test','import',*payload('region',events,[],None,at,src,not outage),org)
    def test_lineage(self):
        a,b,c=[self.load(n,missing=n>1,outage=n==3) for n in [1,2,3]]
        row=self.db.detail(c,'24')
        self.assertEqual([v['sid'] for v in row['series']],[c,b,a])
        self.assertEqual(row['delta']['seen'],self.info(a)['cutoff'])
        self.assertIn('carry_missing',self.db.detail(b,'24')['reasons'])
        self.assertEqual(row['status'],'verify')
        self.assertFalse(self.info(c)['eligible_for_review'])
    def test_compact_projection(self):
        from shiftops.sequence import previous_cases,alive,active_owner
        for name in ('noc','soc','security'):
            s=seed(self.db,name)
            stamp=self.info(s)['cutoff']
            with self.db.session() as db:
                current=list(previous_cases(db,(s,stamp)))
                expected=[]
                for x in db.execute('SELECT body FROM item WHERE sid=? ORDER BY pos',(s,)):
                    row=json.loads(x[0])
                    if alive(row):
                        seen=stamp if row['event'] or row['tickets'] else row.get('delta',{}).get('seen')
                        expected.append((row['id'],active_owner(row),seen))
                self.assertEqual(current,expected)
    def test_import_once(self):
        self.assertEqual(self.load(1),self.load(1))
        self.assertEqual(len(self.db.list()),1)
    def test_same_cutoff(self):
        self.load(1)
        self.assertIsNone(self.info(self.load(1,missing=True))['previous'])
    def test_out_of_order(self):
        self.load(5)
        with self.assertRaisesRegex(Invalid,'older_snapshot'):self.load(3)
    def test_scope(self):
        self.load(1)
        for x in [self.load(2,org='else'),self.load(3,src='other')]:
            self.assertIsNone(self.info(x)['previous'])
    def test_immutable(self):
        self.load(1)
        for table,field in [('shift','meta'),('item','body'),('cut','stamp')]:
            with self.assertRaises(sqlite3.IntegrityError):
                with self.db.session(True) as con:con.execute(f'UPDATE {table} SET {field}="mutate"')
    def test_migration_restore(self):
        old=self.dir/'legacy.db'
        conn=sqlite3.connect(old)
        conn.executescript(DDL)
        conn.execute("INSERT INTO shift(name,meta,created) VALUES('sample','{}','2026-12-12')")
        conn.commit()
        conn.close()
        upgraded=Store(old)
        self.assertEqual(upgraded.list()[0]['name'],'sample')
        Store(old)
        backup,=self.dir.glob('*.bak')
        restored=self.dir/'restored.db'
        shutil.copyfile(backup,restored)
        db=sqlite3.connect(restored)
        try:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT name FROM shift').fetchone()[0],'sample')
        finally:db.close()
    def test_policy(self):
        self.assertIn('notice',required(dict(kind='carrier',required=[])))
        self.assertEqual(self.info(seed(self.db,'noc'))['policy'],VERSION)
    def test_draft_isolation(self):
        s=seed(self.db,'noc')
        self.db.draft(s,'106',0,0,{'note':'SAMPLEONLY'})
        self.assertIsNone(self.db.detail(s,'117')['draft'])
        self.assertEqual(Store(self.db.path).detail(s,'106')['draft']['values']['note'],'SAMPLEONLY')
        with self.db.session() as db:
            self.assertNotIn(b'SAMPLEONLY',markdown(report(db,self.info(s),False,True)))
        self.assertIsNone(self.db.detail(self.db.next(s),'106')['draft'])
    def test_draft_race(self):
        s=self.load(1)
        self.db.draft(s,'24',0,0,{'owner':'A'})
        with self.assertRaisesRegex(Invalid,'conflict'):self.db.draft(s,'24',0,0,{'owner':'B'})
        self.assertEqual(self.db.detail(s,'24')['draft']['values']['owner'],'A')
        p=dict(choice='verify',note='Check',owner='A',due='2026-12-15T00:01:00Z')
        with self.assertRaisesRegex(Invalid,'conflict'):self.db.save(s,'24','op1',0,p,0)
        self.db.save(s,'24','op1',0,p,1)
        with self.assertRaisesRegex(Invalid,'conflict'):self.db.draft(s,'24',0,1,{'owner':'B'})
    def test_failed_write(self):
        s=self.load(1)
        self.db.draft(s,'24',0,0,{'note':'ok'})
        with self.db.session(True) as db:
            db.execute("CREATE TRIGGER err BEFORE INSERT ON draft BEGIN SELECT RAISE(ABORT,'failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):self.db.draft(s,'24',0,1,{'note':'bad'})
        self.assertEqual(self.db.detail(s,'24')['draft']['values']['note'],'ok')
    def test_soc(self):
        s=seed(self.db,'security')
        one=lambda:self.db.detail(s,'AUTH-63')
        self.assertEqual(one()['peers'],['AUTH-64'])
        self.assertFalse(one()['series'][1]['complete'])
        self.db.group(s,'AUTH-63',True)
        self.assertFalse(self.db.detail(s,'AUTH-64')['peers'])
        self.db.group(s,'AUTH-63',False)
        self.assertEqual(one()['peers'],['AUTH-64'])
        self.db.save(s,'AUTH-63','dec1',0,dict(owner='ops-c',choice='handover',note='Verify',due='2026-12-15T19:00:00Z'))
        c=self.db.next(s)
        self.db.accept(c,'lead')
        self.assertTrue(self.info(c)['ack']['local'])
        self.assertFalse(self.info(c)['can_confirm'])
    def test_loopback(self):
        s,stats=exercise(self.db)
        self.assertEqual(self.info(s)['total_ids'],5)
        self.assertEqual((stats['429'],stats['disconnect'],stats['resumed']),(1,3,1))
        self.assertTrue(self.db.detail(s,'201')['event']['closed'])
        self.assertEqual(self.db.detail(s,'205')['reasons'],['missing_owner'])
    def test_cursor_loop(self):
        db=sqlite3.connect(':memory:')
        try:
            with patch('shiftops.feed.read',side_effect=[dict(id=1,jsonrpc='2.0',result=[]),*([dict(issues=[],nextPageToken='x')]*2)]):
                with self.assertRaisesRegex(Invalid,'cursor'):pull(db,0,'2026-12-14T14:00:00Z',{})
            self.assertEqual(db.execute('SELECT count(*) FROM sync').fetchone()[0],0)
        finally:db.close()
    def test_export(self):
        s=seed(self.db,'noc')
        with self.db.session() as db:
            for en in [True,False]:
                lines=report(db,self.info(s),en)
                self.assertNotIn('desk-a',str(lines))
                self.assertIn(VERSION,str(lines))
                self.assertIn('Compared' if en else 'Đối chiếu',str(lines))
                self.assertTrue(pdf(lines,en).startswith(b'%PDF'))
