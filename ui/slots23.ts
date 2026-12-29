export type Job={id:string,site:string,title:string,owner:string,target:string,severity:string,src:string,due:number,rev:number}
export type Snap={now:number,people:string[],me:string,rows:Job[],total:number}
const rank:Record<string,number>={critical:1,major:2,minor:3,none:4}
export const level=(r:Job)=>'P'+(rank[r.severity]||4)
export function project(data:Snap,minutes:number,horizon:number,moves:Map<string,string>){
 const busy=new Map(data.people.map(n=>[n,0]))
 const rows=data.rows.filter(r=>r.due<=data.now+horizon*60).sort((a,b)=>a.due-b.due||(rank[a.severity]||4)-(rank[b.severity]||4)||a.id.localeCompare(b.id))
 return rows.map(r=>{
   const proposed=moves.get(r.id)??r.owner,free=busy.get(proposed)
   const limit=(r.due-data.now)/60,begin=free??0,end=begin+minutes
   if(free!==undefined)busy.set(proposed,end)
   return {...r,proposed,begin,end,limit,missing:free===undefined,late:free===undefined||end>limit}
 })
}
export function advice(data:Snap,minutes:number,horizon:number){
 const baseline=project(data,minutes,horizon,new Map())
 if(data.total>data.rows.length||baseline.length>300)return undefined
 // A move only advances later checks of the sender and delays later checks of
 // the recipient. Accumulate those suffix costs once, in deadline order.
 if(!data.people.includes(data.me))return undefined
 const score=(end:number,limit:number)=>end>limit?100000+Math.min(999,end-limit):0
 const until=new Map(data.people.map(p=>[p,0]))
 const delayed=new Map(data.people.map(p=>[p,0]))
 const unsafe=new Set<string>()
 for(const r of baseline)if(!r.missing)until.set(r.owner,r.end)
 let earlier=0,best=0
 let answer:{id:string,person:string}|undefined
 for(let i=baseline.length-1;i>=0;i--){
   const r=baseline[i]
   if(r.missing)continue
   until.set(r.owner,r.begin)
   const before=score(r.end,r.limit)
   if(r.owner!==data.me){
     const after=score(r.end+minutes,r.limit)
     if(!before&&after)unsafe.add(r.owner)
     delayed.set(r.owner,delayed.get(r.owner)!+after-before)
     continue
   }
   // Reverse iteration preserves the first winner on identical costs.
   if(!r.target)for(let j=data.people.length-1;j>=0;j--){
     const person=data.people[j]
     if(person===data.me||unsafe.has(person))continue
     const next=score(until.get(person)!+minutes,r.limit)
     if(!before&&next)continue
     const change=earlier+delayed.get(person)!+next-before
     if(change< -1e-7&&change<=best+1e-7){
       best=change
       answer={id:r.id,person}
     }
   }
   earlier+=score(r.begin,r.limit)-before
 }
 return answer
}
