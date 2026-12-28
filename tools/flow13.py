"""Local Worker + real D1 engine, controlled transport. No payment goes to a provider."""
import json,secrets,sys,os,time,sqlite3
from pathlib import Path
from unittest.mock import patch
from host13 import Edge,setup,address,Enrollment,SigningKey,publisher,Invalid,policy
from shiftops.online13 import verify_grant,grant,device_hash
from shiftops import business
from shiftops.server import make_app

def main():
    folder=Path(os.environ['SR_LAB'])/('mock-'+secrets.token_hex(5))
    evidence=Path(os.environ['SR_EVIDENCE'])
    key=SigningKey.generate()
    checks=[]
    def passed(s):
        print(s,flush=True)
        checks.append(s)
    with patch.object(publisher,'PUBLIC',bytes(key.verify_key).hex()):
        profile=setup(folder,address(),key,2000,3,2,20,7)
        edge=Edge(folder,profile,'mock')
        try:
            import httpx
            with httpx.Client(base_url=profile['data']['origin'],trust_env=False) as client:
                landing=client.get('/?orderCode=77777777&status=PAID')
                assert landing.status_code==200 and '77777777' not in landing.text and 'PAID' not in landing.text
                assert 'Kiểm tra đơn trong ứng dụng' in landing.text
                assert not edge.command(op='stats')['rows']
                passed('payOS browser redirect never creates or settles orders')
            for i,mode in enumerate(['paid','partial','bad-signature','wrong-link','closed']):
                d=folder/str(i)
                user=Enrollment(d,profile)
                if i==0:
                    from shiftops.online13 import send
                    trial=send(profile['data'],'create',dict(agreement='ops19-v1',key=user.state['key'],amount=2000,campaign=profile['data']['id']))
                    assert trial['status']=='pending'
                result=user.tick(True)
                print('stage',result['status'],flush=True)
                assert result['status']=='pending' and result['checkout'].startswith('https://pay.payos.vn/web/')
                assert user.tick(True)['order']==result['order']
                assert edge.command(op='stats')['posts']==i+1
                edge.command(op='tick',mode=mode)
                again=Enrollment(d,profile)
                result=again.tick()
                print('after',result['status'],flush=True)
                if mode=='paid':
                    assert result['status']=='active' and result['ack']
                    assert grant(again.path)['seats']==2
                    assert Enrollment(d,profile).status()['status']=='active'
                    doc=again.state['receipt']
                    for wrong in (dict(doc,signature='00'*64),dict(doc,data=dict(doc['data'],seats=4))):
                        try:verify_grant(profile,again.state['key'],wrong)
                        except Invalid:pass
                        else:raise AssertionError('tamper')
                    try:verify_grant(profile,secrets.token_hex(32),doc)
                    except Invalid:pass
                    else:raise AssertionError('wrong device')
                    passed('D1 single order, scheduled settlement, closed client, restart, ack and tamper checks')
                else:
                    assert result['status']==('closed' if mode=='closed' else 'review')
                    assert not again.state['receipt']
                    passed(mode+' refused')
                edge.command(op='tick',mode='pending')
            stats=edge.command(op='stats')
            assert stats['posts']==5 and sum(x['ack'] for x in stats['rows'])==1
            assert len(stats['rows'])==5
            try:Enrollment(folder/'limited',profile).tick(True)
            except Invalid as exc:assert str(exc)=='limit'
            else:raise AssertionError('rate limit')
            assert edge.command(op='stats')['posts']==5
            passed('hourly rate limit refuses sixth checkout')
        finally:edge.close()
        # New authenticated merchant fixture for another five orders.
        second=folder/'extra'
        profile2=setup(second,address(),key,2000,3,2,20,7)
        edge=Edge(second,profile2,'mock')
        try:
            for n,mode in enumerate(('duplicate','duplicate','wrong','postfail','paid')):
                edge.command(op='tick',mode='postfail' if mode=='postfail' else 'pending')
                customer=Enrollment(second/str(n),profile2)
                initial=customer.tick(True)
                assert initial['status']==('creating' if mode=='postfail' else 'pending')
                edge.command(op='tick',mode=mode)
                retry=Enrollment(second/str(n),profile2)
                stage=retry.tick()
                assert stage['status']==('active' if n in (0,4) else 'review')
                assert bool(retry.state['receipt'])==(n in (0,4))
                assert retry.tick(True)['order']==initial['order']
                assert edge.command(op='stats')['posts']==n+1
            stats2=edge.command(op='stats')
            assert sum(x['ack'] for x in stats2['rows'])==2
            passed('duplicate transfer, wrong total and ambiguous POST withheld from activation')
        finally:edge.close()
        # Restart the local Worker with the same D1 volume after fulfillment.
        edge=Edge(second,profile2,'mock')
        try:
            restored=send(profile2['data'],'status',dict(key=retry.state['key']))
            assert restored['receipt']==retry.state['receipt'] and not edge.command(op='stats')['posts']
            passed('D1 restart preserves receipt and acknowledgement')
        finally:edge.close()
        allowed=Enrollment(second/'4',profile2)
        for gate in ('paused',device_hash(allowed.state['key'])):
            edge=Edge(second,profile2,'mock',gate)
            try:
                unauthorized=Enrollment(second/'extra-device',profile2)
                try:unauthorized.tick(True)
                except Invalid as exc:assert str(exc)=='paused'
                else:raise AssertionError('access')
                restored=send(profile2['data'],'status',dict(key=allowed.state['key']))
                assert restored['receipt']==allowed.state['receipt'] and not edge.command(op='stats')['posts']
                passed(('paused store' if gate=='paused' else 'private trial')+' denies new device, still delivers existing receipt')
            finally:edge.close()
        path=folder/'0'/'license13.klo'
        off=business.Office(path,folder/'0'/'business.db')
        app=make_app(folder/'0'/'business.db','testserver',off)
        assert off.grant['seats']==2 and not off.expired()
        passed('offline P13 Business load after Worker termination')
        rows=stats['rows']+stats2['rows']
        (evidence/'flow13.json').write_text(json.dumps(dict(simulated=True,checks=checks,orders=len(rows),
            post_count=stats['posts']+stats2['posts'],acknowledged=sum(r['ack'] for r in rows)),indent=2))
if __name__=='__main__':main()
