import json,unittest,base64,time
from unittest.mock import patch
from shiftops import teams,signals,watch14 as w
from tests import test_business_package as p9

def enc(doc):
    return base64.b64encode(json.dumps(doc).encode()).decode()

def z(i,start=1730000000):
    return dict(eventid=str(i),severity='4',clock=str(start),name='Mất kết nối Đà Nẵng '+str(i))

class Desk(unittest.TestCase):
    setUp=p9.Enterprise.setUp
    post=p9.Enterprise.post
    create=p9.Enterprise.create
    enroll=p9.Enterprise.enroll
    def start(self):
        self.create(False)
        self.enroll()
    def submit(self,d):
        p=self.post('watch/import',**d).json()
        return self.post('watch/import',digest=p['digest'],**d).json()
    def board(self,**kw):
        return self.post('watch/query',**kw).json()
    def test_auth_and_roles(self):
        self.post('watch/query',401)
        self.create(False)
        self.post('watch/query',403)
        self.enroll()
        self.assertEqual(self.board()['total'],0)
        for user in ['operator','viewer']:
            self.assertFalse(teams.access(user,'POST','/api/watch/handoff'))
        self.assertFalse(teams.access('viewer','POST','/api/watch/import'))
        self.assertTrue(teams.access('viewer','POST','/api/watch/query'))
        self.assertTrue(teams.access('lead','POST','/api/watch/handoff'))
    def test_large_queue(self):
        self.start()
        d=dict(kind='zabbix',site='hN',data=enc(dict(result=[z(i) for i in range(1,1030)])))
        self.assertEqual(self.submit(d)['add'],1029)
        self.assertEqual(self.board(page=200)['page'],26)
        b=self.board(query='Da Nang 1029',site='HN',source='zabbix')
        self.assertEqual(b['total'],1)
        key=b['rows'][0]['id']
        self.assertIn(key,[x['id'] for x in self.board(locate=key)['rows']])
        self.assertEqual(self.board(query='%')['total'],0)
        self.assertEqual(self.board(tab='waiting')['total'],1029)
        self.assertEqual(self.board(tab='mine')['total'],0)
        r=self.post('watch/handoff').json()
        self.assertEqual(len(r['content'].splitlines()),1030)
        self.assertEqual(r['count'],1029)
        self.assertIn(key,r['content'])
    def test_preview_replay_and_collision(self):
        self.start()
        d=dict(kind='zabbix',site='HN',data=enc([z(7),z(7)]))
        result=self.post('watch/import',**d).json()
        self.assertEqual(result['repeats'],1)
        self.assertEqual(self.board()['open'],0)
        self.post('watch/import',409,**dict(d,site='OTHER'),digest=result['digest'])
        self.submit(d)
        self.post('watch/import',409,**d,digest=result['digest'])
        self.assertEqual(self.post('watch/import',**d).json()['unchanged'],1)
        self.post('watch/import',422,**dict(d,data=enc([z(8),z(7,1700000000)])))
        self.assertEqual(self.board()['total'],1)
        self.submit(dict(d,site='SGN'))
        self.assertEqual(len(self.board()['sites']),2)
    def test_recovered_does_not_close(self):
        self.start()
        d=dict(kind='zabbix',site='HN',data=enc([z(2)]))
        self.submit(d)
        key=self.board()['rows'][0]['id']
        recovered=dict(d,data=enc([dict(z(2),r_eventid='42',r_clock='1730000050')]))
        p=self.post('watch/import',**recovered).json()
        self.post('watch/action',action='claim',id=key,rev=1)
        self.post('watch/import',409,**recovered,digest=p['digest'])
        self.submit(recovered)
        item=self.board()['rows'][0]
        self.assertEqual((item['owner'],item['stage'],item['status']),('admin','active','resolved'))
        self.assertEqual(self.post('watch/import',**d).json()['unchanged'],1)
    def test_malformed_file(self):
        self.start()
        for doc in [[z(9),dict(z(10),severity='x')],[],[dict(z(1),r_eventid='23')],[dict(z(1),name='\x00')]]:
            self.post('watch/import',422,kind='zabbix',site='A',data=enc(doc))
        self.assertFalse(self.board()['total'])
        self.post('watch/query',422,page=0)
        self.post('watch/query',422,order='invalid')
    def test_security_legacy_wcs(self):
        self.start()
        event=dict(id='1.2',timestamp='2025-01-14T00:10:35.001+0700',
            rule=dict(id='210',description='Check sign-in',level=11),full_log='exclude-this',agent={'name':'exclude-this'})
        second=dict(_id='case-2',_source={'@timestamp':'2025-01-14T00:10:35.012345678Z',
               'wazuh':{'rule':dict(id='abcd-ef',name='Review role changes',level='critical')}})
        doc=base64.b64encode((json.dumps(event)+'\n'+json.dumps(second)).encode()).decode()
        self.submit(dict(kind='wazuh',site='SOC1',data=doc))
        self.assertNotIn('exclude-this',str(self.board()))
        self.assertEqual(self.board(severity='critical')['total'],1)
        self.assertEqual(self.board(order='priority')['rows'][0]['ref'],'case-2')
    def test_saved_signals(self):
        self.start()
        v=self.teams.open['trial']
        r=signals.sample()
        run=signals.persist(v,r,'admin','trial')['run']
        signals.decide(v,run,r['events'][0]['id'],'expected','INC-101','admin')
        self.assertEqual(self.submit(dict(kind='auth',site='HN',run=run))['skipped'],1)
        self.assertEqual(self.board(source='auth')['total'],len(r['events'])-1)
        self.post('watch/import',422,kind='auth',site='SGN',run=run)
    def test_escalation_and_history(self):
        self.start()
        key=self.post('watch/action',action='open',title='High load',site='DN',note='CPU high').json()['id']
        self.post('watch/action',action='claim',id=key,rev=1)
        self.post('watch/action',action='escalate',id=key,rev=2,note='Check now')
        due=self.board()['rows'][0]['due']
        self.post('watch/action',action='note',id=key,rev=3,note='Rechecking',minutes=120)
        self.assertEqual(self.board(tab='urgent')['rows'][0]['due'],due)
        with self.teams.open['trial'].session(True) as db:
            for i in range(105):w.log(db,key,'admin','note',str(i))
        rows=[]
        while True:
            r=self.c.get('/api/watch/history',params=dict(id=key,before=rows[-1]['seq'] if rows else 0)).json()
            rows.extend(r['rows'])
            if not r['more']:break
        self.assertEqual([r['action'] for r in rows[-5:]],['note','escalate','claim','open','detected'])
        self.assertEqual(len({r['seq'] for r in rows}),110)
    def test_cached_index_follows_committed_changes(self):
        self.start()
        self.submit(dict(kind='zabbix',site='HN',data=enc([z(2)])))
        x=self.board(query='Da Nang')['rows'][0]
        self.assertEqual(self.board()['sites'][0]['waiting'],1)
        self.post('watch/action',action='claim',id=x['id'],rev=1)
        self.post('watch/action',action='note',id=x['id'],rev=2,note='Mã HĐ-789')
        self.assertEqual(self.board(query='hd-789')['total'],1)
        self.assertEqual(self.board()['sites'][0]['waiting'],0)
        self.post('watch/action',action='close',id=x['id'],rev=3,note='INC-789 verified')
        self.assertEqual(self.board()['open'],0)
        self.assertEqual(self.board(tab='history',query='INC-789')['total'],1)
        self.assertEqual(self.board(tab='history',query='hd-789')['total'],0)
        self.assertEqual(self.board()['sites'][0]['n'],0)
        with self.teams.open['trial'].session() as db:
            self.assertIsNone(db.execute("SELECT 1 FROM main.sqlite_master WHERE name='desk15'").fetchone())

    def test_failed_commit_does_not_refresh_index(self):
        self.start()
        self.submit(dict(kind='zabbix',site='HN',data=enc([z(9)])))
        self.board(query='da')
        with patch.object(self.teams.open['trial'],'persist',side_effect=OSError('test')):
            with self.assertRaises(OSError):
                self._fail()
        self.assertEqual(self.board()['total'],1)
        self.assertEqual(self.board(query='da')['total'],1)
    def _fail(self):
        with self.teams.open['trial'].session(True) as db:
            w.ingest(db,dict(id='qa-03',title='Test',status='local',source='local',start=1,updated=1,
                    severity='minor',url='',services=['HN']))
