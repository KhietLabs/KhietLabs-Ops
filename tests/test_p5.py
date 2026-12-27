"""Deterministic regressions for P5. Fixture data created in memory."""
import base64,datetime,hashlib,json,os,secrets,sqlite3,statistics,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shiftops import archive,intake,attest,factors,policy
from shiftops.inputs import Invalid
from shiftops.scenarios import payload
from shiftops.store import Store
from shiftops.teams import access,Teams

HERE=Path(__file__).resolve().parents[1]
A='2026-12-14T00:30:00Z'
B='2026-12-14T01:00:00Z'
C='2026-12-14T02:15:00Z'
def encode(obj):return json.dumps(obj,separators=(',',':')).encode()

def record():
    return dict(id='external-77',created_at=A,started_at=A,resolved_at=C,status='resolved',impact='major',
        name='PRIVATE-TITLE',incident_updates=[
            dict(id='u3',status='resolved',created_at=C),
            dict(id='u2',status='monitoring',created_at=B),
            dict(id='u1',status='investigating',created_at=A,body='PRIVATE-TEXT')])

def parse(r):return archive.history(encode(dict(incidents=[r])))

class History(unittest.TestCase):
    def test_public_totals(self):
        f=json.loads((HERE/'shiftops/fixtures/trends.json').read_bytes())
        self.assertEqual([f[k] for k in ['count','updates','peak','conflicts','open_cuts']],[50,338,2,2,8])
        self.assertEqual(sum(x['updates'] for x in f['days']),338)
        self.assertEqual(sum(x['opened'] for x in f['days']),50)
        self.assertEqual(sum(x['closed'] for x in f['days']),50)
        self.assertEqual(sum(x['complete'] for d in f['days'] for x in d['cuts']),143)
        self.assertEqual(f['open'],0)
        self.assertEqual((f['first_closed'],f['durations']['n']),(2,48))

    def test_first_post_closed(self):
        s=archive.summarize(parse(dict(record(),incident_updates=record()['incident_updates'][:1])))
        self.assertEqual([s['count'],s['days'][0]['closed'],s['first_closed'],s['peak']],[1,1,1,0])
        self.assertIsNone(s['durations'])
    def test_replay_uses_only_observed_states(self):
        h=parse(record())
        parts,cfg=archive.snapshot(h,B)
        self.assertEqual(json.loads(parts[0])['incidents'][0],dict(id='SP00001',status='monitoring'))
        facts=json.loads(parts[3])['facts']['SP00001']
        self.assertEqual(len(facts['publications']),2)
        self.assertNotIn('impact',facts)
        self.assertNotIn('recovered',facts)
        self.assertIsNone(parts[1])
        self.assertNotIn('resolved',str(parts))
    def test_no_raw_content(self):
        h=parse(record())
        for value in ('PRIVATE','external-77','u1','u2','u3'):
            self.assertNotIn(value,str(archive.summarize(h)))
            self.assertNotIn(value,str(archive.snapshot(h,C)))
    def test_conflicting_times(self):
        h=parse(dict(record(),resolved_at=B))
        s=archive.summarize(h)
        self.assertEqual(s['conflicts'],1)
        self.assertEqual(s['durations']['median'],105.0)
    def test_exact_cut(self):
        h=parse(record())
        self.assertEqual(archive.summarize(h)['days'][0]['cuts'][0]['open'],1)
        self.assertEqual(json.loads(archive.snapshot(h,B)[0][0])['incidents'][0]['status'],'monitoring')
    def test_invalid_window(self):
        with self.assertRaisesRegex(Invalid,'archive_cut'):archive.snapshot(parse(record()),'2026-12-15T00:00:00Z')
    def test_duplicate_updates(self):
        r=record()
        r['incident_updates'].append(r['incident_updates'][0])
        with self.assertRaisesRegex(Invalid,'archive_duplicate'):parse(r)
    def test_not_last(self):
        with self.assertRaisesRegex(Invalid,'archive_incomplete'):parse(dict(record(),status='investigating'))
    def test_reopen(self):
        r=record()
        r['incident_updates'][1]['status']='resolved'
        r['incident_updates'][0]['status']='investigating'
        r['status']='investigating'
        h=parse(r)
        self.assertEqual(archive.summarize(h)['reopened'],1)
        self.assertEqual(archive.summarize(h)['open'],1)
        self.assertNotIn('recovered',str(archive.snapshot(h,C)))
    def test_different_incident(self):
        r=record()
        r['incident_updates'][0]['incident_id']='wrong'
        with self.assertRaisesRegex(Invalid,'archive_relation'):parse(r)
    def test_invalid_clock(self):
        r=record()
        r['incident_updates'][0]['created_at']=B
        with self.assertRaisesRegex(Invalid,'archive_tie'):parse(r)

class Transfers(unittest.TestCase):
    def setUp(self):
        self.issue=dict(key='NET-4',id='9001',fields=dict(updated='2026-12-14T00:30:00.000+0000',
            assignee=dict(accountId='abc:32'),status=dict(statusCategory=dict(key='indeterminate')),
            customfield_55555='41',customfield_66666=C))
    def convert(self,body):
        return intake.jira(encode(body),'east',B,'customfield_55555','customfield_66666').decode()
    def test_jira_open(self):
        data=self.convert(dict(issues=[self.issue],isLast=True))
        self.assertIn('east,41,NET-4,open,abc:32,',data)
    def test_done_unassigned(self):
        self.issue['fields'].update(assignee=None,status=dict(statusCategory=dict(key='done')),customfield_66666=None)
        self.assertIn(',NET-4,closed,,',self.convert(dict(issues=[self.issue],isLast=True)))
    def test_multi_page(self):
        pages=[dict(issues=[],nextPageToken='pg',isLast=False),dict(issues=[self.issue],requestToken='pg',isLast=True)]
        self.assertIn(',NET-4,',self.convert(dict(pages=pages)))
        pages[1]['requestToken']='wrong'
        with self.assertRaisesRegex(Invalid,'jira_cursor'):self.convert(dict(pages=pages))
    def test_duplicate_ticket(self):
        with self.assertRaisesRegex(Invalid,'duplicate_ticket'):self.convert(dict(issues=[self.issue]*2,isLast=True))
    def test_missing_last(self):
        with self.assertRaisesRegex(Invalid,'jira_incomplete'):self.convert(dict(issues=[self.issue]))
    def test_missing_due_mapping(self):
        del self.issue['fields']['customfield_66666']
        with self.assertRaisesRegex(Invalid,'jira_mapping'):self.convert(dict(issues=[self.issue],isLast=True))
    def test_future_update(self):
        self.issue['fields']['updated']=C
        with self.assertRaisesRegex(Invalid,'future_update'):self.convert(dict(issues=[self.issue],isLast=True))
    def test_unknown_state(self):
        self.issue['fields']['status']['statusCategory']['key']='partial'
        with self.assertRaisesRegex(Invalid,'jira_status'):self.convert(dict(issues=[self.issue],isLast=True))
    def test_paired_observation(self):
        header=(HERE/'examples/pilot.csv').read_text().strip()
        data=header+'\na,1,day,wan,10,5,12,2,4,1,1,0,\na,2,day,wan,10,5,14,1,2,1,0,0,\nb,1,day,wan,10,5,14,1,2,1,0,0,\n'
        r=intake.pilot(data.encode())
        self.assertEqual((r['pairs'],r['missing'],r['paired_minutes']),(1,1,-2))
        self.assertEqual(r['trial']['questions'],2)
    def test_pilot_rejects_duplicate(self):
        header=(HERE/'examples/pilot.csv').read_text().strip()
        row='\na,1,day,wan,10,5,12,2,4,1,1,0,'
        with self.assertRaisesRegex(Invalid,'pilot_duplicate'):intake.pilot((header+row*2).encode())
    def test_pilot_exclusions(self):
        header=(HERE/'examples/pilot.csv').read_text().strip()
        r=intake.pilot((header+'\nx,1,am,svc,2,1,7,0,1,1,0,1,\nx,2,pm,svc,2,1,3,0,0,1,0,0,\ny,2,pm,svc,2,1,3,0,0,1,0,0,alarm\n').encode())
        self.assertEqual((r['pairs'],r['mismatch'],r['excluded'],r['paired_minutes']),(0,1,1,None))

class Receipts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Store(Path(self.tmp.name)/'t.db')
        self.sid=self.db.ingest('one','import',*payload('lab',[('1','0')],[('1','T1','open','a',C)],None,B))
        attest.submit(self.db,self.sid,'1','classification','REF-124',A,'writer')
        self.receipt=dict(version=1,source='journal',scope='lab',eid='1',kind='classification',reference='REF-124',occurred=A,outcome='routine')
    def approve(self,d):attest.decide(self.db,self.sid,1,True,'reader',json.dumps(d))
    def test_document_required(self):
        with self.assertRaisesRegex(Invalid,'receipt_required'):attest.decide(self.db,self.sid,1,True,'reader')
    def test_invalid_document_fields(self):
        for k,v in {'kind':'delivery','reference':'another','occurred':B,'eid':'2','scope':'other','outcome':'carrier','version':2}.items():
            with self.assertRaisesRegex(Invalid,'receipt_'):self.approve(dict(self.receipt,**{k:v}))
        self.assertEqual(self.db.page(self.sid)['info']['submitted'],1)
    def test_digest_preserved(self):
        self.approve(self.receipt)
        child=self.db.next(self.sid)
        d=self.db.detail(child,'1')['submissions'][0]
        self.assertEqual(d['digest'],hashlib.sha256(json.dumps(self.receipt).encode()).hexdigest())
        self.assertTrue(self.db.page(child)['info']['can_confirm'])
    def test_reject_without_source(self):
        attest.decide(self.db,self.sid,1,False,'reader')
        self.assertEqual(self.db.page(self.sid)['info']['submitted'],0)
        self.assertFalse(self.db.page(self.sid)['info']['eligible_for_review'])

class Identity(unittest.TestCase):
    def test_rfc6238_six_digits(self):
        self.assertEqual(factors.code(b'12345678901234567890',59//30),'287082')
    def test_fresh_code_only(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        factors.enroll(db)
        secret=factors.generate()
        with patch('shiftops.factors.time.time',return_value=30000):
            otp=factors.code(base64.b32decode(secret),1000)
            recovery=factors.enable(db,'me',secret,otp)
            with self.assertRaisesRegex(Invalid,'otp_invalid'):factors.consume(db,'me',otp)
            with self.assertRaisesRegex(Invalid,'otp_required'):factors.consume(db,'me','')
            self.assertTrue(factors.consume(db,'me',recovery))
            self.assertIsNone(db.execute('select 1 from factor').fetchone())
    def test_old_code(self):
        with patch('shiftops.factors.time.time',return_value=30000):
            key=secrets.token_bytes(20)
            with self.assertRaisesRegex(Invalid,'otp_invalid'):factors.valid(key,factors.code(key,970))
    def test_privileges(self):
        for r in ('operator','lead','viewer'):
            self.assertFalse(access(r,'POST','/api/team/role'))
            self.assertTrue(access(r,'POST','/api/team/factor'))
            self.assertFalse(access(r,'GET','/api/team/audit'))
        self.assertFalse(access('viewer','POST','/api/archive/open'))
