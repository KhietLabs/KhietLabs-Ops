"""Seller-side contract checks. Reject all Internet traffic by using the SDK's in-process test transport."""
import json,os,secrets
from pathlib import Path
from unittest.mock import patch
import httpx
from payos import PayOS
import paycheck10 as case
from sales11 import Merchant,sync,save_account,ledger_status
from shiftops import publisher,billing
from shiftops.inputs import Invalid
from shiftops.teams import protect

checks=[]
root=Path(os.environ['SR_LAB'])/('counter-'+secrets.token_hex(10))
root.mkdir()
keys=[secrets.token_hex(20) for _ in range(3)]
save_account(root/'merchant.klo',*keys)
raw=(root/'merchant.klo').read_bytes()
assert not any(k.encode() in raw for k in keys)
assert set(json.loads(protect(raw,True)).values())==set(keys)
try:save_account(root/'merchant.klo',*keys)
except FileExistsError:pass
else:raise AssertionError('overwritten account')
checks.append('DPAPI round trip and refusal to replace account')
ledger=root/'orders.db'
docs=root/'receipts'
with patch.object(publisher,'PUBLIC',bytes(case.key.verify_key).hex()),httpx.Client(transport=httpx.MockTransport(case.respond),trust_env=False) as http:
    sdk=PayOS(client_id='offline',api_key='offline',checksum_key=case.sdk.checksum_key,
              base_url='https://api-merchant.payos.vn',max_retries=0,http_client=http)
    seller=Merchant(ledger,case.key,sdk,secure=True)
    def new(serial):
        case.code+=1
        case.link=secrets.token_hex(16)
        return seller.create(dict(case.base,serial=serial),case.code,case.amount,3,None,'https://example.invalid/return')
    base=secrets.token_hex(16)
    offer=new(base)
    case.mode='CLOSED'
    completed=sync(seller,docs)
    closure=json.loads((docs/completed[case.code]).read_bytes())
    assert billing.verify(closure)['kind']=='cancelled'
    assert seller.reconcile(case.code)==closure
    checks.append('signed closure issued only for zero funds, repeat reconciliation stable')
    offer=new(base)
    case.mode='PENDING'
    assert json.loads((docs/sync(seller,docs)[case.code]).read_bytes())==offer
    case.mode='PAID'
    paid=sync(seller,docs)
    paid_code=case.code
    assert billing.verify(json.loads((docs/paid[case.code]).read_bytes()))['kind']=='receipt'
    assert sync(seller,docs)=={}
    checks.append('pending -> settled, no second receipt on a second pass')
    seller.db.close()
    assert b'Local exercise' not in ledger.read_bytes() and case.link.encode() not in ledger.read_bytes()
    seller=Merchant(ledger,case.key,sdk,secure=True)
    assert sync(seller,docs,paid_code)==paid
    checks.append('encrypted ledger reopened, original receipt exported')
    new(secrets.token_hex(16))
    try:seller.reconcile(case.code)
    except Invalid as err:assert str(err)=='reference_reused'
    else:raise AssertionError('reference reused across orders')
    assert ledger_status(ledger)==dict(PAID=1,CANCELLED=1,PENDING=1)
    checks.append('duplicate bank reference across orders refused after restart')
    seller.db.close()
(Path(os.environ['SR_EVIDENCE'])/'sales11.json').write_text(json.dumps(
    dict(checks=checks,network=False,settlement=False,provider='payOS SDK simulated HTTP responses'),indent=2))
print(*checks,sep='\n')
