"""Run the worker against an in-process binding stub and validate its SQL locally."""
import subprocess,sqlite3,json,io,contextlib
from retail20 import PROJECT,E
from reach22 import report,guidance
def main():
    js="""
import worker from './cloud/worker.mjs'
const calls=[]
const env={PROFILE:JSON.stringify({data:{until:4000000000}}),LICENSE_KEY:true,API_KEY:true,CHECKSUM_KEY:true,CLIENT_ID:true,
LIMIT_SALT:true,RETURN_ORIGIN:true,SALES:'public',ASSETS:{fetch:async url=>new Response('asset')},
DB:{prepare:sql=>({bind:(...args)=>({run:async()=>calls.push([sql,args])})})}}
const jobs=[]
async function request(path,headers={}){
 const r=await worker.fetch(new Request('https://example.invalid'+path,{headers}),env,{waitUntil:p=>jobs.push(p)})
 await r.text()
 return r.status
}
for(const p of ['/','/?kenh=nhom','/mau-ban-giao-ca?kenh=soc','/?kenh=noc','/download','/setup','/?kenh=gioi-thieu','/?kenh=ignore-private','/health','/?orderCode=42','/support','/mark.svg']){
 if(await request(p)!==200)throw Error('test '+p)
}
await request('/',{'X-KhietLabs-Check':'22'})
await request('/',{'sec-purpose':'prefetch'})
if(await request('/setup1.bin')===200||await request('/bundle0.bin')===200||await request('/sheet22.html')===200)throw Error('direct file')
env.DB.prepare=()=>{throw Error('disabled')}
if(await request('/')!==200)throw Error('counter should be optional')
await Promise.all(jobs)
console.log(JSON.stringify(calls))
"""
    calls=json.loads(subprocess.check_output(['node.exe','--input-type=module','-e',js],cwd=PROJECT))
    assert len(calls)==8 and 'ignore-private' not in str(calls)
    db=sqlite3.connect(':memory:')
    db.row_factory=sqlite3.Row
    db.executescript((PROJECT/'cloud/schema.sql').read_text())
    db.executescript((PROJECT/'cloud/metrics22.sql').read_text())
    for sql,params in calls:db.execute(sql,params)
    one=lambda:dict(db.execute('select * from reach22').fetchone())
    a=one()
    assert (a['home'],a['sheet'],a['downloads'])==(5,1,2) and all(a[k]==1 for k in ('soc','noc','group_post','referral'))
    with contextlib.redirect_stdout(io.StringIO()):
        results=report(lambda sql,args:[dict(r) for r in db.execute(sql,args)],'sample')
        assert all(r['home']==5 and r['started']==0 for r in results)
    assert 'ZIP' in guidance(results[0])
    assert '15 phút' in guidance({**results[0],'paid':1})
    empty=dict(home=0,sheet=0,downloads=0,started=0,paid=0,active=0)
    assert 'phân phối' in guidance(empty)
    assert 'trạng thái đơn' in guidance({**empty,'started':1})
    assert 'Windows' in guidance({**empty,'sheet':1})
    assert 'phản hồi' in guidance({**empty,'started':1,'paid':1,'active':1})
    sql,args=calls[0]
    db.execute('update reach22 set home=11998')
    db.execute(sql,args)
    assert one()['home']==11998
    db.execute(sql,[args[0],args[1]+31,*args[2:]])
    assert one()['home']==1 and one()['sheet']==0 and one()['downloads']==0
    db.close()
    (E/'metrics23.json').write_text(json.dumps(dict(local=True,ok=True,private_data_stored=False,request_count=8,
       bounded_daily=12000,slots=31,counter_failure_nonblocking=True),indent=2))
    print('Worker and SQLite OK')
if __name__=='__main__':main()
