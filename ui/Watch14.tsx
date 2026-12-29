import React,{useState,useEffect,useRef} from 'react'
import {Runway23} from './Runway23'
import {ChartGantt,ListChecks,SlidersHorizontal} from 'lucide-react'
import {api,Any} from './types'
import {Dialog} from './Forms'
import {ArrowUpRight,ArrowLeft,CalendarClock,CheckCheck,Clock3,Download,History,Plus,RefreshCw,Search,ShieldCheck,UserCheck,Radio,ChevronLeft,ChevronRight,FileInput,Network} from 'lucide-react'
import Import15 from './Import15'
import Brief21 from './Brief21'
import Links16 from './Links16'
import {Pulse,Summary17,Timeline17,Groups17,Report17} from './Shift17'
import './watch14.css'
import './desk15.css'

type T=(vi:string,en:string)=>string
const source:Any={github:'GitHub',cloudflare:'Cloudflare',local:'KhietLabs',auth:'SOC',zabbix:'Zabbix',wazuh:'Wazuh'}
const levels:Any={critical:'P1',major:'P2',minor:'P3',none:'P4'}
function fmt(n:number){return new Date((n+25200)*1000).toISOString().replace(/^(\d+)-(\d+)-(\d+)T(\d+:\d+).*/,'$3/$2 · $4')}
function minutes(row:Any,now:number){return Math.ceil((row.due-now)/60)}
export default function Watch({t,me,blocked,go}:{t:T,me:Any,blocked:boolean,go:(s:string)=>void}){
 const [sitesOpen,showSites]=useState(false),[feedOpen,showFeeds]=useState(false)
 const [toolsOpen,setToolsOpen]=useState(false)
 const [simulate,setSim]=useState(false),[closeout,startReview]=useState(false)
 const [brief,showBrief]=useState(false)
 const [report,showReport]=useState(false)
 const [groups,showGroups]=useState(false),[connected,online]=useState(true)
 const deferred=useRef(false)
 const defaults={cluster:'',risk:'',tab:'live',query:'',site:'',severity:'',source:'',order:'due',page:1}
 const [filter,change]=useState(defaults),[key,pick]=useState(''),[query,set]=useState('')
 const [data,put]=useState<Any>({rows:[],sites:[],counts:{},open:0,late:0,feeds:[],people:[],now:0,page:1,size:40,total:0})
 const [trail,log]=useState<Any[]>([]),[more,showMore]=useState(false),[historyBusy,reading]=useState(false)
 const [job,start]=useState(''),[error,fail]=useState(''),[busy,lock]=useState(false),[mobile,expand]=useState(false)
 const [auto,toggle]=useState(false),[feedback,say]=useState(''),[snapshot,freeze]=useState<Any>({})
 const [importing,showImport]=useState(false),[exporting,showExport]=useState(false),[loading,fetching]=useState(false)
 const latest=useRef(0),journal=useRef(0),search=useRef<HTMLInputElement>(null),queue=useRef<HTMLDivElement>(null),focus=useRef<HTMLElement>(null)
 const tab=filter.tab,rows:Any[]=data.rows,r=rows.find(x=>x.id===key)||rows[0],own=r?.owner===me.name
 const filtered=!!(filter.cluster||filter.risk||filter.query||filter.site||filter.source||filter.severity)
 const writable=me.role!=='viewer'&&!blocked&&connected,lead=['lead','admin'].includes(me.role)
 const labels:Any={import:t('Nhập tại trạm','Site import'),recovered:t('Nguồn báo phục hồi','Upstream recovery'),confirm:t('Đã xem báo cáo','Acknowledge escalation'),open:t('Ghi sự cố','Report incident'),claim:t('Nhận xử lý','Take ownership'),offer:t('Giao ca','Offer handoff'),accept:t('Xác nhận nhận ca','Accept handoff'),note:t('Ghi tiến độ','Add progress'),escalate:t('Báo trưởng ca','Escalate'),cancel:t('Rút bàn giao','Withdraw'),close:t('Kết thúc','Close'),reopen:t('Mở lại','Reopen'),takeover:t('Tiếp quản','Take over'),source:t('Nguồn cập nhật','Source update'),detected:t('Ghi nhận','Detected')}
 const state:Any={active:t('Đang xử lý','In progress'),new:t('Chưa nhận','Unassigned'),escalated:t('Chờ trưởng ca','Escalated'),archive:t('Đã phục hồi tại nguồn','Recovered upstream'),closed:t('Đã kết thúc','Closed'),investigating:t('Đang điều tra','Investigating'),identified:t('Đã tìm nguyên nhân','Identified'),monitoring:t('Theo dõi','Monitoring'),resolved:t('Đã khắc phục','Resolved'),postmortem:t('Sau sự cố','Postmortem'),local:t('Ghi tại đơn vị','Local report')}
 function warn(e:unknown){
   const k=(e as Error).message
   const m:Any={search_terms:t('Tối đa 10 từ khóa.','Up to ten search terms.'),conflict:t('Dữ liệu đã thay đổi. Đọc bản mới và thử lại.','Updated by another user. Review and retry.'),watch_cooldown:t('Lần cập nhật kế tiếp cách lần trước ít nhất một phút.','Wait one minute between syncs.'),watch_owner:t('Kiểm tra lại người phụ trách.','Review ownership.'),watch_note:t('Cần ghi chú từ bốn ký tự.','Enter at least four characters.'),analysis_busy:t('Nguồn đang được cập nhật.','Sync already running.')}
   fail(m[k]||t('Chưa thực hiện được. Kiểm tra dữ liệu hoặc quyền truy cập.','Check your input or permissions.'))
 }
 async function load(f=filter,locate='',sync=false,background=false){
   if(sync){lock(true);fail('');say('')}
   const seq=++latest.current
   if(!background)fetching(true)
   try{
     if(sync)await api('watch/sync?compact=true',{})
     const result=await api('watch/query',{...f,locate})
     if(latest.current!==seq)return
     put(result)
     if(result.page!==f.page)change({...f,page:result.page})
     if(locate)pick(locate)
     if(sync)say(t('Đã kiểm tra nguồn lúc ','Checked at ')+fmt(result.now))
     if(!background)requestAnimationFrame(()=>{
       if(locate)queue.current?.querySelector<HTMLElement>('[aria-current=true]')?.scrollIntoView({block:'nearest'})
       else if(queue.current)queue.current.scrollTop=0
     })
   }catch(e){if(latest.current===seq)warn(e)}
   finally{if(latest.current===seq)fetching(false);if(sync)lock(false)}
 }
 function openGroup(cluster:string){
   showGroups(false);update({cluster,tab:'live'},'',true)
 }
 function changed(){
   if(job||busy||loading||groups||importing||exporting||query!==filter.query){deferred.current=true;return}
   load(filter,'',false,true)
 }
 useEffect(()=>{
   if(deferred.current&&!busy&&!job&&!loading&&!groups&&!importing&&!exporting&&query===filter.query){
     deferred.current=false;load(filter,'',false,true)
   }
 },[job,busy,loading,groups,importing,exporting,query,filter])
 function update(delta:Partial<typeof defaults>,locate='',reset=false){
   const f={...(reset?defaults:filter),page:1,...delta}
   change(f);set(f.query);fail('');say('');pick(locate);expand(!!locate);load(f,locate)
 }
 useEffect(()=>{if(!feedback)return;const timer=setTimeout(()=>say(''),4200);return()=>clearTimeout(timer)},[feedback])
 useEffect(()=>{load();return()=>{latest.current++;journal.current++}},[])
 useEffect(()=>{
   if(query===filter.query)return
   const timer=setTimeout(()=>update({query}),240)
   return()=>clearTimeout(timer)
 },[query,filter])
 useEffect(()=>{
   if(busy||job||importing||exporting||loading||sitesOpen)return
   function tick(){
     if(!document.hidden)load(filter,'',!me.shared&&auto&&writable&&Date.now()/1000-Math.max(0,...data.feeds.map((f:Any)=>f.attempt))>=300,true)
   }
   const tm=setInterval(tick,20000)
   document.addEventListener('visibilitychange',tick)
   return()=>{clearInterval(tm);document.removeEventListener('visibilitychange',tick)}
 },[auto,busy,job,writable,data.feeds,filter,importing,exporting,loading,sitesOpen])
 useEffect(()=>{
   function hotkey(e:KeyboardEvent){
     if(document.querySelector('.paidPlan23,.flow23')||document.querySelector('dialog[open]')||busy||loading||e.altKey||e.ctrlKey||e.metaKey)return
     if((e.target as HTMLElement)?.matches('input,textarea,select,[contenteditable=true]'))return
     if(e.key==='/'){e.preventDefault();expand(false);requestAnimationFrame(()=>search.current?.focus())}
     if((e.key==='j'||e.key==='k')&&r){
       const x=rows[rows.indexOf(r)+(e.key==='j'?1:-1)]
       if(x){pick(x.id);requestAnimationFrame(()=>queue.current?.querySelector('[aria-current=true]')?.scrollIntoView({block:'nearest'}))}
     }
     if(e.key==='Escape')expand(false)
   }
   window.addEventListener('keydown',hotkey)
   return()=>window.removeEventListener('keydown',hotkey)
 },[rows,r,busy,loading])
 const failures=data.feeds.filter((x:Any)=>x.error||data.now-x.success>900)
 async function readTrail(before=0){
   const seq=++journal.current
   if(!before){log([]);showMore(false)}
   if(!r){reading(false);return}
   reading(true)
   try{
     const result=await api('watch/history?id='+encodeURIComponent(r.id)+'&before='+before)
     if(seq===journal.current){log(old=>before?[...old,...result.rows]:result.rows);showMore(result.more)}
   }catch(e){if(seq===journal.current)warn(e)}
   finally{if(seq===journal.current)reading(false)}
 }
 useEffect(()=>{readTrail()},[r?.id,r?.rev])
 useEffect(()=>{if(focus.current)focus.current.scrollTop=0},[r?.id])
 useEffect(()=>{if(mobile&&r&&window.matchMedia('(max-width:850px)').matches)document.querySelector('.office9')?.scrollTo(0,0)},[mobile,r?.id])
 function open(action:string){freeze(r||{});fail('');say('');start(action)}
 async function submit(e:React.FormEvent<HTMLFormElement>){
   e.preventDefault()
   if(busy)return
   const form=Object.fromEntries(new FormData(e.currentTarget))
   lock(true);fail('')
   try{
     const out=await api('watch/action',{action:job,...(job==='open'?{}:{id:snapshot.id,rev:snapshot.rev}),...form,minutes:Number(form.minutes||15)})
     start('')
     const keep=job!=='open'&&job!=='close'&&job!=='reopen'&&!filter.query
     update(keep?{tab:'live'}:{tab:job==='close'?'history':'live'},out.id,!keep)
     say(labels[job]+' · '+t('Đã lưu','Saved'))
   }catch(e){warn(e);if((e as Error).message==='conflict'){start('');await load()}}finally{lock(false)}
 }
 async function download(){
   lock(true);fail('')
   try{
     const doc=await api('watch/handoff?language='+t('vi','en'),{})
     const href=URL.createObjectURL(new Blob(['\uFEFF'+doc.content],{type:'text/plain;charset=utf-8'}))
     const a=document.createElement('a');a.href=href;a.download='KhietLabs-'+doc.created+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(href),5000)
     say(t('Đã xuất ','Exported ')+doc.count+t(' mục',' items'))
   }catch(e){warn(e)}finally{showExport(false);lock(false)}
 }
 const action=(s:string,main=false)=><button key={s} data-op={s} className={main?'wmain':''} onClick={()=>open(s)}>{labels[s]}</button>
 const tabs=[['live',t('Đang mở','Open')],['urgent',t('Ưu tiên','Urgent')],['mine',t('Của tôi','Mine')],['history',t('Lịch sử','History')]]
 const overdue=(x:Any)=>{const seconds=x.due-data.now;if(Math.abs(seconds)<60)return seconds===0?t('Đến hạn','Due'):(seconds<0?t('Trễ ','Late '):'< ')+(seconds<0?Math.abs(seconds)+'s':'1m');const m=minutes(x,data.now),n=Math.max(1,Math.abs(m));return (x.late?t('Trễ ','Late '):'')+(n>=1440?Math.floor(n/1440)+t(' ngày','d'):n>=60?Math.floor(n/60)+'h '+n%60+'m':n+'m')}
 const pageCount=Math.ceil(data.total/data.size)
 const category=(x:Any)=>x.source==='auth'||x.source==='wazuh'?'SOC':x.source==='zabbix'?'NOC':''
 const subject=(x:Any)=>x.source==='auth'?(x.reason==='after'?t('Đăng nhập sau nhiều lần thất bại','Sign-in after repeated failures'):t('Lượng đăng nhập lỗi tăng cao','High failure volume')):x.title
 const siteOf=(x:Any)=>x.site||(x.source==='local'?x.services[0]:'')
 const chooseTab=(v:string)=>update({tab:v,...(v==='history'?{risk:'',cluster:''}:{})})
 const hint=(x:Any)=>x.target?t('Đợi xác nhận bàn giao','Waiting for acceptance'):x.stage==='escalated'?t('Chờ trưởng ca phản hồi','Awaiting lead'):!x.owner?t('Cần người nhận xử lý','Assign an owner'):x.status==='resolved'?t('Xác minh sau phục hồi','Check recovery'):t('Theo dõi tiến độ','Follow up')
 if(simulate)return <section className="paidPlan23"><Runway23 t={t} read={()=>api('watch/forecast')} close={()=>{setSim(false);load()}} visit={id=>{setSim(false);update({},id,true)}} offer={writable?async(id,rev,target,note)=>{await api('watch/brief',{action:'offer',target,note,items:[{id,rev}]})}:undefined}/></section>
 return <section className="watch14 w15" data-options={toolsOpen} id="watch14">
  <header><div><small><Radio/> ICT <Pulse t={t} onChange={changed} shared={!!me.shared} online={online}/></small><h1>{t('Điều phối sự cố','Incident watch')}</h1></div>
   <div>{writable&&<><button className="forecast23" id="forecast23" onClick={()=>setSim(true)}><ChartGantt/>{t('Dự báo trễ','Forecast')}</button><button id="closeout23" onClick={()=>{startReview(true);showBrief(true)}}><ListChecks/>{t('Cuối ca','Review')}</button></>}<button id="brief21" disabled={busy||loading} onClick={()=>showBrief(true)}><UserCheck/>{t('Giao ca','Handover')}</button><button id="more23" aria-expanded={toolsOpen} aria-controls="tools23" onClick={()=>setToolsOpen(v=>!v)}><SlidersHorizontal/>{t('Công cụ','Tools')}</button>
   {writable&&<button disabled={busy} className="wmain" id="open14" onClick={()=>open('open')}><Plus/>{labels.open}</button>}</div></header>
  <div id="tools23" hidden={!toolsOpen}>
    <button id="report17" onClick={()=>showReport(true)}><Clock3/>SLA</button>
    {data.sites.length>0&&<button id="sites15" onClick={()=>showSites(true)}><Network/>{t('Trạm','Sites')} · {data.sites.length}</button>}
    {lead&&<button id="export15" disabled={!data.open||blocked||busy} onClick={()=>showExport(true)}><Download/>{t('Xuất tệp','Export')}</button>}
    {writable&&!me.shared&&<button id="import15" disabled={busy} onClick={()=>showImport(true)}><FileInput/>{t('Nhập dữ liệu','Import')}</button>}
  </div>
  <Links16 t={t} admin={me.role==='admin'&&!me.shared&&!blocked&&connected} view={(site,source)=>update({site,source,order:'new'},'',true)} refresh={()=>load(filter)} expanded={feedOpen} toggle={()=>showFeeds(!feedOpen)} online={data.feeds.length-failures.length}/>
  <div className={'feed14 '+(feedOpen?'expanded15':'')}><b>{t('Nguồn công khai','Public feeds')}</b>
   {['github','cloudflare'].map(s=>{const f=data.feeds.find((x:Any)=>x.source===s)
    return <span key={s} className={!f?'':failures.includes(f)?'old':'fresh'}><i/>{source[s]} <small>{!f?t('Chưa kết nối','Not connected'):f.error?t('Lỗi nguồn','Feed error'):fmt(f.success)}</small></span>})}
   {writable&&!me.shared&&<><label><input type="checkbox" checked={auto} onChange={e=>toggle(e.target.checked)}/>{t('5 phút khi mở','5 min while open')}</label><button id="sync14" disabled={busy||loading} onClick={()=>load(filter,'',true)}><RefreshCw/>{t('Đồng bộ','Sync')}</button></>}
  </div>
  {failures.length>0&&<p role="alert">{t('Dữ liệu nguồn cũ hoặc gián đoạn. Kiểm tra trước khi kết luận.','Stale or failed feeds. Verify before deciding.')}</p>}
  {!job&&error&&<p role="alert">{error}</p>}{feedback&&<div className="saved14" role="status">{feedback}</div>}
  {!connected&&<p role="alert">{t('Mất kết nối. Tạm khóa thao tác ghi cho đến khi đồng bộ lại.','Disconnected. Changes are paused until the connection resumes.')}</p>}
  {data.open>0&&<Summary17 t={t} m={data.metrics} risk={filter.risk} filter={risk=>update({risk},'',true)} groups={()=>showGroups(true)}/>}
  {brief&&<Brief21 initialReview={closeout} lead={lead} t={t} write={writable} close={()=>{startReview(false);showBrief(false)}} refresh={()=>load(filter,'',false,true)} visit={id=>{startReview(false);showBrief(false);update({},id,true)}}/>}
  {report&&<Report17 t={t} close={()=>showReport(false)} visit={site=>{showReport(false);update({site},'',true)}}/>}
  {groups&&<Groups17 t={t} close={()=>showGroups(false)} can={writable} select={openGroup}/>}
  <div className={'panels14 '+(mobile&&r?'detail14':'')}>
  <article aria-busy={loading}>
   <div className="tabs14">{tabs.map(([k,title])=><button key={k} data-tab={k} aria-pressed={tab===k} onClick={()=>chooseTab(k)}>{title} <b>{data.counts[k]??0}</b></button>)}</div>
   {filter.cluster&&<button className="clear17" onClick={()=>update({},'',true)}><ArrowLeft/>{t('Đang xem nhóm · Tất cả sự cố','Group view · All incidents')}</button>}
   <div className="filters15">
   <label className="find14"><Search/><input ref={search} type="search" aria-label={t('Tìm sự cố','Find incident')} value={query} maxLength={100} onChange={e=>set(e.target.value)} placeholder={t('Tìm dịch vụ, mã, người nhận…','Find service, ID or owner…')}/><kbd>/</kbd></label>
   <div className="select15">
    <select id="site15" aria-label={t('Trạm','Site')} value={filter.site} onChange={e=>update({site:e.target.value})}><option value="">{t('Mọi trạm','All sites')}</option>
      {data.sites.map((s:Any)=><option key={s.name} value={s.name}>{s.name} · {s.n} {t('mở','open')}{s.late?' · '+s.late+t(' trễ',' late'):''}</option>)}</select>
    <select id="src15" aria-label={t('Nguồn','Source')} value={filter.source} onChange={e=>update({source:e.target.value})}><option value="">{t('Mọi nguồn','All feeds')}</option>{Object.entries(source).map(([k,v])=><option key={k} value={k}>{String(v)}</option>)}</select>
    <select id="level15" aria-label={t('Mức độ','Severity')} value={filter.severity} onChange={e=>update({severity:e.target.value})}><option value="">{t('Mức độ','Priority')}</option>{Object.entries(levels).map(([k,v])=><option key={k} value={k}>{String(v)}</option>)}</select>
   </div>
   {tab!=='history'&&<div className="quick15">
    {[['waiting',t('Chưa nhận','Unassigned')],['pending',t('Chờ giao ca','Handoffs')]].map(([k,title])=><button key={k} data-tab={k} onClick={()=>chooseTab(tab===k?'live':k)} aria-pressed={tab===k}>{title} <b>{data.counts[k]??0}</b></button>)}
    <select aria-label={t('Sắp xếp','Sort')} value={filter.order} onChange={e=>update({order:e.target.value})}><option value="due">{t('Gần hạn','Due first')}</option><option value="priority">{t('P1 trước','Priority')}</option><option value="new">{t('Mới nhất','Newest')}</option></select>
   </div>}
   </div>
   <div className="queue14" ref={queue}>{rows.map(x=><button key={x.id} aria-current={r?.id===x.id} className="incident14" onClick={()=>{pick(x.id);expand(true)}}>
    <span><b className={'sev14 '+x.severity}>{levels[x.severity]}</b> {siteOf(x)||source[x.source]} {siteOf(x)&&x.source!=='local'&&<small>· {source[x.source]}</small>}<em className={x.late?'late':''}>{x.due?<><Clock3/>{overdue(x)}</>:fmt(x.updated)}</em></span>
    <strong>{subject(x)}</strong>{x.group&&!filter.cluster&&<span className="linked17">×{x.group.n}</span>}<small>{x.target?x.owner+' → '+x.target:x.owner||state[x.stage]}{(x.orphan||x.absent)?' · '+t('Vắng người xử lý','Owner disabled'):x.due&&x.owner?' · '+hint(x):''}</small>
   </button>)}</div>
   {!rows.length&&<div className="quiet14">{loading?t('Đang tải…','Loading…'):t('Không có mục trong bộ lọc này.','No entries in this view.')}</div>}
   <footer className="pager15"><small>{data.total?(data.page-1)*data.size+1+'–'+Math.min(data.total,data.page*data.size)+' / '+data.total:'0'}</small>
    {filtered?<button id="clear15" onClick={()=>update({},'',true)}>{t('Xóa bộ lọc','Reset filters')}</button>:<small className="keys15">J / K · {t('chọn việc','navigate')}</small>}
    <button id="prev15" disabled={data.page<=1||loading} aria-label={t('Trang trước','Previous page')} onClick={()=>update({page:data.page-1})}><ChevronLeft/></button>
    <button id="next15" disabled={data.page>=pageCount||loading} aria-label={t('Trang sau','Next page')} onClick={()=>update({page:data.page+1})}><ChevronRight/></button>
   </footer></article>
   <article className="focus14" ref={focus}>{r?<><button className="back14" onClick={()=>expand(false)}><ArrowLeft/>{t('Danh sách','List')}</button>
   <div className="status14"><b className={'sev14 '+r.severity}>{levels[r.severity]}</b> {state[r.stage]} <span>{category(r)&&category(r)+" · "}{source[r.source]}</span></div>
   <h2>{subject(r)}</h2><div className="meta14">{r.services.join(' · ')||state[r.status]} · {fmt(r.start)} ICT</div>
   <Timeline17 r={r} t={t} now={data.now} select={openGroup}/>
   {r.ref&&<div className="proof15"><strong>{r.source==='auth'?t('Sự kiện đăng nhập','Sign-in signal'):source[r.source]} · {r.ref}</strong>
    {r.rule&&<span>{t('Quy tắc','Rule')} {r.rule} · {t('Mức','Level')} {r.level}</span>}
    {r.source==='zabbix'&&<span>{t('Mức','Level')} {r.level} / 5 · {r.status==='resolved'?t('Đã phục hồi','Recovered')+' '+fmt(r.updated):t('Chưa ghi nhận phục hồi','No recovery recorded')}</span>}
    {r.source==='auth'&&<span>{r.attempts} {t('lần thất bại từ','failures since')} {fmt(r.first)} · {r.title.split(' · ').pop()}</span>}
    <small>{r.status==='resolved'?t('Kiểm tra tác động tại trạm trước khi kết thúc.','Confirm site recovery before closure.'):t('Đối chiếu mã với nguồn gốc trước khi kết luận.','Verify the reference at the source before concluding.')}</small></div>}
   {r.url&&<div className="source14"><span>{state[r.status]} · {t('Ảnh hưởng nội bộ cần xác minh','Check local impact')}</span><a target="_blank" rel="noreferrer" href={r.url}>{t('Mở nguồn','Source')}<ArrowUpRight/></a></div>}
   <div className="owner14"><div><small><UserCheck/>{t('Phụ trách','Owner')}</small><b>{r.owner||'—'}</b></div><div><small><CalendarClock/>{r.owner?t('Kiểm tra tiếp','Next check'):t('Hạn tiếp nhận','Response due')}</small><b className={r.late?'late':''}>{r.due?fmt(r.due):'—'}</b></div></div>
   {r.absent&&<p role="alert">{t('Tài khoản nhận đã bị vô hiệu hóa. Hãy rút bàn giao.','Recipient disabled. Withdraw the handoff.')}</p>}{r.target&&<p>{t('Đang chờ ','Waiting for ')}<strong>{r.target}</strong>{t(' xác nhận. Người giao vẫn chịu trách nhiệm.',' to accept. Ownership stays with sender.')}</p>}
   {writable&&<div className="actions14">{lead&&r.stage==='escalated'&&action('confirm')}{!r.due?lead&&action('reopen'):!r.owner?action('claim',true):own?<>{action('note',true)}{r.target?action('cancel'):action('offer')}{r.stage!=='escalated'&&action('escalate')}{!r.target&&action('close')}</>:r.target===me.name?action('accept',true):lead&&action('takeover')}</div>}
   <h3><History/>{t('Nhật ký xử lý','Activity')}</h3>
   <ol>{trail.map((a,i)=><li key={i}><div><b>{labels[a.action]||a.action}</b> · {Object.hasOwn(source,a.actor)?source[a.actor]:a.actor}<time>{fmt(a.at)}</time></div>{a.note&&<span>{Object.hasOwn(state,a.note)?state[a.note]:a.note}</span>}</li>)}</ol>
   {more&&<button className="older15" disabled={historyBusy} onClick={()=>readTrail(trail[trail.length-1].seq)}>{t('Xem nhật ký trước đó','Load earlier activity')}</button>}
   </>:<div className="start14"><ShieldCheck/><h2>{!filtered&&!data.open&&tab==='live'?t('Bắt đầu ca trực','Start a shift'):t('Không có kết quả','No results')}</h2>
    {filtered||tab!=='live'?<button onClick={()=>update({},'',true)}>{t('Xem hàng đợi đang mở','Show open queue')}</button>:<>
     <p>{t('Chọn nguồn để nhận việc. Dữ liệu ca trực được lưu trên máy Windows của nhóm.','Choose how to start. Your operations data stays on this Windows computer.')}</p>
     <div className="begin15">{writable&&!me.shared&&<><button disabled={busy} onClick={()=>showImport(true)}><FileInput/><span><b>{t('Nhập cảnh báo tại trạm','Import site alerts')}</b><small>Zabbix · Wazuh · SOC</small></span><ChevronRight/></button>
      <button disabled={busy} onClick={()=>load(filter,'',true)}><Radio/><span><b>{t('Đọc thông báo dịch vụ','Check service incidents')}</b><small>GitHub · Cloudflare</small></span><ChevronRight/></button></>}
      {!me.shared&&<button onClick={()=>go('home')}><Network/><span><b>{t('Tổng quan vận hành','Operations overview')}</b><small>{t('Ca trực, ticket và các trạm','Shifts, tickets and sites')}</small></span><ChevronRight/></button>}
     </div></>}
   </div>}</article></div>
  {sitesOpen&&<Dialog title={t('Tình hình các trạm','Site overview')} close={()=>showSites(false)}>
    <div className="stats15">
     <p>{t('Số việc đang mở theo trạm trong kho nhóm. Chọn trạm để xem hàng đợi.','Open items by site in this vault. Select a site to see its queue.')}</p>
     <div className="grid15"><span>{t('Trạm','Site')}</span><span>{t('Mở','Open')}</span><span>P1</span><span>{t('Trễ','Late')}</span><span>{t('Chưa nhận','Unassigned')}</span><span>{t('Giao ca','Handoff')}</span></div>
     <div className="siteList15">{data.sites.map((x:Any)=><button key={x.name} className="grid15" onClick={()=>{showSites(false);update({site:x.name,tab:x.n?'live':'history'},'',true)}}>
      <strong>{x.name}</strong><span>{x.n}</span><span className={x.critical?'late':''}>{x.critical}</span><span className={x.late?'late':''}>{x.late}</span><span>{x.waiting}</span><span>{x.pending}</span>
     </button>)}</div>
     <small>{t('Số liệu từ các đợt nhập và ghi nhận tại đơn vị. Hãy kiểm tra thời gian tại nguồn.','Based on local records and imports. Check source timestamps.')}</small>
    </div>
  </Dialog>}
  {importing&&<Import15 t={t} go={go} site={filter.site} close={()=>showImport(false)} saved={(site,source,p)=>{showImport(false);update({site,source,order:'new',tab:p.archive&&!p.add&&!p.recover?'history':'live'},'',true);say(t('Đã lưu thay đổi tại ','Changes saved for ')+site+' · '+(p.add+p.archive+p.recover))}}/>}
  {exporting&&<Dialog title={t('Xuất bàn giao','Export handoff')} close={()=>{if(!busy)showExport(false)}}><div className="form14">
    <b>{t('Tất cả trạm','All sites')} · {data.open} {t('việc đang mở','open items')} · {data.late} {t('quá hạn','overdue')}</b>
    <p>{t('Xuất toàn bộ việc đang mở tại thời điểm lưu, kể cả ngoài bộ lọc. Tệp văn bản có ghi chú nội bộ và thông tin người trực. Chỉ chia sẻ trong nhóm được phép.','Includes every open item at export, even outside your filters. This text file contains internal notes and operator details. Share with authorised staff only.')}</p>
    <button className="primary" id="confirmExport15" disabled={busy} onClick={download}><Download/>{t('Tải tệp bàn giao','Download handoff')}</button></div></Dialog>}
  {job&&<Dialog close={()=>{if(!busy)start('')}} title={labels[job]}><form className="form14" onSubmit={submit}>
   {job==='open'?<><label>{t('Sự cố','Incident')}<input name="title" required minLength={4} maxLength={150}/></label><label>{t('Trạm hoặc dịch vụ','Site or service')}<input name="site" defaultValue={filter.site} required maxLength={44}/></label>
   <label>{t('Mức ưu tiên · Hạn nhận theo SLA của trạm','Priority · Site response SLA applies')}<select name="severity">{Object.entries(levels).map(([k,v])=><option key={k} value={k}>{String(v)}</option>)}</select></label></>:<strong>{snapshot.title}</strong>}
   {job==='offer'&&<label>{t('Người nhận','Recipient')}<select name="target" required defaultValue=""><option value="" disabled>—</option>{data.people.filter((v:string)=>v!==me.name).map((v:string)=><option key={v}>{v}</option>)}</select></label>}
   {job==='note'&&snapshot.stage==='escalated'?<p>{t('Giữ nguyên hạn khẩn đến khi trưởng ca phản hồi.','Urgent deadline remains until acknowledged.')}</p>:job==='note'&&<label>{t('Kiểm tra sau','Next check')}<select name="minutes" defaultValue="15">{[5,15,30,60,120].map(v=><option value={v} key={v}>{v} min</option>)}</select></label>}
   {job==='escalate'&&<p>{t('Đưa vào danh sách Ưu tiên trong ứng dụng, hạn tối đa 5 phút. Không gửi tin nhắn ngoài.','Moves to Urgent with a 5 min limit. No external notification.')}</p>}
   {!['claim','accept','cancel'].includes(job)&&<label>{job==='close'?t('Bằng chứng kết thúc hoặc mã ticket','Closure evidence or ticket'):t('Ghi chú và việc tiếp theo','Notes and next action')}<textarea name="note" required minLength={4} maxLength={420}/></label>}
   {error&&<p role="alert">{error}</p>}<button disabled={busy} className="primary" id="save14"><CheckCheck/>{labels[job]}</button>
  </form></Dialog>}
 </section>
}
