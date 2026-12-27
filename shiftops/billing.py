"""Offline customer-side verification. There is no merchant API credential in this process."""
from __future__ import annotations
from datetime import date,datetime,timezone
import re
import time

from nacl.signing import VerifyKey
from .business import validate,canonical
from .inputs import check,parse_json,Invalid
from .teams import request_info

FIELDS={'v','kind','previous','grant','order','amount','currency','link','valid_until','settled'}
URL='https://pay.payos.vn/web/'


def verify(document):
    from .publisher import PUBLIC
    try:
        check(type(document) is dict and document.keys()=={'bill','signature'},'bill')
        obj=document['bill']
        VerifyKey(bytes.fromhex(PUBLIC)).verify(canonical(obj),bytes.fromhex(document['signature']))
        check(obj.keys()==FIELDS and obj['v']=='kl-pay-1','bill')
        validate(obj['grant'])
        check(obj['grant']['edition']=='business' and re.fullmatch('[a-f0-9]{32}',obj['previous']),'bill')
        check(obj['currency']=='VND' and type(obj['amount']) is int and 0<obj['amount']<10**12,'amount')
        check(type(obj['order']) is int and 0<obj['order']<2**53,'order')
        check(re.fullmatch('[a-f0-9]{32}',obj['link']),'link')
        check(type(obj['valid_until']) is int and 0<obj['valid_until']<2**40,'deadline')
        check((obj['kind'] in ('offer','cancelled') and obj['settled'] is None) or
              (obj['kind']=='receipt' and type(obj['settled']) is int and obj['settled']>0),'state')
        return obj
    except Exception:raise Invalid('bill_invalid') from None


def upgrade(previous,obj):
    grant=obj['grant']
    check(previous['serial']==obj['previous'] and grant['serial']!=obj['previous'] and
          all(previous[k]==grant[k] for k in ('customer','team','edition')),'bill_scope')
    expiry=grant['expires'] or '9999-12-31'
    old=previous['expires'] or '9999-12-31'
    check(grant['seats']>=previous['seats'] and expiry>=old and
          (grant['seats']>previous['seats'] or expiry>old),'bill_terms')
    return grant


def existing(db):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='billing10'").fetchone()


def effective(db,base):
    if existing(db):
        for (data,) in db.execute('SELECT document FROM billing10 ORDER BY rowid'):
            obj=verify(parse_json(data))
            if obj['kind']=='receipt':base=upgrade(base,obj)
    return base


def summary(db):
    rows=[]
    if existing(db):
        for i,(data,) in enumerate(db.execute('SELECT document FROM billing10 ORDER BY rowid DESC LIMIT 16')):
            obj=verify(parse_json(data))
            pending=obj['kind']=='offer'
            active=pending and i==0 and obj['valid_until']>time.time()
            rows.append(dict(order=obj['order'],amount=obj['amount'],seats=obj['grant']['seats'],
                             expires=obj['grant']['expires'],until=obj['valid_until'],settled=obj['settled'],
                             status='pending' if active else 'expired' if pending else 'cancelled' if obj['kind']=='cancelled' else 'paid',
                             url=URL+obj['link'] if active else None))
    return rows


def preview(office,raw):
    obj=verify(parse_json(raw))
    grant=upgrade(office.grant,obj)
    check(obj['kind']!='offer' or obj['valid_until']>time.time(),'bill_offer')
    return dict(kind=obj['kind'],order=obj['order'],amount=obj['amount'],seats=grant['seats'],
                expires=grant['expires'],customer=grant['customer'],until=obj['valid_until'])


def receipt(db,code):
    check(existing(db),'bill_missing')
    row=db.execute('SELECT document FROM billing10 WHERE code=?',(code,)).fetchone()
    check(row,'bill_missing')
    doc=parse_json(row[0])
    obj=verify(doc)
    check(obj['order']==code and obj['kind']=='receipt','bill_missing')
    return doc


def apply(office,vault,raw):
    doc=parse_json(raw)
    obj=verify(doc)
    with office.lock:
        grant=upgrade(office.grant,obj)
        request_info.set(('billing.'+obj['kind'],None,str(obj['order'])))
        with vault.session(True) as db:
            db.execute('CREATE TABLE IF NOT EXISTS billing10 (code INTEGER UNIQUE, document TEXT NOT NULL)')
            prior=db.execute('SELECT document FROM billing10 WHERE code=?',(obj['order'],)).fetchone()
            encoded=canonical(doc).decode()
            if prior:
                old=verify(parse_json(prior[0]))
                check(db.execute('SELECT code FROM billing10 ORDER BY rowid DESC LIMIT 1').fetchone()[0]==obj['order'] and
                      old['kind']=='offer' and obj['kind'] in ('receipt','cancelled') and
                      dict(old,kind=obj['kind'],settled=obj['settled'])==obj,'bill_duplicate')
                db.execute('UPDATE billing10 SET document=? WHERE code=?',(encoded,obj['order']))
            else:
                check(obj['kind']=='receipt' or obj['kind']=='offer' and obj['valid_until']>time.time(),'bill_offer')
                previous=db.execute('SELECT document FROM billing10 ORDER BY rowid DESC LIMIT 1').fetchone()
                if previous:
                    last=verify(parse_json(previous[0]))
                    check(last['kind']!='offer' or last['valid_until']<=time.time(),'bill_pending')
                db.execute('INSERT INTO billing10 VALUES(?,?)',(obj['order'],encoded))
        if obj['kind']=='receipt':office.grant=grant
    return dict(kind=obj['kind'],order=obj['order'])
