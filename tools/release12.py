"""Build the client from an independently verified P11 runtime plus clean P12 sources."""
import argparse, hashlib, json, sys, zipfile
from pathlib import Path
from business9 import BASE,build
from verify_delivery import verify
from shiftops.publisher import PUBLIC
from scan import check

def release(source,expected,staging,license_file,key,out):
    project=Path(__file__).resolve().parents[1]
    if hashlib.sha256(source.read_bytes()).hexdigest()!=expected:raise ValueError('archive')
    verify(source,PUBLIC)
    if not (project/'shiftops/static/index.html').is_file():raise ValueError('build_ui')
    staging.mkdir(parents=True,exist_ok=False)
    template=staging/'template.zip'
    with zipfile.ZipFile(template,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as w, zipfile.ZipFile(source) as prev:
        for name in prev.namelist():
            if name.startswith((BASE+'runtime/',BASE+'notices/')):
                data=prev.read(name)
                if not check(name,data):raise ValueError('input')
                w.writestr(name,data)
        files=[project/name for name in ('Business.cmd','capture.cmd','check_shift.py','reconcile.py')]
        files.extend((project/'shiftops').glob('*.py'))
        for sub in ['static','fonts','fixtures']:
            files.extend(f for f in (project/'shiftops'/sub).rglob('*') if f.is_file())
        files.extend(project/'docs'/name for name in ['QUYEN.md']+['P'+str(i)+'.md' for i in range(5,13)])
        for f in sorted(files):w.writestr(BASE+f.relative_to(project).as_posix(),f.read_bytes())
    digest=hashlib.sha256(template.read_bytes()).hexdigest()
    details=build(template,digest,license_file,key,out)
    details.update(base_sha256=digest,source_sha256=expected)
    print(json.dumps(details,indent=2))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for name in ('source','staging','license-file','key','out'):cli.add_argument('--'+name,required=True,type=Path)
    cli.add_argument('--expected',required=True)
    release(**vars(cli.parse_args()))
