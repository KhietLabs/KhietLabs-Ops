"""Exercise authenticated local workspaces in isolated browser profiles. No saved credentials."""
from look import *
import secrets
from playwright.sync_api import expect
from pathlib import Path
portable='--portable' in sys.argv
root=(s/'Thử gói sạch'/'KhietLabs Shift Review') if portable else p
db=s/('teams-'+str(time.time_ns())+'.db')
pr,u,_=start(db,[str(root/'runtime/python.exe') if portable else sys.executable,'-B','-m','shiftops.server','--no-browser','--store',str(db)],root)
pwds={name:secrets.token_urlsafe(22) for name in ['admin','desk-a','lead-b','viewer','new']}
result=dict(portable=portable,checks=[],errors=[])
def ok(label):
    result['checks'].append(label)
    print(label,flush=True)
def page():
    a=b.new_page(viewport=dict(width=1500,height=900))
    a.set_default_timeout(5500)
    a.on('pageerror',lambda x:result['errors'].append(str(x)))
    a.goto(u)
    a.wait_for_selector('#eid')
    return a
def fetch(a,path,data=None):
    return a.evaluate("""async ([p,d])=>{
        const headers={'x-shift':'1','content-type':'application/json'}
        if(sessionStorage.klTeam)headers['x-workspace']=sessionStorage.klTeam
        const r=await fetch('/api/'+p,d?{headers,method:'POST',body:JSON.stringify(d)}:{headers})
        return [r.status,r.headers.get('content-type').includes('json')?await r.json():null]
    }""",[path,data])
def auth(a,name):
    a.click('#team')
    if name=='admin':a.click('#newTeam')
    a.fill('#access [name=team]','lab-east')
    a.fill('#access [name=name]',name)
    a.fill('#access [name=password]',pwds[name])
    a.click('#access .primary')
    expect(a.locator('#team')).to_contain_text(name,timeout=10000)
    a.wait_for_selector('#eid')
    assert fetch(a,'start')[1]['identity']['name']==name
def escape(a):a.keyboard.press('Escape')
def run():
    global a
    a=page()
    a.click('#cross')
    expect(a.locator('.mxRow')).to_have_count(4)
    a.fill('.chips input','101')
    a.press('.chips input','Enter')
    expect(a.locator('.mxRow')).to_have_count(5)
    snap(a,'compare-five')
    a.focus('.replayAll input')
    a.press('.replayAll input','Home')
    assert not a.locator('.crossLog').count()
    a.press('.replayAll input','End')
    a.locator('.mxRow>button').nth(1).click()
    expect(a.locator('#eid')).to_have_text('#117')
    a.click('#brief');a.click('#segment-impact')
    expect(a.locator('.entry:not(.headings)')).to_have_count(3)
    a.click('#presentShift');snap(a,'lead-screen')
    a.click('#presentShift');a.click('#brief-106')
    a.keyboard.press('Control+Shift+p')
    a.fill('#commandField','117')
    a.press('#commandField','Enter')
    expect(a.locator('#eid')).to_have_text('#117')
    a.click('#row-106')
    ok('compare, replay, jump, impact filter, presentation, commands')
    auth(a,'admin')
    a.click('#team')
    for name,role in [('desk-a','operator'),('lead-b','lead'),('viewer','viewer')]:
        a.fill('#addUser [name=name]',name)
        a.fill('#addUser [name=password]',pwds[name])
        a.select_option('#addUser [name=role]',role)
        a.click('#addUser .primary')
        a.wait_for_selector('.log:has-text("'+name+'")')
    snap(a,'team-admin')
    escape(a)
    admin=a
    ok('admin created three accounts')
    op=a=page()
    auth(op,'desk-a')
    assert fetch(op,'team/members')[0]==403
    assert fetch(op,'3/export/pdf')[0]==403
    assert fetch(op,'3/next',{})[0]==403
    op.click('#attach')
    op.fill('#proofForm [name=reference]','LAB-RECEIPT-71')
    op.fill('#proofForm [name=occurred]','2026-12-14T20:54')
    op.click('#proofForm .primary')
    op.wait_for_selector('dialog .log')
    snap(op,'proof-pending')
    assert fetch(op,'3/review',dict(submission=1,allowed=True,reviewer='lead-b'))[0]==403
    assert fetch(admin,'3/next',{})[0]==422
    ok('operator submitted, cannot review or export, handover pause')
    lead=a=page()
    auth(lead,'lead-b')
    assert fetch(lead,'3/export/pdf?private=true')[0]==403
    assert fetch(lead,'team/audit')[0]==403
    lead.click('#proofs')
    lead.check('.verdict [type=checkbox]')
    snap(lead,'proof-check')
    lead.click('#approve-1')
    lead.wait_for_selector('.log:has-text("Đã duyệt")')
    snap(lead,'proof-approved')
    escape(lead)
    trail=fetch(lead,'3/submissions')[1]
    assert trail[0]['author']=='desk-a' and trail[0]['reviewer']=='lead-b'
    info=fetch(lead,'3/items')[1]['info']
    assert info['verified']==1 and not info['submitted'] and not info['evidence_complete']
    assert not fetch(lead,'3/item?eid=106')[1]['facts'].get('ack')
    with lead.expect_download() as dl:
        lead.click('.nav-export')
        lead.click('#export-pdf')
    dl.value.save_as(e/'team-redacted.pdf')
    assert (e/'team-redacted.pdf').read_bytes().startswith(b'%PDF')
    escape(lead)
    ok('lead approval, original untouched, public PDF')
    a=page()
    assert not fetch(a,'3/submissions')[1]
    auth(a,'viewer')
    assert not a.locator('#decide').count()
    assert fetch(a,'3/submit',{})[0]==403
    assert fetch(a,'team/backup')[0]==403
    assert fetch(admin,'team/disable',dict(name='viewer'))[0]==200
    assert fetch(a,'start')[0]==401
    assert fetch(op,'team/password',dict(current=pwds['desk-a'],password=pwds['new']))[0]==200
    assert fetch(op,'start')[0]==401
    ok('separate demo, viewer denied, revocation and password change')
    a=admin
    admin.click('#team')
    admin.click('dialog .seg button:last-child')
    admin.wait_for_selector('.log:has-text("approved")')
    snap(admin,'team-audit')
    assert not result['errors']
    assert fetch(admin,'team/audit')[1]['records']
    assert fetch(admin,'team/role',dict(name='lead-b',role='viewer'))[0]==200
    assert fetch(lead,'start')[0]==401
    ok('audit log, limited export, role change revokes previous session')
with sync_playwright() as pw:
    b=browser(pw)
    try:run()
    except Exception:
        if 'a' in globals():snap(a,'failed-team')
        raise
    finally:
        b.close();pr.terminate();pr.wait()
        (e/('portable-team.json' if portable else 'team.json')).write_text(json.dumps(result,indent=2))
