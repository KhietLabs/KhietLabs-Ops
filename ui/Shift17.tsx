import React,{useEffect,useRef,useState} from 'react'
import {Activity,AlarmClock,ArrowLeft,ArrowRight,Check,ChevronRight,Clock3,Layers3,Radio,Users,WifiOff} from 'lucide-react'
import {api,Any} from './types'
import {Dialog} from './Forms'
import './shift17.css'
type T=(a:string,b:string)=>string
const digits=(x:number)=>x.toLocaleString('vi-VN')
const clock=(v:number)=>new Date((v+25200)*1000).toISOString().slice(11,19)
function elapsed(s:number,t:T){
 const n=Math.abs(Math.floor(s))
 if(n<60)return n+'s'
 if(n<3600)return Math.floor(n/60)+t(' phút',' min')+(n%60?' '+n%60+'s':'')
 if(n<86400)return Math.floor(n/3600)+'h '+Math.floor(n%3600/60)+'m'
 return Math.floor(n/86400)+t(' ngày','d')+' '+Math.floor(n%86400/3600)+'h'
}
export function Pulse({t,onChange,online,shared}:{t:T,onChange:()=>void,online:(b:boolean)=>void,shared:boolean}){
 const last=useRef(-1),callback=useRef(onChange)
 callback.current=onChange
 const [report,show]=useState<Any|null>(null),[lost,down]=useState(false)
 useEffect(()=>{
   let active=true,reading=false
   async function ping(){
     if(document.hidden||reading)return
     reading=true
     const abort=new AbortController()
     const timeout=setTimeout(()=>abort.abort(),6000)
     try{
       const r=await api('watch/presence',undefined,abort.signal)
       if(!active)return
       if(last.current!==-1&&last.current!==r.revision)callback.current()
       last.current=r.revision
       show(r);down(false);online(true)
     }catch{if(active){down(true);online(false);last.current=-2}}
     finally{clearTimeout(timeout);reading=false}
   }
   ping()
   const timer=setInterval(ping,3000)
   document.addEventListener('visibilitychange',ping)
   return()=>{active=false;clearInterval(timer);document.removeEventListener('visibilitychange',ping)}
 },[])
 return <span id="pulse17" className={lost?'lost17':''} title={report?.users.join(', ')}>{lost?<WifiOff/>:<Users/>}
 {lost?t('Mất kết nối','Disconnected'):report?report.users.length+t(' đang trực',' on shift')+(shared?' · mTLS':''):t('Đang kết nối','Connecting')}</span>
}
export function Summary17({t,m,risk,filter,groups}:{t:T,m:Any,risk:string,filter:(s:string)=>void,groups:()=>void}){
 if(!m)return null
 return <div className="summaryBar17">
  {[[t('P1 đang mở','P1 open'),'critical',m.p1],[t('Quá hạn nhận','Unclaimed past SLA'),'breach',m.breached],[t('Đã nhận trễ','Claimed late'),'late',m.lateClaim],[t('Trễ nguồn ≥ 1 phút','Lag ≥ 1 min'),'delayed',m.delayed]].map(([label,k,n],i)=>
   <button type="button" data-risk={k} key={k} onClick={()=>filter(risk===k?'':k)} aria-pressed={risk===k} className={n>0&&i<2?'urgent17':''}>
    {[<Activity/>,<AlarmClock/>,<Check/>,<Radio/>][i]}<span>{label}</span><b>{digits(n)}</b></button>)}
   <button id="groups17" onClick={groups}><Layers3/><span>{t('Nhóm liên quan','Related groups')}</span><b>{digits(m.clusters)}</b><ChevronRight/></button>
 </div>
}
export function Timeline17({r,t,now,select}:{r:Any,t:T,now:number,select:(s:string)=>void}){
 const s=r.sla
 const [seconds,tick]=useState(0)
 useEffect(()=>{
   tick(0)
   if(!s||s.ack||s.state==='inactive')return
   const started=performance.now()
   const interval=setInterval(()=>tick(Math.floor((performance.now()-started)/1000)),1000)
   return()=>clearInterval(interval)
 },[now,r.id,s?.ack,s?.state])
 if(!s||s.state==='inactive')return null
 const at=now+seconds
 const state=s.state==='waiting'&&at>=s.deadline?'breach':s.state
 const late=['breach','late'].includes(state)
 const states:Any={waiting:t('Còn lại','Remaining'),breach:t('Quá hạn nhận','Unclaimed past SLA'),met:t('Nhận đúng hạn','Claimed on time'),late:t('Nhận trễ','Claimed late')}
 const target=s.deadline
 const d=target-(s.ack||at)
 const left=Math.min(s.seen,s.origin),end=Math.max(target,s.ack||at,s.seen,left+1)
 const pos=(n:number)=>Math.min(100,Math.max(0,(n-left)/(end-left)*100))+'%'
 return <div className="timing17">
  <div className={'clock17 '+(late?'breach17':'')} data-sla={state}>
   {r.policy18&&<small>{r.policy18.customer} · SLA v{r.policy18.revision}</small>}
   <div className="clockHead17"><strong><Clock3/>{t('SLA tiếp nhận','Response SLA')} · {(target-left)/60} {t('phút','min')}</strong>
    <b>{states[state]}{!s.ack||late?' · '+elapsed(d,t):''}</b></div>
   <div className="line17" aria-hidden="true"><span style={{width:pos(Math.min(s.ack||at,target))}}/><em style={{left:pos(s.seen)}}/><i style={{left:pos(target)}}/>{late&&<div style={{left:pos(target)}}/>}</div>
   <div className="ticks17">{[[t('Phát sinh','Source'),s.origin],[t('Vào hàng đợi','In queue'),s.seen],[t('Hạn nhận','Deadline'),s.deadline],[t('Đã nhận','Claimed'),s.ack]].map(([label,v])=><div key={label}><small>{label}</small><strong>{v?clock(v):'—'}</strong></div>)}</div>
   {(s.skew>0||s.lag>=60)&&<small className="lag17">{s.skew?t('Đồng hồ nguồn đi trước ','Source clock ahead by ')+elapsed(s.skew,t):t('Dữ liệu đến sau ','Ingestion delay ')+elapsed(s.lag,t)}{s.seen>s.deadline&&t(' · Đã trễ trước khi tiếp nhận',' · Already overdue on arrival')}</small>}
  </div>
  {r.group&&<button id="related17" onClick={()=>select(r.group.cluster)}><Layers3/>{digits(r.group.n)} {t('cảnh báo cùng nhóm','related alerts')}<ChevronRight/></button>}
 </div>
}
export function Groups17({t,close,select,can}:{t:T,close:()=>void,select:(s:string)=>void,can:boolean}){
 const [batch,set]=useState<Any>({rows:[],page:1,total:0}),[loading,wait]=useState(true),[draft,edit]=useState<Any|null>(null),[err,fail]=useState('')
 const reason:Any={title:t('Cùng tiêu đề','Same title'),trigger:t('Cùng trigger Zabbix','Same Zabbix trigger'),rule:t('Cùng thiết bị và quy tắc','Same device and rule')}
 async function load(page:number){
   wait(true)
   try{set(await api('watch/clusters?page='+page))}
   catch{fail(t('Không đọc được danh sách.','Unable to load groups.'))}finally{wait(false)}
 }
 useEffect(()=>{load(1)},[])
 async function submit(e:React.FormEvent<HTMLFormElement>){
   e.preventDefault()
   if(loading||!draft)return
   const note=new FormData(e.currentTarget).get('note')
   wait(true)
   try{await api('watch/group-claim',{cluster:draft.cluster,rev:draft.rev,count:draft.n,note});select(draft.cluster)}
   catch{edit(null);fail(t('Nhóm đã thay đổi hoặc chưa đủ quyền. Kiểm tra lại.','Group changed or access denied. Review the records.'));await load(batch.page)}
   finally{wait(false)}
 }
 return <Dialog title={t('Nhóm cảnh báo liên quan','Related alert groups')} close={()=>{if(!loading)close()}}>
   <div className="groupList17">
    {err&&<p role="alert">{err}</p>}
    {draft?<form className="form14" onSubmit={submit}>
     <strong>{draft.site} · {draft.title}</strong>
     <p>{t('Bạn sẽ phụ trách ','You will own ')}{draft.n}{t(' cảnh báo. Mỗi hồ sơ vẫn được theo dõi riêng.',' alerts. Each record keeps its own follow-up.')}</p>
     <label>{t('Lý do nhận cả nhóm','Reason for claiming together')}<textarea required minLength={4} maxLength={300} name="note"/></label>
     <div><button type="button" onClick={()=>edit(null)} disabled={loading}>{t('Quay lại','Back')}</button> <button className="wmain" id="take17" disabled={loading}>{t('Xác nhận nhận nhóm','Confirm group claim')}</button></div></form>
    :<><p>{t('Cùng trạm, cách nhau tối đa 10 phút. Cần kiểm tra nguyên nhân trước khi xử lý chung.','Same site within 10 minutes. Verify the cause before acting together.')}</p>
    {batch.rows.map((x:Any)=><div className="bundle17" key={x.cluster}>
     <button disabled={loading} className="goto17" onClick={()=>select(x.cluster)}><b>{x.n}</b><span><strong>{x.title}</strong><small>{x.site} · {reason[x.reason]} · {clock(x.first)}–{clock(x.last)} ICT</small></span><ChevronRight/></button>
     {can&&x.rev&&<button disabled={loading} className="accept17" onClick={()=>{fail('');edit(x)}}>{t('Nhận nhóm','Claim all')}</button>}</div>)}
     {!loading&&!batch.total&&<small>{t('Chưa có nhóm phù hợp.','No matching alerts.')}</small>}
     <div className="paging17"><span>{digits(batch.total)} {t('nhóm','groups')} · {t('Trang','Page')} {batch.page}</span>
      <button aria-label={t('Trước','Previous')} disabled={loading||batch.page===1} onClick={()=>load(batch.page-1)}><ArrowLeft/></button>
      <button aria-label={t('Sau','Next')} disabled={loading||batch.page*20>=batch.total} onClick={()=>load(batch.page+1)}><ArrowRight/></button>
     </div></>}
   </div>
 </Dialog>
}
export function Report17({t,close,visit}:{t:T,close:()=>void,visit:(s:string)=>void}){
 const [customer,filter]=useState('')
 const [days,choose]=useState(1),[data,set]=useState<Any>(),[error,fail]=useState(false)
 useEffect(()=>{
   const abort=new AbortController()
   set(undefined);fail(false)
   api('watch/performance?days='+days+'&customer='+encodeURIComponent(customer),undefined,abort.signal).then(x=>{if(!abort.signal.aborted)set(x)}).catch(()=>{if(!abort.signal.aborted)fail(true)})
   return()=>abort.abort()
 },[days,customer])
 const m=data?.total
 const pct=(x:Any)=>x.rate==null?'—':x.rate.toLocaleString(t('vi-VN','en-US'))+'%'
 const duration=(v:number|null)=>v===null?'—':elapsed(v,t)
 return <Dialog title={t('Hiệu suất tiếp nhận','First response performance')} close={close}>
  <div className="groupList17 report17">
   <div className="ranges17">{[1,7,30].map(n=><button key={n} data-days={n} aria-pressed={n===days} onClick={()=>choose(n)}>{n===1?t('24 giờ','24 hours'):n+t(' ngày',' days')}</button>)}
   {data&&<small>{clock(data.now)} ICT</small>}</div>
   {data&&data.customers?.length>0&&<label className="scope18">{t('Khách hàng','Customer')} <select value={customer} onChange={e=>filter(e.target.value)}><option value="">{t('Tất cả','All')}</option><option value="*">{t('Mặc định','Default')}</option>{data.customers.map((c:string)=><option key={c} value={c}>{c}</option>)}</select></label>}
   {error?<p role="alert">{t('Không tải được báo cáo.','Could not load report.')}</p>:!m?<p role="status">…</p>:<>
    <div className="ratio17" data-period={data.days}>
      <div><strong>{pct(m)}</strong><b>{t('đúng hạn','on time')}</b></div>
      <div><b>{digits(m.total)} {t('hồ sơ','records')}</b><small>{digits(m.waiting)} {t('còn thời gian nhận','still within SLA')}</small></div>
    </div>
    <div className="bar17" aria-hidden="true">{['met','late','breach','waiting'].map(k=><i key={k} className={k} style={{flexGrow:m[k]}}/>)}</div>
    <div className="legend17">{[['met',t('Đúng hạn','On time')],['late',t('Nhận trễ','Late')],['breach',t('Quá hạn nhận','Overdue')],['waiting',t('Còn hạn','Within SLA')]].map(([k,name])=><span key={k}><i className={k}/>{name} <b>{digits(m[k])}</b></span>)}</div>
    <div className="lagGrid17">
      <span>{t('P95 từ phát sinh','P95 from source')}<strong>{duration(m.duration95)}</strong></span>
      <span>{t('P95 từ khi vào hàng','P95 from arrival')}<strong>{duration(m.queue95)}</strong></span>
      <span>{t('Đã trễ khi vào hàng','Overdue on arrival')}<strong>{digits(m.arrival)}</strong></span>
    </div>
    <div className="rank17"><b>{t('Theo trạm','By site')}</b><span>{t('Hồ sơ','Records')}</span><span>{t('Vi phạm','Missed')}</span><span>{t('Đạt SLA','On time')}</span></div>
    {data.sites.map((x:Any)=><button type="button" className="rank17" key={x.site} disabled={!x.site} onClick={()=>visit(x.site)} title={t('Xem việc đang mở tại trạm','Open current queue for site')}>
      <strong>{x.site||t('Chung','General')}{!!x.site&&<ChevronRight/>}</strong><span>{digits(x.total)}</span><span>{digits(x.late+x.breach)}</span><b>{pct(x)}</b></button>)}
    <small>{t('Tính theo lúc vào hàng, gồm cả hồ sơ đã đóng. Tỷ lệ đúng hạn tính trên các việc đã nhận hoặc quá hạn. P95 chỉ tính việc đã nhận.','Based on queue arrival, including closed records. Rate covers claimed or overdue records. P95 covers claims only.')}</small>
    {data.excluded>0&&<small>{t('Loại khỏi báo cáo vì thiếu mốc nhận và không còn chờ nhận · ','Excluded without an applicable claim · ')}{digits(data.excluded)}</small>}
   </>}
  </div>
 </Dialog>
}
