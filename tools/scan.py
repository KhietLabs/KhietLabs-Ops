"""Deny accidental inclusions in distributable trees. This complements manual review."""
import re,sys,zipfile,hashlib
from pathlib import Path,PurePosixPath
paths=re.compile(rb'(?i)[a-z]:[\\/]users[\\/]|[a-z]:[\\/](?:work|scratch|home|repos|documents)[\\/]|/hom[e]/(?!default/|user/)[^/]+/')
keys=re.compile(rb'gh[pousr]_[a-zA-Z0-9]{36}|(?<![a-zA-Z0-9+/])AKIA[A-Z0-9]{16}(?![a-zA-Z0-9+/])|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|sk-(?:proj-)?[A-Za-z0-9_-]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}')
verified={
'utils.py':'4720e22c292047ff1a747546b1ba80e96d1d8e8158e2e21ff01cdddb6498db17',
'_pydantic_core.cp312-win_amd64.pyd':'4e5d4f530f6b453112b1d27186c94710c275d19cf765c1f212d9285d032ed2a4',
'python312.dll':'9a0e3435aaa680d868150f87ab3e388ad2eebc22f87e036155c7b4eda8cd2120'}
def check(name,data):
    path=PurePosixPath(name)
    if path.is_absolute() or set(path.parts)&{'..','node_modules','private','.git','scratch','.aws','local','__pycache__'}:return False
    if path.name.startswith('.env') or path.suffix.lower() in {'.key','.env','.pem','.pfx','.db','.sqlite','.bak','.log','.sqlite3','.pyc','.klo','.klc','.klh','.saving','.lck'}:return False
    if keys.search(data):return False
    if paths.search(data) and hashlib.sha256(data).hexdigest()!=verified.get(path.name):return False
    return True
if __name__=='__main__':
    files=list(Path(sys.argv[1]).glob('*.whl'))+list(Path(sys.argv[1]).glob('*.zip'))
    if len(files)<3:raise SystemExit('Missing package')
    for f in files:
        with zipfile.ZipFile(f) as z:
            if z.testzip():raise SystemExit('archive CRC')
            bad=[n for n in z.namelist() if not check(n,z.read(n))]
            if bad:raise SystemExit(str(bad[:10]))
            print(f.name,len(z.namelist()),'OK')
