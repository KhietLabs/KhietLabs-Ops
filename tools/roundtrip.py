"""Construct a synthetic P2 DB, verify automatic backup and restore a copy."""
import os,sys,sqlite3,subprocess,shutil,json,time
from pathlib import Path
here=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(here))
from shiftops.store import Store
from shiftops.scenarios import seed
from shiftops.export import report,pdf
from shiftops.feed import exercise
from shiftops.status import inspect
e=Path(os.environ['SR_EVIDENCE'])
s=Path(os.environ['SR_LAB'])/('restore-'+str(time.time_ns()))
s.mkdir()
old=Path(os.environ['KL_BASE'])
a=s/'old.db'
b=s/'migration.db'
c=s/'rollback.db'
def run(db,code):
    return subprocess.check_output([sys.executable,'-B','-c',"from shiftops.store import Store;from shiftops.scenarios import seed;import sys,json;db=Store(sys.argv[1]);"+code,str(db)],cwd=old).decode().strip()
sid=int(run(a,"k=seed(db,'noc');db.save(k,'106','roundtrip',0,dict(owner='local',choice='verify',due='2026-12-14T14:30:00Z',note='test'));print(k)"))
def content(path):
    db=sqlite3.connect(path)
    try:
        version=db.execute('pragma user_version').fetchone()[0]
        assert db.execute('pragma integrity_check').fetchone()==('ok',)
        return version,[*db.iterdump()]
    finally:db.close()
original=content(a)
shutil.copyfile(a,b)
migrated=Store(b)
backup,=s.glob('*.bak')
assert content(backup)==original and original[0]==2 and content(b)[0]==3
shutil.copyfile(backup,c)
assert run(c,"print(db.detail(3,'106')['decision']['owner'])")=='local'
assert content(c)==original==content(a)
assert migrated.detail(sid,'106')['decision']['owner']=='local'
assert not migrated.page(sid)['info']['current_policy']
assert not migrated.page(migrated.next(sid))['info']['can_confirm']
(e/'migration.json').write_text(json.dumps(dict(from_version=2,to_version=3,backup_dump_equal=True,restored_dump_equal=True,p2_decision_readable=True,integrity_check=True,legacy_blocked=True)))
db=Store(s/'pdf.db')
n=seed(db,'noc')
a=seed(db,'security')
db.save(a,'AUTH-63','d1',0,dict(owner='ops',choice='handover',due='2026-12-15T18:30:00Z',note='ghi-nhap'))
a=db.next(a)
db.accept(a,'lead')
with db.session() as con:
    for k,name in [(n,'noc-vi'),(n,'noc-en'),(a,'soc-ack')]:
        i=db.info(con,k)
        en=name.endswith('en')
        (e/(name+'.pdf')).write_bytes(pdf(report(con,i,en),en))
cli=json.loads(subprocess.check_output([sys.executable,'-B','-m','shiftops.status','--store',db.path,'--sid',str(a)],cwd=here))
assert cli==inspect(db.path,a) and cli['receiver_state']=='confirmed'
(e/'cli-status.json').write_text(json.dumps(cli,indent=2))
_,stats=exercise(db)
(e/'connectors.json').write_text(json.dumps(stats,indent=2))
print('migration, report, CLI and mock',stats)
