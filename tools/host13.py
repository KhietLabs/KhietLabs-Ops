"""Private operator tools. No customer ZIP contains the worker signing key or payOS keys."""
import argparse, base64, datetime, json, logging, os, re, secrets, socket, subprocess, sys, time
from pathlib import Path
import sales11 as sales
from shiftops import publisher
from shiftops.business import canonical
from shiftops.inputs import check, Invalid
from shiftops.teams import protect
from shiftops.online13 import Enrollment,persist,load,policy,device_hash
from nacl.signing import SigningKey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PrivateFormat,NoEncryption,load_der_private_key

PROJECT=Path(__file__).resolve().parents[1]
HOME=PROJECT.parents[1]/'private'/PROJECT.name
def setup(home,origin,signer,amount,days,seats,limit,lifetime):
    check(bytes(signer.verify_key).hex()==publisher.PUBLIC,'issuer')
    check(0<limit<=1000 and 1<=lifetime<=365,'limits')
    sub=Ed25519PrivateKey.generate()
    stamp=int(time.time())
    data={'v':'kl-store-13','id':secrets.token_hex(16),'origin':origin,'test':origin.startswith('http://127.0.0.1:'),
          'key':sub.public_key().public_bytes_raw().hex(),'from':stamp-90,'until':stamp+86400*lifetime,
          'amount':amount,'days':days,'seats':seats,'daily':limit}
    profile=dict(data=data,signature=signer.sign(canonical(data)).signature.hex())
    policy(profile)
    home.mkdir(parents=True,exist_ok=True)
    check(not (home/'store.klo').exists() and not (home/'store.json').exists(),'exists')
    secret=base64.b64encode(sub.private_bytes(Encoding.DER,PrivateFormat.PKCS8,NoEncryption())).decode()
    persist(home/'store.klo',dict(key=secret,salt=secrets.token_hex(32)))
    with (home/'store.json').open('xb') as f:f.write(canonical(profile))
    return profile

def config(home,profile,mode,device=None):
    q=policy(profile)
    check(mode in ('pilot','mock','public'),'mode')
    check(not q['test'] or mode!='public','origin')
    secrets_=load(home/'store.klo')
    sub=load_der_private_key(base64.b64decode(secrets_['key'],validate=True),password=None)
    check(sub.public_key().public_bytes_raw().hex()==q['key'],'issuer')
    check(mode!='pilot' or re.fullmatch('[0-9a-f]{64}',device or ''),'device')
    if mode=='mock':
        keys=dict(client_id='mock',api_key='mock',checksum_key=secrets.token_hex(32))
    else:keys=load(sales.CONFIG)
    check(all(isinstance(keys[k],str) and keys[k].strip() for k in ('client_id','api_key','checksum_key')),'merchant')
    return dict(PROFILE=canonical(profile).decode(),LICENSE_KEY=secrets_['key'],LIMIT_SALT=secrets_['salt'],
                SALES='public' if mode=='mock' else mode,PILOT_DEVICE=device or '',
                RETURN_ORIGIN='https://payos.vn' if q['test'] else q['origin'],
                CLIENT_ID=keys['client_id'],API_KEY=keys['api_key'],CHECKSUM_KEY=keys['checksum_key'])

class Edge:
    def __init__(self,home,profile,mode,device=None):
        p=policy(profile)
        check(p['test'] and mode in ('mock','pilot'),'test_only')
        self.proc=subprocess.Popen(['node.exe',str(PROJECT/'tools'/'edge13.cjs')],cwd=PROJECT,stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf8',creationflags=subprocess.CREATE_NO_WINDOW)
        cfg=config(home,profile,mode,device)
        if mode=='mock' and device:
            cfg['SALES']='paused' if device=='paused' else 'pilot'
        assets=home/'deploy/public'
        result=self.command(env=cfg,storage=str(home/'d1'),port=int(p['origin'].split(':')[-1]),mock=mode=='mock',publicDir=str(assets) if assets.is_dir() else None)
        check(result['ready'],'worker')
    def command(self,**msg):
        self.proc.stdin.write(json.dumps(msg)+'\n')
        self.proc.stdin.flush()
        for line in self.proc.stdout:
            if line.startswith('KL13 '):
                result=json.loads(line[5:])
                check('failure' not in result,'edge_'+str(result.get('code','')))
                return result
        raise Invalid('worker_exit')
    def close(self):
        self.proc.stdin.close()
        try:self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:self.proc.terminate()

def address():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        return 'http://127.0.0.1:'+str(s.getsockname()[1])

def issuer():
    return SigningKey(protect(sales.ISSUER.read_bytes(),True))
