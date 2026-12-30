"""Browser regression, isolated simulated data. Optional HTTPS diagnostic only against KhietLabs."""
import secrets,time,base64,json,sys,os
from pathlib import Path
from host13 import HOME
from shiftops import business,teams,watch14,factors
from look import browser,sync_playwright,snap,e,p,s
from soak18 import launch

def main():
    root=s/('desk-'+secrets.token_hex(5))
    root.mkdir()
    store=root/'business.db'
    # Ephemeral signing identity scoped to this isolated test process and its loopback child.
    from nacl.signing import SigningKey
    from shiftops import publisher
    key=SigningKey.generate()
    grant=root/'unit.json'
    data=dict(customer='KhietLabs QA',team='demo24',edition='business',serial=secrets.token_hex(16),seats=3,expires=None)
    grant.write_text(json.dumps(dict(grant=data,signature=key.sign(business.canonical(data)).signature.hex())))
    publisher.PUBLIC=bytes(key.verify_key).hex()
    office=business.Office(grant,store)
    group=teams.Teams(store,office)
    office.attach(group)
    profiles=[(user,secrets.token_urlsafe(25),factors.generate()) for user in ('nam.noc','linh.soc','khoa.noc')]
    office.activate(dict(team=office.team,name='nam.noc',password=profiles[0][1],activation=office.code,create=True))
    vault=group.open[office.team]
    for i,(user,pwd,secret) in enumerate(profiles):
        if i:vault.add(user,'operator',pwd)
        vault.factor(user,pwd,secret,factors.code(base64.b32decode(secret),int(time.time())//30-1))
    with vault.session(True) as db:
        watch14.schema(db)
        for i,(title,site,severity,src,note,who) in enumerate([
          ('Đường truyền chính mất tín hiệu','HN','critical','zabbix','Đã chuyển sang tuyến dự phòng. Kiểm tra lại sau 5 phút.','nam.noc'),
          ('Độ trễ tăng tại cụm máy chủ','DNG','major','zabbix','Theo dõi độ trễ trên tuyến dự phòng.','nam.noc'),
          ('Đăng nhập ngoài giờ trực','HCM','major','wazuh','Xác minh với quản trị viên trực đêm.',''),
          ('Dung lượng lưu trữ vượt ngưỡng','HN','minor','zabbix','Kiểm tra lịch sao lưu.','nam.noc'),
          ('Mất đồng bộ đồng hồ trạm','HCM','minor','zabbix','Đối chiếu giờ hệ thống.','khoa.noc'),
          ('Chứng thư sắp hết hạn','DNG','none','local','Rà soát lịch gia hạn.','')]):
            key='case-'+str(101+i)
            ts=int(time.time())-40-i
            watch14.ingest(db,dict(id=key,site=site,source=src,severity=severity,title=title,start=ts,updated=ts,
                status='investigating',ref=str(101+i),services=[site],url=''))
            if who:
                db.execute("UPDATE watch14 SET owner=?,stage='active',rev=rev+1 WHERE id=?",(who,key))
                watch14.log(db,key,who,'claim')
                watch14.log(db,key,who,'note',note)
    vault.close()
    entry="from shiftops import publisher; import runpy; publisher.PUBLIC="+repr(publisher.PUBLIC)+"; runpy.run_module('shiftops.server',run_name='__main__')"
    cmd=[sys.executable,'-B','-c',entry,'--no-browser','--business',grant,'--store',store]
    proc,url=launch(cmd,p)
    results=dict(layout={},errors=[],flow=False)
    try:
        with sync_playwright() as pw:
            ui=browser(pw)
            def login(i):
                a=ui.new_page(viewport=dict(width=1440,height=960),reduced_motion='reduce')
                a.set_default_timeout(12000)
                a.route('https://**/*',lambda route:route.abort())
                a.on('pageerror',lambda exc:results['errors'].append(type(exc).__name__))
                a.goto(url)
                name,pwd,seed=profiles[i]
                a.fill('input[name=name]',name)
                a.fill('input[name=password]',pwd)
                a.fill('input[name=otp]',factors.code(base64.b32decode(seed),int(time.time())//30))
                a.click('#enter9')
                a.click('#watchNav14')
                a.wait_for_selector('#brief21:not([disabled])')
                return a
            def glass(page,label):
                for w in [1440,1024,820,768,390,320]:
                    page.set_viewport_size(dict(width=w,height=960 if w>=700 else 860))
                    page.wait_for_timeout(120)
                    results['layout'][label+str(w)]=page.evaluate("""()=>Math.max(...[document.documentElement,...document.querySelectorAll('.office9,.wan24,.wanLink,.wanGrid,.wanStats,.run23,.flow23,.brief21,.tiles22,.line22,.review22,.item21,.choices21,.fields21,dialog,.modal,.watch14>header')].map(x=>x.scrollWidth-x.clientWidth))""")
                    if w in (1440,390):snap(page,label+'-'+str(w))
                page.set_viewport_size(dict(width=1440,height=960))
            a=login(0)
            a.get_by_text('Đường truyền chính mất tín hiệu',exact=True).first.wait_for()
            glass(a,'board21')
            a.set_viewport_size(dict(width=390,height=860))
            assert a.is_hidden('#sectionsNav23')
            a.click('#sections23')
            assert a.is_visible('#sectionsNav23')
            a.click('#sections23')
            a.click('#more23')
            assert a.is_visible('#report17')
            a.click('#more23')
            a.set_viewport_size(dict(width=1440,height=960))
            a.click('#forecast23')
            a.wait_for_selector('.lane23',timeout=10000)
            glass(a,'forecast23')
            a.select_option('#assign23','linh')
            a.fill('#instruction23','Kiểm tra tuyến sau khi chuyển tải.')
            a.click('#offer23')
            assert 'Xác nhận gửi' in a.inner_text('#offer23')
            a.locator('.decision23 .quiet23').first.click()
            assert a.input_value('#assign23')==''
            a.click('#theme')
            snap(a,'night23')
            a.click('#theme')
            a.click('.head23 .quiet23')
            a.click('#closeout23')
            a.wait_for_selector('#save22')
            glass(a,'review22')
            assert a.inner_text('#filter22-all strong')=='6' and a.inner_text('#filter22-missing strong')=='2'
            a.click('#filter22-missing')
            a.wait_for_selector('#filter22-missing[aria-pressed=true]')
            assert a.locator('.line22').count()==2
            a.select_option('#site22','HN')
            a.wait_for_selector('#filter22-all strong:text-is("2")')
            a.click('#filter22-all')
            a.wait_for_selector('#filter22-all[aria-pressed=true]')
            for enabled in (False,True):
                a.locator('#notes22').set_checked(enabled)
                with a.expect_download() as download:a.click('#save22')
                body=download.value.path().read_text('utf-8-sig')
                assert 'HN' in body and 'DNG' not in body and ('Kiểm tra lại sau' in body)==enabled
            a.click('#back22')
            a.wait_for_selector('#person21')
            assert a.locator('.item21').count()==3
            for i in (0,1):a.locator('.item21 input').nth(i).check()
            a.select_option('#person21','linh')
            a.fill('#note21','Đối chiếu độ trễ sau khi chuyển tuyến dự phòng.')
            glass(a,'offer21')
            a.click('#review21')
            a.click('#send21')
            a.locator('.brief21[aria-busy=false] [role=status]').wait_for()
            assert a.locator('.item21').count()==2
            b=login(1)
            b.click('#brief21')
            b.wait_for_selector('#brief-inbox[aria-pressed=true]')
            assert b.locator('.item21').count()==2
            b.click('#open22')
            b.wait_for_selector('#filter22-pending strong:text-is("2")')
            assert not b.locator('#save22').count()
            b.click('#back22')
            b.locator('.sub21 input').check()
            b.click('#review21')
            glass(b,'accept21')
            b.click('#send21')
            b.locator('.brief21[aria-busy=false] [role=status]').wait_for()
            a.click('#brief-pending')
            a.wait_for_selector('.list21>p')
            a.keyboard.press('Escape')
            a.click('#more23')
            a.click('#report17')
            a.wait_for_selector('.report17')
            snap(a,'report21-1440')
            a.keyboard.press('Escape')
            a.click('#forecast23')
            own=a.locator('.lane23').filter(has_text='minh')
            own.first.click()
            due=a.locator('.decision23 .due23').first.inner_text()
            a.select_option('#assign23','linh')
            a.fill('#instruction23','Kiểm tra lại trong ca và báo kết quả.')
            a.click('#offer23')
            a.click('#offer23')
            a.wait_for_selector('.notice23:text("Đã gửi")')
            assert 'minh' in own.first.inner_text()
            b.keyboard.press('Escape')
            b.click('#brief21')
            b.wait_for_selector('#brief-inbox[aria-pressed=true]')
            b.locator('.sub21 input').check()
            b.click('#review21')
            b.click('#send21')
            b.locator('.brief21[aria-busy=false] [role=status]').wait_for()
            a.click('#reset23')
            a.wait_for_selector('.run23[aria-busy=false]')
            assert own.count()==0
            a.locator('.lane23').filter(has_text='Dung lượng lưu trữ').first.click()
            assert 'linh' in a.locator('.decision23 .due23').last.inner_text()
            assert due==a.locator('.decision23 .due23').first.inner_text()
            results.update(forecast_send=True,forecast_accept=True,due_unchanged=True)
            a.click('#reliability18')
            a.click('#tab18-wan')
            a.wait_for_selector('#startWan24:enabled')
            glass(a,'wan24')
            if '--internet' in sys.argv:
                a.click('#startWan24')
                a.wait_for_selector('#saveWan24:enabled',timeout=85000)
                with a.expect_download() as receipt:a.click('#saveWan24')
                data=json.loads(receipt.value.path().read_bytes())
                assert data['attempts']==6 and data['ok']>=1 and data['host']=='khietlabs-ops.khietlabs.workers.dev'
                (e/'wan-app24.json').write_text(json.dumps(data,indent=2))
                glass(a,'wanLive24')
            results.update(flow=True,items=2,closeout=True,role=True,notes=True)
            ui.close()
        print(results,flush=True)
        assert max(results['layout'].values())<=1 and not results['errors']
    finally:
        if proc.poll() is None:proc.terminate();proc.wait(12)
        (e/('desk-internet24.json' if '--internet' in sys.argv else 'desk-local24.json')).write_text(json.dumps(results,indent=2))
if __name__=='__main__':main()
