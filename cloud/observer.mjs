// No merchant keys or customer data. Verify a synthetic purchase over the public HTTPS path.
const enc=new TextEncoder()
const bytes=s=>enc.encode(s)
const hex=b=>Array.from(new Uint8Array(b),x=>x.toString(16).padStart(2,'0')).join('')
const unhex=s=>Uint8Array.from(s.match(/../g),x=>parseInt(x,16))
const digest=async s=>hex(await crypto.subtle.digest('SHA-256',bytes(s)))
function check(b){if(!b)throw Error('invalid')}
async function run(env,kind,slot){
  const ts=Date.now()
  const r=await env.DB.prepare("INSERT OR IGNORE INTO samples(slot,kind,started,stage) VALUES(?,?,?,'start')").bind(slot,kind,ts).run()
  if(!r.meta.changes)return {duplicate:true}
  let stage='health',ok=0,live=0,colo='-',count=0
  try{
    const opts=()=>({redirect:'manual',signal:AbortSignal.timeout(9500)})
    try{
      const checkLive=await fetch(env.LIVE+'/health',opts())
      const v=await checkLive.json()
      live=Number(checkLive.status===200&&v.service==='KhietLabs'&&v.configured===true)
    }catch{}
    stage='reserve'
    const token=hex(crypto.getRandomValues(new Uint8Array(32)))
    async function send(route,args={}){
      const resp=await fetch(env.SHOP+'/v1/'+route,{...opts(),method:'POST',headers:{'Content-Type':'application/json','x-probe':env.PROBE},
        body:JSON.stringify({key:token,campaign:env.CAMPAIGN,amount:2000,...args})})
      colo=resp.headers.get('cf-ray')?.split('-').pop()?.slice(0,4)||'-'
      if(resp.status!==200){stage+='_'+resp.status;throw Error('remote')}
      count++
      return resp.json()
    }
    const a=await send('create')
    check(a.status==='pending'&&a.amount===2000&&a.days===3&&a.seats===2)
    stage='dedup'
    const b=await send('create')
    check(b.order===a.order)
    stage='settle'
    const paid=await send('status')
    check(paid.order===a.order&&paid.status==='paid')
    stage='signature'
    const {data,signature}=paid.receipt
    const pk=await crypto.subtle.importKey('raw',unhex(env.VERIFY),{name:'Ed25519'},false,['verify'])
    check(await crypto.subtle.verify('Ed25519',pk,unhex(signature),bytes(JSON.stringify(data))))
    stage='binding'
    check(data.device===await digest(token)&&data.order===a.order&&data.campaign===env.CAMPAIGN&&data.amount===2000&&data.seats===2)
    check(data.expires===new Date((data.issued+2*86400)*1000).toISOString().slice(0,10))
    stage='ack'
    check((await send('ack',{order:a.order})).acknowledged===true)
    stage='replay'
    check((await send('status')).receipt.signature===signature)
    ok=1;stage='ok'
  }catch{}
  const ms=Date.now()-ts
  await env.DB.prepare('UPDATE samples SET stage=?,synthetic=?,live=?,elapsed=?,colo=?,calls=? WHERE slot=? AND kind=?').bind(stage,ok,live,ms,colo,count,slot,kind).run()
  return {stage,ok,live,ms,colo,count}
}
const privacy={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
  'X-Robots-Tag':'noindex, nofollow','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"}
async function phone(req,env,path){
  const fail=(status=404)=>new Response(null,{status,headers:privacy})
  const reply=data=>Response.json(data,{headers:privacy})
  if(req.method==='GET'&&(path==='/mobile'||path==='/mobile.js')){
    const html=path==='/mobile'
    return new Response(html?phoneHTML:phoneJS,{headers:{...privacy,'Content-Type':html?'text/html; charset=utf-8':'text/javascript; charset=utf-8'}})
  }
  const pass=req.headers.get('x-phone')||''
  if(req.method!=='POST'||!/^[a-f0-9]{48}$/.test(pass)||!env.PROBE)return fail()
  const ts=Date.now()
  const ticket=await env.DB.prepare('SELECT expires FROM phone_access WHERE id=1 AND digest=? AND expires>?').bind(await digest(pass),ts).first()
  if(!ticket)return fail()
  const slot=Math.floor(ts/1800000)
  if(path==='/mobile/summary'){
    const now=Math.floor(ts/300000)
    const {results}=await env.DB.prepare("SELECT slot,started,live,synthetic,elapsed FROM samples WHERE kind='schedule' AND slot BETWEEN ? AND ? ORDER BY slot DESC LIMIT 289").bind(now-288,now).all()
    const end=results[0]?.slot===now?now:now-1
    return reply({results:results.slice(0,288),end,slot,ts,until:ticket.expires,verify:env.VERIFY,campaign:env.CAMPAIGN})
  }
  const op=path.slice(8)
  if(!['create','status','ack'].includes(op))return fail()
  const token=req.headers.get('x-device')||''
  const requested=Number(req.headers.get('x-window'))
  if(!/^[a-f0-9]{64}$/.test(token)||![slot,slot-1].includes(requested))return fail(400)
  const hash=await digest(token)
  const windowID=await digest('qa|'+pass+'|'+requested)
  if(op==='create'&&requested===slot)
    await env.DB.prepare('INSERT OR IGNORE INTO phone_checks(slot,device) VALUES(?,?)').bind(windowID,hash).run()
  const gate=await env.DB.prepare('UPDATE phone_checks SET requests=requests+1 WHERE slot=? AND device=? AND requests<20').bind(windowID,hash).run()
  if(!gate.meta.changes)return fail(429)
  const body={key:token,campaign:env.CAMPAIGN,amount:2000}
  if(op==='ack'){
    body.order=Number(req.headers.get('x-order'))
    if(!Number.isSafeInteger(body.order)||body.order<=0)return fail(400)
  }
  const result=await fetch(env.SHOP+'/v1/'+op,{method:'POST',headers:{'content-type':'application/json','x-probe':env.PROBE},
    body:JSON.stringify(body),signal:AbortSignal.timeout(12000),redirect:'manual'})
  if(!result.ok)return fail(503)
  const out=await result.json()
  if(out.checkout)return fail(502)
  if(op==='ack'&&out.acknowledged)await env.DB.prepare('UPDATE phone_checks SET confirmed=1 WHERE slot=? AND device=?').bind(windowID,hash).run()
  return reply(out)
}
export default {
  async fetch(req,env){
    const route=new URL(req.url).pathname
    if(route.startsWith('/mobile')){
      try{return await phone(req,env,route)}catch{return new Response(null,{status:503,headers:privacy})}
    }
    if(!env.PROBE||req.headers.get('x-probe')!==env.PROBE)return new Response(null,{status:404})
    const path=new URL(req.url).pathname
    if(req.method==='POST'&&['/qa/v1/create','/qa/v1/status','/qa/v1/ack'].includes(path)){
      const size=Number(req.headers.get('content-length'))
      if(!size||size>768||req.headers.get('content-type')!=='application/json')return new Response(null,{status:400})
      const body=await req.arrayBuffer()
      return fetch(env.SHOP+path.slice(3),{method:'POST',body,headers:{'content-type':'application/json','x-probe':env.PROBE},
        signal:AbortSignal.timeout(12000),redirect:'manual'})
    }
    if(req.method!=='POST'||path!=='/check')return new Response(null,{status:404})
    return Response.json(await run(env,'manual',Math.floor(Date.now()/60000)))
  },
  async scheduled(event,env,ctx){
    if(env.PROBE&&env.VERIFY)ctx.waitUntil(run(env,'schedule',Math.floor(event.scheduledTime/300000)))
  }
}
