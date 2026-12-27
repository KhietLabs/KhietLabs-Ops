"""Bundle from an approved Windows embeddable Python, selected packages and built UI."""
import sys,shutil,hashlib,zipfile,json,os,subprocess
from pathlib import Path
src=Path(__file__).resolve().parents[1]
lib=Path(sys.argv[1]).resolve()
embed=Path(sys.argv[2])
out=Path(sys.argv[3]).resolve()
dest=out/'KhietLabs Shift Review'
assert not dest.exists()
assert hashlib.sha256(embed.read_bytes()).hexdigest()=='4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
runtime=dest/'runtime'
with zipfile.ZipFile(embed) as z:z.extractall(runtime)
(runtime/'python312._pth').write_text('python312.zip\n.\nlib\n..\n',encoding='ascii')
deps='fastapi starlette uvicorn reportlab pillow pydantic pydantic_core h11 annotated_doc annotated_types anyio click colorama idna opentelemetry_api typing_extensions typing_inspection charset_normalizer pynacl cffi pycparser tzdata cryptography'.split()
folders={'pynacl':'nacl','opentelemetry_api':'opentelemetry','pillow':'PIL','typing_extensions':'typing_extensions.py'}
def cp(a,d):
    d.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(a,d)
def folder(a,d):
    for f in a.rglob('*'):
        if f.is_file() and '__pycache__' not in f.parts and f.name not in ['direct_url.json','RECORD'] and f.suffix not in ('.pyc','.pyo'):
            cp(f,d/f.relative_to(a))
for name in deps:
    path=lib/folders.get(name,name)
    assert path.exists(),path
    target=runtime/'lib'/path.name
    if path.is_file():cp(path,target)
    else:folder(path,target)
    meta,=lib.glob(name+'-*.dist-info')
    folder(meta,runtime/'lib'/meta.name)
for f in lib.glob('_cffi_backend*.pyd'):cp(f,runtime/'lib'/f.name)
for f in (src/'shiftops').glob('*.py'):cp(f,dest/'shiftops'/f.name)
for f in ('fixtures','fonts','static'):folder(src/'shiftops'/f,dest/'shiftops'/f)
for f in ('check_shift.py','reconcile.py','Shift Review.cmd','README.md','docs/HUONG_DAN.md','docs/THUONG_MAI.md','docs/PILOT.md','docs/P3.md','docs/P4.md','docs/P5.md','docs/P6.md','docs/P7.md','docs/P8.md','Exercise.cmd','docs/QUYEN.md','examples/pilot.csv','examples/sources.json','capture.cmd'):cp(src/f,dest/f)
for dep in ('@fontsource/be-vietnam-pro','@fontsource-variable/inter','lucide-react','react','react-dom','scheduler'):
    d=src/'ui/node_modules'/dep
    f=next(d.glob('LICENSE*'))
    cp(f,dest/'notices'/(d.name+'.txt'))
archive=out/'KhietLabs-Shift-Review-8.0.0-win-x64.zip'
bad=[]
banned=[x.lower().encode() for d in (Path.home(),src,lib,embed.parent,out) for x in (str(d),d.as_posix())]
banned.extend(v.lower().encode() for v in os.environ.get('SR_EXCLUDE','').split('|') if v)
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for f in sorted(dest.rglob('*')):
        if not f.is_file():continue
        rel=f.relative_to(out)
        raw=f.read_bytes()
        if set(rel.parts)&{'.git','.env','private','scratch','evidence','node_modules','local'} or f.suffix in ['.db','.sqlite','.log','.pem','.key'] or any(t in raw.lower() for t in banned):bad.append(str(rel))
        z.writestr(rel.as_posix(),raw)
with zipfile.ZipFile(archive) as z:
    assert not z.testzip()
    print(len(z.namelist()),archive.stat().st_size,bad[:10])
    assert not bad
