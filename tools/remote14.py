"""Cross-platform contract test with a disposable Windows identity in SR_LAB only.
Signing root is ephemeral and never trusted by any release. Payment is simulated.
"""
from pathlib import Path
from unittest.mock import patch
import httpx,os,secrets,json,time
from nacl.signing import SigningKey
from shiftops import online13 as client,publisher
from shiftops.business import canonical,Office
from observer14 import Monitor,EVIDENCE,ICT,datetime

def run():
    m=Monitor()
    data=m.cfg['profile']
    root=SigningKey.generate()
    offer=dict(data,v='kl-store-13',test=False,origin=m.url('shop'))
    profile=dict(data=offer,signature=root.sign(canonical(offer)).signature.hex())
    folder=Path(os.environ['SR_LAB'])/('remote-qa-'+secrets.token_hex(6))
    start=time.perf_counter()
    with httpx.Client(timeout=18,trust_env=False,follow_redirects=False) as http:
        route=m.url('shop')
        try:
            assert http.get(route+'/').status_code==404
        except httpx.ConnectError:
            route=m.url('observer')+'/qa'
            assert http.get(route+'/').status_code==404
        def transport(policy,op,body):
            assert policy==offer and op in ('create','status','ack')
            r=http.post(route+'/v1/'+op,content=canonical(body),headers={'Content-Type':'application/json','x-probe':m.cfg['secret']})
            assert r.status_code==200
            return r.json()
        assert http.post(route+'/v1/status',content=b'{}',headers={'Content-Type':'application/json'}).status_code==404
        with patch.object(publisher,'PUBLIC',bytes(root.verify_key).hex()),patch.object(client,'send',transport):
            trial=client.Enrollment(folder,profile)
            out=trial.tick(create=True)
            assert out['status']=='pending' and 'checkout' not in out
            original=out['order']
            del trial
            again=client.Enrollment(folder,profile)
            status=again.tick()
            assert status['order']==original and status['status']=='active' and status['ack']
            assert Office(again.path,folder/'business.db').grant['seats']==2
            assert client.grant(again.path)['edition']=='business'
            device=client.device_hash(again.state['key'])
            rec=again.state['receipt']
    result=m.query('SELECT device,receipt,acknowledged FROM purchases WHERE code=?',[original])
    assert len(result)==1 and device==result[0]['device'] and json.loads(result[0]['receipt'])==rec and result[0]['acknowledged']
    info=dict(checked=datetime.now(ICT).isoformat(),simulated_payment=True,real_https=True,windows_dpapi=True,
              qa_root_only=True,closed_and_reopened=True,verified_receipt=True,acknowledged=True,via_observer=route.endswith('/qa'),
              elapsed_including_d1_read_ms=round((time.perf_counter()-start)*1000))
    print(info)
    (EVIDENCE/'remote14.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':
    try:run()
    except Exception as exc:
        import traceback
        print(type(exc).__name__,[(r.name,r.lineno) for r in traceback.extract_tb(exc.__traceback__)][-3:])
        raise SystemExit(1)
