"""Exercise the internal edition with a disposable Windows vault and synthetic site exports."""
import os,sys,json,secrets,time,base64,subprocess,zipfile
from pathlib import Path
from datetime import datetime,timezone
from look import browser,snap,e,s,p,sync_playwright
from host13 import HOME
from shiftops import factors
from shiftops.publisher import PUBLIC
from verify_delivery import verify

def check_ui():
    qa=s/('desk-'+secrets.token_hex(6))
    qa.mkdir()
    home=HOME/('release' if '--release' in sys.argv else 'internal')
    if '--source' in sys.argv:
        cwd=p
        exe=sys.executable
        grant=home/'internal.json'
    else:
        archive=home/'KhietLabs-Business-16-INTERNAL.zip'
        verify(archive,PUBLIC)
        with zipfile.ZipFile(archive) as z:z.extractall(qa)
        cwd=qa/'KhietLabs Shift Review'
        exe=cwd/'runtime'/'python.exe'
        grant=cwd/'organization.json'
    t0=time.perf_counter()
    proc=subprocess.Popen([exe,'-B','-m','shiftops.server','--no-browser','--business',grant,'--store',qa/'local'/'business.db'],cwd=cwd,stdout=subprocess.PIPE)
    stats=dict(widths={},errors=[],signed_package='--source' not in sys.argv,synthetic_sites=True)
    try:
        assert proc.stdout.readline().startswith(b'http://127.0.0.1:')
        stats['server_start_ms']=round((time.perf_counter()-t0)*1000)
        with sync_playwright() as pw:
            b=browser(pw)
            page=b.new_page(viewport=dict(width=1440,height=920))
            page.set_default_timeout(21000)
            page.on('pageerror',lambda exc:stats['errors'].append(type(exc).__name__))
            page.route('https://**/*',lambda route:route.abort())
            page.goto((qa/'local'/'MO-KHIETLABS.html').as_uri())
            pwd=secrets.token_urlsafe(24)
            page.fill('input[name=name]','operator16')
            page.fill('input[name=password]',pwd)
            page.fill('input[name=confirm]',pwd)
            page.click('#enter9')
            page.click('#seed9')
            seed=page.inner_text('code.secret')
            page.fill('input[name=password]',pwd)
            page.fill('input[name=otp]',factors.code(base64.b32decode(seed),int(time.time())//30))
            page.click('#enter9')
            page.click('#done9')
            page.wait_for_selector('#watch14')
            snap(page,'p16-empty')
            print('MFA and empty state ok',flush=True)
            now=int(time.time())
            def upload(site,kind,rows,take=False):
                page.click('#import15')
                page.select_option('#kind15',kind)
                page.fill('.imp15 [name=site]',site)
                page.set_input_files('.imp15 input[type=file]',dict(name='example.json',mimeType='application/json',buffer=json.dumps(rows).encode()))
                page.click('#importSubmit15')
                page.wait_for_selector('.results15')
                if take:snap(page,'p16-preview')
                page.click('#importSubmit15')
                page.wait_for_selector('.imp15',state='detached')
                page.wait_for_selector('article[aria-busy=false] .incident14')
                page.click('#clear15')
                page.wait_for_selector('article[aria-busy=false] .incident14')
            def event(i,title,level):
                return dict(eventid=str(i),clock=str(now-420-i%50),severity=str(level),name=title)
            upload('HN-01','zabbix',dict(result=[event(100,'Mất kết nối đường truyền chính',5),
                event(101,'Độ trễ cao trên tuyến dự phòng',4),
                dict(event(102,'Đồng bộ dữ liệu đã khôi phục',2),r_clock=str(now-20),r_eventid='190')]),True)
            upload('DNG-02','zabbix',[event(100,'Bộ nhớ máy chủ vượt ngưỡng',3)])
            upload('HCM-03','wazuh',[dict(id='A-408',timestamp=datetime.now(timezone.utc).isoformat(),
                rule=dict(level=11,id='901',description='Thay đổi quyền cần xác minh'),full_log='never-retain-fixture')])
            page.locator('.incident14').filter(has_text='đường truyền chính').click()
            def op(k,note=None):
                page.click('[data-op='+k+']')
                if note:page.fill('textarea[name=note]',note)
                page.click('#save14')
                page.wait_for_selector('#save14',state='detached')
                page.wait_for_selector('article[aria-busy=false]')
            op('claim')
            op('note','INC-1501 · Đã chuyển sang đường dự phòng. Theo dõi độ trễ.')
            op('escalate','Nhà mạng chưa xác nhận giờ khôi phục. Đề nghị trưởng ca phối hợp.')
            page.wait_for_selector('[data-op=confirm]')
            print('Imports, note and escalation OK',flush=True)
            page.click('#sites15')
            assert page.locator('.siteList15 button').count()==3
            snap(page,'p16-sites')
            page.locator('.siteList15 button').filter(has_text='HCM-03').click()
            page.locator('.focus14 h2').filter(has_text='Thay đổi quyền').wait_for()
            page.click('#clear15')
            page.wait_for_selector('article[aria-busy=false]')
            page.click('#public16')
            page.wait_for_selector('#sync14')
            page.click('#public16')
            page.locator('.incident14').filter(has_text='đường truyền chính').click()
            page.wait_for_selector('[data-op=confirm]')
            snap(page,'p16-desk')
            page.click('#theme')
            snap(page,'p16-light')
            page.click('#theme')
            page.click('#language')
            page.get_by_text('Incident watch',exact=True).wait_for()
            page.click('#language')
            for width in (1440,1280,1024,870,768,390,320):
                page.set_viewport_size(dict(width=width,height=900 if width>820 else 844))
                if width<=850 and page.locator('.back14').is_visible():page.click('.back14')
                def width_stats(name):
                    stats['widths'][name+str(width)]=page.evaluate("""()=>Math.max(0,...[document.documentElement,...document.querySelectorAll('.office9,.panels14,.w15,.filters15,.quick15,.focus14,.owner14,.queue14,article')].map(x=>x.scrollWidth-x.clientWidth))""")
                width_stats('queue')
                if width==390:snap(page,'p16-mobile')
                if width<=850:
                    page.locator('.incident14').filter(has_text='đường truyền chính').click()
                    width_stats('detail')
                    if width==390:snap(page,'p16-detail')
            page.set_viewport_size(dict(width=1440,height=920))
            page.select_option('#src15','wazuh')
            page.locator('.focus14 h2').filter(has_text='Thay đổi quyền').wait_for()
            snap(page,'p16-soc')
            page.click('#clear15')
            page.wait_for_selector('article[aria-busy=false]')
            page.fill('.find14 input','duong truyen chinh')
            page.get_by_text('1–1 / 1',exact=True).wait_for()
            page.locator('.focus14 h2').filter(has_text='đường truyền chính').wait_for()
            page.click('#clear15')
            print('Search and responsive ok',stats['widths'],flush=True)
            upload('LAB-04','zabbix',[event(i,'Theo dõi chi nhánh '+str(i),2) for i in range(2000,3025)])
            page.select_option('#site15','LAB-04')
            page.get_by_text('1–40 / 1025',exact=True).wait_for()
            page.wait_for_selector('#next15:enabled')
            page.click('#next15')
            page.wait_for_selector('#prev15:enabled')
            assert page.locator('.incident14').count()==40
            snap(page,'p16-scale')
            page.click('#export15')
            with page.expect_download() as result:page.click('#confirmExport15')
            lines=result.value.path().read_text('utf-8-sig').splitlines()
            assert len(lines)>=1030 and 'HN-01' in '\n'.join(lines) and 'never-retain-fixture' not in '\n'.join(lines)
            stats['open_exported']=len(lines)-1
            assert len({line.split(' | ')[-1] for line in lines[1:]})==len(lines)-1
            page.click('#clear15')
            page.locator('.incident14').filter(has_text='đường truyền chính').click()
            op('confirm','Đã phân công theo dõi nhà mạng.')
            op('close','INC-1501 · Kết nối đã ổn định, xác nhận của trạm.')
            page.wait_for_selector('[data-op=reopen]')
            op('reopen','Yêu cầu tiếp tục theo dõi sau khôi phục.')
            page.wait_for_selector('[data-op=offer]')
            if '--lab' in sys.argv:
                page.set_viewport_size(dict(width=1440,height=920))
                lab=s/'lab'
                profiles=json.loads((lab/'qa-private.json').read_bytes())
                assert all(x['url'].startswith('https://127.0.0.1:') for x in profiles)
                page.click('#links16')
                observed=[]
                for i,x in enumerate(profiles):
                    page.click('#add16')
                    page.select_option('#kind16',x['kind'])
                    if i==1:snap(page,'p16-connect')
                    for field in ('site','url','user','pass'):
                        if field=='user' and not x['user']:continue
                        page.fill('#setup16 [name='+field+']',x['secret' if field=='pass' else field])
                    page.select_option('#setup16 [name=period]','60')
                    page.set_input_files('#setup16 [name=ca]',lab/'tls'/'ca.crt')
                    for save in (False,True):
                        with page.expect_response(lambda r:r.url.endswith('/watch/configure')) as response:
                            page.click('#save16')
                        data=response.value.json()
                        assert response.value.ok,data.get('error')
                        assert data['received']==(2 if i==1 else 1)
                        if save:
                            observed.append([x['site'],x['kind'],data['received'],data['add'],data['ms']])
                            page.wait_for_selector('#setup16',state='detached')
                        else:page.wait_for_selector('#preview16')
                print('Direct feeds',observed,flush=True)
                stats['api_reads']=observed
                def control(selector):
                    with page.expect_response(lambda r:r.url.endswith('/watch/control')) as res:page.click(selector)
                    assert res.value.ok
                    return res.value.json()
                for x in profiles:
                    assert control('[data-pull='+x['site']+']')['changes']==0
                stats['duplicate_changes']=0
                control('[data-pause=DNG]')
                page.locator('.item16.paused').wait_for()
                control('[data-pause=DNG]')
                page.locator('.item16.online').nth(2).wait_for()
                snap(page,'p16-sources')
                for width in (1024,768,390,320):
                    page.set_viewport_size(dict(width=width,height=844))
                    stats['widths']['sources'+str(width)]=page.evaluate("()=>Math.max(...[...document.querySelectorAll('dialog,.modal,.item16,.links16,.rail16')].map(x=>x.scrollWidth-x.clientWidth))")
                    if width==390:snap(page,'p16-sources-mobile')
                page.set_viewport_size(dict(width=1440,height=920))
                page.locator('.go16').filter(has_text='DNG').first.click()
                page.get_by_text('1–2 / 2',exact=True).wait_for()
                page.locator('article[aria-busy=false] .incident14').filter(has_text='đặc quyền').first.wait_for()
                assert page.input_value('#site15')=='DNG' and page.input_value('#src15')=='wazuh'
                assert page.locator('.incident14').count()==2
                snap(page,'p16-live')
                page.click('#links16')
                page.click('#add16')
                page.select_option('#kind16','wazuh')
                for width in (390,320):
                    page.set_viewport_size(dict(width=width,height=840))
                    stats['widths']['setup'+str(width)]=page.evaluate("()=>Math.max(...[...document.querySelectorAll('dialog,.modal,.links16,fieldset,.pair16')].map(x=>x.scrollWidth-x.clientWidth))")
                    if width==390:snap(page,'p16-connect-mobile')
                page.keyboard.press('Escape')
                page.set_viewport_size(dict(width=1440,height=920))
                page.click('#clear15')
                page.wait_for_selector('article[aria-busy=false]')
                snap(page,'p16-all')
            b.close()
            assert not any(stats['widths'].values()) and not stats['errors']
            stats['ok']=True
            print(stats)
    finally:
        if proc.poll() is None:proc.terminate();proc.wait(15)
        (e/('source16.json' if '--source' in sys.argv else 'windows16.json')).write_text(json.dumps(stats,indent=2))
if __name__=='__main__':check_ui()
