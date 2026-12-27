import React,{useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowRight,ArrowUpRight,ArrowLeft,AlertCircle,Check,CheckCircle2,ChevronDown,ChevronLeft,ChevronRight,Clock3,Download,FileInput,Languages,Search,Sun,Moon,Database,Ticket,Activity,RefreshCw,ClipboardList,Inbox,ShieldAlert,UserRoundCheck,PanelLeft,Globe2,FileClock,BookmarkCheck,RotateCcw,ArrowUpDown,ArrowRightLeft,CalendarDays,X} from 'lucide-react'
import {api,Any,Detail,Page,Row,Terms,Shift,clock,keyOf,title} from './types'
import {Dialog,ExportPane,ImportForm} from './Forms'
import {ChartGantt,Newspaper,ListFilter,ShieldQuestion} from 'lucide-react'
import {Gate,Take,Brief} from './Brief'
import {Panel} from './Draft'
import {BellRing,Link2Off,Info,Network,ClockAlert,ArrowDownUp,BookOpen,UsersRound,ArrowDownToLine,Archive,Timer,Ellipsis,ChevronsRight,HardDrive,AlignLeft,ListOrdered,FileCheck2,CircleHelp,CalendarClock,PanelTop,History,LayoutList,AlertTriangle,Radio} from 'lucide-react'
import {Fold,Evidence,heading,points,relative} from './Evidence'
import '@fontsource-variable/inter/wght.css'
import '@fontsource/be-vietnam-pro/600.css'
import './style.css'
import './brief.css'
import './studio.css'
const Operations=React.lazy(()=>import('./Operations'))
import {Analysis} from './Analysis'
import {BarChart3} from 'lucide-react'
import './console.css'
import './operations.css'
import {Stream,Comparison,Palette,Impact} from './Desk'
import {Team,ProofDesk} from './Access'
import {Command,GitCompareArrows,FilePlus2,PanelRight,ShieldCheck,Users,KeyRound} from 'lucide-react'

import {Office} from './Business'
function App({business=false}:{business?:boolean}){
 const [en,english]=useState(localStorage.lang==='en'),[dark,night]=useState(localStorage.theme!=='light')
 const t=(v:string,e:string)=>en?e:v
 const [me,login]=useState<Any>(),[stream,toggleStream]=useState(true)
 const [terms,setTerms]=useState<Terms>({}),[shifts,setShifts]=useState<Shift[]>([])
 const label=(k:string,a=false)=>terms[k]?.[(a?2:0)+Number(en)]??k
 const [sid,setId]=useState(0),[page,setPage]=useState<Page>(),[d,detail]=useState<Detail>(),[selected,select]=useState('')
 const [modal,popup]=useState(''),[mobile,openMobile]=useState(false),[state,filter]=useState(''),[offset,skip]=useState(0),[itemOffset,more]=useState(0)
 const [q,query]=useState(''),[search,find]=useState(''),[rev,refresh]=useState(0),[error,fail]=useState(''),[notice,notify]=useState(''),[busy,load]=useState(false)
 const searchBox=useRef<HTMLInputElement>(null),queue=useRef<HTMLDivElement>(null),sheet=useRef<HTMLDivElement>(null)
 const info=page?.info
 const change=(s:number)=>{seek(null);choose('');expand(false);pin(false);unfold('');localStorage.sid=s;setId(s);remember('');select('');detail(undefined);setPage(undefined);popup('');openMobile(false);query('');find('');skip(0);filter('');refresh(n=>n+1)}
 async function init(target?:number){
   const start=await api('start')
   login(start.identity);setTerms(start.terms);setShifts(start.shifts)
   let id=target||Number(location.hash.split('/')[1])||Number(localStorage.sid)
   if(!start.shifts.some((s:Shift)=>s.id===id))id=start.shifts[0]?.id
   if(!id&&business){location.replace('/');return}
   if(!id){const demo=await api('demo/noc',{});return init(Number(location.hash.split('/')[1])===demo.id?undefined:demo.id)}
   const code=!target&&Number(location.hash.split('/')[1])===id?decodeURIComponent(location.hash.split('/')[2]||''):''
   if(code){
     try{
       const data=await api(id+'/item?eid='+encodeURIComponent(code))
       change(id);skip(data.page_offset);select(code);openMobile(true)
       if(location.hash.startsWith('#brief'))unfold(code)
     }catch{change(id);fail('unknown_event')}
   }else change(id)
 }
 useEffect(()=>{init().catch(e=>fail(e.message))},[])
 useEffect(()=>{document.documentElement.dataset.theme=localStorage.theme=dark?'dark':'light';document.documentElement.lang=localStorage.lang=en?'en':'vi'},[dark,en])
 useEffect(()=>{const timeout=setTimeout(()=>{if(q!==search){find(q);skip(0)}},140);return()=>clearTimeout(timeout)},[q,search])
 useEffect(()=>{if(!notice)return;const timeout=setTimeout(()=>notify(''),3400);return()=>clearTimeout(timeout)},[notice])
 useEffect(()=>{
  if(!sid)return
  let active=true;load(true)
  api(sid+'/items?'+new URLSearchParams({state,q:search.replace(/^#/,''),offset:String(offset)})).then((data:Page)=>{
   if(!active)return
   if(offset>=data.count&&offset){skip(0);return}
   if(state==='open'&&!search&&!data.count&&data.info.total_ids){filter('');return}
   setPage({...data,start:offset})
   select(k=>data.items.some(r=>r.id===k)?k:data.items[0]?.id||'')
  }).catch(e=>active&&fail(e.message)).finally(()=>active&&load(false))
  return()=>{active=false}
 },[sid,state,search,offset,rev])
 useEffect(()=>{more(0);sheet.current?.scrollTo(0,0)},[selected])
 useEffect(()=>{
  let active=true
  if(!selected){detail(undefined);return}
  api(sid+'/item?eid='+encodeURIComponent(selected)+'&offset='+itemOffset).then(res=>{if(active)detail(res)}).catch(e=>active&&fail(e.message))
  return()=>{active=false}
 },[selected,itemOffset,rev,sid])
 function focusRow(id:string){requestAnimationFrame(()=>{let el=document.getElementById('row-'+id);el?.focus({preventScroll:true});el?.scrollIntoView({block:'nearest'})})}
 function back(){expand(false);pin(false);openMobile(false);focusRow(selected)}
 useEffect(()=>{
  const key=(e:KeyboardEvent)=>{
    if(modal)return
    if(!business&&(e.ctrlKey||e.metaKey)&&e.shiftKey&&e.key.toLowerCase()==='p'){e.preventDefault();popup('commands');return}
    if(reviewing){if(e.key==='Escape')seek(null);return}
    if(e.key==='Escape'&&panel){hidePanel();return}
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();if(mode==='cases'||mode==='signals'){document.querySelector<HTMLInputElement>('.find7 input,.alias8')?.focus();return}openMobile(false);if(matchMedia('(max-width:800px)').matches)expand(false);setTimeout(()=>{searchBox.current?.focus();searchBox.current?.select()},0);return}
    if(e.key==='Escape'){if(q&&e.target===searchBox.current)query('');else back();return}
    if(/INPUT|TEXTAREA|SELECT/.test((e.target as HTMLElement)?.tagName))return
    if(mode==='room'&&(e.key==='ArrowUp'||e.key==='ArrowDown')){
      e.preventDefault();let list=page?.items||[],i=list.findIndex(r=>r.id===selected)+(e.key==='ArrowDown'?1:-1)
      if(list[i]){select(list[i].id);focusRow(list[i].id)}
    }
    if(e.key==='Enter'&&e.target===document.body&&selected){openMobile(true);sheet.current?.focus()}
  }
  window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)
 })
 async function action(job:()=>Promise<void>){fail('');try{await job()}catch(e){fail((e as Error).message)}}
 const demo=(name:string)=>action(async()=>{view('room');await init((await api('demo/'+name,{})).id)})
 const save=(v:Any)=>action(async()=>{await api(sid+'/save',v);refresh(n=>n+1);notify(t('Đã lưu quyết định trên máy','Decision saved locally'))})
 function switchTab(x:string){skip(0);filter(x);queue.current?.scrollTo(0,0);openMobile(false)}
 const props={t,label}
 const gap=info?.coverage_reasons?.length>0
 const missingText=(info?.coverage_reasons||[]).map((k:string)=>k.split('.').map(x=>x==='events'?t('Sự kiện','Events'):x==='tickets'?'Ticket':label(x)).join(' · ')).join(' / ')
 const registerFocus=()=>{
   const update=()=>{if(me&&sid&&!panel&&!modal&&!reviewing&&document.visibilityState==='visible')refresh(v=>v+1)}
   window.addEventListener('focus',update)
   return()=>window.removeEventListener('focus',update)
 }
 const close=()=>{popup('');fail('')}
 const errMsg=error==='conflict'?t('Hồ sơ đã thay đổi. Tải lại trước khi sửa.','Record changed. Reload before editing.'):error==='identifier'?t('Dùng mã người nhận không dấu, không có khoảng trắng.','Use an ASCII owner code without spaces.'):error==='note'?t('Cần ghi chú bàn giao.','A note is required.'):t('Không thể hoàn tất','Unable to complete')+' · '+error
 const err=error&&<div className="error" role="alert">{errMsg} <button className="link" onClick={()=>{close();sid?refresh(n=>n+1):init().catch(e=>fail(e.message))}}><RefreshCw size={14}/>{t('Tải lại','Retry')}</button></div>
 const captions:Record<string,string>={commands:t('Tìm lệnh','Command menu'),proofs:t('Chứng từ bổ sung','Supplemental evidence'),team:t('Không gian nhóm','Team workspace'),actions:t('Thao tác','Actions'),sort:t('Thứ tự ưu tiên','Priority order'),compare:t('Đối chiếu hai lần nhập','Compare snapshots'),assign:t('Lịch sử phân công','Assignment history'),receipt:t('Kiểm tra biên nhận','Check receipt'),points:t('Mốc đã biết','Known records'),shift:t('Chọn ca trực','Select shift'),raw:t('Bản ghi nguồn đã lược dữ liệu','Minimized source records'),history:t('Nhật ký xử lý','Decision history'),coverage:t('Chất lượng dữ liệu','Source coverage'),export:t('Xuất biên bản','Export report'),import:t('Nhập ca trực','Import shift'),handoff:t('Bàn giao ca','Shift handover'),reset:t('Đặt lại ca mẫu?','Reset this demo?')}
 useEffect(()=>{notify('')},[selected,en,sid])
 const [mode,view]=useState(['gnoc','tickets','triage','relay','cases','signals','fleet'].includes(location.hash.slice(1).split('/')[0])?location.hash.slice(1).split('/')[0]:location.hash.startsWith('#analysis')?'analysis':location.hash.includes('brief')?'brief':location.hash.includes('cross')?'cross':'room')
 const [dense,compact]=useState(false),[pinned,pin]=useState(false),[panel,expand]=useState(false),[choice,choose]=useState('')
 const [replay,seek]=useState<number|null>(null),[inline,unfold]=useState(''),[fold,collapse]=useState(false)
 const reviewing=replay!==null
 useEffect(registerFocus,[me,sid,panel,modal,reviewing])
 const prev=useRef(selected)
 useEffect(()=>{if(selected!==prev.current){prev.current=selected;seek(null);choose('');if(!pinned)expand(false)}},[selected])
 useEffect(()=>{if(selected&&sid)history.replaceState(null,'','#'+mode+'/'+sid+'/'+encodeURIComponent(selected))},[mode,selected,sid])
 function showPanel(k=''){choose(k);expand(true);openMobile(true)}
 function hidePanel(){expand(false);pin(false);requestAnimationFrame(()=>document.getElementById('decide')?.focus())}
 function chooseRow(r:Row){if(selected!==r.id)remember(selected);select(r.id);openMobile(true);if(mode==='brief')unfold(k=>k===r.id?'':r.id)}
 const groups=[['action',t('Cần xử lý trước','Priority')],['verify',t('Chờ xác minh','To verify')],['clear',t('Theo dõi','Monitor')]]
 const selectedDetail=d&&d.id===selected?d:null
 const cur=info&&selectedDetail

 const [width,resize]=useState(Number(localStorage.width)||0),[previous,remember]=useState(''),[saved,markSaved]=useState('')
 const [alt,toggleAlt]=useState(localStorage.variant==='b')
 const limit=(w:number)=>{const n=Math.max(272,Math.min(w,475,innerWidth*.42));resize(n);localStorage.width=n}
 const jump=()=>{const r=page?.items.find(r=>r.id!==selected&&r.status!=='clear'&&!r.saved);if(r)chooseRow(r);else switchTab('pending')}
 const connected=info?.sources_present
 const renderRow=(r:Row)=>{
    const reason=keyOf(r),limit=r.reasons.includes('notice_overdue')?r.facts.notice_due:r.decision?.due||r.due
    const remains=limit?Date.parse(limit)-Date.parse(info!.cutoff):null
    const icon:Record<string,any>={notice_overdue:BellRing,assignment_rollback:ArrowRightLeft,carry_missing:Link2Off,check_due:Clock3,missing_owner:UsersRound,multiple_open_tickets:ClipboardList,open_event_without_match:Ticket,missing_next_check:CalendarClock}
    const Icon=icon[reason]||(r.status==='verify'?ShieldQuestion:r.status==='clear'?CheckCircle2:Activity)
    const text=r.facts.kind==='login'?label('login'):reason==='notice_overdue'?t('Thông báo nhà mạng','Carrier notice'):reason==='assignment_rollback'?t('Phân công bị gán ngược','Assignment reverted'):label(reason)
    return <button className={'row '+(remains===null?r.status==='action'?'uncertain':'':remains<0?'delayed':remains===0?'immediate':'')} id={'row-'+r.id} key={r.id} title={label(reason)} aria-current={selected===r.id} onClick={()=>chooseRow(r)}>
      <Icon/><div><div className="line"><b>{text}</b>{r.saved?<BookmarkCheck className="push ok"/>:!!r.needs.length&&<AlertCircle className="push warn"/>}</div>
      <div className="rowMeta"><code>#{r.id}</code><span title={r.decision?.owner||r.owner}>{r.facts.site||r.decision?.owner||r.owner||'—'}</span><time>{relative(limit,info!.cutoff,t)}</time></div>
      {r.transfer&&<div className="rowProof">{r.transfer[0]} {clock(r.transfer[1])} → {r.owner} {clock(r.transfer[2])}</div>}
      {r.reasons.includes('carry_missing')&&<div className="rowProof">{t('Chưa thấy bằng chứng đóng','Closure evidence missing')}</div>}</div></button>
 }
 const pager=page&&<div className="pager"><span>{page.items.length?page.start+1:0}–{page.start+page.items.length} / {page.count}</span><button className="tool push" aria-label="←" disabled={busy||!offset} onClick={()=>{skip(offset-40);queue.current?.scrollTo(0,0)}}><ChevronLeft/></button><button className="tool" data-page="next" aria-label="→" disabled={busy||offset+40>=page.count} onClick={()=>{skip(offset+40);queue.current?.scrollTo(0,0)}}><ChevronRight/></button></div>
 const filters=<div className="filters"><select id="filter" value={state} onChange={e=>switchTab(e.target.value)} aria-label={t('Lọc hồ sơ','Filter records')}>{[['',t('Tất cả','All')],['open',t('Việc tồn','Open')],['pending',t('Chưa lưu','Undecided')],['action',t('Xử lý','Act')],['verify',t('Xác minh','Verify')],['gaps',t('Thiếu hồ sơ','Gaps')],['clear',t('Theo dõi','Monitor')]].map(([k,v])=><option key={k} value={k}>{v}</option>)}</select><button className="tool" id="compact" title={t('Thu gọn','Compact')} aria-pressed={dense} onClick={()=>compact(!dense)}><ListFilter/></button></div>
 const empty=<div className="blank"><Inbox/>{t('Không có kết quả','No results')}<button className="link" onClick={()=>{query('');switchTab('')}}>{t('Xóa bộ lọc','Clear filters')}</button></div>
 const panelContent=panel&&cur&&info&&!reviewing&&<Panel key={sid+':'+cur.id+':'+cur.revision} {...props} d={cur} info={info} pin={pinned} toggle={()=>pin(!pinned)} close={hidePanel} choice={choice} done={()=>{markSaved(cur.id);choose('');if(!pinned)hidePanel();refresh(n=>n+1);notify(t('Đã lưu quyết định tại máy','Decision saved locally'))}}/>
 const brief=mode!=='room',analytics=mode==='analysis',globalMode=['gnoc','tickets','triage','relay','cases','signals','fleet'].includes(mode)
 const admin=!me||me.role==='admin',lead=admin||me?.role==='lead',readOnly=me?.role==='viewer'
 const changeMode=(v:string)=>{close();view(v);expand(false);pin(false);if(v==='room')back()}
 const visit=(id:string)=>action(async()=>{const other=await api(sid+'/item?eid='+encodeURIComponent(id));close();remember(selected);query('');find('');filter('');skip(other.page_offset);select(id);view('room');openMobile(true);refresh(v=>v+1)})

 return <div style={{'--qw':width?width+'px':'clamp(292px,22vw,360px)'} as React.CSSProperties} className={'app '+(alt?'alt ':'')+(dense?'dense ':'')+(mobile?'detail ':'')+(panel?'expanded ':'')+(fold?'fold ':'')+(reviewing?'replaying ':'')+(brief?'bulletin ':'')}>
 <header>
 <a href={business?'/':'/overview.html'} className="brand"  aria-label="KhietLabs Ops"><Fold size={31}/><b>KhietLabs <span>Ops</span></b></a>
 {!reviewing&&<><button id="shift" onClick={()=>popup('shift')}><b>{info?title(info,en)+(info.parent?t(' · Nhận',' · In'):''):'…'}</b><ChevronDown/></button>
 {info?.simulated&&<small className="demo">{info.family==='import'?t('Dựng lại','Replay'):t('Mô phỏng','Demo')}</small>}
 {['cases','signals','fleet'].includes(mode)?<div className="context7"><Database/>{mode==='fleet'?t('Điều phối','Coordination'):t('Đối soát SOC','Security')}</div>:<label className="search"><Search/><input type="search" maxLength={100} value={q} placeholder={t('Tìm ID, ticket, người nhận','Find ID, ticket, owner')} ref={searchBox} onChange={e=>{view('room');query(e.target.value);filter('');openMobile(false);if(matchMedia('(max-width:800px)').matches)expand(false)}}/>{!q&&<kbd>Ctrl K</kbd>}</label>}
 {info&&<><div className="cutoff"><Clock3/><span>{clock(info.cutoff,true).slice(0,10)}</span><b>{clock(info.cutoff)} ICT</b></div>

 <button id="coverage" title={captions.coverage} onClick={()=>popup('coverage')}><Database/>{connected}/2 {t('nguồn','sources')}<span> · {t('Cục bộ','Local')}</span></button></>}
 {!['cases','signals','fleet'].includes(mode)&&<div className="ioActions">{!readOnly&&<button className="tool nav-import" title={captions.import} aria-label={captions.import} onClick={()=>popup('import')}><FileInput/></button>}{lead&&<button className="tool nav-export" title={captions.export} aria-label={captions.export} onClick={()=>popup('export')}><Download/></button>}</div>}
 <button className="tool" id="theme" title={t('Giao diện','Theme')} onClick={()=>night(!dark)}>{dark?<Sun/>:<Moon/>}</button>
 <button className="tool" id="language" onClick={()=>english(!en)}>{en?'VI':'EN'}</button>
 <button className="tool" id="team" onClick={()=>popup('team')} title={captions.team}>{me?<><ShieldCheck/><span>{me.name}</span></>:<KeyRound/>}</button>
 <button className="tool" id="actions" aria-label={t('Tùy chọn','Options')} onClick={()=>popup('actions')}><Ellipsis/></button>
 </>}
 {reviewing&&<span className="push">{t('Xem lại · Múi giờ ICT','Replay · ICT')}</span>}
 </header>
 {notice&&!reviewing&&<div className="toast" role="status">{notice}</div>}{!modal&&err}{me?.recovered&&<div className="toast">{t('Đã dùng mã khôi phục. Mở Nhóm để thiết lập lại xác thực hai bước.','Recovery used. Set up two-step verification again under Team.')}</div>}
 {info&&page?<main>

 {!reviewing&&!brief&&<><aside id="cases">
 <div className="queueTop">
 <div className="line"><h2>{t('Hàng đợi','Shift queue')}</h2><span className="count">{info.total_ids}</span><button className="tool push" id="sort" onClick={()=>popup('sort')} title={t('Cách xếp ưu tiên','Priority order')}><Info/></button></div>
 <div className="line options">{filters}<span className="push">{state||q?page.count+' '+t('kết quả','results'):''}</span></div>
 <div className="queueChips">
 <button id="pendingOnly" aria-pressed={state==='pending'} onClick={()=>switchTab(state==='pending'?'':'pending')}>{t('Cần làm','Pending')} <b>{info.pending}</b></button>
 <button id="gapOnly" aria-pressed={state==='gaps'} onClick={()=>switchTab(state==='gaps'?'':'gaps')}>{t('Thiếu chứng cứ','Gaps')} <b>{info.gap_ids}</b></button></div>
 </div>
 <div className="queue" aria-busy={busy} ref={queue}>{!page.items.length&&empty}
 {groups.map(([k,v])=>{let items=page.items.filter(r=>r.status===k);return items.length?<React.Fragment key={k}><div className="groupHead"><span>{v}</span><b>{items.length}</b></div>{items.map(renderRow)}</React.Fragment>:null})}</div>
 {pager}</aside>

 <div role="separator" aria-orientation="vertical" aria-controls="cases" aria-label={t('Độ rộng danh sách','Queue width')} tabIndex={0} aria-valuemin={272} aria-valuemax={Math.floor(Math.min(475,innerWidth*.42))} aria-valuenow={Math.round(width||Math.max(292,Math.min(innerWidth*.22,360)))} className="splitter" onPointerDown={ev=>ev.currentTarget.setPointerCapture(ev.pointerId)} onPointerMove={ev=>{if(ev.currentTarget.hasPointerCapture(ev.pointerId))limit(ev.clientX)}} onKeyDown={ev=>{if(ev.key==='ArrowLeft'||ev.key==='ArrowRight'){ev.preventDefault();limit(ev.currentTarget.getBoundingClientRect().x+(ev.key==='ArrowLeft'?-16:16))}}} onDoubleClick={()=>{resize(0);localStorage.width=0}}/></>}
 <section className="stage">
 {!reviewing&&<div className="bar line">
 {!brief&&<button id="collapse" className="tool" title={t('Đóng mở danh sách','Toggle queue')} onClick={()=>collapse(!fold)}><PanelLeft/></button>}
 <button id="room" className="tab" aria-current={!brief} onClick={()=>{view('room');back()}}><LayoutList/>{t('Điều tra','Investigate')}</button>
 <button id="brief" className="tab" aria-current={mode==='brief'} onClick={()=>{view('brief');expand(false);pin(false)}}><BookOpen/>{t('Tổng hợp','Briefing')}</button>
 <button id="cross" className="tab" aria-current={mode==='cross'} onClick={()=>changeMode('cross')}><GitCompareArrows/>{t('Đối chiếu','Compare')}</button>
 {!business&&<button id="analytics" className="tab" aria-current={analytics} onClick={()=>changeMode('analysis')}><BarChart3/>{t('Phân tích','Analytics')}</button>}
 <button id="gnoc" className="tab" aria-current={globalMode} onClick={()=>changeMode('gnoc')}><Globe2/>GNOC</button>
 <button id="proofs" className="tab" onClick={()=>popup('proofs')}><ShieldCheck/>{t('Chứng từ','Proofs')}{info.submitted>0&&<b>{info.submitted}</b>}</button>
 <button className="gate push" onClick={()=>popup('handoff')}><span className={info.ack?'ok':!info.eligible_for_review?'warn':''}>{!info.current_policy?t('Hồ sơ cũ','Historical'):info.ack?t('Đã nhận','Accepted'):info.responsibility?t('Nhận có điều kiện','Conditional'):info.evidence_complete?(info.pending?t('Chờ quyết định','Pending review'):t('Đủ hồ sơ','Evidence complete')):t('Thiếu chứng cứ','Evidence gap')}</span> · {info.pending} {t('chờ quyết định','pending')}</button>
 <button className="outline" id="handoff" onClick={()=>popup('handoff')}><ArrowRightLeft/>{info.ack?t('Đã nhận','Received'):t('Bàn giao ca','Hand over')}</button>
 {!brief&&<button className="tool" id="stream" aria-pressed={stream} title={t('Bản ghi','Records')} onClick={()=>toggleStream(!stream)}><PanelRight/></button>}
 </div>}
 {globalMode?<React.Suspense fallback={<div className="blank">…</div>}><Operations {...props} info={info} me={me} screen={mode} show={changeMode} visit={visit} team={()=>popup('team')} demo={async()=>{await init((await api('demo/triage',{})).id);view('triage')}}/></React.Suspense>:analytics?<Analysis t={t} en={en} readOnly={readOnly} visit={async id=>{view('room');await init(id)}}/>:mode==='cross'?<Comparison key={sid} {...props} info={info} items={page.items} current={selected} visit={visit}/>:brief?<Brief info={info} {...props} fail={fail} review={()=>popup('handoff')} jump={r=>{query('');find('');filter('');skip(r.offset);select(r.id);openMobile(true);view('room');refresh(v=>v+1)}}/>:
 <div className="desk"><div className="sheet" ref={sheet} tabIndex={-1}>
 {!reviewing&&<button className="link mobileBack" onClick={back}><ArrowLeft/>{t('Danh sách','Queue')}</button>}
 {cur?<Evidence readOnly={readOnly} visit={visit} key={sid+':'+selected} {...props} d={cur} info={info} replay={replay} seek={seek} open={popup} decide={showPanel} show={panel} canBack={!!previous&&previous!==cur.id&&page.items.some(x=>x.id===previous)} back={()=>{select(previous);remember(cur.id)}} after={!!cur.decision&&info.pending>0&&!info.child&&!info.ack} jump={jump} group={()=>action(async()=>{await api(sid+'/group',{eid:cur.id,split:!cur.split});refresh(n=>n+1)})}/>:<div className="blank">{selected||busy?t('Đang tải…','Loading…'):t('Chưa chọn hồ sơ','No selection')}</div>}</div>
 {!panel&&!reviewing&&cur&&stream&&<Stream d={cur} info={info} {...props} visit={visit} open={popup}/>}
 {panelContent}</div>}
 </section></main>:<div className="blank">{t('Đang mở ca…','Loading…')}</div>}
 {modal&&<Dialog close={close} title={captions[modal]}>
 {err}

 {modal==='team'&&<Team me={me} t={t} change={login}/>}
 {modal==='commands'&&<Palette {...props} open={popup} change={changeMode} items={page?.items||[]} visit={visit}/>}
 {modal==='proofs'&&info&&<ProofDesk {...props} d={cur||null} info={info} me={me} refresh={()=>refresh(v=>v+1)} visit={visit}/>}
 {modal==='actions'&&<>
 <button className="choice" onClick={()=>changeMode('gnoc')}><Globe2/>GNOC · {t('Lịch trực và chuyển ca','Duty and exchange')}</button>
 {!business&&<button className="choice" onClick={()=>changeMode('analysis')}><BarChart3/>{t('Phân tích & đo thử','Analytics & pilot')}</button>}
 {!business&&<button className="choice" onClick={()=>popup('commands')}><Command/>{captions.commands}<kbd className="push">Ctrl Shift P</kbd></button>}
 <button className="choice" onClick={()=>popup('team')}><Users/>{captions.team}</button>
 <button className="choice" onClick={()=>popup('proofs')}><FilePlus2/>{captions.proofs}</button>
 <button className="choice" onClick={()=>changeMode('cross')}><GitCompareArrows/>{t('Đối chiếu nhiều hồ sơ','Compare records')}</button>
 <button className="choice" disabled={readOnly} id="import" onClick={()=>popup('import')}><FileInput/>{captions.import}</button>
 <button className="choice" disabled={!lead} id="export" onClick={()=>popup('export')}><Download/>{captions.export}</button>
 <button className="choice" id="variant" onClick={()=>{localStorage.variant=alt?'a':'b';toggleAlt(!alt);close()}}><PanelTop/>{alt?t('Bố cục A · Trục ngang','A · Time axis'):t('Bố cục B · Sổ trực','B · Shift log')}</button>
 {business?<a className="choice" href="/"><ArrowUpRight/>{t('Tổng quan vận hành','Operations overview')}</a>:<a className="choice" href="/overview.html"><ArrowUpRight/>{t('Giới thiệu và chi phí','Overview and costs')}</a>}</>}
 {modal==='sort'&&<p>{t('Ưu tiên thông báo quá hạn, gán ngược, việc mất dấu, hạn kỹ thuật rồi đến việc thiếu chủ. Cần làm đếm việc chờ quyết định. Thiếu chứng cứ đếm hồ sơ còn thiếu dữ liệu. Một hồ sơ có thể thuộc cả hai nhóm. Hạn được tính tại giờ chốt. Mức ảnh hưởng chỉ hiện khi nguồn cung cấp.','Priority starts with overdue notices, reassignment, lost work, technical deadlines and missing owners. Pending decisions and evidence gaps may overlap. Timing is relative to cutoff. Impact is shown when available.')}</p>}
 {modal==='receipt'&&cur&&info&&<><p><b>#{cur.id} · {info.policy}</b> / notice</p><h3>{t('Hạn gửi','Notice due')} · {clock(cur.facts.notice_due,true)} ICT</h3>
 <div className="log">{t('Sổ gửi','Delivery log')} · {cur.facts.notice_record?t('Có bản ghi kiểm tra','Log available'):t('Chưa rõ','Unknown')}</div>
 <div className="log">{cur.facts.ack?clock(cur.facts.ack,true):t('Chưa thấy biên nhận gửi. Cần đối chiếu với nhà mạng.','No receipt found. Verify with the carrier.')}</div>
 <pre>{JSON.stringify({notice_due:cur.facts.notice_due,notice_record:cur.facts.notice_record,ack:cur.facts.ack??null},null,2)}</pre></>}
 {modal==='assign'&&cur&&<><p>{t('Biên nhận','Accepted')} · {cur.facts.accepted} · {clock(cur.facts.accepted_at)}</p>{[...cur.facts.assignments].sort((a,b)=>Date.parse(a.applied)-Date.parse(b.applied)).map((r,i)=><div className="log" key={i}><b>{r.owner}</b>　{t('Tạo','Created')} {clock(r.at)}　→　{t('Áp dụng','Applied')} {clock(r.applied)}</div>)}</>}
 {modal==='compare'&&cur&&<><p>{t('Số sự kiện / ticket theo phạm vi. Chưa thấy bằng chứng đóng.','Events / tickets by scope. Closure evidence missing.')}</p>{cur.series.map(x=><div className="log" key={x.sid}>{clock(x.cutoff,true)}　{x.scope} · {x.counts.join(' / ')}　<b>{x.present||x.ticket?t('Có mặt','Seen'):t('Vắng','Absent')}</b></div>)}</>}
 {['receipt','assign','compare'].includes(modal)&&cur&&<div className="line"><button className="link" onClick={()=>popup('raw')}>{captions.raw}</button><button className="primary push" id="verify" disabled={readOnly||!!info?.child||!!info?.ack} onClick={()=>{close();showPanel('verify')}}>{t('Yêu cầu xác minh','Request verification')}</button></div>}
 {modal==='points'&&info&&d&&points(d,info,t).filter(v=>v.known<=(replay??Date.parse(info.cutoff))).map(x=><div key={x.key} className="log"><b>{x.text}</b><code>{x.key}　{x.raw}</code></div>)}
 {modal==='import'&&!readOnly&&<ImportForm business={business} label={label} team={me?.team} t={t} send={async args=>{const next=await api('import',args);view('room');await init(next.id)}}/>}
 {modal==='shift'&&<>{!business&&<><p>{t('Chọn kịch bản mô phỏng','Choose a simulation')}</p>
 <button disabled={readOnly} className="choice" id="demo-security" onClick={()=>demo('security')}><ShieldAlert/>SOC · {t('Ba ca đăng nhập','Three shifts')}</button>
 <button disabled={readOnly} className="choice" id="demo-connector" onClick={()=>demo('connector')}><Database/>Zabbix × Jira · {t('Máy chủ mô phỏng','Local simulator')}</button>
 {['noc','soc','base'].map((s,i)=><button disabled={readOnly} className="choice" id={'demo-'+s} key={s} onClick={()=>demo(s)}>{i===1?<ShieldAlert/>:<Activity/>}{[t('NOC · Có nhật ký bổ sung','NOC · With shift journal'),t('SOC · Đăng nhập bất thường','SOC · Unusual sign-in'),t('NOC · Hai nguồn P0','NOC · P0 sources only')][i]}<ArrowRight/></button>)}
 </>}<h3>{t('Ca đã lưu trên máy','Local shifts')}</h3>{shifts.map(s=><button className="choice" key={s.id} onClick={()=>change(s.id)}>{s.family==='import'?<Database/>:<FileClock/>}{title(s,en)} · {(s as Any).org&&s.family==='import'?(s as Any).org+' · ':''}{s.parent?t('Ca nhận','Incoming'):t('Ca giao','Outgoing')} · #{s.id} · {clock((s as Any).cutoff,true)}{s.id===sid&&<Check/>}</button>)}
 {admin&&info?.family!=='import'&&<button className="link bad" id="reset" onClick={()=>popup('reset')}><RotateCcw/>{t('Đặt lại ca mẫu này','Reset this demo')}</button>}</>}
 {modal==='reset'&&<><p>{t('Xóa ghi chú và xác nhận của hai phía trong ca mẫu này. Các ca nhập được giữ nguyên.','Clear both sides of this demo only. Imports are preserved.')}</p><button className="primary" onClick={()=>action(async()=>init((await api(sid+'/reset',{confirm:'demo'})).id))}>{t('Đặt lại ca mẫu','Reset demo')}</button></>}
 {(modal==='export'&&!lead||modal==='import'&&readOnly)&&<p>{t('Tài khoản này không có quyền thực hiện thao tác.','Your role cannot perform this action.')}</p>}
 {modal==='export'&&lead&&info&&<ExportPane admin={admin} t={t} en={en} info={info}/>}
 {modal==='raw'&&d&&<>{d.ticket_count>20&&<div className="line"><button disabled={!itemOffset} onClick={()=>more(itemOffset-20)}>←</button>{itemOffset+1}–{itemOffset+d.tickets.length} / {d.ticket_count}<button disabled={itemOffset+20>=d.ticket_count} onClick={()=>more(itemOffset+20)}>→</button></div>}<p>{t('Chỉ giữ trường đối soát. Nội dung mô tả và log thô không được lưu.','Only review fields are retained. Raw logs and descriptions are excluded.')}</p><pre>{JSON.stringify({policy:info?.policy,id:d.id,event:d.event,tickets:d.tickets,journal:d.facts,issues:d.issues,gaps:d.gaps,needs:d.needs,proof:d.proof},null,2)}</pre><button className="link" onClick={()=>popup('coverage')}>{captions.coverage}<ArrowUpRight/></button></>}
 {modal==='history'&&d&&info&&<><p>{t('Mốc nguồn theo ICT. Lịch sử quyết định sử dụng giờ lưu trên máy.','Source times in ICT. Decisions use actual local save times.')}</p>
 {d.series.map((v,i)=><button key={v.sid} className="choice" onClick={()=>action(async()=>{const other=await api(v.sid+'/item?eid='+encodeURIComponent(d.id));change(v.sid);skip(other.page_offset);select(d.id);openMobile(true)})}><code>{clock(v.cutoff,true)}</code>{v.scope} · {v.owner||'—'} · {v.complete?t('Đủ nguồn','Covered'):t('Thiếu nguồn','Source gap')} <ArrowRight/></button>)}
 {points(d,info,t).map((v,i)=><div key={i} className="log"><code>{clock(v.raw,true)}</code>{v.text}</div>)}
 {d.group_history.map((g:Any,n:number)=><div className="log" key={'g'+n}>{g.isolated===1?t('Tách nhóm','Split'):t('Hoàn tác tách nhóm','Undo split')} · {clock(g.stamp,true)} ICT</div>)}
 {d.history.map((v,i)=><div className="log" key={i}><b>{label(v.choice)} · {v.owner}</b><p>{v.note}</p><small>{clock(v.when,true)} ICT　→　{clock(v.due,true)} ICT</small></div>)}
 {!d.history.length&&<p>{t('Chưa có quyết định được lưu.','No decision saved.')}</p>}</>}
 {modal==='coverage'&&info&&<><p>{t('Biên nhận xác minh nội dung theo khai báo của bên xuất. Quyền xem và lịch sử nguồn cần được kiểm tra riêng.','Receipts check declared content. Verify source access and history independently.')}</p>
 {gap&&<p className="error">{missingText}</p>}{info.unknown_count>0&&<button className="link" onClick={()=>{close();view('room');switchTab('verify');query('')}}><AlertCircle/>{info.unknown_count+' '+t('hồ sơ cần xác minh','records to verify')}<ArrowRight/></button>}
 {Object.entries(info.coverage).map(([k,val])=>{let v=val as Any;return <div className="log" key={k}><h3>{k==='tickets'?'Ticket':t('Sự kiện','Events')} · {v.count}</h3><b className={v.complete?'ok':'warn'}>{v.complete?t('Đủ theo khai báo','Declared complete'):t('Chưa đủ','Insufficient')}</b><p>{clock(v.at,true)} ICT　/　{v.pages||'—'} {t('trang','pages')}</p><pre>{v.source_id}　{v.export_id}{'\n'}SHA-256　{v.sha256||'—'}</pre></div>})}
 <p>{info.org||'P1'} · {info.policy} · {info.adapter} · {info.scope} · {info.filter_id||'—'} · {info.reason_count} {t('lý do','reasons')} · {info.unique_ids} ID</p>
 {info.connector&&<><h3>{t('Đọc thử trên máy','Simulated pull')}</h3><pre>{JSON.stringify(info.connector,null,2)}</pre></>}
 <p>{t('Nhập tại máy','Local arrival')} · {clock(info.arrived,true)} ICT</p>{info.context_sha256&&<pre>{t('Nhật ký bổ sung','Context')} · SHA-256　{info.context_sha256}</pre>}
 <p>{t('Chỉ hỗ trợ rà soát ca. Không có kết nối SIEM.','Shift review only. No SIEM connection.')}</p></>}
 {modal==='handoff'&&info&&<>
 <button className="link" onClick={()=>popup('proofs')}><ShieldCheck/>{t('Duyệt chứng từ','Evidence review')} · {info.submitted} {t('đợi duyệt','pending')} · {info.verified} {t('đã duyệt','approved')}</button><p>{me?t('Giờ chốt được giữ nguyên. Kho nhóm ghi nhận bằng tài khoản đang đăng nhập.','The cutoff is fixed. The signed-in account records acceptance.'):t('Bàn giao giữ nguyên mốc đối soát. Ghi nhận nhận việc tại máy, không xác thực danh tính.','Handover preserves the reviewed cutoff. Local acceptance does not authenticate identity.')}</p>
 <div className="log">{info.pending} {t('việc chưa ghi quyết định','decisions pending')} · {info.gap_ids??info.unknown_count} {t('hồ sơ thiếu chứng cứ','evidence gaps')}</div>
 <Gate info={info} {...props} open={()=>{if(gap)popup('coverage');else{close();view('room');switchTab('gaps');query('')}}}/>
 {missingText&&<p className="error">{missingText}</p>}
 <Take info={{...info,member:me?.name,can_assume:info.can_assume&&lead}} t={t} send={v=>action(async()=>{await api(sid+'/assume',v);refresh(n=>n+1);notify(t('Đã nhận việc tồn. Hồ sơ vẫn mở.','Follow-up taken. Record remains open.'))})}/>
 {!!info.pending&&<button className="link" onClick={()=>{close();view('room');switchTab('pending');query('')}}>{t('Xem việc chưa ghi','View undecided')}<ArrowRight/></button>}
 {!info.parent?<><p>{t("Mở ca nhận sẽ khóa bản giao. Chỉ chuyển các quyết định đã lưu. Nháp sẽ ở lại bản giao.","Opening the receiving copy locks this shift. Drafts stay here. Only saved decisions transfer.")}</p>
 <button className="primary" id="next" disabled={!lead||info.submitted>0} onClick={()=>action(async()=>init((await api(sid+'/next',{})).id))}>{t('Mở ca nhận','Open incoming shift')}<ArrowRight/></button></>:info.ack?<p className="ok">{t('Đã xác nhận','Acknowledged')} · {info.ack.owner} · {clock(info.ack.at,true)} ICT</p>:
 <form onSubmit={e=>{e.preventDefault();const owner=new FormData(e.currentTarget).get('owner');action(async()=>{await api(sid+'/accept',{owner});refresh(v=>v+1);close();notify(t('Đã nhận ca','Shift accepted'))})}}><label>{t('Mã trưởng ca nhận','Receiving lead ID')}<input name="owner" required defaultValue={me?.name} readOnly={!!me}/></label><button id="accept" className="primary" disabled={!lead||!info.can_confirm}><UserRoundCheck/>{t('Xác nhận đủ hồ sơ','Confirm complete record')}</button></form>}
 <button disabled={!lead} className="link" onClick={()=>popup('export')}><Download/>{captions.export}</button></>}
 </Dialog>}
 </div>
}
const root=createRoot(document.getElementById('root')!)
fetch('/deployment',{cache:'no-store'}).then(async r=>{
 if(!r.ok)throw Error()
 const cfg=await r.json()
 root.render(cfg.business?<Office cfg={cfg} desk={<App business/>}/>:<App/>)
}).catch(()=>root.render(<p role="alert">Không thể đọc cấu hình. <button onClick={()=>location.reload()}>Tải lại</button></p>))
