"""Offline fleet file, keypair and certificate check. Never dials a host or opens a listener."""
from datetime import datetime,timezone
from pathlib import Path
import argparse
import ipaddress
import os
from .inputs import check,Invalid,parse_json
from . import wan


def inspect(path,cfg,passwords=None):
    from cryptography import x509
    from cryptography.x509.oid import ExtendedKeyUsageOID as EKU
    from .fleet import tls,fingerprint,site
    now=datetime.now(timezone.utc)
    root=path.parent
    expirations=[]
    role=cfg['role']
    server=role in ('hub','standby')
    check(server or role=='agent','role')
    check(type(cfg['port']) is int and 1<=cfg['port']<=65535,'port')
    t=cfg.get('interval',15)
    check(type(t) is int and 1<=t<=60,'interval')
    def check_date(cert):
        check(cert.not_valid_before_utc<=now<cert.not_valid_after_utc,'certificate_date')
        expirations.append(cert.not_valid_after_utc)
    def pair(row,serv,variable):
        cert=root/row['cert']
        key=root/row['key']
        leaf=x509.load_pem_x509_certificate(cert.read_bytes())
        check_date(leaf)
        uses=leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
        check((EKU.SERVER_AUTH if serv else EKU.CLIENT_AUTH) in uses,'certificate_eku')
        if serv:
            addresses=leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            check(ipaddress.ip_address(cfg['host']) in addresses.get_values_for_type(x509.IPAddress),'certificate_san')
        # Supplying an empty callback avoids a terminal prompt when a secret is missing.
        pwd=passwords[0 if variable=='KL_TLS_PASSWORD' else 1] if passwords else os.environ.get(variable)
        tls(serv,root/cfg['ca'],cert,key,pwd or (lambda:b''))
        return fingerprint(cert)
    for ca in x509.load_pem_x509_certificates((root/cfg['ca']).read_bytes()):check_date(ca)
    identity=pair(cfg,server,'KL_TLS_PASSWORD')
    if server:
        peers=cfg['peers']
        check(type(peers) is dict and 1<=len(peers)<=64 and len(set(peers.values()))==len(peers),'peers')
        for name,value in peers.items():
            site(name)
            check(wan.pin(value)!=identity,'peer_identity')
        wan.endpoint(dict(host=cfg['host'],port=cfg['port'],pin=identity))
        if role=='standby':
            check('mirror' not in cfg and wan.pin(cfg['mirror_pin']) not in [identity,*peers.values()],'mirror_identity')
        elif 'mirror' in cfg:
            link=cfg['mirror']
            address,port,remote=wan.endpoint(link)
            check((address,port)!=(cfg['host'],cfg['port']) and remote!=identity,'distinct_route')
            client=pair(link,False,'KL_MIRROR_PASSWORD')
            check(client not in [remote,identity,*peers.values()],'mirror_identity')
    else:
        site(cfg['site'])
        if 'standby' in cfg or 'pin' in cfg:
            main=wan.endpoint(cfg)
            spare=wan.endpoint(cfg['standby']) if 'standby' in cfg else None
            check(not spare or main[:2]!=spare[:2] and main[2]!=spare[2],'distinct_route')
            wan.Routes(main,spare,cfg.get('timeout',min(t,4)))
    expires=min(expirations)
    return dict(expires=expires.strftime('%Y-%m-%d %H:%M'),warn=(expires-now).days<30)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('config',type=Path)
    args=parser.parse_args()
    try:
        cfg=parse_json(args.config.read_text(encoding='utf-8-sig'))
        result=inspect(args.config,cfg)
        print('OK',cfg['role'],result['expires'],'UTC', '(<30 days)' if result['warn'] else '')
    except Invalid as exc:raise SystemExit('Invalid configuration: '+str(exc)) from None
    except Exception:raise SystemExit('Check configuration, paths, certificates and key passwords.') from None
