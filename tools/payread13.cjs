// Probe the real payOS GET response with the production Worker verifier. No creation path.
const {Miniflare}=require('miniflare')
const {readFileSync}=require('node:fs')
const {resolve}=require('node:path')
async function main(){
  const bindings=JSON.parse(readFileSync(0,'utf8'))
  const source=readFileSync(resolve(__dirname,'../cloud/worker.mjs'),'utf8').split('export default {')[0]
  const script=source+`
  export default {async fetch(req,env){
    try{
      const row=JSON.parse(env.EXPECTED)
      const data=await merchant(env,'GET',row)
      check(data.status==='PAID'&&data.id===row.link&&data.amountPaid===row.amount&&data.amountRemaining===0,'total')
      check(data.transactions.length===1&&data.transactions[0].amount===row.amount,'transaction')
      return json({checked:true,status:data.status,order:data.orderCode,amount:data.amountPaid,verified:true})
    }catch(e){return json({checked:false,reason:['total','signature','provider_unavailable','order_mismatch','transaction'].includes(e.message)?e.message:e.name})}
  }}`
  const mf=new Miniflare({host:'127.0.0.1',modules:true,script,bindings,compatibilityDate:'2026-01-10'})
  try{
    const r=await mf.dispatchFetch('http://localhost/check')
    console.log(JSON.stringify(await r.json()))
  }finally{await mf.dispose()}
}
main().catch(()=>{console.log('{"checked":false,"reason":"engine"}');process.exitCode=1})
