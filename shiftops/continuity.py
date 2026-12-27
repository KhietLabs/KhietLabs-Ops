"""Signed audit snapshots. The known public key and prior snapshot are held separately."""
from nacl.signing import VerifyKey
from nacl.exceptions import BadSignatureError
from .exchange import station
from .inputs import check,Invalid,instant
from .store import now,dump

def seal(store):
    with store.session(True) as db:
        site,key=station(db)
        records=[dict(r) for r in db.execute('SELECT id,actor,action,sid,eid,stamp FROM activity ORDER BY id')]
        body=dict(format='KhietLabs/Audit/1',site=site,at=now(),records=records)
        check(all(r['id']==i for i,r in enumerate(records,1)),'audit_gap')
        signed=dump(body).encode()
        check(len(signed)<30000000,'audit_size')
        return dict(body=body,signature=key.sign(signed).signature.hex())

def verify(obj,pinned,previous=None):
    try:
        check(set(obj)=={'body','signature'},'audit_shape')
        body=obj['body']
        check(set(body)=={'format','site','at','records'} and body['format']=='KhietLabs/Audit/1','audit_type')
        key=VerifyKey(bytes.fromhex(pinned))
        key.verify(dump(body).encode(),bytes.fromhex(obj['signature']))
        rows=body['records']
        check(type(rows) is list and all(r['id']==i for i,r in enumerate(rows,1)),'audit_gap')
        instant(body['at'])
        if previous is not None:
            prev=verify(previous,pinned)
            check(prev['site']==body['site'] and instant(prev['at'])<=instant(body['at']),'audit_order')
            check(len(rows)>len(prev['records']) and rows[:len(prev['records'])]==prev['records'],'audit_history')
        return body
    except Invalid:raise
    except (BadSignatureError,ValueError,KeyError,TypeError,AttributeError):
        raise Invalid('audit_invalid') from None
