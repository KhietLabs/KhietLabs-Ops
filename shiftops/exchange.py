"""Offline team-to-team briefing, not an acknowledgement of source completeness."""
import hashlib,secrets,json,re
from datetime import datetime,timedelta,timezone
from nacl.public import SealedBox
from nacl.signing import SigningKey,VerifyKey
from nacl.exceptions import CryptoError
from .inputs import check,Invalid,instant,identifier,parse_json
from .store import dump,now
from .policy import VERSION

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS station(site TEXT PRIMARY KEY,secret BLOB NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS trusted(site TEXT PRIMARY KEY,pub TEXT UNIQUE,active INTEGER)')
    db.execute('''CREATE TABLE IF NOT EXISTS dispatch(
      ref TEXT PRIMARY KEY,peer TEXT,side TEXT,doc TEXT,checksum TEXT,packet TEXT,
      receipt TEXT,accepted TEXT,operator TEXT)''')

def public(key):
    return key.verify_key.encode().hex()

def init(store,site):
    site=identifier(site).upper()
    check(len(site)<=14,'site')
    with store.session(True) as db:
        setup(db)
        check(not db.execute('SELECT 1 FROM station').fetchone(),'station_exists')
        key=SigningKey.generate()
        db.execute('INSERT INTO station VALUES(?,?)',(site,bytes(key)))
        return dict(site=site,pub=public(key))

def station(db):
    check(db.execute("SELECT 1 FROM sqlite_master WHERE name='station'").fetchone(),'station_required')
    rec=db.execute('SELECT site,secret FROM station').fetchone()
    check(rec,'station_required')
    return rec[0],SigningKey(rec[1])

def trust(store,site,pub,active):
    site=identifier(site).upper()
    check(len(site)<=14 and re.fullmatch('[0-9a-f]{64}',pub),'peer_key')
    with store.session(True) as db:
        me,key=station(db)
        check(me!=site and pub!=public(key),'peer_key')
        try:VerifyKey(bytes.fromhex(pub)).to_curve25519_public_key()
        except (ValueError,RuntimeError,CryptoError):raise Invalid('peer_key') from None
        if active:
            check(db.execute('INSERT OR IGNORE INTO trusted VALUES(?,?,1)',(site,pub)).rowcount,'conflict')
        else:check(db.execute('UPDATE trusted SET active=0 WHERE site=? AND pub=? AND active=1',(site,pub)).rowcount,'peer_key')
    return dict(ok=True)

def snapshot(store):
    with store.session() as db:
        try:me,key=station(db)
        except Invalid:return dict(site=None,peers=[],items=[])
        peers=[dict(r) for r in db.execute('SELECT site,pub,active FROM trusted ORDER BY site')]
        items=[]
        for ref,peer,side,doc,accepted,actor in db.execute('SELECT ref,peer,side,doc,accepted,operator FROM dispatch ORDER BY rowid DESC LIMIT 100'):
            items.append(dict(ref=ref,peer=peer,side=side,doc=json.loads(doc),accepted=accepted,operator=actor))
        return dict(site=me,pub=public(key),peers=peers,items=items)

def trusted(db,peer):
    r=db.execute('SELECT pub FROM trusted WHERE site=? AND active=1',(peer,)).fetchone()
    check(r,'peer_unknown')
    return VerifyKey(bytes.fromhex(r[0]))

def pack(key,target,body):
    raw=dump(body).encode()
    signed=key.sign(raw)
    cipher=SealedBox(target.to_curve25519_public_key()).encrypt(signed)
    return dump(dict(format='KLO6',site=body['sender'],data=cipher.hex())),hashlib.sha256(raw).hexdigest()

def unpack(db,raw):
    me,key=station(db)
    check(isinstance(raw,str) and 0<len(raw)<=262144,'packet_size')
    try:
        env=parse_json(raw)
        check(type(env) is dict and env.get('format')=='KLO6' and set(env)=={'format','site','data'},'packet')
        peer=identifier(env['site'])
        origin=trusted(db,peer)
        signed=SealedBox(key.to_curve25519_private_key()).decrypt(bytes.fromhex(env['data']))
        body=origin.verify(signed)
        doc=parse_json(body.decode('utf8'))
        check(type(doc) is dict and doc.get('sender')==peer and doc.get('recipient')==me,'recipient')
        check(doc['kind'] in ('offer','receipt') and doc['version']==1 and re.fullmatch('[0-9a-f]{32}',doc['ref']),'packet')
        identifier(doc['author'])
        age=(datetime.now(timezone.utc)-instant(doc['sent'])).total_seconds()
        check(-120<=age<=86400,'packet_age')
        if doc['kind']=='offer':
            check(len(doc['cases'])<=100 and type(doc['cases']) is list,'packet')
            check(all(type(doc[k]) is int and doc[k]>=0 for k in ['pending','gaps','total','sources']),'packet')
            instant(doc['cutoff'])
            for r in doc['cases']:
                identifier(r['alias'])
                if r['due']:instant(r['due'])
                identifier(r['reason'])
        else:check(re.fullmatch('[a-f0-9]{64}',doc['checksum']),'packet')
        return doc,hashlib.sha256(body).hexdigest()
    except Invalid:raise
    except (ValueError,TypeError,KeyError,RecursionError,CryptoError,OverflowError):
        raise Invalid('packet') from None

def issue(store,sid,peer,author):
    with store.session(True) as db:
        me,key=station(db)
        target=trusted(db,peer)
        info=store.info(db,sid)
        check(not info['child'] and not info['ack'] and info['policy']==VERSION,'locked')
        todo=[]
        for row,payload in db.execute("""SELECT body,payload FROM item LEFT JOIN decision USING(sid,eid)
                 WHERE sid=? AND state!='clear' ORDER BY pos LIMIT 100""",(sid,)):
            item=json.loads(row)
            facts=item['facts']
            decision=json.loads(payload) if payload else {}
            dates=[r['next_check_utc'] for r in item['tickets'] if r['state']=='open' and r['next_check_utc']]
            if facts.get('notice_due') and not facts.get('ack'):dates.append(facts['notice_due'])
            if decision.get('due'):dates.append(decision['due'])
            todo.append(dict(alias=item['alias'],reason=(item['reasons'] or item['needs'] or ['verify'])[0],
                             due=min(dates,key=instant) if dates else None,decided=bool(decision)))
        ref=secrets.token_hex(16)
        doc=dict(version=1,kind='offer',sender=me,recipient=peer,ref=ref,sent=now(),author=identifier(author),
                 demo=bool(info.get('simulated') or info['family']!='import'),cutoff=info['cutoff'],
                 total=info['total_ids'],sources=info['sources_present'],pending=info['pending'],gaps=info['gap_ids'],
                 omitted=max(0,info['counts'].get('action',0)+info['counts'].get('verify',0)-len(todo)),cases=todo)
        packet,checksum=pack(key,target,doc)
        db.execute('INSERT INTO dispatch VALUES(?,?,?,?,?,?,NULL,NULL,NULL)',(ref,peer,'out',dump(doc),checksum,packet))
        return dict(ref=ref,packet=packet)

def receive(store,raw):
    with store.session(True) as db:
        doc,checksum=unpack(db,raw)
        ref,peer=doc['ref'],doc['sender']
        if doc['kind']=='offer':
            check(db.execute('INSERT OR IGNORE INTO dispatch VALUES(?,?,?,?,?,?,NULL,NULL,NULL)',
                  (ref,peer,'in',dump(doc),checksum,raw)).rowcount,'replayed')
        else:
            check(db.execute("""UPDATE dispatch SET receipt=?,accepted=?,operator=?
                  WHERE ref=? AND peer=? AND side='out' AND checksum=? AND receipt IS NULL""",
                  (raw,doc['sent'],doc['author'],ref,peer,doc['checksum'])).rowcount,'receipt_invalid')
        return dict(ref=ref,kind=doc['kind'])

def accept(store,ref,author):
    with store.session(True) as db:
        me,key=station(db)
        found=db.execute("SELECT peer,checksum,doc FROM dispatch WHERE ref=? AND side='in' AND receipt IS NULL",(ref,)).fetchone()
        check(found,'conflict')
        peer,checksum,doc=found
        check((datetime.now(timezone.utc)-instant(json.loads(doc)['sent'])).total_seconds()<=86400,'packet_age')
        receipt=dict(version=1,kind='receipt',sender=me,recipient=peer,sent=now(),ref=ref,author=identifier(author),checksum=checksum)
        packet,_=pack(key,trusted(db,peer),receipt)
        db.execute('UPDATE dispatch SET receipt=?,accepted=?,operator=? WHERE ref=?',(packet,receipt['sent'],author,ref))
        return dict(ref=ref,packet=packet)

def repeat(store,ref):
    with store.session() as db:
        row=db.execute("SELECT peer,CASE WHEN side='out' THEN packet ELSE receipt END FROM dispatch WHERE ref=?",(ref,)).fetchone()
        check(row and row[1],'conflict')
        trusted(db,row[0])
        return dict(ref=ref,packet=row[1])
