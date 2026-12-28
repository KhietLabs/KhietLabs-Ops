"""Isolated on-demand test in a real browser at the QA origin, never with a live merchant."""
import time, json, httpx, sys
from pathlib import Path
from hashlib import sha256
from look import browser,sync_playwright,snap,e
from observer14 import Monitor
from phone14 import authorize,revoke

def test(m):
    if m.query('SELECT id FROM phone_access WHERE id=1 AND expires>?',[int(time.time()*1000)]):
        raise RuntimeError('active_private_phone_pass')
    t,expires=authorize(m,180)
    origin=m.url('observer')
    with httpx.Client(base_url=origin,trust_env=False,timeout=12) as c:
        assert c.post('/mobile/summary').status_code==404
        assert c.post('/mobile/summary',headers={'x-phone':t}).status_code==200
        assert c.post('/check',headers={'x-phone':t}).status_code==404
    errors=[]
    with sync_playwright() as pw:
        b=browser(pw)
        try:
            page=b.new_page(viewport={'width':390,'height':890})
            page.on('pageerror',lambda exc:errors.append(type(exc).__name__))
            page.goto(origin+'/mobile',wait_until='load')
            page.evaluate("v=>sessionStorage.setItem('pass',v)",t)
            page.reload(wait_until='load')
            page.wait_for_selector('#run:enabled',timeout=15000)
            for width in (320,390,768,1440,390):
                page.set_viewport_size({'width':width,'height':920})
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            start=time.perf_counter()
            page.locator('#run').click()
            page.wait_for_selector('li.ok:nth-child(4), #status.warn',timeout=45000)
            elapsed=round((time.perf_counter()-start)*1000)
            n=page.locator('li.ok').count()
            if n!=4:
                print('steps',n,page.locator('#status').inner_text()[:105])
                raise ValueError('mobile_steps')
            snap(page,'phone14-390')
            assert not errors and '#' not in page.url
            slot=page.evaluate('state.slot')
            w=sha256(('qa|'+t+'|'+str(slot)).encode()).hexdigest()
            rec=m.query('SELECT confirmed,requests FROM phone_checks WHERE slot=?',[w])
            assert rec[0]['confirmed']==1 and rec[0]['requests']==5
        finally:b.close()
    revoke(m)
    assert httpx.post(origin+'/mobile/summary',headers={'x-phone':t},trust_env=False).status_code==404
    stats=dict(real_cloudflare=True,source='Edge on Windows, mobile viewport, not physical phone',payment='mock',
        total_ms=elapsed,requests=5,steps=n,ack=True,verified_in_browser=True,revocation=True,
        scheduled_samples_excluded=True,errors=errors)
    (e/'phone14.json').write_text(json.dumps(stats,indent=2))
    print(stats)

if __name__=='__main__':
    try:test(Monitor())
    except Exception as exc:
        import traceback
        print(type(exc).__name__,[(r.name,r.lineno) for r in traceback.extract_tb(exc.__traceback__) if r.name=='test'])
        import re
        print(re.sub(r'[0-9A-Za-z_-]{22,}','[redacted]',str(exc).splitlines()[0])[:130])
        sys.exit(1)
