"""Strict policy, persistence, and local service regression tests."""
import unittest,json,sys,subprocess,os,base64,csv
from pathlib import Path
from tempfile import NamedTemporaryFile
from datetime import datetime,timedelta
from shiftops.demo import make_receipt,datasets,CONFIG,AT,HERE
from shiftops.core import review
from shiftops.inputs import Invalid,COLUMNS
from shiftops.store import Store
from shiftops.server import make_app
from fastapi.testclient import TestClient

def b(o):return json.dumps(o).encode()
def at(minutes):return (datetime.fromisoformat(AT)+timedelta(minutes=minutes)).isoformat()
def files(keys,rows,facts=None):
    a=b(dict(jsonrpc='2.0',result=[dict(eventid=k,r_eventid='0') for k in keys]))
    t=(','.join(COLUMNS)+'\n'+''.join(f'lab,{k},{j},open,{o},{due}\n' for k,j,o,due in rows)).encode()
    return [a,t,make_receipt(a,t),b(dict(version=1,scope='lab',facts=facts or {}))]
def run(parts,**kw):return review(*parts,**{**CONFIG,**kw})

class Strict(unittest.TestCase):
    def test_absent_receipt_and_missing_sides(self):
        parts=files(['66'],[('99','T1','',''),('99','T2','','')])
        r=run(parts)
        self.assertEqual(r['reasons'],dict(missing_owner=2,missing_next_check=2,open_event_without_match=1,open_ticket_outside_export=2,multiple_open_tickets=1))
        parts[2]=None
        for event,ticket in [(parts[0],None),(None,parts[1]),tuple(parts[:2])]:
            s=run([event,ticket,None])
            self.assertEqual(s['exit_code'],3)
            self.assertNotIn('open_ticket_outside_export',s['reasons'])
            if ticket:self.assertEqual(s['reasons']['missing_owner'],2)
    def test_empty(self):
        for events,rows,code in [([],[],0),(['808'],[],3),([],[('32','T','a',at(20))],3)]:
            parts=files(events,rows)
            self.assertEqual(run(parts)['exit_code'],code)
            self.assertIsNone(run(parts)['human_confirmation'])
            parts[2]=None
            self.assertEqual(run(parts)['exit_code'],3)
    def test_receipt(self):
        p=files(['31'],[])
        raw=json.loads(p[2])
        for field,new in [('pages',[]),('expected_rows',2),('completeness','partial')]:
            doc=json.loads(p[2]);doc['events'][field]=new
            self.assertEqual(run([*p[:2],b(doc)])['exit_code'],3)
        doc=json.loads(p[2]);doc['tickets']['pages'][0]['number']=2
        self.assertEqual(run([*p[:2],b(doc)])['exit_code'],3)
        raw['tickets']['sha256']='0'*64
        with self.assertRaisesRegex(Invalid,'receipt_hash'):run([*p[:2],b(raw)])
        with self.assertRaises(Invalid):run([*p[:3],b({'invalid':1})])
    def test_hash_before_missing_page(self):
        parts=files(['45'],[])
        raw=json.loads(parts[2]);raw['events']['pages']=[]
        raw['tickets']['sha256']='0'*64
        with self.assertRaisesRegex(Invalid,'receipt_hash'):run([*parts[:2],b(raw)])
    def test_notice_chronology(self):
        for ack,k in [(-11,'verify'),(-5,'clear'),(-4,'action')]:
            r=run(files(['77'],[('77','T','o',at(1))],{'77':dict(opened=at(-10),notice_due=at(-5),ack=at(ack))}))
            self.assertEqual(r['rows'][0]['status'],k)
    def test_clocks(self):
        p=files(['91'],[],{'91':dict(kind='routine',opened=at(-1))})
        self.assertEqual(run(p,replay=at(16))['exit_code'],3)
        self.assertEqual(run(p,replay='2026-12-14T21:00:00+07:00')['exit_code'],1)
        for value in [at(-1),'2026-12-14T21:00:00','bad']:
            with self.assertRaises(Invalid):run(p,replay=value)
    def test_identity(self):
        for p in [files(['1','1'],[]),files([],[('23','T','x',''),('24','T','x','')])]:
            with self.assertRaises(Invalid):run(p)
        r=run(files(['1'],[('01','T','x',at(20))]))
        self.assertEqual({r['event'] for r in r['unresolved']},{'1','01'})
        self.assertEqual(r['exit_code'],3)
    def test_demo(self):
        for name,n in [('base',12),('noc',11),('soc',2)]:
            data,kwargs=datasets(name)
            r=review(*data,**kwargs)
            self.assertEqual(n,r['unique_ids'])
            if name=='soc':self.assertEqual(r['exit_code'],3)
    def test_time_boundary_grace(self):
        for sec,pred in [(119,False),(120,True),(121,True)]:
            r=run(files(['61'],[],{'61':dict(grace_seconds=120,opened=at(-sec/60))}))
            self.assertEqual(bool(r['findings']),pred)
    def test_partial_evidence(self):
        p=files(['22'],[('22','T','',at(40))],{'22':{'required':['assignment']}})
        r=run(p)
        self.assertEqual(r['exit_code'],3)
        self.assertEqual(r['reason_count'],1)
        self.assertFalse(r['eligible_for_review'])
    def test_order_permutation(self):
        parts,cfg=datasets('noc')
        ev=json.loads(parts[0]);ev['result'].reverse()
        h,*rows=parts[1].decode().splitlines()
        a=b(ev); t=('\n'.join([h,*reversed(rows)])+'\n').encode()
        self.assertEqual(run([a,t,make_receipt(a,t),parts[3]])['findings'],run(parts)['findings'])

def scenario(rule,index):
    def test(self):
        k=str(5800+list(('notice','assignment','carry','parent','follow','grace','roles')).index(rule)*10+index)
        events=[k]; tickets=[(k,'T','b',at(20))]; f={'required':[rule]}
        truth={
            'notice':('action','clear','verify'),
            'assignment':('action','clear','verify'),
            'carry':('action','clear','verify'),
            'parent':('clear','action','verify'),
            'follow':('clear','action','verify'),
            'grace':('clear','action','verify'),
            'roles':('clear','action','verify')
        }
        if rule=='notice':
            f.update(notice_due=at(-5))
            if index!=2:f['notice_record']=True
            if index==1:f['ack']=at(-5)
        if rule=='assignment':
            f.update(assignments=[dict(owner='b',at=at(-20),applied=at(-2)),dict(owner='a',at=at(-9),applied=at(-9))])
            if index!=2:f.update(accepted='a',accepted_at=at(-9))
            if index==1:tickets[0]=(k,'T','a',at(20)); f['assignments'].pop(0)
        if rule=='carry':
            tickets=[];events=[];f.update(prior=True)
            if index!=2:f['opened']=at(-40)
            if index==1:f['closed_at']=at(-2)
        if rule=='parent':
            events.insert(0,'4900');tickets=[('4900','T','b',at(20))]
            f.update(parent='4900',parent_accept=at(-5))
            if index!=2:f['parent_until']=at(1-index)
        if rule=='follow':
            events=[];f.update(recovered=at(-10),reason='line',approved_at=at(-8),follow_until=at(1-index))
            if index!=2:f['approval']='lead'
        if rule=='grace':
            tickets=[];f.update(grace_seconds=120)
            if index!=2:f['opened']=at(-1-index)
        if rule=='roles':
            tickets.append((k,'Q','c',at(14)))
            if index!=2:f.update(roles={'T':['a','line'],'Q':['b' if index==0 else 'a','line']})
        r=run(files(events,list(reversed(tickets)),{k:f}))
        self.assertEqual(next(v['status'] for v in r['rows'] if v['id']==k),truth[rule][index])
    return test
for rule in ('notice','assignment','carry','parent','follow','grace','roles'):
    for i in range(3):
        setattr(Strict,'test_'+rule+str(i),scenario(rule,i))

class Workflow(unittest.TestCase):
    def setUp(self):
        f=NamedTemporaryFile(suffix='.db',delete=False);f.close()
        self.path=Path(f.name)
        self.addCleanup(self.path.unlink,missing_ok=True)
        self.db=Store(self.path)
        self.parts=files(['938'],[('938','NEW','',at(10))],{'938':dict(kind='routine',opened=at(-2))})
        self.sid=self.db.ingest('trial','import',self.parts,CONFIG)
        self.payload=dict(owner='private-agent',note='PRIVATE<do-not-export>',choice='handover',due=at(15))
    def test_restart_reimport_and_transfer(self):
        for _ in range(2): self.db.save(self.sid,'938','retry',0,self.payload)
        fresh=Store(self.path)
        self.assertEqual(fresh.ingest('again','import',self.parts,CONFIG),self.sid)
        self.assertEqual(len(fresh.detail(self.sid,'938')['history']),1)
        with self.assertRaisesRegex(Invalid,'conflict'):fresh.save(self.sid,'938','new',0,self.payload)
        c=fresh.next(self.sid)
        self.assertEqual(fresh.next(self.sid),c)
        self.assertEqual(self.payload,fresh.detail(c,'938')['decision'])
        fresh.accept(c,'lead')
        with fresh.session() as db:self.assertEqual(fresh.info(db,c)['ack']['owner'],'lead')
        with self.assertRaisesRegex(Invalid,'import_protected'):fresh.reset(c)
    def test_no_ack_partial(self):
        sid=self.db.ingest('trial','import',self.parts[:2],CONFIG)
        self.db.save(sid,'938','op',0,self.payload)
        with self.assertRaises(Invalid):self.db.accept(self.db.next(sid),'actor')
    def test_owner_search_and_private_escape(self):
        self.db.save(self.sid,'938','decision',0,self.payload)
        self.assertEqual(self.db.page(self.sid,q='PRIVATE-AGENT')['count'],1)
        self.assertEqual(self.db.page(self.sid,q='R00001')['count'],1)
        api=TestClient(make_app(self.path,'testserver'))
        md=api.get(f'/api/{self.sid}/export/md?private=true').text
        self.assertIn('PRIVATE&lt;',md)
        self.assertNotIn('<do-not-export>',md)
    def test_rollback(self):
        with self.db.session(True) as db:db.execute("CREATE TRIGGER stop_write BEFORE INSERT ON decision BEGIN SELECT RAISE(ABORT,'test'); END;")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):self.db.save(self.sid,'938','op',0,self.payload)
        self.assertEqual(self.db.detail(self.sid,'938')['history'],[])
    def test_origin_and_export(self):
        api=TestClient(make_app(self.path,'testserver'))
        path=f'/api/{self.sid}/save'
        args=dict(eid='938',revision=0,op='request',**self.payload)
        self.assertEqual(api.post(path,json=args).status_code,403)
        self.assertEqual(api.post(path,json=args,headers={'Origin':'http://example.invalid','x-shift':'1'}).status_code,403)
        self.assertEqual(api.post(path,json=args,headers={'Origin':'http://testserver','x-shift':'1'}).status_code,200)
        md=api.get(f'/api/{self.sid}/export/md').text
        self.assertNotIn('PRIVATE',md)
        self.assertNotIn('private-agent',md)
        self.assertIn('BẢN NHÁP',md)
        self.assertTrue(api.get(f'/api/{self.sid}/export/pdf').content.startswith(b'%PDF'))
    def test_cli_ui_parity(self):
        api=TestClient(make_app(self.path,'testserver'),headers={'Origin':'http://testserver','x-shift':'1'})
        for key in ('noc','soc','base'):
            parts,cfg=datasets(key)
            params={'name':'try','adapter':'zabbix',**cfg,'parts':[base64.b64encode(p).decode() if p else None for p in parts]}
            sid=api.post('/api/import',json=params).json()['id']
            res=api.get(f'/api/{sid}/items').json()
            a=['soc.json','soc.csv','soc-receipt.json','soc-context.json'] if key=='soc' else ['events.json','tickets.csv','receipt.json','journal.json']
            args=[sys.executable,'check_shift.py',HERE/a[0],'--strict','--adapter',params['adapter'],'--register',HERE/a[1],'--receipt',HERE/a[2]]
            if parts[3]:args+=['--context',HERE/a[3]]
            for k,v in cfg.items():
                if k!='adapter':args+=['--'+('replay-at' if k=='replay' else k.replace('_','-')),v]
            proc=subprocess.run(args,capture_output=True,timeout=25)
            out=json.loads(proc.stdout)
            self.assertEqual(proc.returncode,res['info']['exit_code'])
            self.assertEqual(out['reasons'],res['info']['reasons'])
            self.assertEqual([(r['id'],r['status'],r['reasons'],r['needs']) for r in out['rows']],[(r['id'],r['status'],r['reasons'],r['needs']) for r in res['items']])
if __name__=='__main__':unittest.main()
