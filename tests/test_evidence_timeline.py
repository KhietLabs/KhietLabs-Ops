import unittest,tempfile,sqlite3,json
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from fastapi.testclient import TestClient
from shiftops import feed
from shiftops.inputs import Invalid
from shiftops.store import Store
from shiftops.policy import related
from shiftops.scenarios import payload,seed
from shiftops.server import make_app
from shiftops.export import report,markdown
from shiftops.status import inspect

def at(mm):
    return '2026-12-14T14:'+str(mm).zfill(2)+':00Z'

def sign(minute,service='vpn',**kw):
    return dict(actor='actor1',kind='login',opened=at(minute),service=service,**kw)

class P3(unittest.TestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path=Path(root.name)/'test.db'
        self.db=Store(self.path)
    def pair(self,facts=None):
        return self.db.ingest('unit','import',*payload('lab',[('34','0')],[('34','T','open','u',at(42))],None if facts is None else {'34':facts},at(30)))
    def info(self,sid):return self.db.page(sid)['info']
    def test_missing_classification(self):
        for facts in [None,{},dict(kind='unknown'),dict(kind='routine'),dict(kind='login'),dict(opened=at(1),required=[])]:
            c=self.db.next(self.pair(facts))
            i=self.info(c)
            self.assertEqual(i['sources_present'],2)
            self.assertFalse(i['can_confirm'])
            self.assertEqual(i['receiver_state'],'waiting')
            with self.assertRaises(Invalid):self.db.accept(c,'a')
    def test_declared_routine(self):
        c=self.db.next(self.pair(dict(kind='routine',opened=at(1))))
        self.assertTrue(inspect(self.path,c)['can_confirm'])
        self.db.accept(c,'a')
        self.assertEqual(inspect(self.path,c)['receiver_state'],'confirmed')
    def test_ack_boundary(self):
        for minute,key in [(8,'acknowledged'),(9,'acknowledged'),(10,'notice_late')]:
            sid=self.pair(dict(kind='carrier',notice_due=at(9),ack=at(minute),opened=at(2)))
            r=self.db.detail(sid,'34')
            self.assertIn(key,r['proof']+r['reasons'])
            self.assertEqual(self.info(self.db.next(sid))['can_confirm'],minute<=9)
    def test_ownership(self):
        sid=self.pair()
        with self.assertRaises(Invalid):self.db.assume(sid,'a',at(35),'need history')
        c=self.db.next(sid)
        for args in [('x',at(30),'need history'),('',at(31),'testing'),('x',at(31),' ')]:
            with self.assertRaises(Invalid):self.db.assume(c,*args)
        self.db.assume(c,'person-a',at(35),'private-reason')
        with self.assertRaises(Invalid):self.db.assume(c,'a',at(35),'different')
        with self.assertRaises(Invalid):self.db.accept(c,'a')
        fresh=Store(self.path)
        self.assertEqual(inspect(self.path,c)['receiver_state'],'conditional')
        with fresh.session() as con:
            i=fresh.info(con,c)
            self.assertIsNone(i['ack'])
            for en in (False,True):
                public=markdown(report(con,i,en))
                self.assertNotIn(b'person',public)
                self.assertNotIn(b'private',public)
                self.assertIn(b'private',markdown(report(con,i,en,True)))
    def test_decision_cannot_fill_missing_receipt(self):
        sid=self.pair(dict(kind='carrier',notice_record=True,opened=at(1),notice_due=at(20)))
        self.db.save(sid,'34','abc',0,dict(owner='ops',due=at(40),choice='verify',note='Call carrier'))
        self.assertFalse(self.info(self.db.next(sid))['can_confirm'])
    def test_brief(self):
        sid=seed(self.db,'noc')
        rows=self.db.brief(sid)['entries']
        self.assertEqual(rows[0]['id'],'106')
        self.assertIn('121',[r['id'] for r in rows if r['carried']])
        self.assertIn('closure',next(r for r in rows if r['id']=='121')['gaps'])
    def test_api(self):
        app=make_app(self.path,'testserver')
        with TestClient(app,headers={'Origin':'http://testserver','X-Shift':'1'}) as client:
            c=self.db.next(self.pair())
            url='/api/'+str(c)
            self.assertEqual(client.post(url+'/assume',json=dict(owner='x',due=at(38),reason='waiting')).status_code,200)
            self.assertEqual(client.post(url+'/accept',json=dict(owner='x')).status_code,422)
            self.assertEqual(client.get(url+'/brief').json()['info']['receiver_state'],'conditional')
    def test_conditional_then_valid_complete(self):
        c=self.db.next(seed(self.db,'security'))
        self.db.assume(c,'lead','2026-12-15T19:00:00Z','Need decision')
        self.assertIsNone(self.info(c)['ack'])
        self.db.save(c,'AUTH-63','d1',0,dict(owner='x',due='2026-12-15T18:30:00Z',choice='handover',note='check source'))
        self.db.accept(c,'lead')
        self.assertEqual(self.info(c)['responsibility']['owner'],'lead')
    def test_nontransitive(self):
        ids=['31','32','33']
        sid=self.db.ingest('unit','import',*payload('lab',[(k,'0') for k in ids],[],dict(zip(ids,map(sign,[0,4,8]))),at(30)))
        self.assertEqual(self.db.detail(sid,'31')['peers'],['32'])
        self.assertEqual(set(self.db.detail(sid,'32')['peers']),{'31','33'})
        self.db.group(sid,'32',True)
        self.assertFalse(self.db.detail(sid,'31')['peers'])
        self.db.group(sid,'32',False)
        self.assertEqual([v['isolated'] for v in Store(self.path).detail(sid,'32')['group_history']],[-1,1])
    def test_scope_and_session(self):
        a=sign(1,session_ref='vpn-1')
        self.assertFalse(related(a,a,'org-a','org-b'))
        self.assertFalse(related(a,sign(2,session_ref='vpn-2')))
        self.assertTrue(related(a,sign(16,'sso',session_ref='vpn-1')))
        self.assertFalse(related(a,sign(17,'sso',session_ref='vpn-1')))
        self.assertFalse(related(a,sign(4,'billing',session_ref='vpn-1')))
        self.assertFalse(related(a,sign(4,'sso')))

class Contracts(unittest.TestCase):
    def replay(self,responses,code):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        with patch.object(feed,'read',side_effect=responses):
            with self.assertRaisesRegex(Invalid,code):
                feed.pull(db,1,at(20),Counter())
            self.assertFalse(db.execute('select count(*) from sync').fetchone()[0])
    def z(self,*keys):
        return dict(id=1,jsonrpc='2.0',result=[dict(eventid=k,r_eventid="0") for k in keys])
    def test_zabbix_repeated_page(self):self.replay([self.z('3'),self.z('3')],'cursor')
    def test_zabbix_order(self):self.replay([self.z('8','3')],'cursor')
    def test_zabbix_duplicate_conflict(self):
        r=self.z('5','5')
        r['result'][1]['r_eventid']='8'
        self.replay([r],'inconsistent')
    def test_zabbix_disconnected(self):self.replay([Invalid('offline')],'offline')
    def test_jira_repeated_token(self):
        self.replay([self.z()]+[dict(issues=[],isLast=False,nextPageToken='a')]*2,'cursor')
    def test_jira_dropped_token(self):self.replay([self.z(),dict(issues=[],isLast=False)],'cursor')
    def test_jira_conflict(self):
        a=dict(id='7',fields=dict(updated=at(20)))
        self.replay([self.z(),dict(issues=[a,dict(a,key='N')],isLast=True)],'inconsistent')
    def test_jira_disconnect(self):self.replay([self.z(),Invalid('offline')],'offline')
