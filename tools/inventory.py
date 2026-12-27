"""Runtime software bill of materials, independent of user-installed packages."""
import sys,json,zipfile,hashlib,re
from pathlib import Path
from email.parser import BytesParser
def write(archive,lockfile,target):
    ui=json.loads(Path(lockfile).read_bytes())['packages']
    deps=[]
    def add(kind,name,version,**extra):
        deps.append(dict(type=kind,name=name,version=version,**extra))
    with zipfile.ZipFile(archive) as z:
        for name in sorted(z.namelist()):
            if name.endswith('.dist-info/METADATA'):
                header=BytesParser().parsebytes(z.read(name))
                add('library',header['Name'],header['Version'],purl='pkg:pypi/'+re.sub('[-_.]+','-',header['Name']).lower()+'@'+header['Version'])
        for name in ('@fontsource/be-vietnam-pro','@fontsource-variable/inter','lucide-react','react','react-dom','scheduler'):
            version=ui['node_modules/'+name]['version']
            add('library',name,version,purl='pkg:npm/'+name.replace('@','%40')+'@'+version)
        add('application','CPython','3.12.10',hashes=[{'alg':'SHA-256','content':hashlib.sha256(z.read('KhietLabs Shift Review/runtime/python312.dll')).hexdigest()}])
        for n in z.namelist():
            if n.endswith('.ttf'):
                add('file',Path(n).name,'bundled',hashes=[{'alg':'SHA-256','content':hashlib.sha256(z.read(n)).hexdigest()}])
    obj=dict(bomFormat='CycloneDX',specVersion='1.5',version=1,
        metadata=dict(component=dict(type='application',name='KhietLabs Ops',version='11.0.0')),components=deps)
    Path(target).write_text(json.dumps(obj,indent=2),encoding='utf8')
    print('Runtime inventory',len(deps))
if __name__=='__main__':write(*sys.argv[1:])
