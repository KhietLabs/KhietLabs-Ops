"""Deny accidental inclusions in distributable trees. This complements manual review."""
import re,sys,zipfile,hashlib
from pathlib import Path,PurePosixPath
paths=re.compile(rb'(?i)[a-z]:[\\/]users[\\/]|[a-z]:[\\/](?:work|scratch|home|repos|documents)[\\/]|/hom[e]/(?!default/|user/)[^/]+/')
keys=re.compile(rb'gh[pousr]_[a-zA-Z0-9]{36}|(?<![a-zA-Z0-9+/])AKIA[A-Z0-9]{16}(?![a-zA-Z0-9+/])|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|sk-(?:proj-)?[A-Za-z0-9_-]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}')
verified={
'utils.py':'4720e22c292047ff1a747546b1ba80e96d1d8e8158e2e21ff01cdddb6498db17',
'_pydantic_core.cp312-win_amd64.pyd':'4e5d4f530f6b453112b1d27186c94710c275d19cf765c1f212d9285d032ed2a4',
'python312.dll':'9a0e3435aaa680d868150f87ab3e388ad2eebc22f87e036155c7b4eda8cd2120'}
# Only the complete, byte-for-byte vendor files at these package paths are accepted.
# The SSH serializer defines its format marker. The binary embeds build paths.
vendor={
'KhietLabs Shift Review/runtime/lib/cryptography/hazmat/bindings/_rust.pyd':'2ae1a27cbab160132751b03aea62b83a397ba1c050e17e786204c1061dc3468b',
'KhietLabs Shift Review/runtime/lib/cryptography/hazmat/primitives/serialization/ssh.py':'b01d1b8c833108619e39c1714eb178ad159d65a463f7d95c89dd36b8b5f9f9fd'}
def check(name,data):
    path=PurePosixPath(name)
    if path.is_absolute() or set(path.parts)&{'..','node_modules','private','.git','scratch','.aws','local','__pycache__'}:return False
    if path.name.startswith('.env') or path.suffix.lower() in {'.key','.env','.pem','.pfx','.db','.sqlite','.bak','.log','.sqlite3','.pyc','.klo','.klpay','.klc','.klh','.saving','.lck'}:return False
    if name in vendor:return hashlib.sha256(data).hexdigest()==vendor[name]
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
