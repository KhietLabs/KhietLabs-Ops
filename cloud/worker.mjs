// KhietLabs Ops 19. The signed catalog and secrets are configured by the publisher.
const encoder=new TextEncoder()
const bytes=s=>encoder.encode(s)
const hex=data=>Array.from(new Uint8Array(data),n=>n.toString(16).padStart(2,'0')).join('')
const digest=async value=>hex(await crypto.subtle.digest('SHA-256',bytes(value)))
const now=()=>Math.floor(Date.now()/1000)
const api='https://api-merchant.payos.vn/v2/payment-requests'
const url='https://pay.payos.vn/web/'
const ordered=o=>Object.fromEntries(Object.keys(o).sort().map(k=>[k,o[k]]))
const day=n=>new Date(n*1000).toISOString().slice(0,10)
const baseHeaders={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff'}
const json=(body,status=200)=>Response.json(body,{status,headers:baseHeaders})
const error=(msg,status=400)=>json({error:msg},status)
function check(ok,code){if(!ok)throw Error(code)}
function stringify(data){
  return Object.keys(data).sort().map(k=>{
    let v=data[k]
    if(Array.isArray(v))v=JSON.stringify(v.map(x=>x&&typeof x==='object'?ordered(x):x))
    if(v==null||v==='null'||v==='undefined')v=''
    return k+'='+v
  }).join('&')
}
async function merchant(env,method,order){
  const key=await crypto.subtle.importKey('raw',bytes(env.CHECKSUM_KEY),{name:'HMAC',hash:'SHA-256'},false,['sign','verify'])
  const headers={'x-api-key':env.API_KEY,'x-client-id':env.CLIENT_ID,'Content-Type':'application/json'}
  const args={method,headers,redirect:'manual',signal:AbortSignal.timeout(8000)}
  if(method==='POST'){
    const dest=env.RETURN_ORIGIN+'/'
    check(/^https:\/\/[a-z0-9.-]+\/$/.test(dest),'configuration')
    const fields={amount:order.amount,cancelUrl:dest,description:'K'+order.code,orderCode:order.code,returnUrl:dest}
    args.body=JSON.stringify({...fields,expiredAt:order.until_at,signature:hex(await crypto.subtle.sign('HMAC',key,bytes(stringify(fields))))})
  }
  const response=await fetch(api+(method==='GET'?'/'+order.code:''),args)
  if(!response.ok)throw Error('provider_unavailable')
  const {code,data,signature}=await response.json()
  check(code==='00'&&data,'provider_unavailable')
  check(/^[a-f0-9]{64}$/i.test(signature)&&await crypto.subtle.verify('HMAC',key,
    Uint8Array.from(signature.match(/../g),s=>parseInt(s,16)),bytes(stringify(data))),'signature')
  check(data.orderCode===order.code&&data.amount===order.amount,'order_mismatch')
  return data
}
function publicState(row){
  const view={order:row.code,status:row.state,amount:row.amount,seats:row.seats,days:row.days,until:row.until_at}
  if(row.state==='pending'&&row.until_at>now())view.checkout=url+row.link
  if(row.state==='paid')view.receipt=JSON.parse(row.receipt)
  return json(view)
}
const one=(env,device)=>env.DB.prepare('SELECT * FROM purchases WHERE device=?').bind(device).first()
const sql=(env,query,...args)=>env.DB.prepare(query).bind(...args)
async function hold(env,row,reason){
  await sql(env,"UPDATE purchases SET state='review',reason=? WHERE code=? AND state IN ('creating','pending')",reason,row.code).run()
}
async function order(env,device,policy,ip){
  const stamp=now()
  const slot=Math.floor(stamp/3600)
  const bucket=await digest(ip+'|'+slot+'|'+env.LIMIT_SALT)
  const throttle=await sql(env,'INSERT INTO limits(bucket,used,expires) VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET used=used+1 RETURNING used',bucket,stamp+7200).first()
  if(throttle.used>5)return error('limit',429)
  // A durable reservation precedes the only POST. Never retry uncertain creates.
  const code=10000000+crypto.getRandomValues(new Uint32Array(1))[0]%90000000
  const result=await sql(env,`INSERT OR IGNORE INTO purchases
    (device,code,campaign,created,until_at,amount,seats,days,state,next_poll,agreement)
    SELECT ?,?,?,?,?,?,?,?,'creating',?,'ops19-v1' WHERE
    (SELECT count(*) FROM purchases WHERE campaign=? AND created>=?)<?`,
    device,code,policy.id,stamp,stamp+3600,policy.amount,policy.seats,policy.days,stamp+60,
    policy.id,stamp-86400,policy.daily).run()
  let row=await one(env,device)
  if(!row)return error('capacity',429)
  if(result.meta.changes!==1)return publicState(row)
  try{
    const data=await merchant(env,'POST',row)
    check(data.status==='PENDING'&&data.currency==='VND'&&/^[0-9a-f]{32}$/.test(data.paymentLinkId)&&
      data.checkoutUrl===url+data.paymentLinkId,'link')
    await sql(env,"UPDATE purchases SET state='pending',link=?,next_poll=? WHERE code=? AND state='creating'",
      data.paymentLinkId,now()+8,code).run()
  }catch{
    // A lost POST goes to manual review. Do not guess the payment link or POST twice.
    await sql(env,"UPDATE purchases SET next_poll=? WHERE code=? AND state='creating'",now()+15,code).run()
  }
  return publicState(await one(env,device))
}
async function issue(env,row,data){
  const policy=JSON.parse(env.PROFILE).data
  const tx=data.transactions
  check(row.campaign===policy.id&&row.amount===policy.amount&&row.days===policy.days&&row.seats===policy.seats,'policy')
  check(data.status==='PAID'&&data.amountPaid===row.amount&&data.amountRemaining===0&&
    Array.isArray(tx)&&tx.length>0&&tx.length<=12&&tx.every(t=>Number.isSafeInteger(t.amount)&&t.amount>0&&typeof t.reference==='string'&&t.reference.trim())&&
    tx.reduce((a,t)=>a+t.amount,0)===row.amount,'amount')
  const refs=await Promise.all(tx.map(t=>digest(t.reference.trim())))
  check(new Set(refs).size===refs.length,'duplicate')
  const stamp=now()
  check(stamp>=row.created&&stamp<=policy.until+86400,'late')
  const payload=ordered({v:'kl-online-13',device:row.device,order:row.code,link:row.link,
    amount:row.amount,issued:stamp,expires:day(stamp+(row.days-1)*86400),seats:row.seats,
    campaign:row.campaign,serial:(await digest(row.device+'|'+row.link)).slice(0,32)})
  const secret=Uint8Array.from(atob(env.LICENSE_KEY),c=>c.charCodeAt(0))
  const key=await crypto.subtle.importKey('pkcs8',secret,{name:'Ed25519'},false,['sign'])
  const signature=hex(await crypto.subtle.sign('Ed25519',key,bytes(JSON.stringify(payload))))
  const doc=JSON.stringify({data:payload,signature})
  try{
    await env.DB.batch([
      ...refs.map(ref=>sql(env,'INSERT INTO transfer_refs(ref,code) VALUES(?,?)',ref,row.code)),
      sql(env,"UPDATE purchases SET state='paid',receipt=?,settled=?,reason=NULL WHERE code=? AND state='pending'",doc,stamp,row.code)
    ])
  }catch{
    await hold(env,row,'reference_check')
  }
}
async function poll(env,row){
  const stamp=now()
  if(!['pending','creating'].includes(row.state)||row.next_poll>stamp)return
  const claimed=await sql(env,"UPDATE purchases SET next_poll=?,attempts=attempts+1 WHERE code=? AND state=? AND next_poll<=?",stamp+30,row.code,row.state,stamp).run()
  if(!claimed.meta.changes)return
  try{
    const data=await merchant(env,'GET',row)
    if(row.state==='creating'){
      // An unknown link must be reviewed by the seller; never auto-attach by order code alone.
      return await hold(env,row,'confirm_link')
    }
    check(data.id===row.link,'link')
    if(data.status==='PAID')return await issue(env,row,data)
    check(data.amountPaid===0&&Array.isArray(data.transactions)&&data.transactions.length===0,'amount')
    if(['EXPIRED','CANCELLED'].includes(data.status)){
      await sql(env,"UPDATE purchases SET state='closed' WHERE code=? AND state='pending'",row.code).run()
    }else check(data.status==='PENDING'||data.status==='PROCESSING','status')
  }catch(e){
    if(['signature','order_mismatch','link','amount','policy','late','duplicate','status'].includes(e.message))
      await hold(env,row,e.message)
    else if((row.state==='creating'&&row.attempts>=2)||stamp>row.until_at+86400)await hold(env,row,'provider_check')
    else await sql(env,"UPDATE purchases SET next_poll=? WHERE code=? AND state IN ('pending','creating')",stamp+Math.min(300,30*(1+row.attempts)),row.code).run()
  }
}
async function scheduled(env){
  const due=await sql(env,"SELECT * FROM purchases WHERE state IN ('pending','creating') AND next_poll<=? ORDER BY next_poll LIMIT 6",now()).all()
  for(const row of due.results)await poll(env,row)
  await sql(env,'DELETE FROM limits WHERE expires<?',now()).run()
  await sql(env,'DELETE FROM helpdesk WHERE created<?',now()-90*86400).run()
}
async function help(req,env){
  const origin=new URL(req.url).origin
  if(req.headers.get('origin')!==origin||req.headers.get('content-type')!=='application/json'||
     !/^[1-9][0-9]{0,3}$/.test(req.headers.get('content-length')||'')||Number(req.headers.get('content-length'))>4400)return error('request')
  const data=await req.json()
  if(typeof data.code!=='string'||!/^[a-f0-9]{32}$/.test(data.code))return error('code')
  const hashed=await digest('support:'+data.code)
  const stamp=now()
  const bucket=await digest('help|'+(req.headers.get('CF-Connecting-IP')||'local')+'|'+Math.floor(stamp/3600)+'|'+env.LIMIT_SALT)
  const t=await sql(env,'INSERT INTO limits(bucket,used,expires) VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET used=used+1 RETURNING used',bucket,stamp+7200).first()
  if(t.used>50)return error('limit',429)
  if(data.message!==undefined){
    if(typeof data.message!=='string'||data.message.trim().length<8||data.message.length>800||/[\u0000-\u0008\u000b-\u001f\u007f-\u009f]/.test(data.message))return error('message')
    const create=await sql(env,'INSERT OR IGNORE INTO helpdesk(digest,created,message) SELECT ?,?,? WHERE (SELECT count(*) FROM helpdesk WHERE created>?)<150',hashed,stamp,data.message.trim(),stamp-86400).run()
    if(!create.meta.changes)return error('conflict',409)
  }
  const r=await sql(env,'SELECT created,answer,answered FROM helpdesk WHERE digest=?',hashed).first()
  return r?json(r):error('missing',404)
}
async function handle(req,env){
  const path=new URL(req.url).pathname
  const configured=!!(env.DB&&env.PROFILE&&env.LICENSE_KEY&&env.API_KEY&&env.CHECKSUM_KEY&&env.CLIENT_ID&&env.LIMIT_SALT&&env.RETURN_ORIGIN)
  const saleOpen=configured&&env.SALES==='public'&&JSON.parse(env.PROFILE).data.until>=now()+3600
  const trialOpen=configured&&env.SALES==='pilot'&&!!env.PILOT_DEVICE&&JSON.parse(env.PROFILE).data.until>=now()+3600
  if(req.method==='GET'&&path==='/wan24/ping'&&saleOpen){
    const nonce=new URL(req.url).searchParams.get('nonce')||''
    if(!/^[a-f0-9]{32}$/.test(nonce))return error('invalid',400)
    return json({service:'KhietLabs-WAN-24',nonce,edge:req.cf?.colo||'UNK'})
  }
  if(req.method==='GET'&&path==='/health')return json({service:'KhietLabs',configured,saleOpen,trialOpen})
  // The redirect is never evidence of payment. Do not render any query data.
  if(req.method==='GET'&&path==='/'&&new URL(req.url).searchParams.has('orderCode')){
    return new Response(`<!doctype html><html lang="vi"><meta charset="utf-8">
      <meta name="viewport" content="width=device-width,initial-scale=1">
      <title>Kiểm tra đơn · KhietLabs Ops</title>
      <style>*{box-sizing:border-box}body{background:#09131e;color:#edf6fa;font:17px/1.6 'Segoe UI',sans-serif;margin:0}
      main{max-width:620px;margin:12vh auto;padding:24px}strong{font-size:22px}em{font-style:normal;color:#67e1c9}
      h1{letter-spacing:-.035em;line-height:1.15;font-size:clamp(30px,6vw,46px)}p{color:#c0d1de}
      aside{margin-top:28px;border-left:3px solid #67e1c9;padding:12px 18px;background:#142433}</style>
      <main><strong>KhietLabs <em>Ops</em></strong><h1>Kiểm tra đơn trong ứng dụng</h1>
      <p>Quay lại KhietLabs trên máy đã tạo đơn. Nếu đã đóng ứng dụng, hãy mở lại MO-KHIETLABS.cmd trong cùng thư mục.</p>
      <p>Ứng dụng sẽ tự kích hoạt khi đối soát đủ tiền. Trang này không xác nhận giao dịch thành công.</p>
      <aside>Nếu ngân hàng đã trừ tiền, đừng chuyển lần nữa. Giữ mã đơn để được hỗ trợ.</aside></main></html>`,
      {headers:{...baseHeaders,'Content-Type':'text/html; charset=utf-8',
      'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"}})
  }
  if(req.method==='POST'&&path==='/help'&&configured)return help(req,env)
  if(req.method==='GET'&&env.ASSETS){
    if(path==='/support'||path==='/support.js'){
      const script=path.endsWith('.js')
      const f=await env.ASSETS.fetch(new URL(script?'/support.js':'/support.html',req.url).href)
      check(f.status===200,'help')
      return new Response(f.body,{headers:{...baseHeaders,'Content-Type':script?'text/javascript; charset=utf-8':'text/html; charset=utf-8',
        'Content-Security-Policy':"default-src 'none'; script-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}})
    }
    if((path==='/download'||path==='/setup')&&saleOpen){
      const setup=path==='/setup'
      const parts=await Promise.all([0,1].map(i=>env.ASSETS.fetch(new URL((setup?'/setup':'/bundle')+i+'.bin',req.url).href)))
      check(parts.every(p=>p.ok),'asset')
      const stream=new ReadableStream({async start(c){for(const p of parts){const reader=p.body.getReader()
        for(;;){const v=await reader.read();if(v.done)break;c.enqueue(v.value)}}c.close()}})
      return new Response(stream,{headers:{...baseHeaders,'Content-Type':setup?'application/octet-stream':'application/zip','Content-Disposition':setup?'attachment; filename="KhietLabs-Ops-20-Setup.exe"':'attachment; filename="KhietLabs-Ops-20-Windows.zip"'}})
    }
    if(path==='/policies'){
      const policyPage=await env.ASSETS.fetch(new URL('/policies.html',req.url).href)
      if(policyPage.status!==200)return error('unavailable',404)
      return new Response(policyPage.body,{headers:{...baseHeaders,'Content-Type':'text/html; charset=utf-8',
        'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"}})
    }
    const guides={"/ban-giao-ca-noc-zabbix":"noc24.html","/ban-giao-ca-soc-wazuh":"soc24.html","/kiem-tra-wan":"wan24.html"}
    if(saleOpen&&Object.hasOwn(guides,path)){
      const file=await env.ASSETS.fetch(new URL('/'+guides[path],req.url).href)
      check(file.status===200,'guide')
      const headers={...baseHeaders,'Content-Type':'text/html; charset=utf-8',
        'Content-Security-Policy':"default-src 'none'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
        'Permissions-Policy':'camera=(),microphone=(),geolocation=()'}
      if(path!=='/kiem-tra-wan')headers['Content-Security-Policy']=headers['Content-Security-Policy'].replace("connect-src 'self'", "connect-src 'none'")
      return new Response(file.body,{headers})
    }
    const catalog={
      '/guide24.js':'text/javascript; charset=utf-8',
      '/guide24.css':'text/css; charset=utf-8',
      '/trial23.js':'text/javascript; charset=utf-8',
      '/trial23.css':'text/css; charset=utf-8',
      '/forecast23.png':'image/png',
      '/sheet22.js':'text/javascript; charset=utf-8',
      '/review22.png':'image/png',
      '/store21.js':'text/javascript; charset=utf-8',
      '/board21.png':'image/png',
      '/offer21.png':'image/png',
      '/report21.png':'image/png',
      '/mark.svg':'image/svg+xml',
      '/inter-LICENSE.txt':'text/plain; charset=utf-8',
      '/inter-vietnamese.woff2':'font/woff2',
      '/inter-latin.woff2':'font/woff2',
      '/inter-latin-ext.woff2':'font/woff2',
      '/robots.txt':'text/plain; charset=utf-8',
      '/sitemap.xml':'application/xml; charset=utf-8'
    }
    if((saleOpen||path==='/mark.svg'||path==='/sheet22.js')&&Object.hasOwn(catalog,path)){
      const file=await env.ASSETS.fetch(new URL(path,req.url).href)
      check(file.status===200,'catalog')
      return new Response(file.body,{headers:{...baseHeaders,'Content-Type':catalog[path],
        'Cache-Control':path.endsWith('.png')||path.endsWith('.woff2')?'public, max-age=86400':'no-cache',
        'Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'; base-uri 'none'"}})
    }
    if(path==='/mau-ban-giao-ca'){
      const page=await env.ASSETS.fetch(new URL('/sheet22.html',req.url).href)
      check(page.status===200,'sheet')
      return new Response(page.body,{headers:{...baseHeaders,'Content-Type':'text/html; charset=utf-8',
        'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; img-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'; connect-src 'none'",
        'Permissions-Policy':'camera=(),microphone=(),geolocation=()'}})
    }
    if(path==='/'&&saleOpen){
      const file=await env.ASSETS.fetch(new URL('/index.html',req.url).href)
      check(file.status===200,'site')
      return new Response(file.body,{headers:{...baseHeaders,'Content-Type':'text/html; charset=utf-8',
        'Content-Security-Policy':"default-src 'none'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self'; font-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"}})
    }
    if(path==='/')return new Response('KhietLabs · Tạm ngừng nhận đơn mới. Đơn đã tạo vẫn được đối soát trong ứng dụng.',
      {status:503,headers:{...baseHeaders,'Content-Type':'text/plain; charset=utf-8'}})
  }
  if(req.method!=='POST'||!['/v1/create','/v1/status','/v1/ack'].includes(path))return error('unavailable',404)
  if(req.headers.has('origin')||req.headers.get('content-type')!=='application/json'||
     !/^[1-9][0-9]{0,3}$/.test(req.headers.get('content-length')||'')||Number(req.headers.get('content-length'))>768)return error('request')
  const body=await req.json()
  if(!/^[a-f0-9]{64}$/.test(body.key)||typeof body.key!=='string')return error('request')
  const device=await digest(body.key)
  let row=await one(env,device)
  if(path==='/v1/create'&&!row){
    if(!configured||env.SALES!=='public'&&!(env.SALES==='pilot'&&device===env.PILOT_DEVICE))return error('paused',403)
    const p=JSON.parse(env.PROFILE).data
    if(body.agreement!=='ops19-v1')return error('terms',409)
    if(body.campaign!==p.id||body.amount!==p.amount||p.from>now()||p.until<now()+3600)return error('changed',409)
    return order(env,device,p,req.headers.get('CF-Connecting-IP')||'local')
  }
  if(!row)return error('unknown',404)
  if(path==='/v1/ack'){
    if(row.state!=='paid'||body.order!==row.code)return error('not_paid',409)
    if(!row.acknowledged)await sql(env,"UPDATE purchases SET acknowledged=? WHERE code=? AND acknowledged IS NULL",now(),row.code).run()
    return json({acknowledged:true})
  }
  if(row.next_poll<=now()&&['pending','creating'].includes(row.state)){
    await poll(env,row)
    row=await one(env,device)
  }
  return publicState(row)
}
// Fixed-size, anonymous daily totals. No client beacon, device key, form contents or raw URL stored.
async function countPage(req,env){
  const {pathname:route,searchParams}=new URL(req.url)
  const pathname=route==='/setup'?'/download':route
  if(req.method!=='GET'||!['/','/mau-ban-giao-ca','/download'].includes(pathname)||
    searchParams.has('orderCode')||req.headers.get('X-KhietLabs-Check')==='22'||
    req.headers.get('Sec-Purpose')==='prefetch'||req.headers.get('Purpose')==='prefetch')return
  const d=Math.floor((now()+25200)/86400)
  const k=pathname==='/download'?'':searchParams.get('kenh')
  const values=[pathname==='/',pathname==='/mau-ban-giao-ca',pathname==='/download',
    k==='noc',k==='soc',k==='nhom',k==='gioi-thieu'].map(Number)
  const fields=['home','sheet','downloads','noc','soc','group_post','referral']
  const modify=fields.map(f=>f+'=CASE WHEN day=excluded.day THEN '+f+'+excluded.'+f+' ELSE excluded.'+f+' END')
  // A bounded write budget keeps this optional measurement below the commerce workload limit.
  await sql(env,'INSERT INTO reach22(slot,day,'+fields.join(',')+') VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(slot) DO UPDATE SET '+
    modify.join(',')+',day=excluded.day WHERE day<excluded.day OR (day=excluded.day AND home+sheet+downloads<12000)',d%31,d,...values).run()
}
export default {
  async fetch(req,env,ctx){
    let response
    try{response=await handle(req,env)}catch{return error('unavailable',503)}
    if(ctx&&response.status===200&&req.method==='GET')ctx.waitUntil(countPage(req,env).catch(()=>{}))
    return response
  },
  async scheduled(_event,env,ctx){ctx.waitUntil(scheduled(env))}
}
