"""Owner-only, local entitlement issuance. The DPAPI key must stay outside deliveries."""
import argparse,json,sys,secrets
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nacl.signing import SigningKey
from shiftops.teams import protect
from shiftops.business import canonical,validate

def issue(key_path,out,customer,team,seats,edition='business',expires=None,initialize=False):
    pub=Path(__file__).resolve().parents[1]/'shiftops'/'publisher.py'
    grant=validate(dict(edition=edition,serial=secrets.token_hex(16),customer=customer,team=team,seats=seats,expires=expires))
    if initialize:
        if pub.exists() or key_path.exists():raise ValueError('publisher_exists')
        key_path.parent.mkdir(parents=True,exist_ok=True)
        key=SigningKey.generate()
        with key_path.open('xb') as f:f.write(protect(bytes(key)))
        with pub.open('x',encoding='ascii',newline='\n') as f:
            f.write('"""Public verification key for issued organization grants."""\nPUBLIC='+repr(bytes(key.verify_key).hex())+'\n')
    key=SigningKey(protect(key_path.read_bytes(),True))
    from shiftops.publisher import PUBLIC
    if bytes(key.verify_key).hex()!=PUBLIC:raise ValueError('publisher_mismatch')
    signed=dict(grant=grant,signature=key.sign(canonical(grant)).signature.hex())
    with out.open('x',encoding='utf8') as f:json.dump(signed,f,ensure_ascii=False,indent=2)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--key',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--team',required=True)
    parser.add_argument('--customer',required=True)
    parser.add_argument('--seats',required=True,type=int)
    parser.add_argument('--expires')
    parser.add_argument('--edition',choices=['internal','business'],default='business')
    parser.add_argument('--initialize',action='store_true')
    a=vars(parser.parse_args())
    issue(a.pop('key'),**a)
