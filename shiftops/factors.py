"""Authenticator apps. RFC 6238, 30-second steps, six decimal digits."""
import base64,time,secrets,hmac,hashlib
from .inputs import check,Invalid

def enroll(db):
    db.execute("""CREATE TABLE IF NOT EXISTS factor(
        name TEXT PRIMARY KEY,seed BLOB NOT NULL,last_step INTEGER NOT NULL,recovery BLOB NOT NULL)""")

def code(seed,step):
    digest=hmac.digest(seed,step.to_bytes(8,'big'),'sha1')
    pos=digest[-1]&15
    value=int.from_bytes(digest[pos:pos+4],'big')&0x7fffffff
    return f'{value%1000000:06}'

def valid(seed,raw,last=-1):
    check(isinstance(raw,str) and raw.isascii() and len(raw)==6 and raw.isdigit(),'otp_invalid')
    now=int(time.time())//30
    for step in (now,now-1,now+1):
        if step>last and hmac.compare_digest(code(seed,step),raw):return step
    raise Invalid('otp_invalid')

def generate():
    return base64.b32encode(secrets.token_bytes(20)).decode()

def enable(db,name,secret,otp):
    check(isinstance(secret,str) and len(secret)==32 and all(c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567' for c in secret),'invalid_secret')
    seed=base64.b32decode(secret)
    step=valid(seed,otp)
    recovery=secrets.token_hex(16)
    added=db.execute('INSERT OR IGNORE INTO factor VALUES(?,?,?,?)',
                     (name,seed,step,hashlib.sha256(recovery.encode()).digest()))
    check(added.rowcount==1,'already_enabled')
    return recovery

def consume(db,name,otp,retain=False):
    row=db.execute('SELECT seed,last_step,recovery FROM factor WHERE name=?',(name,)).fetchone()
    if not row:return False
    check(bool(otp),'otp_required')
    if len(otp)==32 and hmac.compare_digest(hashlib.sha256(otp.encode()).digest(),row[2]):
        if retain:db.execute('UPDATE factor SET recovery=? WHERE name=?',(b'',name))
        else:db.execute('DELETE FROM factor WHERE name=?',(name,))
        return True
    step=valid(row[0],otp,row[1])
    db.execute('UPDATE factor SET last_step=? WHERE name=?',(step,name))
    return False
