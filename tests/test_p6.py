import csv,io,os,json,zipfile,tempfile,unittest,secrets,shutil
from pathlib import Path
from unittest.mock import patch
from shiftops import operations as op,workload as log,exchange as relay,policy
from shiftops.inputs import Invalid
from shiftops.teams import Vault,access
from shiftops.store import Store
from shiftops.scenarios import seed
class TicketLog(unittest.TestCase):
    def body(self,*rows):
        return ('\n'.join([','.join(log.FIELDS),*rows])+'\n').encode()
    def test_partial(self):
        r=log.analyze(self.body('INC,Active,1/2/2026 07:31,1,G1,?,1 - Critical,0,0'))
        self.assertEqual(len(r['cuts']),1)
        self.assertFalse(r['cuts'][0]['complete'])
        self.assertEqual((r['peak'],r['cuts'][0]['unowned'],r['cuts'][0]['urgent']),(1,1,1))
    def test_order_no_future_hindsight(self):
        r=log.analyze(self.body('INC,Closed,1/2/2026 18:00,3,G1,user,1,2,1',
          'INC,Active,1/2/2026 12:00,2,G2,user,1,1,0',
          'INC,New,1/2/2026 08:00,1,G1,?,3,0,0'))
        self.assertEqual([x['work'] for x in r['cuts']],[1,1,0])
        self.assertEqual([x['changed'] for x in r['cuts']],[0,1,1])
        self.assertEqual([x['unowned'] for x in r['cuts']],[1,0,0])
        self.assertEqual((r['rerouted'],r['reopened'],r['returned']),(1,1,1))
        self.assertNotIn('G2',str(r))
    def test_duplicate(self):
        a='INC,Closed,1/2/2026 18:00,3,G1,user,1,2,1'
        r=log.analyze(self.body(a,a))
        self.assertEqual(r['duplicates'],1)
    def test_tied(self):
        a='INC,Closed,1/2/2026 18:00,3,G1,user,1,2,1'
        r=log.analyze(self.body(a,a.replace('Closed','New')))
        self.assertEqual((r['ties'],r['cuts'][-1]['uncertain']),(1,1))
    def test_unknown(self):
        r=log.analyze(self.body('INC,-100,1/2/2026 18:00,3,G1,user,1,2,1'))
        self.assertEqual(r['unknown_state'],1)
        self.assertEqual(r['cuts'][-1]['work'],1)
    def test_unsupported(self):
        for raw in [b'PKnothing',b'foo,bar\n',b'',b'\0']:
            with self.assertRaises(Invalid):log.analyze(raw)
    def test_zip(self):
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w') as z:
            z.writestr('1.csv','')
            z.writestr('2.csv','')
        with self.assertRaises(Invalid):log.analyze(buffer.getvalue())
    def test_totals(self):
        data=json.loads((Path(__file__).resolve().parents[1]/'shiftops/fixtures/workload.json').read_bytes())
        self.assertEqual([data[k] for k in ['tickets','rows','peak','rerouted','reopened','returned']],[24918,141712,1869,11369,275,2628])
        self.assertEqual(sum(x['first'] for x in data['cuts']),24918)
        self.assertEqual(sum(x['updates'] for x in data['cuts']),141712)
        self.assertEqual(len(data['cuts']),1067)

class Base(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.base=Path(d.name)
        self.db=Store(self.base/'test.db')
class Schedule(Base):
    def make(self,when):
        return op.coverage([dict(site='NYC',zone='America/New_York',start='00:00',stop='08:00')],when)
    def test_spring_forward(self):
        self.assertEqual(self.make('2026-03-08T09:00:00Z')['uncovered'],17*60)
    def test_fall_back(self):
        self.assertEqual(self.make('2026-11-01T09:00:00Z')['uncovered'],15*60)
    def test_overnight(self):
        r=op.coverage([dict(site='TYO',zone='Asia/Tokyo',start='22:00',stop='07:00')],'2026-12-14T16:00:00Z')
        self.assertEqual((r['on'],r['uncovered']),(1,900))
        self.assertTrue(r['sites'][0]['local'].startswith('2026-12-15T01:00'))
    def test_end_exclusive(self):
        self.assertEqual(self.make('2026-12-15T13:00:00Z')['on'],0)
    def test_default(self):
        a=op.coverage(op.DEFAULT,'2026-12-14T14:00:00Z')
        self.assertEqual((a['on'],a['uncovered'],a['overlap']),(3,0,720))
    def test_version(self):
        op.save_roster(self.db,op.DEFAULT[:2],0)
        with self.assertRaisesRegex(Invalid,'conflict'):op.save_roster(self.db,op.DEFAULT,0)
        with self.db.session() as db:self.assertEqual(op.roster(db),(1,op.DEFAULT[:2]))
    def test_reject(self):
        for rows in [[],op.DEFAULT*2,[dict(op.DEFAULT[0],start='24:00')],[dict(op.DEFAULT[0],zone='invalid/zone')],[dict(op.DEFAULT[0],zone='../x')]]:
            with self.assertRaises(Invalid):op.zones(rows)
class Review(Base):
    def setUp(self):
        super().setUp()
        self.sid=seed(self.db,'triage')
        self.a=self.db.detail(self.sid,'AUTH-10')['facts']
        self.b=self.db.detail(self.sid,'AUTH-11')['facts']
    def test_limits(self):
        self.assertIsNone(policy.relationship(self.a,self.b))
        self.assertEqual(op.lead(self.a,self.b),'device_review')
        self.assertIsNone(op.lead(self.a,self.b,'alpha','beta'))
        self.assertIsNone(op.lead(self.a,dict(self.b,opened='2026-12-14T13:16:01Z')))
    def test_veto(self):
        for k,v in [('trace_ref','mismatch'),('device_ref','mismatch'),('actor','other'),('service','unrelated')]:
            self.assertIsNone(op.lead(self.a,dict(self.b,**{k:v})))
    def test_isolation(self):
        # A device lead is not a group. Only a direct relationship can be split.
        with self.assertRaises(Invalid):self.db.group(self.sid,'AUTH-10',True)
        self.db.group(self.sid,'AUTH-12',True)
        self.assertEqual(len(op.assess(self.db,self.sid)['items']),2)
        with self.assertRaisesRegex(Invalid,'isolated'):op.adjudicate(self.db,self.sid,'AUTH-12','AUTH-13','linked','lead')
    def test_record(self):
        act=lambda:op.adjudicate(self.db,self.sid,'AUTH-10','AUTH-11','separate','lead')
        act()
        with self.assertRaisesRegex(Invalid,'conflict'):act()
        with self.assertRaises(Invalid):op.adjudicate(self.db,self.sid,'AUTH-11','AUTH-10','linked','lead')
        child=self.db.next(self.sid)
        with self.assertRaisesRegex(Invalid,'locked'):act()
        self.assertEqual(op.assess(self.db,child)['items'][-1]['review']['actor'],'lead')
        self.assertFalse(self.db.detail(child,'AUTH-10')['peers'])
    def test_deny_unknown(self):
        with self.assertRaises(Invalid):op.adjudicate(self.db,self.sid,'AUTH-14','AUTH-15','linked','lead')
        with self.assertRaises(Invalid):op.adjudicate(self.db,self.sid,'unknown','AUTH-15','linked','lead')
    def test_permissions(self):
        for path in ['trust','station','offer','receive','confirm','relay','repeat']:
            for role in ['viewer','operator']:self.assertFalse(access(role,'POST','/api/team/'+path))
        self.assertFalse(access('lead','POST','/api/team/trust'))
        self.assertTrue(access('lead','POST','/api/team/offer'))
        self.assertFalse(access('operator','POST','/api/1/triage'))
        self.assertFalse(access('viewer','POST','/api/rota'))
class Exchange(Base):
    def setUp(self):
        super().setUp()
        self.sid=seed(self.db,'noc')
        self.b=Store(self.base/'b.db')
        self.c=Store(self.base/'c.db')
        self.a_key=relay.init(self.db,'HAN')['pub']
        self.b_key=relay.init(self.b,'TYO')['pub']
        relay.init(self.c,'LON')
        relay.trust(self.db,'TYO',self.b_key,True)
        relay.trust(self.b,'HAN',self.a_key,True)
        relay.trust(self.c,'HAN',self.a_key,True)
    def offer(self):return relay.issue(self.db,self.sid,'TYO','sender')
    def test_roundtrip(self):
        original=self.db.page(self.sid)['info']
        sent=self.offer()
        self.assertNotIn('sender',sent['packet'])
        self.assertNotIn(self.a_key,sent['packet'])
        self.assertEqual(sent,relay.repeat(self.db,sent['ref']))
        relay.receive(self.b,sent['packet'])
        rec=relay.snapshot(self.b)['items'][0]
        self.assertTrue(rec['doc']['demo'])
        self.assertEqual(len(rec['doc']['cases']),11)
        self.assertNotIn('desk-a',str(rec))
        with self.assertRaisesRegex(Invalid,'replayed'):relay.receive(self.b,sent['packet'])
        ack=relay.accept(self.b,sent['ref'],'receiver')
        with self.assertRaises(Invalid):relay.accept(self.b,sent['ref'],'receiver')
        self.assertEqual(ack,relay.repeat(self.b,sent['ref']))
        relay.receive(self.db,ack['packet'])
        with self.assertRaisesRegex(Invalid,'receipt_invalid'):relay.receive(self.db,ack['packet'])
        self.assertEqual(relay.snapshot(self.db)['items'][0]['operator'],'receiver')
        self.assertEqual(original,self.db.page(self.sid)['info'])
    def test_wrong_recipient(self):
        with self.assertRaisesRegex(Invalid,'packet'):relay.receive(self.c,self.offer()['packet'])
        self.assertEqual(relay.snapshot(self.c)['items'],[])
    def test_expired(self):
        with patch('shiftops.exchange.now',return_value='2020-01-01T00:00:00Z'):
            old=self.offer()
        with self.assertRaisesRegex(Invalid,'packet_age'):relay.receive(self.b,old['packet'])
    def test_revoked(self):
        sent=self.offer()
        relay.trust(self.b,'HAN',self.a_key,False)
        with self.assertRaisesRegex(Invalid,'peer_unknown'):relay.receive(self.b,sent['packet'])
        with self.assertRaisesRegex(Invalid,'conflict'):relay.trust(self.b,'HAN',self.a_key,True)
    def test_unknown_station(self):
        with self.assertRaises(Invalid):relay.issue(self.db,self.sid,'ZZZ','sender')
        with self.assertRaises(Invalid):relay.init(self.db,'ZZZ')
        with self.assertRaises(Invalid):relay.trust(self.db,'HAN',self.a_key,True)
    def test_bad_input(self):
        for item in ['{}','',None,'x']:
            with self.assertRaises(Invalid):relay.receive(self.db,item)
    def test_locked(self):
        self.db.next(self.sid)
        with self.assertRaisesRegex(Invalid,'locked'):self.offer()
    @unittest.skipUnless(os.name=='nt','Windows vault')
    def test_backup_roundtrip(self):
        f=self.base/'team-east.klo'
        original=Vault(f,True)
        try:
            sid=seed(original,'noc')
            pub=relay.init(original,'HAN')['pub']
            relay.trust(original,'TYO',self.b_key,True)
            op.save_roster(original,op.DEFAULT[:2],0)
            report=relay.issue(original,sid,'TYO','sender')
            shutil.copyfile(f,self.base/'backup.klo')
        finally:original.close()
        restored=Vault(self.base/'backup.klo')
        try:
            self.assertEqual(relay.snapshot(restored)['pub'],pub)
            self.assertEqual(relay.repeat(restored,report['ref']),report)
            self.assertEqual(restored.page(sid)['count'],21)
            with restored.session() as db:self.assertEqual(op.roster(db),(1,op.DEFAULT[:2]))
        finally:restored.close()
