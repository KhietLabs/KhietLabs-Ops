"""Real payOS SDK using in-process HTTP transport. No customer keys, payments or Internet."""
from pathlib import Path
import sys,os,sqlite3,json,secrets
from unittest.mock import patch
import httpx
from payos import PayOS
from payos._core.exceptions import InvalidSignatureError
from merchant10 import Merchant
from shiftops import billing,publisher
from shiftops.inputs import Invalid
from nacl.signing import SigningKey

key=SigningKey.generate()
code=12345678
amount=50000
link=secrets.token_hex(16)
base=dict(team='test',customer='Local exercise',edition='business',seats=1,expires=None,serial=secrets.token_hex(16))
calls=[]
mode='PENDING'
def respond(req):
    assert req.url.host=='api-merchant.payos.vn'
    calls.append(req.method)
    data=dict(orderCode=code,amount=amount,status='PENDING')
    if req.method=='POST':
        body=json.loads(req.content)
        assert body['orderCode']==code and len(body['signature'])==64 and body['amount']==amount
        data.update(bin='000000',accountNumber='000',accountName='Test',description='KL'+str(code),currency='VND',
                    paymentLinkId=link,checkoutUrl=billing.URL+link,qrCode='test')
    else:
        assert req.url.path.endswith('/'+str(code))
        tx=dict(reference='TEST',amount=amount,accountNumber='000',description='Test',transactionDateTime='2026-01-01 00:15:00')
        data.update(id=link,amountPaid=amount,amountRemaining=0,status='PAID',createdAt='2026-01-01T00:00:00Z',transactions=[tx])
        if mode=='PENDING':data.update(status='PENDING',amountPaid=0,amountRemaining=amount,transactions=[])
        if mode=='PARTIAL':data.update(amountPaid=amount-1,amountRemaining=1,status='UNDERPAID')
        if mode=='DUPLICATE':data.update(transactions=[dict(tx,amount=amount//2)]*2)
        if mode=='WRONG':data.update(amount=amount+10)
        if mode=='CLOSED':data.update(status='CANCELLED',amountPaid=0,amountRemaining=amount,transactions=[])
        if mode=='LINK':data.update(id='a'*32)
    sig=sdk.crypto.create_signature_from_object(data,sdk.checksum_key)
    if mode=='INVALID':sig='f'*64
    return httpx.Response(200,json=dict(data=data,signature=sig,code='00',desc='success'))

checks=[]
with patch.object(publisher,'PUBLIC',bytes(key.verify_key).hex()),httpx.Client(transport=httpx.MockTransport(respond),trust_env=False) as http:
    sdk=PayOS(client_id='offline',api_key='offline',checksum_key=secrets.token_hex(32),
              base_url='https://api-merchant.payos.vn',max_retries=0,http_client=http)
    service=Merchant(':memory:',key,sdk)
    args=base,code,amount,3,None,'https://example.invalid/return'
    offer=service.create(*args)
    assert billing.verify(offer)['kind']=='offer'
    try:service.create(*args)
    except sqlite3.IntegrityError:checks.append('duplicate creation refused before second POST')
    else:raise AssertionError()
    assert offer==service.reconcile(code)
    checks.append('signed PENDING offer')
    for mode in ('PARTIAL','DUPLICATE','WRONG','LINK','INVALID'):
        try:service.reconcile(code)
        except (Invalid,InvalidSignatureError):checks.append(mode+' refused')
        else:raise AssertionError(mode)
    mode='PAID'
    receipt=service.reconcile(code)
    assert billing.verify(receipt)['kind']=='receipt'
    assert service.reconcile(code)==receipt
    checks.append('signed PAID receipt, idempotent repeat')
    assert calls.count('POST')==1 and calls.count('GET')==7
    service.db.close()
out=dict(provider='payOS',sdk='1.1.1',transport='httpx.MockTransport',network=False,real_money=False,checks=checks,calls=calls)
(Path(os.environ['SR_EVIDENCE'])/'payos10.json').write_text(json.dumps(out,indent=2))
print(*checks,sep='\n')
