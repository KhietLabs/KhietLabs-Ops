"""Read-only connectors and GNOC controls. No dependency on an external service."""
import json,time,unittest,secrets,datetime as dt
from unittest.mock import patch
from shiftops import reader16 as source,teams,import15,fleet
from shiftops.inputs import Invalid
from tests import test_business_package as p9

class Connector(unittest.TestCase):
    def test_fixed_targets(self):
        self.assertEqual(source.endpoint('zabbix','https://monitor.local/zabbix/api_jsonrpc.php')[1],443)
        for bad in ('https://user@host/','https://host/#pass','http://host','https://host/_cat','https://host:0','https://host?pass'):
            self.assertRaises(Invalid,source.endpoint,'wazuh',bad)
        for ip in ('::','169.254.169.254','::ffff:169.254.169.254','224.0.0.1'):
            self.assertFalse(source.permitted(ip))
    def test_wcs_and_completeness(self):
        now=int(time.time())
        event={'_id':'abc','_source':{'@timestamp':source.utc(now-5),'wazuh':{'rule':dict(id='500',level='high',name='WCS')}}}
        hits=dict(total=dict(value=1,relation='eq'),hits=[event])
        output=dict(timed_out=False,_shards=dict(failed=0,total=1,successful=1),hits=hits)
        p=dict(kind='wcs',site='QA')
        with patch.object(source,'post',return_value=output) as post:
            self.assertEqual(source.read(p)[0][0]['severity'],'major')
            self.assertIn('@timestamp',str(post.call_args.args[1]))
            for n in (0,2001):
                hits['total']['value']=n
                self.assertRaises(Invalid,source.read,p)
            hits['total']['value']=1
            output['timed_out']=True
            self.assertRaises(Invalid,source.read,p)
            output['timed_out']=False
            output['_shards']=dict(total=0,successful=0,failed=0)
            self.assertRaises(Invalid,source.read,p)
            output['_shards']=dict(total=2,successful=1,failed=0)
            self.assertRaises(Invalid,source.read,p)
            output['_shards']['failed']=1
            self.assertRaises(Invalid,source.read,p)
    def test_read_only_zabbix(self):
        with patch.object(source,'post',return_value=dict(jsonrpc='2.0',id=16,result=[])) as post:
            self.assertEqual(source.read(dict(kind='zabbix',site='QA'))[0],[])
            self.assertEqual(post.call_args.args[1]['method'],'problem.get')
        with patch.object(source,'post',return_value=dict(error='unsafe details')):
            self.assertRaisesRegex(Invalid,'source_rpc',source.read,dict(kind='zabbix',site='QA'))

class Operations(unittest.TestCase):
    setUp=p9.Enterprise.setUp
    def post(self,path,code=200,**data):
        result=self.c.post('/api/'+path,json=data)
        self.assertEqual(result.status_code,code,(path,result.status_code,result.json().get('error')))
        return result
    create=p9.Enterprise.create
    enroll=p9.Enterprise.enroll
    def begin(self):
        self.create()
        self.poll=self.app.state.links16
        self.addCleanup(self.poll.stop)
        self.cfg=dict(kind='zabbix',url='https://example.invalid/api_jsonrpc.php',site='QL',secret=secrets.token_hex(32),period=60)
        self.z=dict(eventid='16',severity='4',name='Uplink',clock=str(int(time.time())-30))
        def read(profile,previous=0):
            return [import15.zabbix(self.z,profile['site'])],int(time.time())
        self.mock=patch.object(source,'read',side_effect=read)
        self.reader=self.mock.start()
        self.addCleanup(self.mock.stop)
    def links(self):
        data=self.c.get('/api/watch/links')
        self.assertEqual(data.status_code,200)
        self.assertTrue(self.cfg['secret'] not in data.text)
        return data.json()['items']
    def save(self):
        return self.post('watch/configure',**self.cfg,save=True).json()['id']
    def test_roles_preview_privacy(self):
        self.assertEqual(self.c.get('/api/watch/links').status_code,401)
        self.begin()
        for role in ['viewer','lead','operator']:
            self.assertFalse(teams.access(role,'POST','/api/watch/configure'))
            self.assertFalse(teams.access(role,'POST','/api/watch/control'))
        self.assertEqual(self.post('watch/configure',**self.cfg).json()['add'],1)
        self.assertEqual(self.links(),[])
        self.assertFalse(self.poll.credentials.exists())
        self.save()
        file=next(self.poll.credentials.glob('*.klo'))
        self.assertTrue(self.cfg['secret'].encode() not in file.read_bytes())
        with self.poll.vault().session() as db:
            self.assertTrue(self.cfg['secret'].encode() not in db.serialize())
            self.assertNotIn('url',__import__('shiftops.links16',fromlist=['public']).public(db,False)[0])
        self.assertEqual(self.links()[0]['status'],'online')
        self.assertEqual(fleet.totals(self.poll.vault(),True)[0]['opened'],1)
    def test_resume_revoke_and_rotation(self):
        self.begin()
        sid=self.save()
        old=next(self.poll.credentials.glob('*.klo'))
        self.post('watch/control',action='pause',id=sid,rev=1)
        self.post('watch/control',409,action='pull',id=sid,rev=1)
        self.post('watch/control',409,action='pull',id=sid,rev=2)
        self.post('watch/control',action='resume',id=sid,rev=2)
        self.post('watch/configure',409,**dict(self.cfg,url='https://other.invalid/api_jsonrpc.php',rev=3))
        self.post('watch/configure',**self.cfg,rev=3,save=True)
        self.assertGreater(self.reader.call_args.args[1],0)
        self.assertEqual(teams.protect(old.read_bytes(),True),b'{}')
        self.post('watch/control',action='revoke',id=sid,rev=4)
        self.assertTrue(all(teams.protect(f.read_bytes(),True)==b'{}' for f in self.poll.credentials.glob('*.klo')))
    def test_recover_dupes_failure(self):
        self.begin()
        sid=self.save()
        def pull():
            return self.post('watch/control',action='pull',id=sid,rev=1).json()
        self.assertEqual(pull()['changes'],0)
        with patch.object(source,'read',side_effect=Invalid('source_tls')):
            self.assertEqual(pull()['issue'],'source_tls')
        self.assertEqual(self.links()[0]['status'],'error')
        self.z.update(r_clock=str(int(time.time())),r_eventid='40')
        self.assertEqual(pull()['changes'],1)
        self.assertEqual(self.links()[0]['status'],'online')
        self.assertEqual(self.post('watch/query').json()['rows'][0]['status'],'resolved')
        self.assertEqual(pull()['changes'],0)
        self.assertEqual(self.post('watch/query').json()['total'],1)
    def test_scheduled_policy(self):
        self.begin()
        sid=self.save()
        with self.poll.vault().session() as db:db.execute('UPDATE links16 SET attempt=0')
        with patch.object(self.poll.network,'restriction',return_value='readonly'):
            self.assertRaisesRegex(Invalid,'central_readonly',self.poll.pull,sid,1,True)
        self.assertEqual(self.reader.call_count,1)
        self.poll.tick()
        self.poll.pool.shutdown()
        self.assertEqual(len(self.links()[0]['recent']),2)
        self.assertEqual(self.reader.call_count,2)
    def test_disabled_mfa_prevents_poll(self):
        self.begin()
        sid=self.save()
        with self.poll.vault().session() as db:db.execute("UPDATE factor SET recovery='' WHERE name='admin'")
        self.poll.scheduled(sid,1)
        self.assertEqual(self.reader.call_count,1)
        self.assertEqual(self.poll.blocked[sid],'source_policy')

    def test_rebuild_after_activity(self):
        self.begin()
        self.save()
        self.assertEqual(self.post('watch/query').json()['total'],1)
        self.assertEqual(self.post('watch/query',tab='history').json()['total'],0)
        self.cfg['site']='DX'
        self.z.update(r_clock=str(int(time.time())),r_eventid='39')
        self.save()
        self.assertEqual(self.post('watch/query',tab='history',site='DX').json()['total'],1)
        self.assertEqual(self.post('watch/query',tab='history').json()['total'],1)
        self.assertEqual(self.post('watch/query',tab='live').json()['total'],1)
