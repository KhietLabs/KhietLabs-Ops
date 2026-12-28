// Start a local instance of the identical Worker. Configuration travels via stdin, never argv.
const {Miniflare, Response}=require('miniflare')
const {readFileSync}=require('node:fs')
const path=require('node:path')
const crypto=require('node:crypto')
const readline=require('node:readline')
const root=path.resolve(__dirname,'../cloud')
let mf,db,mode='pending',posts=0,events=0,settings
const state=new Map()
const encode=async (req)=>{
  let code=Number(new URL(req.url).pathname.split('/').at(-1))
  if(req.method==='POST'){
    const payload=await req.json()
    posts++
    code=payload.orderCode
    const expected=crypto.createHmac('sha256',settings.CHECKSUM_KEY).update(['amount','cancelUrl','description','orderCode','returnUrl'].map(k=>k+'='+payload[k]).join('&')).digest('hex')
    if(expected!==payload.signature||state.has(code))return new Response('{}',{status:400})
    state.set(code,{amount:payload.amount,id:crypto.randomBytes(16).toString('hex')})
    if(mode==='postfail')return new Response('{}',{status:503})
  }
  const item=state.get(code)
  if(!item)return new Response('{}',{status:404})
  const data={amount:item.amount,orderCode:code,status:'PENDING'}
  if(req.method==='POST')Object.assign(data,{currency:'VND',paymentLinkId:item.id,checkoutUrl:'https://pay.payos.vn/web/'+item.id})
  else{
    events++
    Object.assign(data,{id:item.id,amountPaid:0,amountRemaining:item.amount,transactions:[]})
    if(['paid','wrong','duplicate','partial','bad-signature','wrong-link'].includes(mode)){
      const paid=mode==='partial'?item.amount-1:item.amount
      Object.assign(data,{status:'PAID',amountPaid:paid,amountRemaining:item.amount-paid,
        transactions:[{amount:paid,reference:mode==='duplicate'?'ref-test':('ref-'+code)}]})
      if(mode==='wrong')data.amount+=1
      if(mode==='wrong-link')data.id='b'.repeat(32)
    }
    if(mode==='closed')data.status='CANCELLED'
  }
  const message=Object.keys(data).sort().map(k=>k+'='+(typeof data[k]==='string'?data[k]:JSON.stringify(data[k]))).join('&')
  const signature=mode==='bad-signature'?'0'.repeat(64):crypto.createHmac('sha256',settings.CHECKSUM_KEY).update(message).digest('hex')
  return Response.json({data,signature,code:'00'})
}
async function run(argv){
  if(!mf){
    settings=argv.env
    const opts={host:'127.0.0.1',port:argv.port,compatibilityDate:'2026-01-10',
      modules:true,scriptPath:path.join(root,'worker.mjs'),bindings:settings,
      d1Databases:{DB:'khietlabs13'},d1Persist:argv.storage,verbose:false}
    if(argv.mock)opts.outboundService=encode
    if(argv.mock&&argv.publicDir)opts.serviceBindings={ASSETS:async req=>{
      const file=new URL(req.url).pathname.slice(1)
      if(!['index.html','policies.html','support.html','support.js','bundle0.bin','bundle1.bin'].includes(file))return new Response(null,{status:404})
      return new Response(readFileSync(path.join(argv.publicDir,file)))
    }}
    mf=new Miniflare(opts)
    const ready=await mf.ready
    db=await mf.getD1Database('DB')
    for(const sql of readFileSync(path.join(root,'schema.sql'),'utf8').split(';'))if(sql.trim())await db.prepare(sql).run()
    return {ready:true,port:ready.port}
  }
  if(argv.op==='stop'){await mf.dispose();process.exit(0)}
  if(argv.op==='stats'){
    const rows=await db.prepare('SELECT code,state,amount,attempts,acknowledged IS NOT NULL AS ack FROM purchases ORDER BY created').all()
    return {rows:rows.results,posts,events}
  }
  if(argv.op==='tick'){
    if(settings.CLIENT_ID==='mock'){
      mode=argv.mode
      await db.prepare('UPDATE purchases SET next_poll=0').run()
    }
    await (await mf.getWorker()).scheduled()
    return {ok:true}
  }
  throw Error('command')
}
async function main(){
  for await (const line of readline.createInterface({input:process.stdin})){
    try{const result=await run(JSON.parse(line));console.log('KL13 '+JSON.stringify(result))}
    catch(e){console.log('KL13 '+JSON.stringify({failure:e.name,code:e.code||'runtime'}));process.exit(1)}
  }
  if(mf)await mf.dispose()
}
main().catch(()=>process.exit(1))
