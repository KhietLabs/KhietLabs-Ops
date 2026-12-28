"""User-started Cloudflare setup for the approved private 2,000 VND acceptance test."""
import json, logging, os, subprocess, sys
from pathlib import Path
from host13 import HOME,PROJECT,check,Invalid,load
from shiftops.online13 import policy
from oauth13 import login,auth
from cloud13 import publish

def start():
    local=HOME/'pilot'/'windows'/'KhietLabs Shift Review'/'local'/'license13.klo'
    if local.exists():check(not load(local)['accepted'],'already_local')
    home=HOME/'cloud-pilot'
    print('KhietLabs · Nghiệm thu qua Cloudflare · 2.000 đồng thật, một bản cài')
    print('Không gửi khóa qua chat. Chỉ tiếp tục nếu tài khoản Cloudflare đang dùng gói Free.')
    try:auth()
    except Exception:
        login()
        auth()
    if (home/'deployed.txt').exists():
        import httpx
        p=policy(json.loads((home/'store.json').read_bytes()))
        status=httpx.get(p['origin']+'/health',timeout=12,trust_env=False).json()
        check(status.get('configured') and status.get('trialOpen') and not status.get('saleOpen'),'trial_check')
        check((p['amount'],p['seats'],p['days'],p['daily'])==(2000,2,3,1),'wrong_plan')
    else:
        print('Tạo D1 và Worker thử riêng, lưu thông tin kênh payOS và khóa cấp phép giới hạn tại Workers Secrets.')
        print('Không đăng bộ cài công khai, không chuyển tiền tự động, không mua gói trả phí.')
        check(input('Gõ 2000 để triển khai, Enter để dừng > ').strip()=='2000','cancel')
        publish(trial=True,oauth=True)
    app=home/'windows'/'KhietLabs Shift Review'
    runtime=app/'runtime'/'python.exe'
    subprocess.run([runtime,'-B','-m','shiftops.verify_install'],cwd=app,check=True)
    if local.exists():check(not load(local)['accepted'],'already_local')
    print('Chỉ thanh toán đúng một đơn 2.000 đồng. Kiểm tra người nhận và số tiền trước khi nhấn xác nhận.')
    return subprocess.call([runtime,'-B','-m','shiftops.shop13'],cwd=app)
if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    try:sys.exit(start())
    except Invalid as exc:
        sys.exit({'login_required':'Chưa nhận đăng nhập trong 2 phút. Đăng nhập trước vào dash.cloudflare.com rồi mở lại.',
            'register_workers_dev':'Cần đăng ký tên miền con miễn phí workers.dev trong Workers & Pages rồi mở lại.',
            'select_account':'Có nhiều hoặc chưa có tài khoản. Dùng mục 3 để chọn đúng tài khoản.',
            'already_local':'Máy này đã gửi yêu cầu tạo đơn cục bộ. Không thanh toán thêm. Dùng mục 2 để kiểm tra.',
            'trial_check':'Cần kiểm tra trạng thái triển khai thử riêng trước khi tạo đơn.',
            'cancel':'Đã dừng trước khi triển khai.'}.get(str(exc),'Chưa hoàn tất · '+str(exc)))
    except Exception as exc:sys.exit('Không tạo thêm đơn. Kiểm tra trạng thái kết nối. '+type(exc).__name__)
