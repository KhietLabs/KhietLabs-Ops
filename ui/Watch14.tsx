import React,{useState,useEffect,useRef} from 'react'
import {api,Any} from './types'
import {Dialog} from './Forms'
import {ArrowUpRight,ArrowLeft,CalendarClock,CheckCheck,Clock3,Download,History,Plus,RefreshCw,Search,ShieldCheck,UserCheck,Radio} from 'lucide-react'
import './watch14.css'

type T=(vi:string,en:string)=>string
const source:Any={github:'GitHub',cloudflare:'Cloudflare',local:'KhietLabs'}
const levels:Any={critical:'P1',major:'P2',minor:'P3',none:'P4'}
function fmt(n:number){return new Date((n+25200)*1000).toISOString().replace(/^(\d+)-(\d+)-(\d+)T(\d+:\d+).*/,'$3/$2 · $4')}
function minutes(row:Any,now:number){return Math.ceil((row.due-now)/60)}
export default function Watch({t,me,blocked,go}:{t:T,me:Any,blocked:boolean,go:(s:string)=>void}){
 const [data,put]=useState<Any>({rows:[],feeds:[],people:[],now:0}),[key,pick]=useState(''),[tab,view]=useState('live'),[query,set]=useState(''),[trail,log]=useState<Any[]>([])
 const [job,start]=useState(''),[error,fail]=useState(''),[busy,lock]=useState(false),[mobile,expand]=useState(false)
 const [auto,toggle]=useState(false),[feedback,say]=useState(''),[snapshot,freeze]=useState<Any>({})
 const latest=useRef(0)
 const writable=me.role!=='viewer'&&!blocked,lead=['lead','admin'].includes(me.role)
 const labels:Any={confirm:t('Đã xem báo cáo','Acknowledge escalation'),open:t('Ghi sự cố','Report incident'),claim:t('Nhận xử lý','Take ownership'),offer:t('Giao ca','Offer handoff'),accept:t('Xác nhận nhận ca','Accept handoff'),note:t('Ghi tiến độ','Add progress'),escalate:t('Báo trưởng ca','Escalate'),cancel:t('Rút bàn giao','Withdraw'),close:t('Kết thúc','Close'),reopen:t('Mở lại','Reopen'),takeover:t('Tiếp quản','Take over'),source:t('Nguồn cập nhật','Source update'),detected:t('Ghi nhận','Detected')}
 const state:Any={active:t('Đang xử lý','In progress'),new:t('Chưa nhận','Unassigned'),escalated:t('Chờ trưởng ca','Escalated'),archive:t('Đã phục hồi tại nguồn','Recovered upstream'),closed:t('Đã kết thúc','Closed'),investigating:t('Đang điều tra','Investigating'),identified:t('Đã tìm nguyên nhân','Identified'),monitoring:t('Theo dõi','Monitoring'),resolved:t('Đã khắc phục','Resolved'),postmortem:t('Sau sự cố','Postmortem'),local:t('Ghi tại đơn vị','Local report')}
 function warn(e:unknown){
   const k=(e as Error).message
   const m:Any={conflict:t('Dữ liệu đã thay đổi. Đọc bản mới và thử lại.','Updated by another user. Review and retry.'),watch_cooldown:t('Lần cập nhật kế tiếp cách lần trước ít nhất một phút.','Wait one minute between syncs.'),watch_owner:t('Kiểm tra lại người phụ trách.','Review ownership.'),watch_note:t('Cần ghi chú từ bốn ký tự.','Enter at least four characters.'),analysis_busy:t('Nguồn đang được cập nhật.','Sync already running.')}
   fail(m[k]||t('Chưa thực hiện được. Kiểm tra dữ liệu hoặc quyền truy cập.','Check your input or permissions.'))
 }
 async function load(sync=false){
   if(sync){lock(true);fail('');say('')}
   const seq=++latest.current
   try{const r=await api(sync?'watch/sync':'watch',sync?{}:undefined)
     if(latest.current===seq){put(r);if(sync)say(t('Đã kiểm tra nguồn lúc ','Checked at ')+fmt(r.now))}
   }catch(e){warn(e)}finally{if(sync)lock(false)}
 }
 useEffect(()=>{load()},[])
 useEffect(()=>{if(busy||job)return
  const tm=setInterval(()=>{if(!document.hidden)load(auto&&writable&&Date.now()/1000-Math.max(0,...data.feeds.map((f:Any)=>f.attempt))>=300)},20000)
  return ()=>clearInterval(tm)
 },[auto,busy,job,writable,data.feeds])
 const list:Any[]=data.rows
 const live=list.filter(x=>x.due),history=list.filter(x=>!x.due)
 const urgent=live.filter(x=>x.late||x.stage==='escalated'||x.orphan||x.absent)
 const mine=live.filter(x=>x.owner===me.name||x.target===me.name)
 const groups:Any={live,urgent,mine,history}
 const rows:Any[]=groups[tab].filter((x:Any)=>[x.id,x.title,x.source,x.owner,x.target,x.note,...x.services].join(' ').toLowerCase().includes(query.toLowerCase().trim()))
 const r=rows.find(x=>x.id===key)||rows[0],own=r?.owner===me.name
 const failures=data.feeds.filter((x:Any)=>x.error||data.now-x.success>900)
 useEffect(()=>{let ok=true;log([]);if(r)api('watch/trail?id='+encodeURIComponent(r.id)).then(v=>{if(ok)log(v)}).catch(warn);return()=>{ok=false}},[r?.id,r?.rev])
 function open(action:string){freeze(r||{});fail('');say('');start(action)}
 async function submit(e:React.FormEvent<HTMLFormElement>){
   e.preventDefault()
   const form=Object.fromEntries(new FormData(e.currentTarget))
   lock(true);fail('')
   try{
     const out=await api('watch/action',{action:job,...(job==='open'?{}:{id:snapshot.id,rev:snapshot.rev}),...form,minutes:Number(form.minutes||15)})
     say(labels[job]+' · '+t('Đã lưu','Saved'))
     start('');set('');view(job==='close'?'history':'live');pick(out.id);expand(true);await load()
   }catch(e){warn(e);if((e as Error).message==='conflict'){start('');await load()}}finally{lock(false)}
 }
 function download(){
   const lines=[t('Bàn giao ca trực','Shift handoff')+' · '+fmt(data.now)+' ICT',...live.map(x=>[levels[x.severity],source[x.source],x.title,x.id,
      state[x.stage],x.owner||'—',x.target?'→ '+x.target+' ('+t('chưa nhận','pending')+')':'',fmt(x.due)+' ICT',x.note||'—',x.url].filter(Boolean).join(' | '))]
   const href=URL.createObjectURL(new Blob([lines.join('\r\n')],{type:'text/plain;charset=utf-8'}))
   const a=document.createElement('a');a.href=href;a.download='KhietLabs-'+data.now+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(href),5000)
 }
 const action=(s:string,main=false)=><button key={s} data-op={s} className={main?'wmain':''} onClick={()=>open(s)}>{labels[s]}</button>
 const tabs=[['live',t('Đang mở','Open')],['urgent',t('Ưu tiên','Urgent')],['mine',t('Của tôi','Mine')],['history',t('Lịch sử','History')]]
 const overdue=(x:Any)=>x.late?t('Trễ ','Late ')+Math.max(1,-minutes(x,data.now))+'m':minutes(x,data.now)+'m'
 return <section className="watch14" id="watch14">
  <header><div><small><Radio/> {t('PHÒNG TRỰC','OPERATIONS')} <i/> ICT · UTC+7</small><h1>{t('Sự cố cần theo dõi','Incident watch')}</h1></div>
   <div>{lead&&<button disabled={!live.length||blocked||data.truncated} onClick={download} title={t('Chứa ghi chú nội bộ','Includes internal notes')}><Download/>{t('Xuất bàn giao','Export handoff')}</button>}
   {writable&&<button className="wmain" id="open14" onClick={()=>open('open')}><Plus/>{labels.open}</button>}</div></header>
  <div className="feed14"><b>{t('Trạng thái dịch vụ','Service status')}</b>
   {['github','cloudflare'].map(s=>{const f=data.feeds.find((x:Any)=>x.source===s)
    return <span key={s} className={!f?'':failures.includes(f)?'old':'fresh'}><i/>{source[s]} <small>{!f?t('Chưa kết nối','Not connected'):f.error?t('Lỗi nguồn','Feed error'):fmt(f.success)}</small></span>})}
   {writable&&<><label><input type="checkbox" checked={auto} onChange={e=>toggle(e.target.checked)}/>{t('5 phút khi mở','5 min while open')}</label><button id="sync14" disabled={busy} onClick={()=>load(true)}><RefreshCw/>{busy?t('Đang tải','Syncing'):t('Đồng bộ','Sync')}</button></>}
  </div>
  {failures.length>0&&<p role="alert">{t('Dữ liệu nguồn cũ hoặc gián đoạn. Kiểm tra trước khi kết luận.','Stale or failed feeds. Verify before deciding.')}</p>}
  {data.truncated&&<p role="alert">{t('Chỉ hiển thị 1.000 mục.','Showing 1,000 entries only.')}</p>}
  {!job&&error&&<p role="alert">{error}</p>}{feedback&&<div className="saved14" role="status">{feedback}</div>}
  <div className={'panels14 '+(mobile&&r?'detail14':'')}>
   <article><div className="tabs14">{tabs.map(([k,title])=><button key={k} data-tab={k} aria-pressed={tab===k} onClick={()=>{view(k);pick('');expand(false)}}>{title} <b>{groups[k].length}</b></button>)}</div>
   <label className="find14"><Search/><input type="search" aria-label={t('Tìm sự cố','Find incident')} value={query} onChange={e=>set(e.target.value)} placeholder={t('Dịch vụ, trạm, người nhận…','Service, site or owner…')}/></label>
   <div className="queue14">{rows.map(x=><button key={x.id} aria-current={r?.id===x.id} className="incident14" onClick={()=>{pick(x.id);expand(true)}}>
    <span><b className={'sev14 '+x.severity}>{levels[x.severity]}</b> {source[x.source]} <em className={x.late?'late':''}>{x.due?<><Clock3/>{overdue(x)}</>:fmt(x.updated)}</em></span>
    <strong>{x.title}</strong><small>{x.target?x.owner+' → '+x.target:x.owner||state[x.stage]}{(x.orphan||x.absent)?' · '+t('Vắng người xử lý','Owner disabled'):''}</small>
   </button>)}</div>
   {!rows.length&&<div className="quiet14">{t('Không có mục trong bộ lọc này.','No entries in this view.')}</div>}</article>
   <article className="focus14">{r?<><button className="back14" onClick={()=>expand(false)}><ArrowLeft/>{t('Danh sách','List')}</button>
   <div className="status14"><b className={'sev14 '+r.severity}>{levels[r.severity]}</b> {state[r.stage]} <span>{source[r.source]}</span></div>
   <h2>{r.title}</h2><div className="meta14">{r.services.join(' · ')||state[r.status]} · {fmt(r.start)} ICT</div>
   {r.url&&<div className="source14"><span>{state[r.status]} · {t('Ảnh hưởng nội bộ cần xác minh','Check local impact')}</span><a target="_blank" rel="noreferrer" href={r.url}>{t('Mở nguồn','Source')}<ArrowUpRight/></a></div>}
   <div className="owner14"><div><small><UserCheck/>{t('Phụ trách','Owner')}</small><b>{r.owner||'—'}</b></div><div><small><CalendarClock/>{t('Kiểm tra tiếp','Next check')}</small><b className={r.late?'late':''}>{r.due?fmt(r.due):'—'}</b></div></div>
   {r.absent&&<p role="alert">{t('Tài khoản nhận đã bị vô hiệu hóa. Hãy rút bàn giao.','Recipient disabled. Withdraw the handoff.')}</p>}{r.target&&<p>{t('Đang chờ ','Waiting for ')}<strong>{r.target}</strong>{t(' xác nhận. Người giao vẫn chịu trách nhiệm.',' to accept. Ownership stays with sender.')}</p>}
   {writable&&<div className="actions14">{lead&&r.stage==='escalated'&&action('confirm')}{!r.due?lead&&action('reopen'):!r.owner?action('claim',true):own?<>{action('note',true)}{r.target?action('cancel'):action('offer')}{r.stage!=='escalated'&&action('escalate')}{!r.target&&action('close')}</>:r.target===me.name?action('accept',true):lead&&action('takeover')}</div>}
   <h3><History/>{t('Nhật ký xử lý','Activity')}</h3>
   <ol>{trail.map((a,i)=><li key={i}><div><b>{labels[a.action]||a.action}</b> · {Object.hasOwn(source,a.actor)?source[a.actor]:a.actor}<time>{fmt(a.at)}</time></div>{a.note&&<span>{Object.hasOwn(state,a.note)?state[a.note]:a.note}</span>}</li>)}</ol>
   </>:<div className="start14"><ShieldCheck/><h2>{!list.length?t('Bắt đầu ca trực','Start a shift'):t('Chọn sự cố để xem','Select an incident')}</h2>
   <p>{t('Đồng bộ sự cố công khai của GitHub và Cloudflare hoặc ghi sự cố tại đơn vị. Không gửi nhật ký nội bộ ra ngoài.','Sync public incidents or record a local issue. No internal logs are sent.')}</p><button onClick={()=>go('home')}>{t('Đến tổng quan vận hành','Operations overview')}<ArrowUpRight/></button></div>}</article></div>
  {job&&<Dialog close={()=>{if(!busy)start('')}} title={labels[job]}><form className="form14" onSubmit={submit}>
   {job==='open'?<><label>{t('Sự cố','Incident')}<input name="title" required minLength={4} maxLength={150}/></label><label>{t('Trạm hoặc dịch vụ','Site or service')}<input name="site" required maxLength={44}/></label>
   <label>{t('Hạn kiểm tra đầu tiên','First check')}<select name="severity">{Object.entries(levels).map(([k,v],i)=><option key={k} value={k}>{String(v)} · {[5,15,30,60][i]} min</option>)}</select></label></>:<strong>{snapshot.title}</strong>}
   {job==='offer'&&<label>{t('Người nhận','Recipient')}<select name="target" required defaultValue=""><option value="" disabled>—</option>{data.people.filter((v:string)=>v!==me.name).map((v:string)=><option key={v}>{v}</option>)}</select></label>}
   {job==='note'&&<label>{t('Kiểm tra sau','Next check')}<select name="minutes" defaultValue="15">{[5,15,30,60,120].map(v=><option value={v} key={v}>{v} min</option>)}</select></label>}
   {job==='escalate'&&<p>{t('Đưa vào danh sách Ưu tiên trong ứng dụng, hạn tối đa 5 phút. Không gửi tin nhắn ngoài.','Moves to Urgent with a 5 min limit. No external notification.')}</p>}
   {!['claim','accept','cancel'].includes(job)&&<label>{job==='close'?t('Bằng chứng kết thúc hoặc mã ticket','Closure evidence or ticket'):t('Ghi chú và việc tiếp theo','Notes and next action')}<textarea name="note" required minLength={4} maxLength={420}/></label>}
   {error&&<p role="alert">{error}</p>}<button disabled={busy} className="primary" id="save14"><CheckCheck/>{labels[job]}</button>
  </form></Dialog>}
 </section>
}
