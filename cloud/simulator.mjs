// Test-only adapter. No real credentials, no real checkout links, no production license authority.
async function simulator(endpoint,args){
  const post=args.method==='POST'
  const body=post?JSON.parse(args.body):null
  const code=post?body.orderCode:Number(endpoint.split('/').at(-1))
  const id=(await digest('synthetic|'+code)).slice(0,32)
  const data={amount:2000,orderCode:code}
  const key=await crypto.subtle.importKey('raw',bytes('fixture-only'),{name:'HMAC',hash:'SHA-256'},false,['sign'])
  const mac=async fields=>hex(await crypto.subtle.sign('HMAC',key,bytes(stringify(fields))))
  if(post){
    const {amount,cancelUrl,description,orderCode,returnUrl}=body
    check(body.signature===await mac({amount,cancelUrl,description,orderCode,returnUrl}),'signature')
    Object.assign(data,{currency:'VND',paymentLinkId:id,checkoutUrl:url+id,status:'PENDING'})
  }else Object.assign(data,{id,status:'PAID',amountPaid:2000,amountRemaining:0,transactions:[{amount:2000,reference:'fixture-'+code}]})
  return Response.json({code:'00',data,signature:await mac(data)})
}
export default {
  async fetch(req,env){
    if(req.method!=='POST'||!env.PROBE||req.headers.get('x-probe')!==env.PROBE)return new Response(null,{status:404})
    try{
      const result=await handle(req,{DB:env.DB,PROFILE:env.PROFILE,SALES:'public',LIMIT_SALT:env.PROBE,
        CLIENT_ID:'fixture',API_KEY:'fixture',CHECKSUM_KEY:'fixture-only',LICENSE_KEY:env.LICENSE_KEY,RETURN_ORIGIN:'https://example.invalid'})
      const out=await result.json()
      if(out.checkout)delete out.checkout
      return json(out,result.status)
    }catch{return error('failed',503)}
  }
}
