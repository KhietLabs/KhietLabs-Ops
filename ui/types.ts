export type Any=Record<string,any>
export type Shift={id:number;name:string;family:string;parent?:number;created:string}
export type Row={id:string;gaps?:string[];transfer?:string[];alias:string;status:string;reasons:string[];needs:string[];proof:string[];ticket:string;owner:string;due:string;saved:boolean;decision?:Any;delta?:Any;facts:Any;ticket_count:number}
export type Detail=Row&{connections:Any[];submissions:Any[];group_history:Any[];series:Any[];peers:string[];split:boolean;draft?:Any; tickets:Any[];event:Any;decision:Any;history:Any[];revision:number;issues:Any[]}
export type Page={info:Shift&Any;items:Row[];count:number;start:number}
export type Terms=Record<string,string[]>
export function auth():Record<string,string>{
 return sessionStorage.klTeam?{'x-workspace':sessionStorage.klTeam}:{}
}
export function switchSpace(token=''){
 if(token)sessionStorage.klTeam=token
 else sessionStorage.removeItem('klTeam')
 localStorage.removeItem('sid')
 location.replace(location.pathname+'?space='+Date.now())
}
export async function download(url:string,filename:string){
 const r=await fetch(url,{headers:auth()})
 if(!r.ok){if(r.status===401)switchSpace();throw Error('download')}
 const href=URL.createObjectURL(await r.blob())
 const a=document.createElement('a');a.href=href;a.download=filename;a.click()
 setTimeout(()=>URL.revokeObjectURL(href),20000)
}
export async function api(path:string,body?:Any,signal?:AbortSignal){
 const r=await fetch('/api/'+path,body?{signal,method:'POST',headers:{'content-type':'application/json','x-shift':'1',...auth()},body:JSON.stringify(body)}:{signal,headers:auth()})
 if(r.status===401&&sessionStorage.klTeam){switchSpace();throw Error('session_expired')}
 const data=await r.json()
 if(data?.error==='central_readonly')throw Error(document.documentElement.lang==='en'?'Read only. Check connection and central policy.':'Chỉ đọc. Kiểm tra kết nối và chính sách trung tâm.')
 if(data?.error==='mfa_policy')throw Error(document.documentElement.lang==='en'?'Enable MFA under Team first.':'Bật xác thực hai bước trong Nhóm trước khi thao tác.')
 if(!r.ok) throw Error(data.error||'request')
 return data
}
export function clock(s?:string,full=false){
 if(!s)return '—'
 const d=new Date(new Date(s).getTime()+7*3600000).toISOString()
 return (full?d.slice(8,10)+'/'+d.slice(5,7)+'/'+d.slice(0,4)+' ':'')+d.slice(11,16)
}
export function inputTime(s:string,delta=0){return new Date(new Date(s).getTime()+7*3600000+delta*60000).toISOString().slice(0,16)}
export function keyOf(r:Row){return r.reasons[0] || r.needs[0] || r.proof[0] || 'clear'}
export const ict=(s:string)=>s+':00+07:00'
export const title=(s:Shift,en:boolean)=>s.family==='security'?s.name:s.family==='connector'?'Zabbix × Jira':s.family==='noc'&&s.name!=='noc'?s.name:s.family==='noc'?(en?'NOC · Afternoon':'NOC · Ca chiều'):s.family==='soc'?(en?'SOC · Sign-in':'SOC · Đăng nhập'):s.family==='base'?'NOC · P0':s.name
export const readPart=(f:File|null)=>new Promise<string|null>((ok,no)=>{
 if(!f||!f.name){ok(null);return}
 if(f.size>16777216||!f.size){no(Error('file_size'));return}
 const r=new FileReader();r.onload=()=>ok(String(r.result).split(',')[1]);r.onerror=()=>no(Error('read'));r.readAsDataURL(f)
})
export const ix=(reasons:string[],n:number)=>reasons[n]||'verify'
