"""No network, live credentials or external data. All responses are synthetic."""
import json,os,unittest
from unittest.mock import patch
from pathlib import Path
from shiftops import capture
from shiftops.inputs import Invalid,instant
from shiftops.core import review

class Reader(unittest.TestCase):
    def setUp(self):
        self.c=json.loads((Path(__file__).resolve().parents[1]/'examples/sources.json').read_bytes())
        self.calls=[]
        clock=patch('shiftops.capture.now',return_value=instant('2026-12-14T14:00:00Z'))
        clock.start()
        self.addCleanup(clock.stop)
        self.item=dict(id='55',key='NOC-22',fields=dict(updated='2026-12-14T12:00:00Z',
          customfield_10101='15',customfield_10102='2026-12-14T15:00:00Z',
          status=dict(statusCategory=dict(key='new')),assignee=dict(accountId='desk-3',displayName='SECRET-NAME')))
    def stub(self,kind,q):
        self.calls.append((kind,q))
        if kind=='zabbix':
            rows=[dict(eventid='15',r_eventid='0',name='SECRET-EVENT')] if q['id']==1 else []
            return dict(id=q['id'],jsonrpc='2.0',result=rows)
        if not q.get('nextPageToken'):return dict(issues=[self.item],isLast=False,nextPageToken='SECRET-CURSOR')
        return dict(issues=[],isLast=True)
    def test_minimized_pages(self):
        r=capture.collect(self.c,self.stub)
        self.assertNotIn('SECRET',str(r))
        self.assertEqual([x[0] for x in self.calls],['zabbix','zabbix','jira','jira'])
        self.assertEqual(self.calls[1][1]['params']['eventid_from'],'16')
        self.assertEqual(self.calls[2][1]['jql'],'project = "NOC" ORDER BY key ASC')
        self.assertIn('NOC-22',r['tickets'])
        self.assertEqual(self.calls[0][1]['method'],'event.get')
    def test_invalid_projects_hosts_and_fields(self):
        for key,value in [('zabbix','http://demo'),('jira','tenant.atlassian.net.other.net'),('team','../test'),
                          ('hours',999),('project','A OR B'),('event_field','comment'),('token','x')]:
            with self.assertRaises(Invalid):capture.collect(dict(self.c,**{key:value}),self.stub)
        self.assertFalse(self.calls)
    def test_bad_clock(self):
        it=iter(map(instant,['2026-12-14T13:00:00Z','2026-12-14T13:01:00Z','2026-12-14T13:02:01Z']))
        with self.assertRaisesRegex(Invalid,'capture_window'):capture.collect(self.c,self.stub,lambda:next(it))
    def test_cursor_loop(self):
        with self.assertRaisesRegex(Invalid,'jira_cursor'):
            capture.collect(self.c,lambda kind,q:self.stub(kind,q) if kind=='zabbix' else self.stub(kind,{}))
    def test_event_cursor(self):
        def stub(kind,q):
            return dict(id=q['id'],jsonrpc='2.0',result=[dict(eventid='22',r_eventid='0')])
        with self.assertRaisesRegex(Invalid,'event_cursor'):capture.collect(self.c,stub)
    def test_http_redirect_stops(self):
        with patch('shiftops.capture.http.client.HTTPSConnection') as c,patch('shiftops.capture.ssl.create_default_context'):
            c.return_value.getresponse.return_value.status=302
            with self.assertRaisesRegex(Invalid,'service_http'):
                capture.post(self.c['jira'],capture.JPATH,'test',{})
            c.return_value.request.assert_called_once()
            c.return_value.close.assert_called_once()
    @unittest.skipUnless(os.name=='nt','Windows')
    @patch('shiftops.core.datetime')
    def test_windows_capture(self,timer):
        timer.now.return_value=instant('2026-12-14T14:00:05Z')
        data,n=capture.seal(capture.collect(self.c,self.stub))
        self.assertEqual(n,1)
        self.assertNotIn(b'NOC-22',data)
        with self.assertRaisesRegex(Invalid,'team_scope'):capture.unpack(data,'other')
        parts,cfg=capture.unpack(data,self.c['team'])
        report=review(*parts,**cfg)
        self.assertFalse(report['eligible_for_review'])
        self.assertIn('events.no_receipt',report['coverage_reasons'])
        self.assertIn('tickets.no_receipt',report['coverage_reasons'])
