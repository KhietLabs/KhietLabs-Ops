"""Interactive, offline replacement of a device profile. Preserve former identity and original files."""
from __future__ import annotations
import getpass
from pathlib import Path
import secrets
import sys
import warnings

from .business import Office
from .teams import Teams,request_info
from .inputs import check,parse_json
from . import linkkit


def replace(office,vault,packet,code,label):
    root=office.root.resolve()
    current=root/'link11'
    check(not (root/'fleet.json').exists(),'legacy')
    if current.exists():
        prefix=linkkit.load(root)[0]
        old=parse_json(prefix.read_text(encoding='utf8'))
        check(label=={'hub':'PRIMARY','standby':'STANDBY','agent':old.get('site')}[old['role']],'kit_label')
    with vault.session() as db:
        tables={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'managed' in tables:check(label==db.execute('SELECT name FROM managed').fetchone()[0],'managed')
        if 'wan_role' in tables:
            role=db.execute('SELECT role FROM wan_role').fetchone()[0]
            check(label=={'primary':'PRIMARY','standby':'STANDBY'}[role],'fixed_role')
    nonce=secrets.token_hex(12)
    staging=root/('replacement-'+nonce)
    before=root/('former-'+nonce)
    staging.mkdir()
    linkkit.prepare(staging,office.grant,packet,code,label)
    incoming=staging/'link11'
    for path in (current,incoming,before):
        check(path.resolve().is_relative_to(root) and not path.is_symlink() and not path.is_junction(),'location')
    if current.exists():current.rename(before)
    try:incoming.rename(current)
    except Exception:
        if before.exists() and not current.exists():before.rename(current)
        raise


def main():
    check(sys.stdin.isatty(),'terminal')
    warnings.simplefilter('error',getpass.GetPassWarning)
    store=Path('local/business.db')
    office=Office(Path('organization.json'),store)
    check(office.ready,'setup')
    office.lock_installation()
    teams=Teams(store,office)
    try:
        office.attach(teams)
        name=input('Administrator > ').strip()
        pwd=getpass.getpass('Password > ')
        code=getpass.getpass('Authenticator (6 digits) > ')
        check(len(code)==6 and code.isdigit(),'otp_required')
        request_info.set(('network.maintenance',None,None))
        actor=teams.login(office.team,name,pwd,otp=code)['identity']
        check(actor['role']=='admin' and actor.get('mfa'),'role')
        path=Path(input('New profile file (.kln) > ').strip().strip('"'))
        check(path.is_file() and path.stat().st_size<=65536,'kit')
        name=input('Device label (PRIMARY / STANDBY / site code) > ').strip()
        secret=getpass.getpass('Unlock code > ')
        check(input('Type REPLACE to keep the old profile and install the new one > ')=='REPLACE','cancel')
        replace(office,teams.open[office.team],path.read_bytes(),secret,name)
        print('Profile installed. Recheck replication consent on both hosts.')
    finally:
        for v in teams.open.values():v.close()
        office.stop()


if __name__=='__main__':
    try:main()
    except Exception:raise SystemExit('Replacement refused. Check access, profile, role and file location.') from None
