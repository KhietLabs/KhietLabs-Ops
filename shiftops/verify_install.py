"""Check the unpacked signed release and guard against accidental file replacement."""
from pathlib import Path,PurePosixPath
import hashlib,hmac
from nacl.signing import VerifyKey
from .publisher import PUBLIC

def verify(root):
    folder=root/'KhietLabs Shift Review'
    raw=(root/'SHA256SUMS.txt').read_bytes()
    VerifyKey(bytes.fromhex(PUBLIC)).verify(raw,(root/'SHA256SUMS.sig').read_bytes())
    names=set()
    for line in raw.decode().splitlines():
        digest,key=line.split('  ',1)
        path=PurePosixPath(key)
        if key in names or path.is_absolute() or '..' in path.parts or '\\' in key or ':' in key:
            raise ValueError('manifest')
        source=root/key
        if not source.resolve().is_relative_to(root.resolve()) or not hmac.compare_digest(hashlib.sha256(source.read_bytes()).hexdigest(),digest):
            raise ValueError('file_changed')
        names.add(key)
    for sub in ('runtime','shiftops'):
        for f in (folder/sub).rglob('*'):
            if f.is_file() and f.relative_to(root).as_posix() not in names:raise ValueError('unexpected_file')
    grants={'KhietLabs Shift Review/organization.json','KhietLabs Shift Review/store.json'}
    grants.add('KhietLabs Shift Review/distribution19.json')
    if len(names & grants)!=1 or 'KhietLabs Shift Review/Business.cmd' not in names:
        raise ValueError('missing')
    return len(names)+2
if __name__=='__main__':
    try:print('Verified files:',verify(Path(__file__).resolve().parents[2]))
    except Exception:raise SystemExit('Installation check failed. Unpack a verified original delivery in a new folder.') from None
