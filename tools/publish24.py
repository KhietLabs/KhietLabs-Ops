"""P23 to P24 in-place. Preserve D1, public catalog, limits, secrets and old clients."""
import argparse,logging,sys,json,time,httpx,hashlib
from build24 import PREV,BEFORE,digest
from retail20 import SETUP23,PROJECT,db_call,E,SHOP,ZIP,NAME,ASSETS,check,live,stage,keyfile,auth,run
ORIGIN='https://khietlabs-ops.khietlabs.workers.dev'
def manifest(home):
    return json.loads((home/'deploy/wrangler.jsonc').read_bytes())
def verify_web(home,assets):
    with httpx.Client(timeout=65,headers={"X-KhietLabs-Check":"22"},trust_env=False,follow_redirects=False) as client:
        status=client.get(ORIGIN+'/health').json()
        check(status.get('saleOpen') and status.get('configured') and not status.get('trialOpen'),'state')
        for route,name in [('/','index.html'),('/policies','policies.html'),('/support','support.html')]+[({"noc24.html":"/ban-giao-ca-noc-zabbix","soc24.html":"/ban-giao-ca-soc-wazuh","wan24.html":"/kiem-tra-wan","sheet22.html":"/mau-ban-giao-ca"}.get(a,'/'+a),a) for a in assets]:
            r=client.get(ORIGIN+route)
            check(r.status_code==200 and (home/'deploy/public'/name).read_bytes()==r.content,'public_'+name)
        check(client.get(ORIGIN+'/download').content==(home/ZIP).read_bytes(),'download')
        if home in (PREV,SHOP):
            setup=client.get(ORIGIN+'/setup')
            check(setup.status_code==200 and 'attachment' in setup.headers.get('Content-Disposition','') and setup.content==(home/SETUP23).read_bytes(),'setup')
def main(publish):
    doc,p=keyfile()
    check(SHOP.name=='shop' and SHOP!=PREV,'target')
    check(p['origin']==ORIGIN and digest(PREV/ZIP)==BEFORE and NAME=='khietlabs-ops','channel')
    check(all(digest(SHOP/f)==digest(PREV/f) for f in ('dbid.txt','store.json')),'identity')
    db=(SHOP/'dbid.txt').read_text().strip()
    folder=stage(SHOP/'deploy',db,doc)
    check(manifest(PREV)==manifest(SHOP) and manifest(SHOP)['name']==NAME,'configuration')
    check(digest(PREV/'deploy/schema.sql')==digest(folder/'schema.sql'),'schema')
    check({f.name for f in (folder/'public').iterdir()}==set(ASSETS)|{'index.html','bundle0.bin','bundle1.bin','setup0.bin','setup1.bin','policies.html','support.html','support.js'},'assets')
    for f in ('support.js',):
        check(digest(PREV/'deploy/public'/f)==digest(folder/'public'/f),'unchanged')
    check('Ran 97 tests' in (E/'suite24.txt').read_text('utf8') and (E/'suite24.txt').read_text('utf8').strip().endswith('OK'),'suite')
    desk=json.loads((E/'desk24.json').read_bytes())
    check(desk['flow'] and desk['items']==2 and not desk['errors'] and max(desk['layout'].values())==0,'desk')
    check(json.loads((E/'upgrade24.json').read_bytes())['sha256']==digest(SHOP/ZIP),'upgrade')
    check(json.loads((E/'launch24.json').read_bytes())['sha256']==digest(SHOP/SETUP23),'setup23')
    check(json.loads((E/'upgrade24.json').read_bytes())['setup']==digest(SHOP/SETUP23),'upgrader')
    check(desk['forecast_send'] and desk['due_unchanged'] and 'wan241440' in desk['layout'],'wan_panel')
    check(json.loads((E/'msix24.json').read_bytes())['roundtrip'],'msix')
    check(json.loads((E/'signature24.json').read_bytes())['test_trusted']==False,'lab')
    check(desk['closeout'] and desk['role'] and desk['notes'],'closeout')
    check(json.loads((E/'metrics23.json').read_bytes())['ok'],'metrics')
    sheet=json.loads((E/'sheet23.json').read_bytes())
    check(sheet['ok'] and len(sheet['layout'])>=8 and all(digest(folder/'public'/k)==v for k,v in sheet['hashes'].items()),'sheet')
    guide=json.loads((E/'guide24.json').read_bytes())
    check(guide['ok'] and guide['stale_rejected'] and len(guide['layout'])>=9 and all(digest(folder/'public'/k)==v for k,v in guide['hashes'].items()),'guides')
    print('Checked channel, package, schema and operational tests',flush=True)
    run(PREV/'deploy',['deploy','--dry-run'])
    run(folder,['deploy','--dry-run'])
    print('Wrangler dry run OK',flush=True)
    if not publish:return
    site=json.loads((E/'site24.json').read_bytes())
    check(site['ok'] and len(site['layout'])>=10 and not site['errors'] and site['html_sha256']==digest(folder/'public/index.html') and site['script_sha256']==digest(folder/'public/store21.js'),'store')
    check(not (SHOP/'verified-20.1.flag').exists(),'already_live')
    previous=PREV
    check(manifest(previous)==manifest(SHOP),'rollback_config')
    verify_web(previous,[v for v in ASSETS if (previous/'deploy/public'/v).is_file()])
    print('Confirmed live baseline',flush=True)
    account,token=auth()
    base='https://api.cloudflare.com/client/v4/accounts/'+account
    with httpx.Client(timeout=40,headers={'Authorization':'Bearer '+token},trust_env=False,follow_redirects=False) as http:
        sub=http.get(base+'/workers/subdomain').json()['result']['subdomain']
        check(ORIGIN=='https://'+NAME+'.'+sub+'.workers.dev','account')
        check(http.get(base+'/d1/database/'+db).json()['result']['name']==NAME+'-orders','db')
        cols=db_call(http,base,db,'SELECT count(*) AS count FROM reach22')
        check(0<=cols[0]['count']<=31,'metrics_table')
        print('Verified bounded aggregate table',flush=True)
    env=dict(CLOUDFLARE_ACCOUNT_ID=account,CLOUDFLARE_API_TOKEN=token)
    print('Deploying the approved store only',flush=True)
    run(folder,['deploy','--keep-vars'],env)
    print('Uploaded, verifying public site',flush=True)
    for delay in (2,6,14,24,40,45):
        time.sleep(delay)
        try:
            verify_web(SHOP,ASSETS)
            break
        except (ValueError,httpx.HTTPError,RuntimeError) as exc:
            print('Waiting for public response',type(exc).__name__,str(exc) if type(exc).__name__=='Invalid' else '',flush=True)
    else:
        print('Unverified publication. Restoring previous verified content',flush=True)
        run(previous/'deploy',['deploy','--keep-vars'],env)
        time.sleep(6)
        verify_web(previous,[])
        raise ValueError('restored')
    live(ORIGIN,True)
    (SHOP/'verified-20.1.flag').write_text(str(int(time.time())))
if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    cli=argparse.ArgumentParser()
    cli.add_argument('--publish',action='store_true')
    try:main(cli.parse_args().publish)
    except Exception as exc:
        print('Stopped',type(exc).__name__,str(exc)[:80] if isinstance(exc,ValueError) and len(str(exc))<80 else '')
        sys.exit(1)
