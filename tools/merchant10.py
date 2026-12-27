"""Publisher utility only. Offline client never sees the merchant account or signing key."""
import argparse
import hashlib
import getpass
import json
import logging
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import time
from datetime import date,datetime,timezone

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nacl.signing import SigningKey
from shiftops import billing
from shiftops.business import canonical,entitlement,validate
from shiftops.inputs import check,parse_json,Invalid
from shiftops.teams import protect
from shiftops.publisher import PUBLIC


def document(key,obj):
    result=dict(bill=obj,signature=key.sign(canonical(obj)).signature.hex())
    billing.verify(result)
    return result


def previous(path):
    check(path.stat().st_size<=8192,'size')
    raw=parse_json(path.read_text(encoding='utf-8-sig'))
    if 'grant' in raw:return entitlement(path)
    obj=billing.verify(raw)
    check(obj['kind']=='receipt','receipt')
    return obj['grant']


class Merchant:
    def __init__(self,ledger,key,client,secure=False):
        self.secure=secure
        self.key=key
        self.client=client
        self.db=sqlite3.connect(ledger,timeout=5)
        self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute("""CREATE TABLE IF NOT EXISTS orders (
            code INTEGER PRIMARY KEY,base TEXT NOT NULL,stage TEXT NOT NULL, bill TEXT NOT NULL)""")
        self.db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS one_open ON orders(base)
                           WHERE stage NOT IN ('CANCELLED','EXPIRED')""")
        self.db.execute('CREATE TABLE IF NOT EXISTS matched_refs (digest TEXT PRIMARY KEY,code INTEGER NOT NULL)')
        self.db.commit()

    def save(self,obj,stage,prior=None,refs=()):
        doc=document(self.key,obj)
        encoded=canonical(doc).decode()
        if self.secure:encoded=protect(encoded.encode())
        with self.db:
            for ref in refs:
                ident=hashlib.sha256(ref.encode()).hexdigest()
                check(self.db.execute('INSERT OR IGNORE INTO matched_refs VALUES(?,?)',(ident,obj['order'])).rowcount,'reference_reused')
            if prior is None:
                self.db.execute("INSERT INTO orders VALUES(?,?,?,?)",(obj['order'],obj['previous'],stage,encoded))
            else:
                cursor=self.db.execute("UPDATE orders SET bill=?,stage=? WHERE code=? AND stage=?",
                                       (encoded,stage,obj['order'],prior))
                check(cursor.rowcount==1,'order_changed')
        return doc

    def create(self,base,code,amount,seats,expires,redirect):
        from payos.types import CreatePaymentLinkRequest
        check(re.fullmatch(r'https://[a-z0-9.-]+\.[a-z]{2,}/[a-zA-Z0-9_/-]*',redirect),'return_url')
        grant=validate(dict(base,serial=secrets.token_hex(16),seats=seats,expires=expires))
        check(not expires or expires>datetime.now(timezone.utc).date().isoformat(),'expires')
        obj=dict(v='kl-pay-1',kind='offer',previous=base['serial'],grant=grant,order=code,amount=amount,
                 currency='VND',link='0'*32,valid_until=int(time.time())+86400,settled=None)
        billing.upgrade(base,obj)
        # Reserve before POST. An ambiguous connection loss must never trigger a second charge.
        request=CreatePaymentLinkRequest(order_code=code,amount=amount,description='KL'+str(code),
                    cancel_url=redirect,return_url=redirect,expired_at=obj['valid_until'])
        self.save(obj,'CREATING')
        created=self.client.payment_requests.create(request)
        check(created.order_code==code and created.amount==amount and created.currency=='VND' and
              created.status=='PENDING' and created.checkout_url==billing.URL+created.payment_link_id and
              created.payment_link_id!='0'*32,'provider')
        obj['link']=created.payment_link_id
        return self.save(obj,'PENDING','CREATING')

    def reconcile(self,code,recover=None):
        row=self.db.execute("SELECT * FROM orders WHERE code=?",(code,)).fetchone()
        check(row,'unknown_order')
        saved=parse_json(protect(row['bill'],True).decode() if self.secure else row['bill'])
        obj=billing.verify(saved)
        check(obj['order']==code and obj['previous']==row['base'],'ledger')
        if row['stage'] in ('CANCELLED','EXPIRED'):
            check(obj['kind']=='cancelled','closed')
            return saved
        if row['stage']=='PAID':
            check(obj['kind']=='receipt','receipt')
            return saved
        check(row['stage'] in ('PENDING','CREATING') and obj['kind']=='offer','state')
        item=self.client.payment_requests.get(code)
        link=obj['link'] if row['stage']=='PENDING' else recover
        check(link and link!='0'*32 and item.id==link and item.order_code==code and item.amount==obj['amount'],'mismatch')
        obj['link']=link
        if item.status in ('EXPIRED','CANCELLED') and item.amount_paid==0 and not item.transactions:
            obj.update(kind='cancelled')
            return self.save(obj,item.status,row['stage'])
        if item.status=='PENDING' and item.amount_paid==0 and not item.transactions:
            return self.save(obj,'PENDING',row['stage'])
        check(item.status=='PAID' and item.amount_paid==obj['amount'] and item.amount_remaining==0,'not_paid')
        tx=item.transactions
        check(tx and all(t.amount>0 and t.reference.strip() for t in tx) and
              len({t.reference.strip() for t in tx})==len(tx) and sum(t.amount for t in tx)==item.amount_paid,'transactions')
        obj.update(kind='receipt',settled=int(time.time()))
        return self.save(obj,'PAID',row['stage'],[t.reference.strip() for t in tx])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['create','reconcile'])
    parser.add_argument('--live',action='store_true',required=True)
    for name in ('ledger','key','out'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--order',type=int,required=True)
    parser.add_argument('--base',type=Path)
    parser.add_argument('--amount',type=int)
    parser.add_argument('--seats',type=int)
    parser.add_argument('--expires')
    parser.add_argument('--return-url')
    parser.add_argument('--recover-link-id')
    a=parser.parse_args()
    check(sys.stdin.isatty() and not a.out.exists(),'terminal')
    key=SigningKey(protect(a.key.read_bytes(),True))
    check(bytes(key.verify_key).hex()==PUBLIC,'issuer')
    logging.disable(logging.CRITICAL)
    import httpx
    from payos import PayOS
    with httpx.Client(timeout=12,trust_env=False,follow_redirects=False) as http:
        sdk=PayOS(client_id=getpass.getpass('payOS client ID > '),api_key=getpass.getpass('API key > '),
                  checksum_key=getpass.getpass('Checksum key > '),base_url='https://api-merchant.payos.vn',
                  max_retries=0,timeout=12,http_client=http)
        merchant=Merchant(a.ledger,key,sdk)
        try:
            if a.action=='create':
                base=previous(a.base)
                result=merchant.create(base,a.order,a.amount,a.seats,a.expires or base['expires'],a.return_url)
            else:result=merchant.reconcile(a.order,a.recover_link_id)
            with a.out.open('xb') as f:f.write(canonical(result))
            print(result['bill']['kind'],a.order)
        finally:merchant.db.close()


if __name__=='__main__':
    try:main()
    except Invalid as err:sys.exit('Không thể phát hành · '+str(err))
    except Exception:sys.exit('Chưa phát hành. Kiểm tra sổ đơn và đối chiếu mã đơn trên payOS trước khi tiếp tục.')
