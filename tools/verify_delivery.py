"""Use a trusted copy of this tool and PyNaCl, plus an independently supplied public key."""
import hashlib,hmac,re,sys,zipfile
from pathlib import Path,PurePosixPath
from nacl.signing import VerifyKey

def verify(path,public):
    def require(ok):
        if not ok:raise ValueError('invalid_delivery')
    with zipfile.ZipFile(path) as z:
        files=z.infolist()
        require(len(files)<8000 and sum(i.file_size for i in files)<450_000_000)
        names=set()
        for item in files:
            name=item.filename
            require(name.casefold() not in names and item.file_size<=128_000_000 and
                    not item.is_dir() and not (item.external_attr>>16)&0o170000==0o120000 and
                    '\\' not in name and ':' not in name and not name.startswith('/') and
                    all(v not in {'','.','..'} and v.rstrip(' .')==v for v in name.split('/')))
            names.add(name.casefold())
        data=z.read('SHA256SUMS.txt')
        key=VerifyKey(bytes.fromhex(public))
        key.verify(data,z.read('SHA256SUMS.sig'))
        expected={'SHA256SUMS.txt','SHA256SUMS.sig'}
        for line in data.decode('utf8').splitlines():
            digest,name=line.split('  ',1)
            require(re.fullmatch('[a-f0-9]{64}',digest) and name not in expected)
            expected.add(name)
            require(hmac.compare_digest(hashlib.sha256(z.read(name)).hexdigest(),digest))
        require(expected==set(z.namelist()) and z.testzip() is None)
    return len(expected)
if __name__=='__main__':
    print('Verified',verify(Path(sys.argv[1]),sys.argv[2]))
