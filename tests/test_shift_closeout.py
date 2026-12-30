import unittest
from unittest.mock import patch
from tests import test_handoff_workflow as p
from shiftops import teams,shared17,watch14

class Closeout(unittest.TestCase):
    for name in ('setUp','create','enroll','start','board','post','prepare','read','items','offer'):
        locals()[name]=getattr(p.Handoff,name)
    def summary(self,**params):
        r=self.c.get('/api/watch/closeout',params=params)
        self.assertEqual(r.status_code,200)
        return r.json()
    def test_filter_and_missing(self):
        self.prepare(2)
        self.post('watch/action',action='open',site='DNG',severity='major',title='Delay',note='Check route')
        data=self.summary()
        self.assertEqual(data['counts']['all'],3)
        self.assertEqual(data['rows'][0]['severity'],'critical')
        self.assertEqual(self.summary(group='missing')['rows'][0]['site'],'DNG')
        self.assertEqual(data['counts']['critical'],2)
        self.assertEqual(self.summary(group='missing')['counts']['missing'],1)
        self.assertEqual(self.summary(site='DNG',group='critical')['rows'],[])
        self.assertEqual(self.summary(site='HN')['counts']['all'],2)
    def test_deadline_boundaries(self):
        self.prepare(1)
        end=self.summary()['rows'][0]['due']
        for offset,key in ((900,'soon'),(0,'late'),(-1,'late')):
            with patch.object(watch14,'stamp',return_value=end-offset):
                self.assertEqual(len(self.summary(group=key)['rows']),1)
        with patch.object(watch14,'stamp',return_value=end-901):
            self.assertEqual(self.summary()['counts']['soon'],0)
    def test_offered_does_not_transfer(self):
        self.prepare()
        self.offer(self.items())
        result=self.summary(group='pending')
        self.assertEqual(result['counts']['pending'],2)
        self.assertTrue(all(r['owner']=='admin' and r['target']=='linh' for r in result['rows']))
        self.assertEqual(self.read('pending')['counts']['pending'],2)
    def test_pagination_and_empty(self):
        self.prepare(13)
        a,b=self.summary(),self.summary(page=99)
        self.assertEqual((len(a['rows']),len(b['rows']),b['page']),(12,1,2))
        self.assertEqual(len({r['id'] for r in a['rows']+b['rows']}),13)
        self.assertEqual(self.summary(site='not-here')['rows'],[])
    def test_gate(self):
        path='/api/watch/closeout'
        self.assertEqual(self.c.get(path).status_code,401)
        self.assertFalse(teams.access('viewer','GET',path))
        self.assertTrue(teams.access('operator','GET',path))
        self.assertTrue(shared17.permitted('GET',path))
        self.assertFalse(shared17.permitted('POST',path))
        self.start()
        self.assertEqual(self.c.get(path,params={'group':'other'}).status_code,422)
