const {strict:assert}=require('node:assert')
const {writeFileSync}=require('node:fs')
const {join}=require('node:path')
const {performance}=require('node:perf_hooks')
const {buildSync}=require('esbuild')
const code=buildSync({entryPoints:['slots23.ts'],bundle:true,platform:'node',write:false}).outputFiles[0].text
const mod={exports:{}}
new Function('module','exports',code)(mod,mod.exports)
const {project,advice}=mod.exports
const item=(i,owner,due)=>({id:String(i),title:'#'+i,owner,target:'',severity:'major',due:1000+due*60,rev:1})
const team={me:'a',people:['a','b','c'],now:1000,rows:['a','a','c','a','b','c'].map((owner,i)=>item(i,owner,[6,8,12,14,19,24][i])),total:6}
const original=JSON.stringify(team)
const decision=advice(team,5,30)
const errors=(data,moves=new Map())=>project(data,5,30,moves).filter(x=>x.late).length
assert.equal(errors(team),2)
assert.equal(errors(team,new Map([[decision.id,decision.person]])),0)
assert.equal(original,JSON.stringify(team))
assert.equal(advice({...team,total:2001},5,30),undefined)
assert.equal(advice({...team,rows:team.rows.map(x=>({...x,target:'b'}))},5,30),undefined)
assert.equal(errors({...team,rows:[item(0,'',25)]}),1)
assert.equal(project(team,5,15,new Map()).length,4)
// Exhaustive reference retained only in this test.
function brute(data,minutes,horizon){
 const baseline=project(data,minutes,horizon,new Map())
 const score=rows=>rows.reduce((s,x)=>s+(x.late?100000+Math.min(999,Math.max(0,x.end-x.limit)):0),0)
 let best=score(baseline)
 let answer
 for(const r of baseline){
   if(r.owner!==data.me||r.target)continue
   for(const p of data.people){
     if(p===data.me)continue
     const after=project(data,minutes,horizon,new Map([[r.id,p]]))
     const cost=score(after)
     if(cost>=best||after.some((v,i)=>v.late&&!baseline[i].late))continue
     best=cost;answer={id:r.id,person:p}
   }
 }
 return answer
}
let seed=2321
function random(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n}
for(let i=0;i<350;i++){
 const rows=Array.from({length:1+random(21)},(_,k)=>({...item(k,['a','b','a','c',''][random(5)],random(43)-4),target:random(8)===0?'b':''}))
 const data={...team,rows,total:rows.length}
 const duration=[3,5,8,10][random(4)],range=[15,30,60][random(3)]
 assert.deepEqual(advice(data,duration,range),brute(data,duration,range))
}
const proof={equivalence_checks:350,runtime:process.version,people:3,local:true,sample_risk:[2,0],measurements:[]}
for(const n of [6,300,2000]){
 const data={...team,total:n,rows:Array.from({length:n},(_,i)=>item(i,'a',(i%60)+1))}
 const durations=[]
 for(let i=0;i<15;i++){
   const t=performance.now()
   const table=project(data,5,60,new Map())
   const suggestion=advice(data,5,60)
   durations.push(performance.now()-t)
   assert.equal(table.length,n)
   if(n>300)assert.equal(suggestion,undefined)
 }
 durations.sort((a,b)=>a-b)
 proof.measurements.push({rows:n,advice_enabled:n<=300,median_ms:+durations[7].toFixed(2),max_ms:+durations[14].toFixed(2)})
}
writeFileSync(join(process.env.SR_EVIDENCE,'forecast23.json'),JSON.stringify(proof,null,2))
console.log(proof)
