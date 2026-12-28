"""Read-only check of a local or private cloud pilot. Only report non-sensitive fields."""
import argparse, json, logging, os, re, subprocess
from pathlib import Path
from datetime import datetime,timezone
from host13 import HOME,PROJECT,load,check,sales,policy
from shiftops.online13 import grant

def inspect(home):
    path=home/'windows'/'KhietLabs Shift Review'/'local'/'license13.klo'
    if not path.exists():return dict(status='not_installed')
    state=load(path)
    p=policy(state['profile'])
    check(state['profile']==json.loads((home/'store.json').read_bytes()),'profile')
    info=dict(status='not_ordered',amount=p['amount'],activated=False,acknowledged=False,provider_verified=False)
    if not state['accepted']:return info
    if 'order' not in state:return dict(info,status='creating')
    order=state['order']
    check(type(order) is int and 10**7<=order<10**8,'code')
    info.update(status='pending_or_review',order=order)
    if state['receipt']:
        valid=grant(path)
        check(state['receipt']['data']['order']==order,'receipt')
        info.update(status='activated',activated=True,acknowledged=bool(state['ack']),seats=valid['seats'],expires=valid['expires'])
        link=state['receipt']['data']['link']
    elif 'checkout' in state:link=state['checkout'].rsplit('/',1)[-1]
    else:return info
    check(re.fullmatch('[0-9a-f]{32}',link),'link')
    account=load(sales.CONFIG)
    payload=dict(CLIENT_ID=account['client_id'],API_KEY=account['api_key'],CHECKSUM_KEY=account['checksum_key'],
                 EXPECTED=json.dumps(dict(code=order,amount=p['amount'],link=link)))
    result=subprocess.run(['node.exe',str(PROJECT/'tools'/'payread13.cjs')],input=json.dumps(payload),
                          text=True,capture_output=True,timeout=35,check=True)
    out=json.loads(result.stdout)
    if out.get('verified') and out.get('checked') and out.get('status')=='PAID' and out['order']==order and out['amount']==p['amount']:
        info['provider_verified']=True
        if not info['activated']:info['status']='paid_waiting_activation'
    return info

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--cloud',action='store_true')
    mode='cloud-pilot' if parser.parse_args().cloud else 'pilot'
    info=inspect(HOME/mode)
    info.update(mode=mode,checked_utc=datetime.now(timezone.utc).isoformat())
    print('Trạng thái',dict(not_installed='Chưa cài',not_ordered='Chưa tạo đơn',creating='Đang tạo đơn',
          pending_or_review='Đang chờ hoặc cần đối soát',activated='Đã kích hoạt',
          paid_waiting_activation='Đã trả tiền, chờ kích hoạt')[info['status']])
    if info.get('order'):
        print('Mã đơn',info['order'],'· Số tiền',info['amount'],'VND')
        print('Đã xác minh đủ tiền với payOS', 'Có' if info['provider_verified'] else 'Chưa')
        print('Máy khách đã báo nhận', 'Có' if info['acknowledged'] else 'Chưa')
        if not info['provider_verified']:print('Kiểm tra trong trang quản trị. Không chuyển tiền lần hai.')
    dest=Path(os.environ['SR_EVIDENCE'])/(mode+'-status.json')
    dest.write_text(json.dumps(info,indent=2))
if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    try:main()
    except Exception as e:raise SystemExit('Chưa xác minh được. Không chuyển tiền lại. '+type(e).__name__)
