"""Exercise the packaged local-only GNOC UI on the same PC."""
import sys,subprocess,json,secrets,time
from pathlib import Path
from look import browser,snap,e,s,p,sync_playwright
from host13 import HOME

if __name__=='__main__':
    dest=s/('stations-'+secrets.token_hex(6))
    dest.mkdir()
    installed='--release' in sys.argv
    cwd=HOME/'release/windows/KhietLabs Shift Review' if installed else p
    exe=cwd/'runtime/python.exe' if installed else sys.executable
    proc=subprocess.Popen([exe,'-B','-m','shiftops.server','--lab-network','--no-browser','--store',dest/'demo.db'],
        cwd=cwd,stdout=subprocess.PIPE)
    try:
        u=proc.stdout.readline().decode().strip()
        assert u.startswith('http://127.0.0.1:')
        with sync_playwright() as pw:
            b=browser(pw)
            page=b.new_page(viewport=dict(width=1440,height=960))
            page.on('pageerror',lambda err:print(type(err).__name__,flush=True))
            page.route('https://**/*',lambda route:route.abort())
            page.goto(u+'/#fleet')
            page.wait_for_selector('#interrupt16:enabled',timeout=18000)
            page.wait_for_selector('.summary16',timeout=12000)
            page.locator('button.node8 .online').nth(2).wait_for()
            snap(page,'p16-gnoc')
            page.click('#interrupt16')
            t=time.monotonic()
            page.wait_for_selector('button.node8 .offline',timeout=16500)
            off=round(time.monotonic()-t,1)
            assert page.locator('button.node8 .online').count()==2
            snap(page,'p16-gnoc-interrupted')
            page.locator('button.node8 .online').nth(2).wait_for(timeout=14500)
            on=round(time.monotonic()-t,1)
            widths={}
            for width in [1440,1024,768,390,320]:
                page.set_viewport_size(dict(width=width,height=900))
                widths[width]=page.evaluate("()=>Math.max(...[document.documentElement,...document.querySelectorAll('.grid8,.drill16,.summary16,.fleet8,.node8')].map(x=>x.scrollWidth-x.clientWidth))")
                if width==390:snap(page,'p16-gnoc-mobile')
            report=dict(installed=installed,offline_seen_s=off,restored_seen_s=on,online=3,other_sites_maintained=2,overflow=widths)
            (e/'exercise16.json').write_text(json.dumps(report,indent=2))
            print(report)
            b.close()
            assert not any(widths.values())
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(12)
