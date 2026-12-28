"""Prepare offline by default. Only an interactive publisher can enable external service."""
import argparse, os, json, sys, secrets, re, shutil, html, getpass, subprocess, logging, hashlib, warnings, time, zipfile
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from host13 import HOME, PROJECT, issuer, config, policy, setup, check, Invalid, load, Enrollment, device_hash
from pack13 import pack
from verify_delivery import verify
from shiftops.publisher import PUBLIC

TOOL=Path(os.environ.get('NODE_PATH',Path(os.environ['SR_LAB'])/'cf'/'node_modules'))/'wrangler'/'bin'/'wrangler.js'
def run(folder,argv,env=None,payload=None):
    variables=dict(os.environ,WRANGLER_SEND_METRICS='false',CI='true',CLOUDFLARE_LOAD_DEV_VARS_FROM_DOT_ENV='false')
    variables.update(env or {})
    # Do not write secrets to files, command lines or reports.
    result=subprocess.run(['node.exe',str(TOOL),*argv],cwd=folder,env=variables,
        input=payload or '',text=True,encoding='utf8',errors='replace',capture_output=True,timeout=240)
    if result.returncode:
        if not env and not payload:print(result.stderr[-500:])
        raise Invalid('wrangler_'+argv[0])
    return result.stdout

def stage(home,name,dbid,terms):
    check(re.fullmatch(r'[a-z][a-z0-9-]{2,48}',name),'worker')
    check(re.fullmatch('[a-f0-9-]{36}',dbid),'database')
    check(re.fullmatch('https://[a-z0-9.-]+/[a-zA-Z0-9/_-]+',terms),'terms')
    profile=json.loads((home/'store.json').read_bytes())
    p=policy(profile)
    archive=home/'KhietLabs-Ops-14-Windows.zip'
    if not archive.exists():pack(home)
    verify(archive,PUBLIC)
    with zipfile.ZipFile(archive) as z:
        check(json.loads(z.read('KhietLabs Shift Review/store.json'))==profile,'profile_mismatch')
    folder=home/'deploy'
    assets=folder/'public'
    assets.mkdir(exist_ok=True,parents=True)
    allowed={'bundle0.bin','bundle1.bin','index.html'}
    check(not assets.is_symlink() and not folder.is_symlink(),'unexpected_directory')
    if terms==p['origin']+'/policies':allowed.add('policies.html')
    check(all(not f.is_symlink() and f.is_file() and f.name in allowed for f in assets.iterdir()),'unexpected_asset')
    if 'policies.html' in allowed:
        from seller14 import approved
        (assets/'policies.html').write_bytes(approved().encode('utf8'))
    files=PROJECT/'cloud'
    settings=json.loads((files/'wrangler.jsonc').read_text('utf8'))
    settings.update(name=name)
    settings['d1_databases'][0].update(database_name=name+'-orders',database_id=dbid)
    (folder/'wrangler.jsonc').write_text(json.dumps(settings,indent=2))
    for f in ('worker.mjs','schema.sql'):shutil.copyfile(files/f,folder/f)
    raw=archive.read_bytes()
    check(len(raw)<48*1024**2,'package_size')
    for n,part in enumerate((raw[:len(raw)//2],raw[len(raw)//2:])):
        (assets/f'bundle{n}.bin').write_bytes(part)
    page=(files/'site.html').read_text('utf8')
    for k,v in dict(PRICE=format(p['amount'],',').replace(',','.'),SEATS=p['seats'],DAYS=p['days'],
                     HASH=hashlib.sha256(raw).hexdigest(),TERMS=terms).items():
        page=page.replace('__'+k+'__',html.escape(str(v),quote=True))
    (assets/'index.html').write_text(page,'utf8')
    return folder

def confirm(word):
    check(input('Gõ '+word+' để xác nhận, hoặc Enter để dừng > ')==word,'cancel')

def secret(http,base,name,key,value):
    result=http.put(base+'/workers/scripts/'+name+'/secrets',json=dict(type='secret_text',name=key,text=value))
    result.raise_for_status()
    check(result.json().get('success') is True,'secret')

def activate(http,base,name,values):
    # Disable ordering first and enable it only after all credentials were accepted.
    secret(http,base,name,'SALES','paused')
    for k,v in values.items():
        if k!='SALES' and v:secret(http,base,name,k,v)
    secret(http,base,name,'SALES',values['SALES'])

def load_trial(home,profile):
    archive=home/'KhietLabs-Ops-14-Windows.zip'
    verify(archive,PUBLIC)
    dest=home/'windows'
    if not dest.exists():
        with zipfile.ZipFile(archive) as z:z.extractall(dest)
    app=dest/'KhietLabs Shift Review'
    check(json.loads((app/'store.json').read_bytes())==profile,'wrong_installation')
    user=Enrollment(app/'local',profile)
    return device_hash(user.state['key'])

def manage(http,base,home,name,action):
    db=(home/'dbid.txt').read_text().strip()
    check(re.fullmatch('[a-f0-9-]{36}',db),'database')
    if action=='pause':
        print('Dừng nhận đơn mới trên',name,'và giữ đối soát đơn cũ.')
        confirm('TẠM DỪNG')
        secret(http,base,name,'SALES','paused')
        print('Đã gửi lệnh tạm dừng. Kiểm tra /health sau khi cấu hình lan truyền.')
        return
    query=('SELECT code,state,amount,datetime(created,\'unixepoch\') AS created_utc,'
           'datetime(settled,\'unixepoch\') AS settled_utc,acknowledged IS NOT NULL AS delivered,reason '
           'FROM purchases ORDER BY created DESC LIMIT 50')
    r=http.post(base+'/d1/database/'+db+'/query',json=dict(sql=query))
    r.raise_for_status()
    rows=r.json()['result'][0]['results']
    print('50 đơn gần nhất · Mã | Trạng thái | VND | Tạo UTC | Đối soát UTC | Đã nhận | Cần kiểm tra')
    for row in rows:
        print(' | '.join(str(row[k] or '-') for k in ('code','state','amount','created_utc','settled_utc','delivered','reason')))
    print(len(rows),'đơn hiển thị')

def publish(trial=False,action='deploy',oauth=False):
    check(sys.stdin.isatty() or (oauth and trial),'terminal')
    if not trial and action=='deploy':
        from seller14 import approved
        approved()  # Validate the owner's disclosures before touching credentials, signer or D1.
    warnings.simplefilter('error',getpass.GetPassWarning)
    print('Chủ tài khoản Cloudflare ·', 'Thử riêng 1 máy' if trial else 'Bán công khai',action)
    if oauth:
        check(trial and action in ('deploy','report'),'private_trial_only')
        from oauth13 import auth
        account,token=auth()
    else:
        account=input('Cloudflare Account ID > ').strip()
        token=getpass.getpass('Token API giới hạn ở Workers và D1 của tài khoản này > ')
    check(re.fullmatch('[0-9a-f]{32}',account),'account')
    def approve(word):
        if not oauth:confirm(word)
        else:check(trial and word in ('LƯU GÓI','TẠO D1','TRIỂN KHAI','THỬ RIÊNG'),'scope')
    base='https://api.cloudflare.com/client/v4/accounts/'+account
    env=dict(CLOUDFLARE_ACCOUNT_ID=account,CLOUDFLARE_API_TOKEN=token)
    with httpx.Client(timeout=20,headers={'Authorization':'Bearer '+token},trust_env=False,follow_redirects=False) as http:
        info=http.get(base+'/workers/subdomain')
        info.raise_for_status()
        sub=info.json()['result']['subdomain']
        check(re.fullmatch('[a-z0-9-]+',sub),'domain')
        home=HOME/('cloud-pilot' if trial else 'cloud')
        if action!='deploy':check((home/'store.json').is_file(),'no_store')
        if (home/'store.json').exists():
            profile=json.loads((home/'store.json').read_bytes())
            p=policy(profile)
            name=urlsplit(p['origin']).hostname.split('.')[0]
            check(not p['test'] and p['origin']==f'https://{name}.{sub}.workers.dev','origin')
        else:
            name='khietlabs-'+secrets.token_hex(5)
            origin=f'https://{name}.{sub}.workers.dev'
            if trial:
                amount=2000 if oauth else int(input('Tiền thật thử riêng, nhập 2000 hoặc 5000 VND > '))
                check(amount in (2000,5000),'amount')
                seats,days,daily=2,3,1
            else:
                amount=int(input('Giá bán được phê duyệt, VND > '))
                seats=int(input('Số tài khoản > '))
                days=int(input('Thời hạn theo ngày UTC > '))
                daily=int(input('Giới hạn tạo đơn trong 24 giờ > '))
            print(origin,amount,'VND',seats,'chỗ',days,'ngày',daily,'đơn')
            approve('LƯU GÓI')
            profile=setup(home,origin,issuer(),amount,days,seats,daily,7 if trial else 90)
            p=policy(profile)
        print('Chính sách',p['origin'],p['amount'],'VND',p['seats'],'chỗ',p['days'],'ngày')
        if oauth:check((p['amount'],p['days'],p['seats'],p['daily'])==(2000,3,2,1),'wrong_plan')
        if action!='deploy':return manage(http,base,home,name,action)
        check(p['until']>=time.time()+3600,'expired_policy')
        terms='https://example.invalid/terms' if trial else p['origin']+'/policies'
        if not trial:
            from seller14 import approved
            approved()
            print('Điều khoản sẽ được phục vụ cùng cửa hàng tại',terms)
        dbfile=home/'dbid.txt'
        if not dbfile.exists():
            print('Tạo cơ sở dữ liệu D1',name+'-orders','trên tài khoản đã chọn. Kiểm tra tài khoản đang ở gói miễn phí.')
            approve('TẠO D1')
            resp=http.post(base+'/d1/database',json={'name':name+'-orders'})
            resp.raise_for_status()
            dbid=resp.json()['result']['uuid']
            dbfile.write_text(dbid)
        else:dbid=dbfile.read_text().strip()
    folder=stage(home,name,dbid,terms)
    run(folder,['deploy','--dry-run'])
    device=load_trial(home,profile) if trial else None
    print('Đích',p['origin'],'· Đưa Worker và cơ sở dữ liệu lên Cloudflare. Khóa ký gốc ở lại máy này.')
    if trial:
        settings=json.loads((folder/'wrangler.jsonc').read_bytes())
        settings.pop('assets')
        (folder/'wrangler.jsonc').write_text(json.dumps(settings))
        run(folder,['deploy','--dry-run'])
        print('Trang tải bị tắt. Chỉ bản cài đã ghép trên máy này tạo được đơn.')
    else:print('Gồm trang bán và bộ cài công khai. Nếu đang bán, cần tạm dừng trước khi triển khai lại.')
    approve('TRIỂN KHAI')
    marker=home/'deployed.txt'
    with httpx.Client(timeout=25,headers={'Authorization':'Bearer '+token},trust_env=False,follow_redirects=False) as http:
        if marker.exists():secret(http,base,name,'SALES','paused')
        run(folder,['d1','execute',name+'-orders','--remote','--file=schema.sql','--yes'],env)
        r=http.post(base+'/d1/database/'+dbid+'/query',json=dict(sql='SELECT code,state,acknowledged FROM purchases LIMIT 1'))
        r.raise_for_status()
        check(r.json()['result'][0]['success'],'database')
        run(folder,['deploy','--keep-vars'],env)
        marker.write_text(name)
        print('Workers Secrets sẽ nhận Client ID, API Key, Checksum Key payOS và khóa cấp phép giới hạn của gói.')
        approve('THỬ RIÊNG' if trial else 'BẬT BÁN')
        values=config(home,profile,'pilot' if trial else 'public',device)
        if trial:
            activate(http,base,name,values)
        else:
            # Publish the service terms and verify their exact text while orders are still paused.
            activate(http,base,name,{**values,'SALES':'paused'})
            verified=False
            for _ in range(10):
                try:
                    state=httpx.get(p['origin']+'/health',timeout=10,trust_env=False).json()
                    page=httpx.get(terms,timeout=12,trust_env=False,follow_redirects=False)
                    if (state.get('configured') and state.get('saleOpen') is False and
                            page.status_code==200 and page.text==approved()):
                        verified=True
                        break
                except httpx.HTTPError:pass
                time.sleep(4)
            check(verified,'policy_not_served')
            secret(http,base,name,'SALES','public')
        try:
            ok=False
            for attempt in range(8):
                try:
                    r=httpx.get(p['origin']+'/health',timeout=10,trust_env=False)
                    status=r.json()
                    if r.status_code==200 and status.get('configured') and status.get('saleOpen') is (not trial) and status.get('trialOpen') is trial:
                        if trial:
                            check(httpx.get(p['origin']+'/download',timeout=10,trust_env=False).status_code==404,'restricted')
                        else:
                            from download13 import download
                            check(httpx.get(terms,timeout=12,trust_env=False).text==approved(),'terms')
                            download(home,p['origin'])
                        ok=True
                        break
                except Exception:pass
                time.sleep(4)
            check(ok,'check_health')
        except BaseException:
            print('Kiểm tra chưa đạt. Đang yêu cầu tạm dừng nhận đơn. Kiểm tra SALES trong Workers trước khi tiếp tục.')
            secret(http,base,name,'SALES','paused')
            raise
    print('Đã kiểm tra trạng thái cấu hình. Địa chỉ',p['origin'])
    if trial:print('Mở bản thử riêng tại',home/'windows'/'MO-KHIETLABS.cmd')

if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    parser=argparse.ArgumentParser()
    parser.add_argument('op',choices=['dry-run','publish','trial','report','pause'])
    parser.add_argument('--trial',action='store_true')
    parser.add_argument('--oauth-private-2000',dest='oauth',action='store_true',help='Chỉ dùng cho đợt thử riêng 2.000 đồng đã duyệt')
    a=parser.parse_args()
    try:
        if a.op=='dry-run':
            folder=stage(HOME/'pilot','khietlabs-test','00000000-0000-0000-0000-000000000000','https://example.invalid/terms')
            out=run(folder,['deploy','--dry-run','--outdir','../preview'])
            print(out[-700:])
        elif a.op in ('report','pause'):publish(a.trial,a.op,a.oauth)
        else:publish(a.op=='trial',oauth=a.oauth)
    except Invalid as exc:sys.exit('Bước cần kiểm tra • '+str(exc))
    except Exception as exc:sys.exit('Chưa hoàn tất • '+type(exc).__name__)
