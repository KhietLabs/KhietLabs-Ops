import hashlib,tempfile,zipfile,unittest
from pathlib import Path
from nacl.signing import SigningKey
from nacl.exceptions import BadSignatureError
from tools.verify_delivery import verify
class Package(unittest.TestCase):
    def setUp(self):
        self.key=SigningKey.generate()
        self.pub=bytes(self.key.verify_key).hex()
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'release.zip'
    def build(self,data=b'hello',extra=False):
        with zipfile.ZipFile(self.path,'w') as z:
            z.writestr('docs/demo',data)
            m=(hashlib.sha256(b'hello').hexdigest()+'  docs/demo\n').encode()
            z.writestr('SHA256SUMS.txt',m)
            z.writestr('SHA256SUMS.sig',self.key.sign(m).signature)
            if extra:z.writestr('not-listed',b'demo')
    def test_ok(self):
        self.build()
        self.assertEqual(verify(self.path,self.pub),3)
    def test_wrong_key(self):
        self.build()
        with self.assertRaises(BadSignatureError):verify(self.path,bytes(SigningKey.generate().verify_key).hex())
    def test_extra(self):
        self.build(extra=True)
        with self.assertRaises(ValueError):verify(self.path,self.pub)
    def test_changed(self):
        self.build(b'changed')
        with self.assertRaises(ValueError):verify(self.path,self.pub)
