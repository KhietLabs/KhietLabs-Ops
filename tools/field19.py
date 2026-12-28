"""Offline corroboration of signed reports against a preapproved topology. No auto-release."""
import argparse,datetime,os,time,json
from pathlib import Path
from nacl.signing import VerifyKey
from shiftops.inputs import check,parse_json
from shiftops.customer19 import signed


def corroborate(entries,now):
    check(3<=len(entries)<=51,'topology')
    roles=set()
    keys=set()
    teams=set()
    ends=[]
    today=datetime.datetime.fromtimestamp(now,datetime.timezone.utc).date().isoformat()
    hub=set()
    for role,license_doc,envelope in entries:
        check(role and role not in roles and role.isascii() and role.isprintable(),'duplicate_role')
        roles.add(role)
        license_data=signed(license_doc)
        key=license_data['installation']
        check(key not in keys and license_data['grant']['expires']>=today,'device')
        keys.add(key)
        teams.add(license_data['grant']['team'])
        check(set(envelope)=={'payload','signature'},'envelope')
        VerifyKey(bytes.fromhex(key)).verify(envelope['payload'].encode(),bytes.fromhex(envelope['signature']))
        d=parse_json(envelope['payload'])
        check(d['format']=='khietlabs-availability-19' and d['installation']==key and
              d['revision']==license_data['version'],'report')
        r=d['report']
        check(r['days']==30 and r['goal']==99.9 and r['scope']=='configured' and r['stale'] is False,'coverage')
        end=r['end']
        check(type(end) is int and end%60==0 and 0<=now-end<=86400 and end-90<=r['stamp']<end+60,'age')
        ends.append(end)
        check(r['kind']==('hub' if role=='@hub' else 'agent'),'role')
        rows=r['rows']
        check(rows[0]['scope']=='host' and rows[0]['name']=='' and len(rows)>=2,'host')
        routes=set()
        for i,row in enumerate(rows):
            if i:
                check(row['scope']=='configured' and row['name'] and row['name'] not in routes,'site')
                routes.add(row['name'])
            check(row['status']=='met' and row['current'] in ('up','standby') and
                row['expected']==row['observed']==43200 and row['coverage']==100 and row['budget']==43
                and row['missing']==0 and len(row['bins'])==24,'window')
            counts={k:0 for k in ('up','degraded','standby','down','missing')}
            for block in row['bins']:
                check(set(block)==set(counts) and all(type(x) is int and x>=0 for x in block.values())
                      and sum(block.values())==1800,'series')
                for k in counts:counts[k]+=block[k]
            check(all(row[k]==v for k,v in counts.items()) and counts['down']+counts['degraded']==row['bad']<=43,'budget')
        if role=='@hub':hub=routes
        else:check(routes=={role},'station')
    check(len(teams)==1 and '@hub' in roles and hub==roles-{'@hub'} and max(ends)-min(ends)<=300,'topology')
    return dict(technical_windows_match=True,installations=len(keys),stations=len(hub),days=30,
                max_skew_seconds=max(ends)-min(ends),physical_sites_verified=False,release_authorized=False)

def inspect_folder(path):
    from host13 import HOME
    folder=path.resolve()
    check(folder.is_relative_to((HOME/'field').resolve()),'folder')
    def read(p):
        check(p.is_file() and p.resolve().is_relative_to(HOME.resolve()) and not p.is_symlink()
              and p.stat().st_size<2_000_000,'document')
        return parse_json(p.read_text(encoding='utf-8-sig'))
    mapping=read(folder/'sites.json')
    entries=[]
    for role,serial in mapping.items():
        import re
        check(re.fullmatch('[a-f0-9]{32}',serial),'serial')
        entries.append((role,read(HOME/'entitlements'/serial/'KHIETLABS.klorg'),read(folder/(serial+'.json'))))
    return corroborate(entries,int(time.time()))

def run():
    cli=argparse.ArgumentParser()
    cli.add_argument('folder',type=Path)
    print(json.dumps(inspect_folder(cli.parse_args().folder),indent=2))
if __name__=='__main__':
    try:run()
    except Exception:raise SystemExit('Chưa xác minh được bộ báo cáo. Kiểm tra cấu hình, phiên bản giấy phép, thời điểm và độ phủ.') from None
