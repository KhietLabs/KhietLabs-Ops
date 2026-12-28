// Offline asset exercise with dummy bindings only. No connection to a merchant.
const {unstable_dev}=require("wrangler")
const {readFileSync}=require("node:fs")
const path=require("node:path")
const readline=require("node:readline")
async function run(){
  const vars={SALES:'public',LICENSE_KEY:'mock',LIMIT_SALT:'mock',CHECKSUM_KEY:'mock',API_KEY:'mock',
    CLIENT_ID:'mock',PROFILE:readFileSync('../store.json','utf8'),RETURN_ORIGIN:'https://example.invalid'}
  if(!JSON.parse(vars.PROFILE).data.test)throw Error('test only')
  const app=await unstable_dev('worker.mjs',{ip:'127.0.0.1',port:0,config:'wrangler.jsonc',local:true,
    inspect:false,logLevel:'error',persist:false,vars,experimental:{disableExperimentalWarning:true,
    disableDevRegistry:true,forceLocal:true,liveReload:false,showInteractiveDevSession:false}})
  console.log('STORE '+app.port)
  for await(const line of readline.createInterface({input:process.stdin}))break
  await app.stop()
}
run().then(()=>process.exit(0)).catch(e=>{console.error(e.name);process.exit(1)})
