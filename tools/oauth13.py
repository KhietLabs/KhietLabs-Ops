"""Isolated Cloudflare CLI OAuth. Never emit CLI output or authentication material."""
import json, os, subprocess, sys, logging
from pathlib import Path
import httpx
from host13 import HOME,check,Invalid
from cloud13 import TOOL

def isolate():
    home=HOME.parent/'P13-20261228-1532'/'wrangler-session'
    check(home.is_dir(),'login_required')
    home.mkdir(parents=True,exist_ok=True)
    for k in tuple(os.environ):
        if k.startswith(('CF_','CLOUDFLARE_','WRANGLER_')):os.environ.pop(k)
    os.environ.update(USERPROFILE=str(home),HOME=str(home),XDG_CONFIG_HOME=str(home),
        WRANGLER_LOG_PATH=str(HOME/'private.log'),WRANGLER_LOG_SANITIZE='true',
        WRANGLER_SEND_METRICS='false',CLOUDFLARE_LOAD_DEV_VARS_FROM_DOT_ENV='false')
    return home

def cli(args,timeout=40):
    home=isolate()
    res=subprocess.run(['node.exe',str(TOOL),*args],cwd=home,stdin=subprocess.DEVNULL,capture_output=True,
                       text=True,encoding='utf8',errors='replace',timeout=timeout)
    check(res.returncode==0,'login_required')
    return res.stdout

def login():
    print('Đăng nhập tại trang Cloudflare do Wrangler mở. Không gửi mã hay liên kết qua chat.',flush=True)
    cli(['login','--scopes','account:read','workers_scripts:write','d1:write'],155)
    print('Đăng nhập Wrangler thành công.',flush=True)

def auth():
    # Use only the project-specific Wrangler session authorized by the operator.
    result=json.loads(cli(['auth','token','--json']))
    check(result['type']=='oauth' and result['token'],'oauth_required')
    token=result['token']
    api='https://api.cloudflare.com/client/v4/accounts'
    with httpx.Client(headers={'Authorization':'Bearer '+token},timeout=20,trust_env=False,follow_redirects=False) as client:
        accounts=client.get(api)
        accounts.raise_for_status()
        rows=accounts.json()['result']
        check(len(rows)==1,'select_account')
        account=rows[0]['id']
        resp=client.get(api+'/'+account+'/workers/subdomain')
        check(resp.status_code==200 and resp.json()['result'].get('subdomain'),'register_workers_dev')
    return account,token

if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    try:
        if sys.argv[1]=='login':login()
        if sys.argv[1] in ('login','check'):
            auth()
            print('KhietLabs có thể dùng một tài khoản Cloudflare đã bật workers.dev.')
        elif sys.argv[1]=='logout':
            cli(['logout'])
            print('Đã đăng xuất phiên Wrangler của KhietLabs.')
    except Invalid as e:raise SystemExit('Chưa kết nối • '+str(e))
    except Exception as e:raise SystemExit('Chưa kết nối • '+type(e).__name__)
