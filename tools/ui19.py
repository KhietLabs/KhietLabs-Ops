"""End-to-end browser exercise against a supervised temporary installation on localhost."""
from guardtest18 import *
from look import browser,snap,sync_playwright

def check_ui(release):
    root,app,cmd,profiles,clients=prepare(180,release)
    stop=threading.Event()
    procs=[]
    def spawn(args,**options):
        args[0]=cmd[0]
        child=subprocess.Popen(args,cwd=app,**options)
        procs.append(child)
        return child
    grant=Path(cmd[cmd.index('--business')+1])
    worker=threading.Thread(target=guard18.run,args=(grant,root/'business.db',True,True,spawn,stop),daemon=True)
    worker.start()
    metrics=dict(signed=release,overflow={},errors=[])
    try:
        wait(lambda:(root/'guard18.json').exists())
        clients[0].login(profiles[1])
        with sync_playwright() as pw:
            b=browser(pw)
            page=b.new_page(viewport=dict(width=1440,height=900))
            page.set_default_timeout(10000)
            page.on('pageerror',lambda error:metrics['errors'].append(type(error).__name__))
            page.route('https://**/*',lambda route:route.abort())
            page.goto((root/'MO-KHIETLABS.html').as_uri())
            team,user,pwd,seed=profiles[0]
            page.fill('input[name=name]',user)
            page.fill('input[name=password]',pwd)
            page.fill('input[name=otp]',factors.code(base64.b32decode(seed),int(time.time())//30))
            page.click('#enter9')
            page.click('#reliability18')
            def glass(label,widths=(1440,1024,768,390,320)):
                for width in widths:
                    page.set_viewport_size(dict(width=width,height=900 if width>500 else 850))
                    page.wait_for_timeout(90)
                    metrics['overflow'][label+str(width)]=page.evaluate("""()=>Math.max(0,...[document.documentElement,...document.querySelectorAll('.office9,.r18,.slo19,.lane19,.heading19,.period19,.numbers19,nav.links9,.target18,.overview18,.tabs18,.unit18,.history18,.infra18,.modal,dialog,#edit18')].map(x=>x.scrollWidth-x.clientWidth))""")
                    if width in (1440,390):snap(page,'p19-'+label+('-mobile' if width==390 else ''))
                page.set_viewport_size(dict(width=1440,height=900))
            page.click('#tab18-availability')
            page.wait_for_selector('.lane19')
            glass('monitor')
            for period in [7,30,1]:
                page.click('#days19-'+str(period))
                page.wait_for_selector(f'[data-days19="{period}"]')
            with page.expect_download() as download:page.click('#export19')
            data=json.loads(download.value.path().read_bytes())
            assert data['days']==1 and data['rows'][0]['expected']==1440 and data['rows'][0]['status']=='incomplete'
            metrics['export']=True
            page.click('#tab18-policy')
            for i,(site,customer,mins) in enumerate([('HN','METRO NORTH',[2,10,20,40]),('DNG','METRO CENTRAL',[3,12,25,60]),('HCM','METRO SOUTH',[5,12,20,45])]):
                page.click('#create18')
                page.fill('#edit18 input[name=site]',site)
                page.fill('#edit18 input[name=customer]',customer)
                page.fill('#edit18 input[name=reason]','Áp dụng cho ca trực thử nghiệm')
                for n,x in enumerate(mins,1):page.fill('#edit18 input[name=p'+str(n)+']',str(x))
                if i==1:glass('edit')
                page.click('#edit18 button[type=submit]')
                page.wait_for_selector('[data-edit='+site+']')
            glass('sla')
            page.click('#theme')
            glass('light',(1440,390))
            page.click('#theme')
            print('Policy forms saved',flush=True)
            page.click('#tab18-history')
            glass('history')
            page.click('#tab18-server')
            glass('recovery')
            page.click('#tab18-device')
            page.click('[data-revoke=desk-03]')
            page.fill('#edit18 input[name=password]',pwd)
            page.click('#edit18 button[type=submit]')
            page.wait_for_selector('[data-revoke=desk-03]',state='detached')
            page.wait_for_selector('.r18 [role=status]')
            glass('devices')
            page.click('#watchNav14')
            page.click('#open14')
            page.fill('dialog input[name=title]','Mất tín hiệu tại nút trung chuyển')
            page.fill('dialog input[name=site]','HN')
            page.select_option('dialog select[name=severity]','critical')
            page.fill('dialog textarea[name=note]','Đang xác minh tại trạm')
            page.locator('dialog form button').last.click()
            page.get_by_text('METRO NORTH · SLA v1',exact=True).first.wait_for()
            snap(page,'p19-incident')
            page.click('#report17')
            page.select_option('.scope18 select','METRO NORTH')
            page.wait_for_selector('.report17 .ratio17')
            assert page.locator('.scope18 select').input_value()=='METRO NORTH'
            glass('report')
            page.keyboard.press('Escape')
            page.click('#reliability18')
            page.click('[data-reset=HN]')
            page.fill('#edit18 input[name=reason]','Đặt lại hợp đồng mẫu')
            page.click('#edit18 button[type=submit]')
            page.wait_for_selector('[data-reset=HN]',state='detached')
            page.click('[data-edit=HN]')
            page.fill('#edit18 input[name=customer]','METRO NORTH')
            page.fill('#edit18 input[name=reason]','Tạo phiên bản thay thế')
            page.click('#edit18 button[type=submit]')
            page.wait_for_selector('[data-reset=HN]')
            metrics['reconfigured_after_reset']=True
            page.click('#language')
            page.click('#reliability18')
            page.wait_for_selector('.target18')
            glass('en',(1440,390,320))
            b.close()
        metrics.update(confirmed_sla=True,revoked=True,customer_filter=True)
        print(metrics)
        assert not metrics['errors'] and not any(metrics['overflow'].values())
        metrics['ok']=True
    finally:
        (e/('ui19.json' if release else 'preview19.json')).write_text(json.dumps(metrics,indent=2))
        stop.set()
        for client in clients:client.disconnect()
        for child in procs:
            if child.poll() is None:child.terminate();child.wait(12)
        worker.join(5)
if __name__=='__main__':check_ui('--release' in sys.argv)
