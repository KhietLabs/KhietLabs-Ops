"""Produce a minimal offline reference from the public CISA KEV JSON file."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shiftops.remediation import project
if __name__=='__main__':
    output=project(Path(sys.argv[1]).read_bytes())
    with Path(sys.argv[2]).open('x',encoding='utf-8') as f:
        json.dump(output,f,sort_keys=True,separators=(',',':'))
    print(output['sha256'],len(output['entries']))
