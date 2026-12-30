import unittest
from tests import test_handoff_workflow as p
from shiftops import teams,shared17,watch14
from unittest.mock import patch

class Forecast(unittest.TestCase):
    for name in ('setUp','create','enroll','start','board','post','prepare','read','items','offer'):
        locals()[name]=getattr(p.Handoff,name)
    endpoint='/api/watch/forecast'
    def get(self):
        r=self.c.get(self.endpoint)
        self.assertEqual(r.status_code,200)
        return r.json()
    def test_permissions(self):
        self.assertEqual(self.c.get(self.endpoint).status_code,401)
        self.assertFalse(teams.access('viewer','GET',self.endpoint))
        self.assertTrue(teams.access('operator','GET',self.endpoint))
        self.assertFalse(shared17.permitted('POST',self.endpoint))
        self.assertTrue(shared17.permitted('GET',self.endpoint))
    def test_pending_not_transferred(self):
        self.prepare(3)
        before=self.get()
        self.assertEqual(before['total'],3)
        self.assertIn('linh',before['people'])
        self.offer(self.items())
        after=self.get()
        self.assertTrue(all(r['owner']=='admin' and r['target']=='linh' and 'note' not in r for r in after['rows']))
        self.assertEqual([r['due'] for r in before['rows']],[r['due'] for r in after['rows']])
    def test_time_limits(self):
        self.prepare(1)
        deadline=self.get()['rows'][0]['due']
        for offset,n in [(3601,0),(3600,1),(-1,1)]:
            with patch.object(watch14,'stamp',return_value=deadline-offset):
                self.assertEqual(self.get()['total'],n)
    def test_all_pages_and_no_write(self):
        self.prepare(13)
        self.assertEqual(self.get()['total'],13)
        self.assertEqual(self.read('send')['counts']['send'],13)
        self.assertEqual(self.get()['rows'],self.get()['rows'])
    def test_upgrade_contract(self):
        from pathlib import Path
        src=Path(__file__).resolve().parents[1]
        for f in ['shiftops/shop13.html','tools/pack13.py','docs/Store20.md','cloud/site.html']:
            content=(src/f).read_text('utf8')
            self.assertIn('NANG-CAP-TU-19',content)
            self.assertNotIn('NANG-CAP-TU-P20',content)
