"""KhietLabs public retail channel only. New worker, separate D1. No payOS transactions in deploy/verification."""
import argparse,hashlib,html,json,os,re,sys,time,zipfile,logging,secrets,shutil
from pathlib import Path
import httpx
from host13 import HOME,PROJECT,check,issuer,config,setup,policy
from oauth13 import auth
from cloud13 import activate,secret,run
from pack13 import pack
from verify_delivery import verify
from shiftops.publisher import PUBLIC
NAME='khietlabs-ops'
SHOP=HOME/'shop'
E=Path(os.environ.get('SR_EVIDENCE',HOME/'evidence'))
ZIP='KhietLabs-Ops-19-Windows.zip'
from win23 import NAME as SETUP23
ASSETS=["guide24.js","guide24.css","soc24.html","noc24.html","wan24.html","trial23.js","trial23.css","forecast23.png","sheet22.html","sheet22.js","review22.png","store21.js","board21.png","offer21.png","report21.png","mark.svg","inter-LICENSE.txt","inter-vietnamese.woff2","inter-latin.woff2","inter-latin-ext.woff2","robots.txt","sitemap.xml"]
def keyfile():
    doc=json.loads((SHOP/'store.json').read_bytes())
    p=policy(doc)
    check((p['amount'],p['days'],p['seats'],p['daily'],p['test'])==(99000,30,3,20,False),'plan')
    return doc,p
def init(http,base):
    sub=http.get(base+'/workers/subdomain').json()['result']['subdomain']
    check(re.fullmatch('[a-z0-9-]+',sub),'domain')
    origin='https://'+NAME+'.'+sub+'.workers.dev'
    if not (SHOP/'store.json').exists():
        r=http.get(base+'/workers/scripts/'+NAME+'/settings')
        check(r.status_code==404 and any(e.get('code')==10007 for e in r.json().get('errors',[])),'worker_name_unavailable')
        setup(SHOP,origin,issuer(),99000,30,3,20,365)
    doc,p=keyfile()
    check(origin==p['origin'],'origin')
    print('Kênh riêng',origin,flush=True)
    if not (SHOP/ZIP).exists():pack(SHOP)
    check(verify(SHOP/ZIP,PUBLIC)>1000,'zip')
    print('Đã xác minh bộ cài, chưa tiếp nhận đơn.',flush=True)
def bind(http,base):
    file=SHOP/'dbid.txt'
    if not file.exists():
        r=http.post(base+'/d1/database',json={'name':NAME+'-orders'})
        check(r.status_code==200 and r.json()['success'],'db_create')
        value=r.json()['result']['uuid']
        check(re.fullmatch('[a-f0-9-]{36}',value),'database')
        with file.open('x') as f:f.write(value)
    db=file.read_text().strip()
    check(re.fullmatch('[a-f0-9-]{36}',db),'id')
    detail=http.get(base+'/d1/database/'+db).json()['result']
    check(detail['name']==NAME+'-orders','db_owner')
    return db
def stage(folder,db,profile=None):
    source=PROJECT/'cloud'
    public=folder/'public'
    public.mkdir(exist_ok=True,parents=True)
    allowed={*ASSETS,'index.html','policies.html','support.html','support.js','bundle0.bin','bundle1.bin','setup0.bin','setup1.bin'}
    check(all(x.is_file() and not x.is_symlink() and x.name in allowed for x in public.iterdir()),'assets')
    folder=folder.resolve()
    cfg=json.loads((source/'wrangler.jsonc').read_bytes())
    cfg['name']=NAME
    cfg['d1_databases'][0].update(database_name=NAME+'-orders',database_id=db)
    (folder/'wrangler.jsonc').write_text(json.dumps(cfg))
    for f in ('worker.mjs','schema.sql'):shutil.copyfile(source/f,folder/f)
    for f in (*ASSETS,'policies.html','support.html','support.js'):shutil.copyfile(source/f,public/f)
    home=folder.parent
    if profile is None:profile,p=keyfile()
    p=policy(profile)
    check(p['amount']==99000 and p['seats']==3 and p['days']==30,'quote')
    check(verify(home/ZIP,PUBLIC)>1000,'delivery')
    # The signed Windows build predates the unified repository's server-only changes.
    frozen=hashlib.sha256((home/ZIP).read_bytes()).hexdigest()=='8f7a6c85a71c9f76acf3f64e8ee71a334a57875b2728230afa583a3385904a72'
    windows={'server.py':'3de0acf2eb0baa1ae2e5fd3347da777856754ce4aab3d7ca2ab86cf8a8535d25',
             'teams.py':'1d937e31a08692faf1b1091e941548f16c8c58510697d91d7ba48bd850252855',
             'business.py':'41688c128b1b28c5bf9d4201eba88b9a2320fa6241a03cd593dbb1781eeb02e4'}
    with zipfile.ZipFile(home/ZIP) as z:
        check(json.loads(z.read('KhietLabs Shift Review/store.json'))==profile,'zip_profile')
        check(not any(n.lower().endswith(('.klo','.klorg','.pem','.db','.p12','organization.json')) for n in z.namelist()),'package')
        for path in ('shop13.py','online13.py','shop13.html','guard18.py','server.py','migrate21.py','brief21.py','closeout22.py','forecast23.py','wan24.py','teams.py','business.py'):
            if frozen and path in windows:
                check(hashlib.sha256(z.read('KhietLabs Shift Review/shiftops/'+path)).hexdigest()==windows[path],'windows_source')
                continue
            check(z.read('KhietLabs Shift Review/shiftops/'+path)==(PROJECT/'shiftops'/path).read_bytes(),'source')
        for name in ('trial23.js','trial23.css'):
            check(z.read('KhietLabs Shift Review/shiftops/'+name)==(source/name).read_bytes(),'trial')
    installer=(home/SETUP23).read_bytes()
    if frozen:check(hashlib.sha256(installer).hexdigest()=='56390d90fd9dbb5596f8eb524461c49d73db73abb796a4020a5bf046343be467','matching_installer')
    check(installer.startswith(b'MZ') and len(installer)<48*1024**2,'installer')
    for i,part in enumerate((installer[:len(installer)//2],installer[len(installer)//2:])):(public/f'setup{i}.bin').write_bytes(part)
    blob=(home/ZIP).read_bytes()
    check(len(blob)<48*1024**2,'size')
    for i,part in enumerate((blob[:len(blob)//2],blob[len(blob)//2:])):(public/f'bundle{i}.bin').write_bytes(part)
    content=(source/'site.html').read_text('utf8').replace('__HASH__',hashlib.sha256(blob).hexdigest()).replace('__SIZE__',str(round(len(blob)/1_000_000,1)).replace('.',','))
    content=content.replace('__EXEHASH__',hashlib.sha256(installer).hexdigest()).replace('__EXESIZE__',str(round(len(installer)/1_000_000,1)).replace('.',','))
    (public/'index.html').write_text(content,encoding='utf8')
    return folder
def db_call(http,base,db,stmt,params=None):
    res=http.post(base+'/d1/database/'+db+'/query',json={'sql':stmt,'params':params or []})
    check(res.status_code==200 and res.json().get('success'),'db_query')
    return res.json()['result'][0]['results']
def live(origin,active):
    with httpx.Client(timeout=50,headers={"X-KhietLabs-Check":"22"},trust_env=False,follow_redirects=False) as h:
        for _ in range(12):
            try:
                info=h.get(origin+'/health').json()
                if info['configured'] and info['saleOpen']==active and not info['trialOpen']:break
            except Exception:pass
            time.sleep(3)
        else:raise ValueError('unverified_health')
        for route,path in [('/support','support.html'),('/support.js','support.js'),('/policies','policies.html')]+([('/','index.html')] if active else []):
            res=h.get(origin+route)
            check(res.status_code==200 and res.content==(SHOP/'deploy/public'/path).read_bytes(),'page_check')
        if not active:
            check(h.get(origin+'/download').status_code!=200,'paused_download')
            return
        setup=h.get(origin+'/setup')
        check(setup.status_code==200 and setup.content==(SHOP/SETUP23).read_bytes(),'wrong_installer')
        res=h.get(origin+'/download')
        check(res.status_code==200 and res.content==(SHOP/ZIP).read_bytes(),'delivery_changed')
        proof=dict(setup=hashlib.sha256(setup.content).hexdigest(),url=origin,public=True,verified_at=int(time.time()),files=verify(SHOP/ZIP,PUBLIC),bytes=len(res.content),
            sha256=hashlib.sha256(res.content).hexdigest(),price_vnd=99000,seats=3,days=30,daily=20,live_payment_test=False)
        (E/'live.json').write_text(json.dumps(proof,indent=2))
        print(json.dumps(proof),flush=True)
def execute(action):
    if action=='verify':return live(keyfile()[1]['origin'],True)
    account,token=auth()
    base='https://api.cloudflare.com/client/v4/accounts/'+account
    env=dict(CLOUDFLARE_ACCOUNT_ID=account,CLOUDFLARE_API_TOKEN=token)
    with httpx.Client(timeout=40,headers={'Authorization':'Bearer '+token},trust_env=False,follow_redirects=False) as http:
        if action=='init':return init(http,base)
        doc,p=keyfile()
        check(p['origin']=='https://'+NAME+'.'+http.get(base+'/workers/subdomain').json()['result']['subdomain']+'.workers.dev','identity')
        origin=p['origin']
        check((SHOP/'dbid.txt').exists() or action=='prepare','new_database')
        db=bind(http,base)
        if action=='prepare':
            folder=stage(SHOP/'deploy',db)
            print('Đã tạo D1 riêng, đang kiểm tra bundle.',flush=True)
            run(folder,['deploy','--dry-run'])
            for stmt in (folder/'schema.sql').read_text().split(';'):
                if stmt.strip():db_call(http,base,db,stmt)
            print('Đã tạo bảng đơn hàng và hỗ trợ.',flush=True)
            return
        if action=='deploy':
            folder=stage(SHOP/'deploy',db)
            check(not (SHOP/'live.flag').exists(),'already_active')
            r=http.get(base+'/workers/scripts/'+NAME+'/settings')
            if not (SHOP/'deployed.flag').exists():check(r.status_code==404,'worker_exists')
            else:secret(http,base,NAME,'SALES','paused')
            values=config(SHOP,doc,'public')
            print('Triển khai kênh riêng, khóa gốc ở máy.',flush=True)
            run(folder,['deploy','--keep-vars'],env)
            (SHOP/'deployed.flag').write_text('paused')
            print('Đã triển khai mã. Đang xác minh cấu hình tạm khóa.',flush=True)
            activate(http,base,NAME,{**values,'SALES':'paused'})
            live(origin,False)
            print('Đã xác nhận trạng thái tạm khóa và trang hỗ trợ.')
            return
        check((SHOP/'deployed.flag').is_file(),'not_deployed')
        if action=='pause':
            secret(http,base,NAME,'SALES','paused')
            live(origin,False)
            print('Đã ngưng đơn mới, vẫn xử lý đơn cũ.')
        elif action=='open':
            qa=json.loads((E/'desk24.json').read_bytes())
            check(qa['flow'] and qa['items']==2 and not qa['errors'],'qa')
            check(json.loads((E/'site24.json').read_bytes())['ok'],'site')
            check(json.loads((E/'upgrade24.json').read_bytes())['sha256']==hashlib.sha256((SHOP/ZIP).read_bytes()).hexdigest(),'upgrade')
            live(origin,False)
            secret(http,base,NAME,'SALES','public')
            try:live(origin,True)
            except BaseException:
                secret(http,base,NAME,'SALES','paused')
                raise
            (SHOP/'live.flag').write_text(str(int(time.time())))
        elif action=='reach':
            from reach22 import report
            report(lambda sql,params:db_call(http,base,db,sql,params),p['id'])
        elif action=='summary':
            from summary21 import report
            report(lambda sql,params:db_call(http,base,db,sql,params),p['id'])
        elif action=='orders':
            recent=db_call(http,base,db,'SELECT code,state,amount,acknowledged IS NOT NULL AS activated, reason FROM purchases ORDER BY created DESC LIMIT 50')
            if not recent:print('Chưa có đơn hàng.')
            for row in recent:print(row)
        elif action=='support':
            rows=db_call(http,base,db,"SELECT id,datetime(created,'unixepoch') AS utc,message FROM helpdesk WHERE answer IS NULL ORDER BY id LIMIT 50")
            for row in rows:print(row['id'],row['utc'],ascii(row['message']) if not row['message'].isprintable() else row['message'])
            if not rows:return print('Chưa có yêu cầu mới.')
            item=input('Số yêu cầu cần trả lời, Enter để thoát > ').strip()
            if not item:return
            check(item.isdigit() and int(item) in {row['id'] for row in rows},'id')
            reply=input('Trả lời khách > ').strip()
            check(2<=len(reply)<=1200 and reply.isprintable(),'length')
            if input('Gõ GUI để gửi > ')=='GUI':db_call(http,base,db,'UPDATE helpdesk SET answer=?,answered=? WHERE id=? AND answer IS NULL',[reply,int(time.time()),int(item)])
if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    try:execute(sys.argv[1])
    except Exception as exc:
        from shiftops.inputs import Invalid
        print('Lỗi bước',sys.argv[1],str(exc) if isinstance(exc,Invalid) and re.fullmatch('[a-z0-9_-]+',str(exc)) else type(exc).__name__)
        sys.exit(1)
