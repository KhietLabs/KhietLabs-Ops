import React,{useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowRight,ArrowUpRight,ArrowLeft,AlertCircle,Check,CheckCircle2,ChevronDown,ChevronLeft,ChevronRight,Clock3,Download,FileInput,Languages,Search,Sun,Moon,Database,Ticket,Activity,RefreshCw,ClipboardList,Inbox,ShieldAlert,UserRoundCheck,PanelLeft,Globe2,FileClock,BookmarkCheck,RotateCcw,ArrowUpDown,ArrowRightLeft,CalendarDays,X} from 'lucide-react'
import {api,Any,Detail,Page,Row,Terms,Shift,clock,keyOf,title} from './types'
import {Decision,Dialog,ExportPane,ImportForm} from './Forms'
import {Evidence,Icon,Status,timeline} from './Evidence'
import '@fontsource-variable/inter/wght.css'
import '@fontsource/be-vietnam-pro/600.css'
import './style.css'

function App(){
 const [en,english]=useState(localStorage.lang==='en'),[dark,night]=useState(localStorage.theme==='dark')
 const t=(v:string,e:string)=>en?e:v
 const [terms,setTerms]=useState<Terms>({}),[shifts,setShifts]=useState<Shift[]>([])
 const label=(k:string,a=false)=>terms[k]?.[(a?2:0)+Number(en)]??k
 const [sid,setId]=useState(0),[page,setPage]=useState<Page>(),[d,detail]=useState<Detail>(),[selected,select]=useState('')
 const [modal,popup]=useState(''),[mobile,openMobile]=useState(false),[state,filter]=useState('open'),[offset,skip]=useState(0),[itemOffset,more]=useState(0)
 const [q,query]=useState(''),[search,find]=useState(''),[rev,refresh]=useState(0),[error,fail]=useState(''),[notice,notify]=useState(''),[busy,load]=useState(false)
 const searchBox=useRef<HTMLInputElement>(null),queue=useRef<HTMLDivElement>(null),sheet=useRef<HTMLDivElement>(null)
 const info=page?.info
 const change=(s:number)=>{localStorage.sid=s;setId(s);select('');detail(undefined);setPage(undefined);popup('');openMobile(false);query('');find('');skip(0);filter('open');refresh(n=>n+1)}
 async function init(target?:number){
   const start=await api('start')
   setTerms(start.terms);setShifts(start.shifts)
   let id=target||Number(localStorage.sid)
   if(!start.shifts.some((s:Shift)=>s.id===id))id=start.shifts[0]?.id
   if(!id){const demo=await api('demo/noc',{});return init(demo.id)}
   change(id)
 }
 useEffect(()=>{init().catch(e=>fail(e.message))},[])
 useEffect(()=>{document.documentElement.dataset.theme=localStorage.theme=dark?'dark':'light';document.documentElement.lang=localStorage.lang=en?'en':'vi'},[dark,en])
 useEffect(()=>{const timeout=setTimeout(()=>{find(q);skip(0)},140);return()=>clearTimeout(timeout)},[q])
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
 function back(){openMobile(false);focusRow(selected)}
 useEffect(()=>{
  const key=(e:KeyboardEvent)=>{
    if(modal)return
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();openMobile(false);setTimeout(()=>{searchBox.current?.focus();searchBox.current?.select()},0);return}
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
 const captions:Record<string,string>={shift:t('Chọn ca trực','Select shift'),raw:t('Bản ghi nguồn đã lược dữ liệu','Minimized source records'),history:t('Nhật ký xử lý','Decision history'),coverage:t('Chất lượng dữ liệu','Source coverage'),export:t('Xuất biên bản','Export report'),import:t('Nhập ca trực','Import shift'),handoff:t('Bàn giao ca','Shift handover'),reset:t('Đặt lại ca mẫu?','Reset this demo?')}
 return <div className={'app '+(mobile?'show-detail':'')}>
 <header>
  <div className="brand"><img src={new URL('./mark.svg',import.meta.url).href} alt=""/>KhietLabs <span>Ops</span></div><div className="product">Shift Review</div>
  <div className="tools">
  <button className="icon" id="theme" title={t('Giao diện sáng hoặc tối','Toggle theme')} aria-label={t('Đổi giao diện','Toggle theme')} onClick={()=>night(!dark)}>{dark?<Sun/>:<Moon/>}</button>
  <button className="language" id="language" onClick={()=>english(!en)} title={en?'Tiếng Việt':'English'}><Globe2/>{en?'VI':'EN'}</button>
  <div className="split"/>
  <button className="outline" id="import" aria-label={captions.import} title={captions.import} onClick={()=>popup('import')}><FileInput/><span>{t('Nhập tệp','Import')}</span></button>
  <button className="primary" id="export" aria-label={captions.export} title={captions.export} disabled={!info} onClick={()=>popup('export')}><Download/><span>{captions.export}</span></button>
  </div>
 </header>
 {!modal&&err}
 {notice&&<div className="toast" role="status"><CheckCircle2/>{notice}</div>}
 {info&&page?<><nav>
  <button id="shift" title={title(info,en)} onClick={()=>popup('shift')}><span className="square"><ArrowRightLeft/></span><span className="shiftTitle">{title(info,en)}</span>{info.parent?' · '+t('Nhận','In'):''}<ChevronDown size={15}/></button>
  {info.simulated&&<span className="demo">{t('Mô phỏng','Demo')}</span>}
  <span className="cut"><CalendarDays/>{clock(info.cutoff,true).slice(0,10)} <span>·</span> {t('Chốt','Cut')} <b>{clock(info.cutoff)} ICT</b></span>
  <button id="coverage" onClick={()=>popup('coverage')} title={captions.coverage}>
  {['events','tickets'].map((k,i)=>{const x=info.coverage[k];return <span key={k} className={x.complete?'ok':'warn'}>{x.complete?<CheckCircle2/>:<AlertCircle/>}{i?'Ticket':t('Sự kiện','Events')} <b>{x.count}</b></span>})}<ChevronRight size={14}/></button>
  <button className="soft" id="handoff" onClick={()=>popup('handoff')}><ClipboardList/>{info.ack?t('Đã nhận','Received'):t('Bàn giao','Handover')} <ArrowRight/></button></nav>
 {(gap||info.unknown_count>0)&&<button className="gap" onClick={()=>popup('coverage')}><AlertCircle/>{t('Chỉ lập nháp','Draft only')} · {missingText||info.unknown_count+' '+t('hồ sơ cần xác minh','records to verify')}</button>}
 <main>
 <aside>
 <div className="queueTop"><div className="sub"><h2>{t('Hàng đợi','Review queue')} <span className="count">{page.count}</span></h2>
 <select id="filter" value={state} onChange={e=>switchTab(e.target.value)} aria-label={t('Lọc hồ sơ','Filter records')}>
 {[['open',t('Việc tồn','Open')],['pending',t('Chưa lưu','Undecided')],['action',t('Cần xử lý','Action')],['verify',t('Xác minh','Verify')],['clear',t('Theo dõi','Monitor')],['',t('Tất cả','All')]].map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></div>
 <div className="search"><Search/><input type="search" aria-label={t('Tìm hồ sơ','Search records')} maxLength={128} ref={searchBox} value={q} onChange={e=>{query(e.target.value);if(e.target.value&&state==='open')filter('')}} placeholder={t('Tìm ID, ticket, người nhận','Find ID, ticket, owner')}/>{!q&&<kbd>Ctrl K</kbd>}</div></div>
 <div className="queue" ref={queue} aria-busy={busy}>
 {page.items.map((r:Row)=><button key={r.id} id={'row-'+r.id} className="queueRow" aria-current={selected===r.id} onClick={()=>{select(r.id);openMobile(true)}}>
 <Icon r={r}/><span className="rowMain"><b>{r.facts.kind==='login'&&<>{label('login')} · </>}{label(keyOf(r))}</b>
 <span className="ref"><code>#{r.id}</code>{r.ticket&&<code>{r.ticket}</code>}{r.owner&&<span>{r.owner}</span>}</span></span>
 <span className="rowRight">{r.needs.length>0&&<AlertCircle className="warn" size={14} aria-label={label("verify")}/>}{r.saved?<BookmarkCheck className="ok"/>:<time className={r.reasons.some(k=>['notice_overdue','check_due'].includes(k))?'bad':''}>{clock(r.facts.notice_due||r.due||r.facts.opened)}</time>}<ChevronRight/></span></button>)}
 {!page.items.length&&<div className="blank"><Inbox/>{t('Không có kết quả','No results')}<button className="link" onClick={()=>{query('');switchTab('')}}>{t('Xóa bộ lọc','Clear filters')}</button></div>}</div>
 <div className="pager"><span>{page.items.length?page.start+1:0}–{page.start+page.items.length} / {page.count}</span><button aria-label={t('Trang trước','Previous')} data-page="prev" disabled={busy||!offset} onClick={()=>{skip(offset-40);queue.current?.scrollTo(0,0)}}><ChevronLeft/></button><button aria-label={t('Trang sau','Next')} data-page="next" disabled={busy||offset+40>=page.count} onClick={()=>{skip(offset+40);queue.current?.scrollTo(0,0)}}><ChevronRight/></button></div>
 </aside>
 <div className="sheet" ref={sheet} tabIndex={-1}><button className="mobileBack" onClick={back}><ArrowLeft/>{t('Hàng đợi','Queue')}</button>
 {selected&&d&&d.id===selected?<div className="sheetGrid">
 <section key={selected} className="evidence"><Evidence {...props} d={d} info={info} source={()=>popup('raw')} history={()=>popup('history')} more={more} offset={itemOffset}/></section>
 <Decision key={sid+':'+d.id+':'+d.revision} {...props} d={d} info={info} save={save} open={()=>popup('history')}/>
 </div>:<div className="blank"><Inbox/>{selected||busy?t('Đang tải…','Loading…'):t('Không có hồ sơ phù hợp','No matching records')}</div>}</div>
 </main>
 <footer><span><span className="online"/> {t('Cục bộ','Local only')} <b>·</b> {t('Không đồng bộ mạng','Offline storage')}</span><span className="hints">↑ ↓　{t('Chọn việc','Select')}　　 Enter　{t('Mở','Open')}　　 Esc　{t('Quay lại','Back')}</span><span>{info.ack?t('Đã nhận cục bộ','Acknowledged locally'):info.pending+' '+t('việc chưa có quyết định','undecided items')}<b>·</b>{t('Xác nhận thủ công','Manual sign-off')}</span></footer>
 </>:!error&&<div className="blank">{t('Đang mở ca trực…','Loading shift…')}</div>}
 {modal&&<Dialog close={close} title={captions[modal]}>
 {err}
 {modal==='import'&&<ImportForm t={t} send={async args=>init((await api('import',args)).id)}/>}
 {modal==='shift'&&<><p>{t('Dữ liệu giả lập · chốt lúc 21:00 ICT ngày 14/12/2026','Synthetic data · 14 Dec 2026 at 21:00 ICT')}</p>
 {['noc','soc','base'].map((s,i)=><button className="choice" id={'demo-'+s} key={s} onClick={()=>demo(s)}>{i===1?<ShieldAlert/>:<Activity/>}{[t('NOC · Có nhật ký bổ sung','NOC · With shift journal'),t('SOC · Đăng nhập bất thường','SOC · Unusual sign-in'),t('NOC · Hai nguồn P0','NOC · P0 sources only')][i]}<ArrowRight/></button>)}
 <h3>{t('Ca đã lưu trên máy','Local shifts')}</h3>{shifts.map(s=><button className="choice" key={s.id} onClick={()=>change(s.id)}>{s.family==='import'?<Database/>:<FileClock/>}{title(s,en)} · {s.parent?t('Ca nhận','Incoming'):t('Ca giao','Outgoing')} · #{s.id}{s.id===sid&&<Check/>}</button>)}
 {info?.family!=='import'&&<button className="link bad" id="reset" onClick={()=>popup('reset')}><RotateCcw/>{t('Đặt lại ca mẫu này','Reset this demo')}</button>}</>}
 {modal==='reset'&&<><p>{t('Xóa ghi chú và xác nhận của hai phía trong ca mẫu này. Các ca nhập được giữ nguyên.','Clear both sides of this demo only. Imports are preserved.')}</p><button className="primary" onClick={()=>action(async()=>init((await api(sid+'/reset',{confirm:'demo'})).id))}>{t('Đặt lại ca mẫu','Reset demo')}</button></>}
 {modal==='export'&&info&&<ExportPane t={t} en={en} info={info}/>}
 {modal==='raw'&&d&&<><p>{t('Chỉ giữ trường đối soát. Nội dung mô tả và log thô không được lưu.','Only review fields are retained. Raw logs and descriptions are excluded.')}</p><pre>{JSON.stringify({event:d.event,tickets:d.tickets,journal:d.facts,issues:d.issues,needs:d.needs,proof:d.proof},null,2)}</pre><button className="link" onClick={()=>popup('coverage')}>{captions.coverage}<ArrowUpRight/></button></>}
 {modal==='history'&&d&&info&&<><p>{t('Mốc nguồn theo ICT. Lịch sử quyết định sử dụng giờ lưu trên máy.','Source times in ICT. Decisions use actual local save times.')}</p>
 {timeline(d,info,t).map((v,i)=><div key={i} className="log"><code>{clock(v.time,true)}</code> {v.name}</div>)}
 {d.history.map((v,i)=><div className="log" key={i}><b>{label(v.choice)} · {v.owner}</b><p>{v.note}</p><small>{clock(v.when,true)} ICT　→　{clock(v.due,true)} ICT</small></div>)}
 {!d.history.length&&<p>{t('Chưa có quyết định được lưu.','No decision saved.')}</p>}</>}
 {modal==='coverage'&&info&&<><p>{t('Biên nhận xác minh nội dung theo khai báo của bên xuất. Quyền xem và lịch sử nguồn cần được kiểm tra riêng.','Receipts check declared content. Verify source access and history independently.')}</p>
 {gap&&<p className="error">{missingText}</p>}{info.unknown_count>0&&<button className="link" onClick={()=>{close();switchTab('verify');query('')}}><AlertCircle/>{info.unknown_count+' '+t('hồ sơ cần xác minh','records to verify')}<ArrowRight/></button>}
 {Object.entries(info.coverage).map(([k,val])=>{let v=val as Any;return <div className="log" key={k}><h3>{k==='tickets'?'Ticket':t('Sự kiện','Events')} · {v.count}</h3><b className={v.complete?'ok':'warn'}>{v.complete?t('Đủ theo khai báo','Declared complete'):t('Chưa đủ','Insufficient')}</b><p>{clock(v.at,true)} ICT　/　{v.pages||'—'} {t('trang','pages')}</p><pre>{v.source_id}　{v.export_id}{'\n'}SHA-256　{v.sha256||'—'}</pre></div>})}
 <p>{info.adapter} · {info.scope} · {info.filter_id||'—'} · {info.reason_count} {t('lý do','reasons')} · {info.unique_ids} ID</p>
 {info.context_sha256&&<pre>{t('Nhật ký bổ sung','Context')} · SHA-256　{info.context_sha256}</pre>}
 <p>{t('Chỉ hỗ trợ rà soát ca. Không có kết nối SIEM.','Shift review only. No SIEM connection.')}</p></>}
 {modal==='handoff'&&info&&<><p>{t('Bàn giao giữ nguyên mốc đối soát. Ghi nhận nhận việc tại máy, không xác thực danh tính.','Handover preserves the reviewed cutoff. Local acceptance does not authenticate identity.')}</p>
 <div className="log">{info.pending} {t('việc chưa ghi quyết định','decisions pending')} · {info.unknown_count} {t('cần xác minh','unverified')}</div>
 {!info.eligible_for_review&&<p className="error">{t('Chỉ chuyển nháp. Cần bổ sung dữ liệu.','Draft transfer only. Supply missing evidence.')} {missingText}</p>}
 {!!info.pending&&<button className="link" onClick={()=>{close();switchTab('pending');query('')}}>{t('Xem việc chưa ghi','View undecided')}<ArrowRight/></button>}
 {!info.parent?<><p>{t('Mở ca nhận sẽ khóa bản giao và chuyển toàn bộ hồ sơ, ghi chú cùng lịch sử.','Opening the incoming shift locks the outgoing copy and transfers all records and notes.')}</p>
 <button className="primary" id="next" onClick={()=>action(async()=>init((await api(sid+'/next',{})).id))}>{t('Mở ca nhận','Open incoming shift')}<ArrowRight/></button></>:info.ack?<p className="ok">{t('Đã xác nhận','Acknowledged')} · {info.ack.owner} · {clock(info.ack.at,true)} ICT</p>:
 <form onSubmit={e=>{e.preventDefault();const owner=new FormData(e.currentTarget).get('owner');action(async()=>{await api(sid+'/accept',{owner});refresh(v=>v+1);close();notify(t('Đã nhận ca','Shift accepted'))})}}><label>{t('Mã trưởng ca nhận','Receiving lead ID')}<input name="owner" required/></label><button id="accept" className="primary" disabled={!info.can_confirm}><UserRoundCheck/>{t('Xác nhận nhận ca tại máy','Acknowledge locally')}</button></form>}
 <button className="link" onClick={()=>popup('export')}><Download/>{captions.export}</button></>}
 </Dialog>}
 </div>
}
createRoot(document.getElementById('root')!).render(<App/>)

