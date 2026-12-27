"""Private site enrollment. The ephemeral CA signing key never leaves the issuing process."""
from __future__ import annotations
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import ipaddress
import os
from pathlib import Path
import secrets
import threading

from . import business, wan
from .inputs import check, Invalid, parse_json
from .teams import protect

LOCK=threading.Lock()
NAMES={'ca.crt','node.crt','node.pem','sync.crt','sync.pem'}
MAGIC=b'KLN11\0'


def local_address(host):
    wan.endpoint(dict(host=host,port=8743,pin='0'*64))
    return ipaddress.IPv4Address(host)


def generate(grant,primary,standby,sites,port=8743,interval=15,*,lab=False):
    from cryptography import x509
    from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID as Use
    from cryptography.hazmat.primitives import hashes,serialization as ser
    from cryptography.hazmat.primitives.asymmetric import ec
    from .fleet import site
    check(type(port) is int and 1024<=port<=65535 and type(interval) is int and 2<=interval<=60,'kit_port')
    check(1<=len(sites)<=16 and len(set(sites))==len(sites),'kit_sites')
    check(all(site(n) and n not in ('PRIMARY','STANDBY','SYNC','CON','PRN','NUL','AUX') for n in sites),'kit_sites')
    hosts=[primary]+([standby] if standby else [])
    check(len(set(hosts))==len(hosts) and all(not local_address(h).is_loopback or lab for h in hosts),'kit_host')
    group=secrets.token_hex(10)
    issued=datetime.now(timezone.utc)
    def name(label):return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'KhietLabs '+group+' '+label)])
    issuer=name('CA')
    ca=ec.generate_private_key(ec.SECP384R1())

    def issue(label,key,host=None,authority=False):
        builder=(x509.CertificateBuilder().issuer_name(issuer).subject_name(name(label))
                 .public_key(key.public_key()).serial_number(x509.random_serial_number())
                 .not_valid_before(issued-timedelta(minutes=5))
                 .not_valid_after(issued+timedelta(days=366 if authority else 180))
                 .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()),critical=False)
                 .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca.public_key()),critical=False)
                 .add_extension(x509.BasicConstraints(ca=authority,path_length=0 if authority else None),critical=True)
                 .add_extension(x509.KeyUsage(True,False,False,False,False,authority,authority,None,None),critical=True))
        if not authority:
            builder=builder.add_extension(x509.ExtendedKeyUsage([Use.SERVER_AUTH if host else Use.CLIENT_AUTH]),critical=False)
            if host:builder=builder.add_extension(x509.SubjectAlternativeName([x509.IPAddress(local_address(host))]),False)
        return builder.sign(ca,hashes.SHA384())

    pem=ser.Encoding.PEM
    root=issue('CA',ca,authority=True).public_bytes(pem).decode()
    material={}
    pins={}
    labels=['PRIMARY',*sites]+(['STANDBY','SYNC'] if standby else [])
    for label in labels:
        key=ec.generate_private_key(ec.SECP384R1())
        host={'PRIMARY':primary,'STANDBY':standby}.get(label)
        crt=issue(label,key,host)
        pins[label]=crt.fingerprint(hashes.SHA256()).hex()
        password=secrets.token_urlsafe(32)
        encrypted=key.private_bytes(pem,ser.PrivateFormat.PKCS8,ser.BestAvailableEncryption(password.encode()))
        material[label]=(crt.public_bytes(pem).decode(),encrypted.decode(),password)
    peers={k:pins[k] for k in sites}
    result=[]
    for label in labels:
        if label=='SYNC':continue
        cert,key,password=material[label]
        cfg=dict(team=grant['team'],port=port,host=primary,interval=interval,ca='ca.crt',cert='node.crt',key='node.pem')
        files={'ca.crt':root,'node.crt':cert,'node.pem':key}
        passwords=[password,None]
        if standby:reserve=dict(host=standby,port=port,pin=pins['STANDBY'])
        if label=='PRIMARY':
            cfg.update(role='hub',peers=peers)
            if standby:
                cfg['mirror']=dict(**reserve,cert='sync.crt',key='sync.pem')
                files['sync.crt'],files['sync.pem'],passwords[1]=material['SYNC']
        elif label=='STANDBY':
            cfg.update(role='standby',host=standby,peers=peers,mirror_pin=pins['SYNC'])
        else:
            cfg.update(role='agent',site=label,pin=pins['PRIMARY'],timeout=min(interval*.4,4))
            if standby:cfg['standby']=reserve
        package=dict(format=11,team=grant['team'],customer=grant['customer'],group=group,label=label,
                     cfg=cfg,files=files,passwords=passwords)
        secret=secrets.token_urlsafe(21)
        encrypted=MAGIC+business.seal(business.canonical(package),secret)
        result.append(dict(label=label,code=secret,file=base64.b64encode(encrypted).decode(),
                           sha256=hashlib.sha256(encrypted).hexdigest()))
    return dict(group=group,profiles=result,expires=(issued+timedelta(days=180)).date().isoformat())


def unpack(grant,packet,code):
    try:
        check(len(packet)<=65536 and packet.startswith(MAGIC),'kit')
        data=parse_json(business.unseal(packet[len(MAGIC):],code).decode())
        check(data['format']==11 and data['team']==grant['team'] and data['customer']==grant['customer'],'kit_owner')
        cfg=data['cfg']
        check(cfg['team']==grant['team'] and (cfg['ca'],cfg['cert'],cfg['key'])==('ca.crt','node.crt','node.pem'),'kit')
        check(len(data['group'])==20 and all(x in '0123456789abcdef' for x in data['group']),'kit')
        check(cfg['role'] in ('hub','standby','agent') and type(cfg['port']) is int and cfg['port']>=1024,'kit')
        if cfg['role']=='agent':
            wan.endpoint(cfg)
            if 'standby' in cfg:wan.endpoint(cfg['standby'])
        if cfg['role']=='hub':check('standby' not in cfg,'kit')
        names={'ca.crt','node.crt','node.pem'}
        if 'mirror' in cfg:
            check(cfg['role']=='hub' and cfg['mirror']['cert']=='sync.crt' and cfg['mirror']['key']=='sync.pem','kit')
            names.update(('sync.crt','sync.pem'))
        check(set(data['files'])==names and all('ENCRYPTED PRIVATE KEY' in data['files'][n] for n in names if n.endswith('.pem')),'kit')
        check(data['label']=={'hub':'PRIMARY','standby':'STANDBY','agent':cfg.get('site')}[cfg['role']],'kit')
        return data
    except Exception:raise Invalid('kit_invalid') from None


def prepare(root,grant,packet,code,expect):
    """Activate only after the typed identity matches the decrypted profile."""
    from .preflight import inspect
    check(LOCK.acquire(False),'analysis_busy')
    try:
        target=root/'link11'
        check(not target.exists() and not (root/'fleet.json').exists(),'kit_exists')
        data=unpack(grant,packet,code)
        check(data['label']==expect,'kit_label')
        stage=root/('staging-'+secrets.token_hex(10))
        stage.mkdir()
        cfg=data['cfg']
        for name,text in data['files'].items():
            check(name in NAMES,'kit')
            (stage/name).write_bytes(text.encode('ascii'))
        profile=stage/'fleet.json'
        profile.write_bytes(business.canonical(cfg))
        inspect(profile,cfg,data['passwords'])
        manifest={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in stage.iterdir()}
        locked=dict(group=data['group'],label=data['label'],passwords=data['passwords'],hashes=manifest)
        (stage/'access.klo').write_bytes(protect(business.canonical(locked)))
        stage.rename(target)
        return dict(label=data['label'],group=data['group'])
    finally:LOCK.release()


def load(root):
    folder=root/'link11'
    doc=parse_json(protect((folder/'access.klo').read_bytes(),True).decode())
    check(set(doc['hashes'])<=NAMES|{'fleet.json'} and 'fleet.json' in doc['hashes'],'kit')
    for name,digest in doc['hashes'].items():
        check(hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest,'kit_modified')
    return folder/'fleet.json',doc['passwords']
