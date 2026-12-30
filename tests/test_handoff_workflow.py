import unittest,secrets
from tests import test_control_desk as previous
from shiftops import teams,shared17

class Handoff(unittest.TestCase):
    setUp=previous.Desk.setUp
    create=previous.Desk.create
    enroll=previous.Desk.enroll
    start=previous.Desk.start
    board=previous.Desk.board
    post=previous.Desk.post
    def prepare(self,count=2):
        self.start()
        self.second=secrets.token_urlsafe(23)
        self.teams.open['trial'].add('linh','operator',self.second)
        for i in range(count):
            self.post('watch/action',action='open',site='HN',severity='critical',title='Sự cố '+str(i),note='Trực thử')
        self.assertEqual(self.read('unowned')['counts']['unowned'],count)
        for item in self.board()['rows']:
            self.post('watch/action',action='claim',id=item['id'],rev=item['rev'])
    def read(self,scope,page=1):
        result=self.c.get('/api/watch/brief',params=dict(scope=scope,page=page))
        self.assertEqual(result.status_code,200)
        return result.json()
    def items(self,scope='send'):
        return [dict(id=r['id'],rev=r['rev']) for r in self.read(scope)['rows']]
    def offer(self,items,code=200,who='linh'):
        return self.post('watch/brief',code,action='offer',target=who,note='Kiểm tra uplink',items=items)
    def test_acceptance_and_history(self):
        self.prepare()
        original=self.read('send')['rows']
        self.offer(self.items())
        self.assertTrue(all(r['owner']=='admin' and r['target']=='linh' for r in self.read('pending')['rows']))
        self.post('watch/brief',422,action='accept',items=self.items('pending'))
        token=self.post('team/login',name='linh',password=self.second,team='trial').json()['token']
        self.c.headers.update({'x-workspace':token})
        self.pwd=self.second
        self.enroll()
        items=self.items('inbox')
        self.assertEqual(len(items),2)
        self.post('watch/brief',action='accept',items=items)
        self.post('watch/brief',409,action='accept',items=items)
        after=self.read('send')['rows']
        self.assertEqual([x['due'] for x in original],[x['due'] for x in after])
        self.assertTrue(all(x['owner']=='linh' and not x['target'] for x in after))
        with self.teams.open['trial'].session() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM log14 WHERE action IN ('offer','accept')").fetchone()[0],4)
    def test_stale_rolls_back_entire_selection(self):
        self.prepare()
        picked=self.items()
        self.post('watch/action',action='note',note='Cập nhật trước',minutes=15,**picked[-1])
        self.offer(picked,409)
        self.assertEqual(self.read('pending')['counts']['pending'],0)
        self.assertEqual(self.read('send')['counts']['send'],2)
    def test_roles_scope_and_limits(self):
        self.assertFalse(teams.access('viewer','POST','/api/watch/brief'))
        self.assertTrue(shared17.permitted('POST','/api/watch/brief'))
        self.assertEqual(self.c.get('/api/watch/brief').status_code,401)
        self.prepare()
        picked=self.items()
        self.offer(picked,422,'admin')
        self.offer(picked,422,'unknown')
        self.offer(picked[:1]*2,422)
        self.offer(picked[:1]*13,422)
        self.assertEqual(self.read('send')['counts']['send'],2)
    def test_empty_and_pagination(self):
        self.prepare(13)
        self.assertEqual(self.read('send',99)['page'],2)
        self.assertEqual(len(self.items()),12)
        self.offer(self.items())
        self.assertEqual(len(self.items()),1)
        self.assertEqual(self.read('pending')['counts']['pending'],12)
