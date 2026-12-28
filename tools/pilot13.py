"""Prepare an isolated pilot. A new payOS link requires the owner's explicit UI click."""
import argparse, os, time, json, subprocess, zipfile, re, logging, webbrowser
import httpx
from pathlib import Path
from host13 import HOME,setup,address,issuer,Edge,Enrollment,device_hash,policy,check
from pack13 import pack,verify
from shiftops.publisher import PUBLIC
from shiftops.online13 import grant,load

def run(amount,show):
    home=HOME/'pilot'
    cloud=HOME/'cloud-pilot'/'windows'/'KhietLabs Shift Review'/'local'/'license13.klo'
    if cloud.exists() and load(cloud)['accepted']:
        raise SystemExit('Đã có đơn thử qua Cloudflare. Chọn mục 4 để kiểm tra. Không tạo thêm đơn cục bộ.')
    if not (home/'store.json').exists():
        profile=setup(home,address(),issuer(),amount,3,2,1,3)
    else:profile=json.loads((home/'store.json').read_bytes())
    check(policy(profile)['amount']==amount,'existing')
    archive=home/'KhietLabs-Ops-13-Windows.zip'
    if not archive.exists():pack(home)
    dest=home/'windows'
    app=dest/'KhietLabs Shift Review'
    check(verify(archive,PUBLIC)>1000,'package')
    if not dest.exists():
        with zipfile.ZipFile(archive) as z:z.extractall(dest)
    runtime=app/'runtime'/'python.exe'
    subprocess.run([runtime,'-B','-m','shiftops.verify_install'],cwd=app,check=True)
    user=Enrollment(app/'local',profile)
    if user.state['receipt'] and user.state['ack']:
        subprocess.run([runtime,'-B','-m','shiftops.shop13']+([] if show else ['--no-browser']),cwd=app)
        return
    page=app/'local'/'MUA-KHIETLABS.html'
    running=False
    if page.exists():
        m=re.search(r'(http://127\.0\.0\.1:[0-9]{4,5})/#([a-f0-9]{48})',page.read_text('utf8'))
        if m:
            try:
                with httpx.Client(timeout=2,trust_env=False,follow_redirects=False) as http:
                    reply=http.get(m[1]+'/status',headers={'x-enrollment':m[2]})
                    running=reply.status_code==200 and reply.json()['amount']==amount
                    if running:
                        if show:webbrowser.open(m[1]+'/#'+m[2])
                        if http.get(policy(profile)['origin']+'/health').json().get('configured'):return
            except Exception:pass
    edge=Edge(home,profile,'pilot',device_hash(user.state['key']))
    child=None
    try:
        if not running:child=subprocess.Popen([runtime,'-B','-m','shiftops.shop13']+([] if show else ['--no-browser']),cwd=app)
        closed=None
        previous=None
        while True:
            time.sleep(8)
            edge.command(op='tick')
            rows=edge.command(op='stats')['rows']
            if rows:
                state=rows[0]
                if previous!=state:
                    print(json.dumps(state),flush=True)
                    previous=state
                if state['state']=='paid' and state['ack']:
                    check(grant(user.path)['seats']==2,'grant')
                    break
            if child is not None and child.poll() is not None:
                if not rows or rows[0]['state'] in ('closed','review','paid'):break
                closed=closed or time.monotonic()
                if time.monotonic()-closed>1800:break
    finally:edge.close()
    if child and child.poll() is None:child.wait()
if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    args=argparse.ArgumentParser()
    args.add_argument('--amount',required=True,type=int,choices=[2000,5000])
    args.add_argument('--no-browser',action='store_true')
    opts=args.parse_args()
    try:run(opts.amount,not opts.no_browser)
    except Exception as exc:raise SystemExit('Kiểm tra lại trạng thái đơn. Không chuyển thêm tiền. '+type(exc).__name__)
