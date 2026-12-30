"""P17 offline regression checks. No customer credentials or payment flows."""
import time,unittest,json
from unittest.mock import patch
from tests import test_control_desk as prev,test_zabbix_wazuh as last
from shiftops import reader16 as reader,shared17,import15,operations17
from shiftops.inputs import Invalid

def event(i,age=840,trigger=12):
    return dict(prev.z(i,int(time.time())-age),severity='5',objectid=str(trigger))

class Response(unittest.TestCase):
    setUp=prev.Desk.setUp
    create=prev.Desk.create
    enroll=prev.Desk.enroll
    post=last.Operations.post
    start=prev.Desk.start
    submit=prev.Desk.submit
    board=prev.Desk.board
    def seed(self,*items,site='HN'):
        self.submit(dict(kind='zabbix',site=site,data=prev.enc(list(items))))
    def groups(self):
        return self.c.get('/api/watch/clusters').json()['rows']
    def claim_group(self,x,code=200):
        return self.post('watch/group-claim',code,cluster=x['cluster'],count=x['n'],rev=x['rev'],note='Đã đối chiếu')
    def test_late_at_arrival_and_immutable_ack(self):
        self.start()
        self.seed(event(1),event(2,-300))
        r,=self.board(risk='breach')['rows']
        self.assertEqual(r['sla']['deadline'],r['start']+300)
        self.assertEqual(r['sla']['state'],'breach')
        self.assertGreaterEqual(r['sla']['lag'],840)
        self.assertEqual(self.board(risk='delayed')['total'],1)
        future=self.board(order='due')['rows'][1]['sla']
        self.assertEqual(future['deadline'],future['seen']+300)
        with patch.object(operations17,'rebuild',side_effect=AssertionError('unexpected rescan')):
            self.post('watch/action',action='claim',id=r['id'],rev=r['rev'])
            row,=self.board(risk='late')['rows']
            self.assertGreater(row['due'],int(time.time()))
            self.assertEqual(row['sla']['state'],'late')
            self.post('watch/action',action='note',id=row['id'],rev=row['rev'],note='Kiểm tra cổng')
            self.assertEqual(self.board(risk='late')['rows'][0]['sla'],row['sla'])
    def test_report_keeps_closed_and_excludes_undecided(self):
        self.start()
        self.seed(event(1,15),event(2,22),event(3,900),event(4,1100))
        row=self.board(order='due')['rows'][0]
        self.post('watch/action',action='claim',id=row['id'],rev=row['rev'])
        self.post('watch/action',action='close',id=row['id'],rev=row['rev']+1,note='Đã xác minh')
        out=self.c.get('/api/watch/performance?days=7').json()
        self.assertEqual(len(out['sites']),1)
        m=out['total']
        self.assertEqual((m['late'],m['breach'],m['waiting'],m['total'],m['arrival']),(1,1,2,4,2))
        self.assertEqual(m['rate'],0)
        self.assertGreaterEqual(m['duration95'],1100)
        self.assertLess(m['queue95'],30)
        self.assertEqual(self.c.get('/api/watch/performance?days=31').status_code,422)
    def test_stale_batch_atomic_and_scope(self):
        self.start()
        self.seed(event(1),event(2),event(3,200),event(4,840,13))
        self.seed(event(5),site='HCM')
        g,=self.groups()
        self.assertEqual(g['n'],2)
        r=self.board(cluster=g['cluster'])['rows'][0]
        self.post('watch/action',action='claim',id=r['id'],rev=r['rev'])
        self.claim_group(g,409)
        self.assertEqual(self.board(tab='waiting')['total'],4)
        self.assertEqual(self.groups()[0]['free'],1)
        self.assertNotIn('rev',self.groups()[0])
    def test_batch_action_and_replay(self):
        self.start()
        self.seed(event(1,10),event(2,20))
        g,=self.groups()
        self.claim_group(g)
        self.claim_group(g,409)
        self.assertEqual(self.board(tab='waiting')['total'],0)
        self.assertEqual(self.groups()[0]['free'],0)
        for r in self.board()['rows']:
            self.assertEqual(r['sla']['state'],'met')
            self.assertTrue(r['owner'])
            self.assertEqual(r['rev'],2)
    def test_title_only_and_cap(self):
        self.start()
        self.seed(*[dict(event(i,10,0),name='Chập chờn tuyến Metro') for i in (1,2)])
        self.seed(*[event(i,10) for i in range(3,104)])
        rows=self.groups()
        self.assertEqual(sorted(g['n'] for g in rows),[2,101])
        self.assertFalse(any('rev' in g for g in rows))
        for row in rows:
            self.claim_group(dict(row,rev='0'*64),422 if row['n']>100 else 409)
            if row['n']>100:self.claim_group(dict(row,n=100,rev='0'*64),409)
        self.assertEqual(self.board(tab='waiting')['total'],103)

class Connectors(unittest.TestCase):
    def test_sites_and_privacy(self):
        def key(name,site='HN'):
            r=import15.wazuh(dict(id='123',agent=dict(name=name),rule=dict(id='130',level=14),
                timestamp=reader.utc(int(time.time()))),site)
            self.assertNotIn(name,json.dumps(r))
            return operations17.correlation(site,json.dumps(r))
        self.assertNotEqual(key('node123'),key('node124'))
        self.assertNotEqual(key('node123'),key('node123','HCM'))
        self.assertEqual(key('node123'),key('NODE123'))
    def test_zabbix_cursor_and_non_progress(self):
        calls=[]
        def reply(p,b):
            params=b['params']
            calls.append(params.get('eventid_till'))
            high=int(params.get('eventid_till','2050'))
            return dict(id=16,jsonrpc='2.0',result=[event(i) for i in range(high,max(0,high-500),-1)])
        profile=dict(kind='zabbix',site='HN')
        with patch.object(reader,'post',side_effect=reply):
            rows,_=reader.read(profile)
        self.assertEqual(calls,[None,'1550','1050','550','50'])
        self.assertEqual((len(rows),rows.pages),(2050,5))
        with patch.object(reader,'post',return_value=reply(None,dict(params={}))):
            self.assertRaisesRegex(Invalid,'source_incomplete',reader.read,profile)
    def test_scroll_incomplete_is_not_success(self):
        source={'timestamp':reader.utc(int(time.time())-15),'rule':dict(id='301',level=12)}
        def page(hits):
            return dict(_scroll_id='example',timed_out=False,_shards=dict(total=1,successful=1,failed=0),
                 hits=dict(total=dict(value=2,relation='eq'),hits=hits))
        hit=dict(_id='12345',_source=source)
        for trailing in ([],[hit]):
            with patch.object(reader,'post',side_effect=[page([hit]),page(trailing),{}]) as call:
                self.assertRaises(Invalid,reader.read,dict(kind='wazuh',site='HN'))
            self.assertEqual(call.call_args.args[1:],(dict(scroll_id=['example']),'clear'))
    def test_window_burst_retains_overlap(self):
        last=int(time.time())-120
        with patch.object(reader,'wpages',side_effect=[Invalid('source_size'),reader.Batch()]) as get:
            batch,end=reader.read(dict(kind='wazuh',site='HN'),last)
            self.assertTrue(batch.more)
            self.assertEqual(get.call_args.args[2],last-300)
            self.assertLess(end,last+120)
        with patch.object(reader,'wpages',side_effect=Invalid('source_size')):
            self.assertRaises(Invalid,reader.read,dict(kind='wazuh',site='HN'),last)
    def test_network_scope(self):
        for host in ['0.0.0.0','169.254.0.1','192.0.2.20','224.0.0.1']:
            self.assertRaises(Invalid,shared17.address,dict(bind=host,port=8743))
        for path in ('/api/watch/configure','/api/team/admin','/api/team/setup','/api/watch/import'):
            self.assertFalse(shared17.permitted('POST',path))
        self.assertEqual(shared17.address(dict(bind='192.168.1.24',port=8743)),('192.168.1.24',8743))
