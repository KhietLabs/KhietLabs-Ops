import React,{useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowRight,ArrowUpRight,ArrowLeft,AlertCircle,Check,CheckCircle2,ChevronDown,ChevronLeft,ChevronRight,Clock3,Download,FileInput,Languages,Search,Sun,Moon,Database,Ticket,Activity,RefreshCw,ClipboardList,Inbox,ShieldAlert,UserRoundCheck,PanelLeft,Globe2,FileClock,BookmarkCheck,RotateCcw,ArrowUpDown,ArrowRightLeft,CalendarDays,X} from 'lucide-react'
import {api,Any,Detail,Page,Row,Terms,Shift,clock,keyOf,title} from './types'
import {Dialog,ExportPane,ImportForm} from './Forms'
import {ChartGantt,Newspaper,ListFilter,ShieldQuestion} from 'lucide-react'
import {Panel} from './Draft'
import {Evidence,heading,points,relative} from './Evidence'
import '@fontsource-variable/inter/wght.css'
import '@fontsource/be-vietnam-pro/600.css'
import './style.css'

function App(){
 const [en,english]=useState(localStorage.lang==='en'),[dark,night]=useState(localStorage.theme==='dark')
 const t=(v:string,e:string)=>en?e:v
 const [terms,setTerms]=useState<Terms>({}),[shifts,setShifts]=useState<Shift[]>([])
 const label=(k:string,a=false)=>terms[k]?.[(a?2:0)+Number(en)]??k
 const [sid,setId]=useState(0),[page,setPage]=useState<Page>(),[d,detail]=useState<Detail>(),[selected,select]=useState('')
 const [modal,popup]=useState(''),[mobile,openMobile]=useState(false),[state,filter]=useState(''),[offset,skip]=useState(0),[itemOffset,more]=useState(0)
 const [q,query]=useState(''),[search,find]=useState(''),[rev,refresh]=useState(0),[error,fail]=useState(''),[notice,notify]=useState(''),[busy,load]=useState(false)
 const searchBox=useRef<HTMLInputElement>(null),queue=useRef<HTMLDivElement>(null),sheet=useRef<HTMLDivElement>(null)
 const info=page?.info
 const change=(s:number)=>{seek(null);choose('');expand(false);pin(false);unfold('');localStorage.sid=s;setId(s);select('');detail(undefined);setPage(undefined);popup('');openMobile(false);query('');find('');skip(0);filter('');refresh(n=>n+1)}
 async function init(target?:number){
   const start=await api('start')
   setTerms(start.terms);setShifts(start.shifts)
   let id=target||Number(location.hash.split('/')[1])||Number(localStorage.sid)
   if(!start.shifts.some((s:Shift)=>s.id===id))id=start.shifts[0]?.id
   if(!id){const demo=await api('demo/noc',{});return init(demo.id)}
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
    if(reviewing){if(e.key==='Escape')seek(null);return}
    if(e.key==='Escape'&&panel){hidePanel();return}
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();openMobile(false);if(matchMedia('(max-width:760px)').matches)expand(false);setTimeout(()=>{searchBox.current?.focus();searchBox.current?.select()},0);return}
    if(e.key==='Escape'){if(q&&e.target===searchBox.current)query('');else back();return}
    if(/INPUT|TEXTAREA|SELECT/.test((e.target as HTMLElement)?.tagName))return
    if(e.key==='ArrowUp'||e.key==='ArrowDown'){
      e.preventDefault();let list=page?.items||[],i=list.findIndex(r=>r.id===selected)+(e.key==='ArrowDown'?1:-1)
      if(list[i]){select(list[i].id);focusRow(list[i].id)}
    }
    if(e.key==='Enter'&&e.target===document.body&&selected){openMobile(true);sheet.current?.focus()}
  }
  window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)
 })
 async function action(job:()=>Promise<void>){fail('');try{await job()}catch(e){fail((e as Error).message)}}
 const demo=(name:string)=>action(async()=>init((await api('demo/'+name,{})).id))
 const save=(v:Any)=>action(async()=>{await api(sid+'/save',v);refresh(n=>n+1);notify(t('Đã lưu quyết định trên máy','Decision saved locally'))})
 function switchTab(x:string){skip(0);filter(x);queue.current?.scrollTo(0,0);openMobile(false)}
 const props={t,label}
 const gap=info?.coverage_reasons?.length>0
 const missingText=(info?.coverage_reasons||[]).map((k:string)=>k.split('.').map(x=>x==='events'?t('Sự kiện','Events'):x==='tickets'?'Ticket':label(x)).join(' · ')).join(' / ')
 const close=()=>{popup('');fail('')}
 const errMsg=error==='conflict'?t('Hồ sơ đã thay đổi. Tải lại trước khi sửa.','Record changed. Reload before editing.'):error==='identifier'?t('Dùng mã người nhận không dấu, không có khoảng trắng.','Use an ASCII owner code without spaces.'):error==='note'?t('Cần ghi chú bàn giao.','A note is required.'):t('Không thể hoàn tất','Unable to complete')+' · '+error
 const err=error&&<div className="error" role="alert">{errMsg} <button className="link" onClick={()=>{close();sid?refresh(n=>n+1):init().catch(e=>fail(e.message))}}><RefreshCw size={14}/>{t('Tải lại','Retry')}</button></div>
 const captions:Record<string,string>={points:t('Mốc đã biết','Known records'),shift:t('Chọn ca trực','Select shift'),raw:t('Bản ghi nguồn đã lược dữ liệu','Minimized source records'),history:t('Nhật ký xử lý','Decision history'),coverage:t('Chất lượng dữ liệu','Source coverage'),export:t('Xuất biên bản','Export report'),import:t('Nhập ca trực','Import shift'),handoff:t('Bàn giao ca','Shift handover'),reset:t('Đặt lại ca mẫu?','Reset this demo?')}
 const [mode,view]=useState(location.hash.includes('brief')?'brief':'room')
 const [dense,compact]=useState(false),[pinned,pin]=useState(false),[panel,expand]=useState(false),[choice,choose]=useState('')
 const [replay,seek]=useState<number|null>(null),[inline,unfold]=useState(''),[fold,collapse]=useState(false)
 const reviewing=replay!==null
 const prev=useRef(selected)
 useEffect(()=>{if(selected!==prev.current){prev.current=selected;seek(null);choose('');if(!pinned)expand(false)}},[selected])
 useEffect(()=>{if(selected&&sid)history.replaceState(null,'','#'+mode+'/'+sid+'/'+encodeURIComponent(selected))},[mode,selected,sid])
 function showPanel(k=''){choose(k);expand(true);openMobile(true)}
 function hidePanel(){expand(false);pin(false);requestAnimationFrame(()=>document.getElementById('decide')?.focus())}
 function chooseRow(r:Row){select(r.id);openMobile(true);if(mode==='brief')unfold(k=>k===r.id?'':r.id)}
 const groups=[['action',t('Cần xử lý trước','Priority')],['verify',t('Chờ xác minh','To verify')],['clear',t('Theo dõi','Monitor')]]
 const selectedDetail=d&&d.id===selected?d:null
 const cur=info&&selectedDetail
 const renderRow=(r:Row)=>{
   const due=r.decision?.due||r.facts.notice_due||r.due
   const reason=keyOf(r)
   const headline=r.facts.kind==='login'?label('login'):label(reason)
   const urgent=!r.decision&&(r.reasons.includes('notice_overdue')||r.reasons.includes('check_due'))
   return <button className={'row '+r.status} id={'row-'+r.id} key={r.id} title={label(reason)+(r.needs.length?' · '+label('verify'):'')} aria-current={selected===r.id} onClick={()=>chooseRow(r)}>
   <i/><div><div className="line"><b>{headline}</b>{r.saved&&<BookmarkCheck className="ok push"/>}{!!r.needs.length&&<AlertCircle className="warn"/>}</div>
   <div className="rowMeta"><code>#{r.id}</code><span>{r.decision?.owner||r.owner||'—'}</span><time className={urgent?'red':''}>{relative(due,info!.cutoff,t)}</time></div></div></button>
 }
 const pager=page&&<div className="pager"><span>{page.items.length?page.start+1:0}–{page.start+page.items.length} / {page.count}</span><button className="tool push" aria-label="←" disabled={busy||!offset} onClick={()=>{skip(offset-40);queue.current?.scrollTo(0,0)}}><ChevronLeft/></button><button className="tool" data-page="next" aria-label="→" disabled={busy||offset+40>=page.count} onClick={()=>{skip(offset+40);queue.current?.scrollTo(0,0)}}><ChevronRight/></button></div>
 const filters=<div className="filters"><select id="filter" value={state} onChange={e=>switchTab(e.target.value)} aria-label={t('Lọc hồ sơ','Filter records')}>{[['',t('Tất cả','All')],['open',t('Việc tồn','Open')],['pending',t('Chưa lưu','Undecided')],['action',t('Xử lý','Act')],['verify',t('Xác minh','Verify')],['clear',t('Theo dõi','Monitor')]].map(([k,v])=><option key={k} value={k}>{v}</option>)}</select><button className="tool" id="compact" title={t('Thu gọn','Compact')} aria-pressed={dense} onClick={()=>compact(!dense)}><ListFilter/></button></div>
 const empty=<div className="blank"><Inbox/>{t('Không có kết quả','No results')}<button className="link" onClick={()=>{query('');switchTab('')}}>{t('Xóa bộ lọc','Clear filters')}</button></div>
 const panelContent=panel&&cur&&info&&!reviewing&&<Panel key={sid+':'+cur.id+':'+cur.revision} {...props} d={cur} info={info} pin={pinned} toggle={()=>pin(!pinned)} close={hidePanel} choice={choice} done={()=>{choose('');if(!pinned)hidePanel();refresh(n=>n+1);notify(t('Đã lưu quyết định tại máy','Decision saved locally'))}}/>
 const toolbar=cur&&info&&!reviewing&&<footer><div className="owner"><UserRoundCheck/><div><small>{cur.decision?t('Đã lưu tại máy','Saved locally'):t('Trên ticket','On ticket')}</small><b>{cur.decision?.owner||cur.tickets[0]?.owner||t('Chưa giao','Unassigned')}</b></div></div>
 {!panel&&<><button className="outline push" id="verify" disabled={!!info.child||!!info.ack} onClick={()=>showPanel('verify')}><ShieldQuestion/>{t('Xác minh','Verify')}</button>
 <button id="decide" className="primary" onClick={()=>showPanel()}>{info.child||info.ack?t('Xem quyết định','Decision'):cur.draft?t('Tiếp tục nháp','Resume draft'):cur.decision?t('Sửa quyết định','Edit decision'):t('Ghi quyết định','Decide')}<ArrowRight/></button></>}
 <button id="handoff" className="outline" onClick={()=>popup('handoff')}><ArrowRightLeft/>{info.ack?t('Đã nhận','Received'):t('Bàn giao','Handover')}</button></footer>
 const rail=(key:string,text:string,I:any,on:()=>void)=><button key={key} id={key} className="railBtn" aria-label={text} title={text} onClick={on} aria-current={mode===key}><I/></button>
 const brief=mode==='brief'
 return <div className={'app '+(dense?'dense ':'')+(mobile?'detail ':'')+(panel?'expanded ':'')+(fold?'fold ':'')+(reviewing?'replaying ':'')+(brief?'bulletin ':'')}>
 {!reviewing&&<nav><a href="/overview.html" aria-label="KhietLabs Ops"><img src={new URL('./mark.svg',import.meta.url).href}/></a>
 {rail('room',t('Điều tra','Investigate'),ChartGantt,()=>{view('room');unfold('');back()})}
 {rail('brief',t('Bản tin đổi ca','Shift digest'),Newspaper,()=>{view('brief');expand(false);pin(false);openMobile(false)})}
 <div className="divider"/>
 {rail('import',captions.import,FileInput,()=>popup('import'))}
 {rail('export',captions.export,Download,()=>popup('export'))}
 <div className="grow"/>
 {rail('theme',t('Đổi giao diện','Theme'),dark?Sun:Moon,()=>night(!dark))}
 <button className="railBtn" id="language" onClick={()=>english(!en)}>{en?'VI':'EN'}</button>
 </nav>}
 <header><div className="brand">KhietLabs <span>Ops</span></div>
 {!reviewing&&<><button id="shift" onClick={()=>popup('shift')}><b>{info?title(info,en)+(info.parent?t(' · Nhận',' · In'):''):'…'}</b><ChevronDown/></button>
 {info?.simulated&&<small className="demo">{t('Mô phỏng','Demo')}</small>}
 <label className="search"><Search/><input type="search" maxLength={100} value={q} placeholder={t('Tìm ID, ticket, người nhận','Find ID, ticket, owner')} ref={searchBox} onChange={e=>{query(e.target.value);filter('');openMobile(false);if(matchMedia('(max-width:760px)').matches)expand(false)}}/>{!q&&<kbd>Ctrl K</kbd>}</label>
 {info&&<><div className="cutoff"><Clock3/><span>{clock(info.cutoff,true).slice(0,10)}</span><b>{clock(info.cutoff)} ICT</b></div>
 <button id="coverage" title={captions.coverage} className={gap||info.unknown_count?'warn':'ok'} onClick={()=>popup('coverage')}>{gap||info.unknown_count?<AlertCircle/>:<CheckCircle2/>}{gap||info.unknown_count?t('Chỉ nháp','Draft only'):t('Đủ hai nguồn','Both sources')}<ChevronDown/></button></>}</>}
 {reviewing&&<button className="link push" onClick={()=>seek(null)}><ArrowLeft/>{t('Thoát xem lại','Exit replay')}</button>}
 </header>
 {notice&&!reviewing&&<div className="toast" role="status">{notice}</div>}{!modal&&err}
 {info&&page?<main>
 {!reviewing&&!brief&&<aside><div className="line sideHead"><h2>{t('Việc trong ca','Queue')}</h2>{filters}</div>
 <div className="queue" aria-busy={busy} ref={queue}>{!page.items.length&&empty}
 {groups.map(([k,v])=>{let items=page.items.filter(r=>r.status===k);return items.length?<React.Fragment key={k}><div className="groupHead"><span>{v}</span><b>{items.length}</b></div>{items.map(renderRow)}</React.Fragment>:null})}</div>
 {pager}</aside>}
 {brief?<article className="digest" ref={sheet}><div className="line"><span className="kicker">{t('Bản tin đổi ca','Shift digest')}　 /　{clock(info.cutoff,true)} ICT</span>{filters}</div>
 <h1>{info.pending+t(' việc chờ quyết định, ',' awaiting decisions, ')+info.unknown_count+t(' cần xác minh.',' to verify.')}</h1><p className="intro">{t('Theo dịch vụ và đầu mối · ','By service and owner · ')}{page.count} {t('kết quả','matches')}</p>
 <button className="primary" onClick={()=>popup('handoff')}>{t('Bàn giao','Handover')}<ArrowRight/></button>
 {!page.items.length&&empty}
 {[...new Set(page.items.map(r=>r.facts.service||r.facts.kind||info.scope))].map(k=><section key={k}><h3>{k==="carrier"?t("Nhà mạng","Carrier"):k==="lab"?t("Hạ tầng","Infrastructure"):k}</h3>{page.items.filter(r=>(r.facts.service||r.facts.kind||info.scope)===k).map(r=><div key={r.id}>{renderRow(r)}
 {inline===r.id&&selected===r.id&&cur&&<div className="inline"><h3>{heading(cur,info,t,label)[0]}</h3><p>{heading(cur,info,t,label)[1]}</p><p><code>{r.ticket}</code>　{r.decision?.owner||r.owner||'—'}　{clock(r.decision?.due||r.due,true)}</p><button className="link" onClick={()=>popup('raw')}>{t('Bản ghi nguồn','Source records')}</button>　<button className="link" onClick={()=>{view('room');openMobile(true)}}>{t('Điều tra','Investigate')}<ArrowRight/></button></div>}</div>)}</section>)}
 <h3>{t('Cam kết đã lưu trên trang','Saved commitments on this page')}</h3>{page.items.filter(r=>r.saved).map(r=><p key={r.id}>#{r.id}　{r.decision?.owner}　{clock(r.decision?.due,true)} ICT</p>)}{!page.items.some(r=>r.saved)&&<p>—</p>}{pager}</article>:
 <div className="desk"><div className="sheet" ref={sheet} tabIndex={-1}>
 {!reviewing&&<button className="link mobileBack" onClick={back}><ArrowLeft/>{t('Danh sách','Queue')}</button>}
 {!reviewing&&<button id="collapse" className="tool" title={t('Ẩn hoặc hiện danh sách','Toggle queue')} onClick={()=>collapse(!fold)}><PanelLeft/></button>}
 {cur?<Evidence key={sid+selected} {...props} d={cur} info={info} replay={replay} seek={seek} open={popup} group={()=>action(async()=>{await api(sid+'/group',{eid:cur.id,split:!cur.split});refresh(n=>n+1)})}/>:<div className="blank">{selected||busy?t('Đang tải…','Loading…'):t('Chưa chọn hồ sơ','No selection')}</div>}</div>{toolbar}</div>}
 {panelContent}</main>:<div className="blank">{t('Đang mở ca…','Loading…')}</div>}

 {modal&&<Dialog close={close} title={captions[modal]}>
 {err}
 {modal==='points'&&info&&d&&points(d,info,t).filter(v=>v.known<=(replay??Date.parse(info.cutoff))).map(x=><div key={x.key} className="log"><b>{x.text}</b><code>{x.key}　{x.raw}</code></div>)}
 {modal==='import'&&<ImportForm t={t} send={async args=>init((await api('import',args)).id)}/>}
 {modal==='shift'&&<><p>{t('Chọn kịch bản mô phỏng','Choose a simulation')}</p>
 <button className="choice" id="demo-security" onClick={()=>demo('security')}><ShieldAlert/>SOC · {t('Ba ca đăng nhập','Three shifts')}</button>
 <button className="choice" id="demo-connector" onClick={()=>demo('connector')}><Database/>Zabbix × Jira · {t('Máy chủ mô phỏng','Local simulator')}</button>
 {['noc','soc','base'].map((s,i)=><button className="choice" id={'demo-'+s} key={s} onClick={()=>demo(s)}>{i===1?<ShieldAlert/>:<Activity/>}{[t('NOC · Có nhật ký bổ sung','NOC · With shift journal'),t('SOC · Đăng nhập bất thường','SOC · Unusual sign-in'),t('NOC · Hai nguồn P0','NOC · P0 sources only')][i]}<ArrowRight/></button>)}
 <h3>{t('Ca đã lưu trên máy','Local shifts')}</h3>{shifts.map(s=><button className="choice" key={s.id} onClick={()=>change(s.id)}>{s.family==='import'?<Database/>:<FileClock/>}{title(s,en)} · {(s as Any).org&&s.family==='import'?(s as Any).org+' · ':''}{s.parent?t('Ca nhận','Incoming'):t('Ca giao','Outgoing')} · #{s.id} · {clock((s as Any).cutoff,true)}{s.id===sid&&<Check/>}</button>)}
 {info?.family!=='import'&&<button className="link bad" id="reset" onClick={()=>popup('reset')}><RotateCcw/>{t('Đặt lại ca mẫu này','Reset this demo')}</button>}</>}
 {modal==='reset'&&<><p>{t('Xóa ghi chú và xác nhận của hai phía trong ca mẫu này. Các ca nhập được giữ nguyên.','Clear both sides of this demo only. Imports are preserved.')}</p><button className="primary" onClick={()=>action(async()=>init((await api(sid+'/reset',{confirm:'demo'})).id))}>{t('Đặt lại ca mẫu','Reset demo')}</button></>}
 {modal==='export'&&info&&<ExportPane t={t} en={en} info={info}/>}
 {modal==='raw'&&d&&<>{d.ticket_count>20&&<div className="line"><button disabled={!itemOffset} onClick={()=>more(itemOffset-20)}>←</button>{itemOffset+1}–{itemOffset+d.tickets.length} / {d.ticket_count}<button disabled={itemOffset+20>=d.ticket_count} onClick={()=>more(itemOffset+20)}>→</button></div>}<p>{t('Chỉ giữ trường đối soát. Nội dung mô tả và log thô không được lưu.','Only review fields are retained. Raw logs and descriptions are excluded.')}</p><pre>{JSON.stringify({policy:info?.policy,id:d.id,event:d.event,tickets:d.tickets,journal:d.facts,issues:d.issues,needs:d.needs,proof:d.proof},null,2)}</pre><button className="link" onClick={()=>popup('coverage')}>{captions.coverage}<ArrowUpRight/></button></>}
 {modal==='history'&&d&&info&&<><p>{t('Mốc nguồn theo ICT. Lịch sử quyết định sử dụng giờ lưu trên máy.','Source times in ICT. Decisions use actual local save times.')}</p>
 {d.series.map((v,i)=><button key={v.sid} className="choice" onClick={()=>action(async()=>{const other=await api(v.sid+'/item?eid='+encodeURIComponent(d.id));change(v.sid);skip(other.page_offset);select(d.id);openMobile(true)})}><code>{clock(v.cutoff,true)}</code>{v.scope} · {v.owner||'—'} · {v.complete?t('Đủ nguồn','Covered'):t('Thiếu nguồn','Source gap')} <ArrowRight/></button>)}
 {points(d,info,t).map((v,i)=><div key={i} className="log"><code>{clock(v.raw,true)}</code>{v.text}</div>)}
 {d.history.map((v,i)=><div className="log" key={i}><b>{label(v.choice)} · {v.owner}</b><p>{v.note}</p><small>{clock(v.when,true)} ICT　→　{clock(v.due,true)} ICT</small></div>)}
 {!d.history.length&&<p>{t('Chưa có quyết định được lưu.','No decision saved.')}</p>}</>}
 {modal==='coverage'&&info&&<><p>{t('Biên nhận xác minh nội dung theo khai báo của bên xuất. Quyền xem và lịch sử nguồn cần được kiểm tra riêng.','Receipts check declared content. Verify source access and history independently.')}</p>
 {gap&&<p className="error">{missingText}</p>}{info.unknown_count>0&&<button className="link" onClick={()=>{close();switchTab('verify');query('')}}><AlertCircle/>{info.unknown_count+' '+t('hồ sơ cần xác minh','records to verify')}<ArrowRight/></button>}
 {Object.entries(info.coverage).map(([k,val])=>{let v=val as Any;return <div className="log" key={k}><h3>{k==='tickets'?'Ticket':t('Sự kiện','Events')} · {v.count}</h3><b className={v.complete?'ok':'warn'}>{v.complete?t('Đủ theo khai báo','Declared complete'):t('Chưa đủ','Insufficient')}</b><p>{clock(v.at,true)} ICT　/　{v.pages||'—'} {t('trang','pages')}</p><pre>{v.source_id}　{v.export_id}{'\n'}SHA-256　{v.sha256||'—'}</pre></div>})}
 <p>{info.org||'P1'} · {info.policy} · {info.adapter} · {info.scope} · {info.filter_id||'—'} · {info.reason_count} {t('lý do','reasons')} · {info.unique_ids} ID</p>
 {info.connector&&<><h3>{t('Đọc thử trên máy','Simulated pull')}</h3><pre>{JSON.stringify(info.connector,null,2)}</pre></>}
 <p>{t('Nhập tại máy','Local arrival')} · {clock(info.arrived,true)} ICT</p>{info.context_sha256&&<pre>{t('Nhật ký bổ sung','Context')} · SHA-256　{info.context_sha256}</pre>}
 <p>{t('Chỉ hỗ trợ rà soát ca. Không có kết nối SIEM.','Shift review only. No SIEM connection.')}</p></>}
 {modal==='handoff'&&info&&<><p>{t('Bàn giao giữ nguyên mốc đối soát. Ghi nhận nhận việc tại máy, không xác thực danh tính.','Handover preserves the reviewed cutoff. Local acceptance does not authenticate identity.')}</p>
 <div className="log">{info.pending} {t('việc chưa ghi quyết định','decisions pending')} · {info.unknown_count} {t('cần xác minh','unverified')}</div>
 {!info.eligible_for_review&&<p className="error">{t('Chỉ chuyển nháp. Cần bổ sung dữ liệu.','Draft transfer only. Supply missing evidence.')} {missingText}</p>}
 {!!info.pending&&<button className="link" onClick={()=>{close();switchTab('pending');query('')}}>{t('Xem việc chưa ghi','View undecided')}<ArrowRight/></button>}
 {!info.parent?<><p>{t("Mở ca nhận sẽ khóa bản giao. Chỉ chuyển các quyết định đã lưu. Nháp sẽ ở lại bản giao.","Opening the receiving copy locks this shift. Drafts stay here. Only saved decisions transfer.")}</p>
 <button className="primary" id="next" onClick={()=>action(async()=>init((await api(sid+'/next',{})).id))}>{t('Mở ca nhận','Open incoming shift')}<ArrowRight/></button></>:info.ack?<p className="ok">{t('Đã xác nhận','Acknowledged')} · {info.ack.owner} · {clock(info.ack.at,true)} ICT</p>:
 <form onSubmit={e=>{e.preventDefault();const owner=new FormData(e.currentTarget).get('owner');action(async()=>{await api(sid+'/accept',{owner});refresh(v=>v+1);close();notify(t('Đã nhận ca','Shift accepted'))})}}><label>{t('Mã trưởng ca nhận','Receiving lead ID')}<input name="owner" required/></label><button id="accept" className="primary" disabled={!info.can_confirm}><UserRoundCheck/>{t('Xác nhận nhận ca tại máy','Acknowledge locally')}</button></form>}
 <button className="link" onClick={()=>popup('export')}><Download/>{captions.export}</button></>}
 </Dialog>}
 </div>
}
createRoot(document.getElementById('root')!).render(<App/>)

