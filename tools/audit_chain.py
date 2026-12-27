"""Compare station audit logs against a public key pinned out of band."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shiftops.continuity import verify
from shiftops.inputs import parse_json

def read(path):
    with open(path,'rb') as f:
        raw=f.read(31000001)
        if len(raw)>31000000:raise ValueError()
        return parse_json(raw.decode('utf-8'))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('snapshot')
    parser.add_argument('pinned')
    parser.add_argument('--previous')
    args=parser.parse_args()
    try:body=verify(read(args.snapshot),args.pinned,read(args.previous) if args.previous else None)
    except (OSError,ValueError,RecursionError):sys.exit('REJECTED')
    print('OK',body['site'],body['at'],len(body['records']))
