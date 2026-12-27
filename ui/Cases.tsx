import React,{useState,useEffect} from 'react'
import {ArrowDownToLine,ArrowUpRight,Check,ChevronRight,ChevronLeft,Clock3,Database,FileInput,FileCheck2,Inbox,Search,ShieldCheck,Ticket,UserCheck,History} from 'lucide-react'
import {api,Any,readPart} from './types'
import {Dialog} from './Forms'
type T=(vi:string,en:string)=>string
export const utc=(s:string)=>new Date(s).toISOString().slice(0,16).replace('T',' ')
const fmt=(s:string)=>{const k=utc(s);return k.slice(8,10)+'/'+k.slice(5,7)+' · '+k.slice(-5)}
const count=(n:number)=>n.toLocaleString('vi-VN')
function save(data:Any){
 const href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
 const a=document.createElement('a');a.href=href;a.download='review-'+data.digest.slice(0,12)+'.json';a.click()
 setTimeout(()=>URL.revokeObjectURL(href),15000)
}
export function Cases({t,me,team}:{t:T,me?:Any,team:()=>void}){
 const [data,set]=useState<Any>(),[runs,history]=useState<Any[]>([]),[raw,keep]=useState<Any>()
 const [busy,load]=useState(false),[error,fail]=useState(''),[modal,open]=useState(''),[filter,scope]=useState('all')
 const [q,search]=useState(''),[site,select]=useState(''),[page,flip]=useState(0),[id,pick]=useState(''),[choice,choose]=useState('')
 const lead=me&&['admin','lead'].includes(me.role),canImport=me?.role!=='viewer'
 const states:Any={missing:t('Thiếu ticket','Missing ticket'),unassigned:t('Chưa phân công','Unassigned'),waiting:t('Chờ xác nhận','Awaiting receipt'),
 mismatch:t('Sai xác nhận','Receipt mismatch'),closed:t('Ticket đã đóng','Closed ticket'),matched:t('Khớp người nhận','Owner matched')}
 const hints:Any={missing:t('Đề nghị kíp phụ trách bổ sung mã ticket.','Request a ticket from the owning team.'),
 unassigned:t('Yêu cầu trưởng ca chỉ định người phụ trách.','Ask the lead to assign an owner.'),
 waiting:t('Liên hệ người nhận để xác nhận phân công.','Ask the assigned owner for confirmation.'),
 mismatch:t('Đối chiếu tên và thời điểm nhận với lần phân công mới nhất.','Check the recipient and time against the latest assignment.'),
 closed:t('Kiểm tra chứng từ khắc phục trước khi chốt hồ sơ.','Check remediation evidence before clearing this case.'),
 matched:t('Kiểm tra tiến độ khắc phục theo hạn nội bộ.','Follow remediation progress against the internal deadline.')}
 const actions:Any={escalate:t('Chuyển cấp','Escalate'),verify:t('Xác minh lại','Recheck'),monitor:t('Theo dõi','Monitor')}
 function reset(){flip(0);pick('')}
 function show(d:Any,input?:Any){set(d);keep(input);search('');select('');scope('all');reset();open('')}
 const explain=(code:string)=>({
  case_future:t('Mốc đối soát nằm trong tương lai.','Future cutoff.'),
  case_fields:t('Trường JSON không đúng mẫu.','Unexpected JSON fields.'),
  case_key:t('Trùng mã hồ sơ hoặc CVE không hợp lệ.','Duplicate case or invalid CVE.'),
  ticket_link:t('Ticket trùng hoặc thiếu liên kết hồ sơ.','Duplicate or orphan ticket.'),
  receipt_link:t('Xác nhận trùng, sai mốc hoặc thiếu ticket.','Duplicate, future or orphan receipt.'),
  team_scope:t('Mã org phải trùng mã nhóm.','The org must match your team.'),
  catalog_old:t('Bản KEV cũ hơn danh mục đi kèm.','Older than the bundled KEV.'),
  conflict:t('Dữ liệu đã được ghi. Mở lại lịch sử để kiểm tra.','Already recorded. Refresh the history.'),
  locked:t('Đã có đợt mới. Hãy xem lịch sử.','A newer run exists. Open history.')
 } as Any)[code]||t('Kiểm tra dữ liệu','Check input')+' · '+code
 async function perform(fn:()=>Promise<void>){load(true);fail('');try{await fn()}catch(ex){fail(explain((ex as Error).message))}finally{load(false)}}
 async function archive(){if(me)history(await api('cases/runs'))}
 useEffect(()=>{void perform(async()=>{show(await api('cases'));await archive()})},[])
 async function upload(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault()
  const form=new FormData(e.currentTarget)
  await perform(async()=>{
   const input={data:await readPart(form.get('data') as File),feed:await readPart(form.get('feed') as File)}
   show(await api('cases/inspect',input),input)
  })
 }
 const alert=error&&<p className="error" role="alert">{error}</p>
 if(!data)return <p role="status">{error||'…'}</p>
 const uploadForm=<form className="form7" onSubmit={upload}>
 <p>{t('Chỉ nhập mã đã ẩn danh. Mỗi hồ sơ còn mở liên kết tối đa một ticket và một xác nhận mới nhất.','Use pseudonyms only. One current ticket and latest acceptance per open case.')}</p>
 <a className="link" href="/cases.json" download><ArrowDownToLine/>{t('Tải JSON mẫu','Download example JSON')}</a>
 <label>{t('Hồ sơ, ticket và xác nhận · JSON','Cases, tickets and receipts · JSON')}<input name="data" required type="file" accept=".json"/></label>
 <label>{t('Danh mục CISA KEV mới hơn · tùy chọn','Newer CISA KEV catalog · optional')}<input name="feed" type="file" accept=".json"/></label>
 <small>{t('Chỉ dùng danh mục từ nguồn tin cậy. Kiểm tra tệp ở máy này, chưa ghi vào kho.','Use trusted catalogs. Local inspection does not save the data.')}</small>
 <button className="primary" disabled={busy}>{busy?'…':t('Đối soát','Review')}</button></form>
 if(data.empty)return <section className="empty9"><ShieldCheck/><h1>{t('Đối soát khắc phục','Remediation review')}</h1>
 <p>{t('Chưa nhập hồ sơ. Đối chiếu hồ sơ nội bộ, ticket và xác nhận với danh mục CISA KEV.','Import case, ticket and receipt records to check against CISA KEV.')}</p>
 {canImport&&<button className="primary" id="import7" onClick={()=>open('import')}><FileInput/>{t('Nhập hồ sơ','Import cases')}</button>}
 {modal==='import'&&<Dialog title={t('Nhập hồ sơ','Import cases')} close={()=>{if(!busy)open('')}}>{uploadForm}{alert}</Dialog>}</section>
 const rows:Any[]=data.rows, source=data.catalog
 const isGap=(r:Any)=>r.status!=='matched'
 const isOpen=(r:Any)=>!data.actions?.[r.id]
 const tabs:[string,string,(r:Any)=>boolean][]=[
  ['all',t('Hồ sơ mở','Open cases'),()=>true],['late',t('Đã đến hạn','Due now'),r=>r.late],
  ['gaps',t('Lệch bàn giao','Handoff gaps'),isGap],['kev',t('Có trong KEV','Listed in KEV'),r=>!!r.kev]]
 if(data.run)tabs.push(['pending',t('Chưa quyết định','Undecided'),isOpen])
 const pass=tabs.find(r=>r[0]===filter)?.[2]||tabs[0][2]
 const shown=rows.filter(r=>pass(r)&&(!site||site===r.site)&&[r.id,r.cve,r.ticket?.id,r.ticket?.owner,r.receipt?.by].some(k=>k?.toLowerCase().includes(q.trim().toLowerCase())))
 const first=page*8
 const slice=shown.slice(first,first+8)
 const row=slice.find(r=>r.id===id)||slice[0]
 const decision=row&&data.actions?.[row.id]
 const stale=(Date.now()-Date.parse(source.released))>7*86400000
 const label=data.sample?t('Ca mô phỏng','Demo shift'):data.run?'#'+data.run+' · '+data.org:t('Xem trước','Preview')+' · '+data.org
 const mustReview=row&&isGap(row)
 function close(){if(!busy){open('');fail('')}}
 const detail=row&&<div className="caseDetail7">
 <div className="bar7"><strong>{row.id}</strong><span className="muted">{row.site}</span>{row.late&&<b className="danger7"><Clock3/>{t('Đến hạn','Due')}</b>}</div>
 <div className="stages7">
 {[[ShieldCheck,t('Hồ sơ khắc phục','Remediation case'),row.cve,row.kev?'KEV · '+row.kev[0]:t('Chưa đối chiếu được với KEV','No KEV match at cutoff')],
 [Ticket,t('Phân công ticket','Ticket assignment'),row.ticket?.id||'—',row.ticket?(row.ticket.owner||t('Chưa rõ người nhận','No owner'))+' · '+fmt(row.ticket.assigned):states.missing],
 [UserCheck,t('Người xác nhận','Receiving shift'),row.receipt?.by||'—',row.receipt?fmt(row.receipt.at):t('Chưa có xác nhận','Receipt missing')]].map(([Icon,name,v,extra]:any[],i)=>
 <div className={i===2&&mustReview?'issue7':''} key={i}><span><Icon/></span><div><small>{name}</small><b>{v}</b><small>{extra}</small></div></div>)}
 </div>
 <div className="guide7"><b>{states[row.status]}</b><p>{hints[row.status]}</p>
 <small>{t('Hạn nội bộ','Internal due')} · {fmt(row.due)} UTC</small>
 {row.kev&&<small>{t('Hạn CISA tham khảo','CISA reference date')} · {row.kev[1]}</small>}</div>
 {decision?<div className="line ok"><Check/>{actions[decision.action]} · {decision.actor} · {fmt(decision.stamp)}</div>:
 data.run&&lead&&runs[0]?.id===data.run?<div className="line">{Object.keys(actions).filter(k=>k!=='monitor'||!row.late&&!mustReview).map(k=><button className="outline" key={k} onClick={()=>{choose(k);open('confirm')}}>{actions[k]}</button>)}</div>:
 data.sample?<small>{t('Ca mẫu chỉ để đối chiếu. Vào nhóm để ghi quyết định.','Sample only. Import in a team vault to record decisions.')}</small>:null}
 </div>
 return <>
 <div className="opsTitle"><div><h1>{t('Đối soát khắc phục','Remediation review')}</h1>
 <div className="opsMeta"><span className="example7">{label}{!data.sample&&data.template?t(' · Dữ liệu mẫu',' · Sample data'):null}</span>{utc(data.at)} UTC</div></div>
 <div className="opsToolbar">
 {me&&<button className="outline" id="runs7" disabled={busy} onClick={()=>perform(async()=>{await archive();open('history')})}><History/>{t('Lịch sử','History')}</button>}
 {(!me||lead)&&<button className="outline" id="export7" onClick={()=>save({...data,rows:shown,filtered:shown.length!==rows.length,actions:Object.fromEntries(shown.filter(r=>data.actions?.[r.id]).map(r=>[r.id,data.actions[r.id]]))})}><ArrowDownToLine/>{t('Xuất','Export')} · {shown.length}</button>}
 {canImport&&<button id="import7" className="primary" disabled={busy} onClick={()=>{fail('');open('import')}}><FileInput/>{t('Nhập hồ sơ','Import cases')}</button>}
 </div></div>
 <div className="feed7"><Database/><span>CISA KEV · {source.version} · {count(source.count)} {t('mục','entries')}{data.custom?t(' · Tệp tự cung cấp',' · Supplied file'):''}</span>
 {stale&&<b className="warn">{t('Danh mục quá 7 ngày','Catalog over 7 days old')}</b>}
 <button className="link" onClick={()=>open('source')}>{t('Nguồn & quy tắc','Source & rules')}<ArrowUpRight/></button>
 {!me?.business&&!data.sample&&<button className="link" onClick={()=>perform(async()=>show(await api('cases')))}>{t('Ca mẫu','Demo')}</button>}</div>
 {raw&&<div className="bar7 preview7">{me?<button disabled={busy} className="primary" id="keep7" onClick={()=>perform(async()=>{
 const r=await api('cases/register',{...raw,digest:data.digest});await archive();show(await api('cases/runs/'+r.run))
 })}><FileCheck2/>{t('Lưu đợt đối soát','Save review')}</button>:<button className="link" onClick={team}>{t('Vào kho nhóm để lưu','Join a team to save')}</button>}
 <small>{t('Chưa lưu. Kiểm tra nguồn và mã nhóm.','Unsaved. Check source and team code.')}</small></div>}
 {!modal&&alert}
 <nav className="tabs7" aria-label={t('Lọc hồ sơ','Case filters')}>{tabs.map(([key,name,fn])=><button key={key} aria-pressed={filter===key} onClick={()=>{scope(key);reset()}}><span>{name}</span><strong>{count(rows.filter(fn).length)}</strong></button>)}</nav>
 <div className="desk7">
 <section>
 <div className="find7"><label><Search/><input type="search" value={q} onChange={e=>{search(e.target.value);reset()}} placeholder={t('Tìm hồ sơ, ticket, CVE, người nhận','Find case, ticket, CVE, owner')} aria-label={t('Tìm hồ sơ','Find case')}/>{!q&&<kbd>Ctrl K</kbd>}</label>
 <select value={site} aria-label={t('Trạm','Site')} onChange={e=>{select(e.target.value);reset()}}><option value="">{t('Mọi trạm','All sites')}</option>{Array.from(new Set(rows.map(r=>r.site))).sort().map(v=><option key={v}>{v}</option>)}</select></div>
 <div className="caseLine7 headings7"><span>{t('Hồ sơ · Trạm','Case · Site')}</span><span>Ticket</span><span>{t('Tình trạng','State')}</span><span>{t('Hạn UTC','Due UTC')}</span><span/></div>
 {slice.map(r=><button className="caseLine7" key={r.id} aria-pressed={row?.id===r.id} onClick={()=>{pick(r.id);if(matchMedia('(max-width:960px)').matches)open('detail')}}>
 <span><b>{r.id} {data.actions?.[r.id]&&<Check/>}</b><small>{r.site}{r.kev&&<em>KEV</em>}</small></span>
 <span>{r.ticket?.id||'—'}<small>{r.ticket?.owner||'—'}</small></span>
 <span className={'state7 '+r.status}><i/>{states[r.status]}</span>
 <span className={r.late?'danger7':''}>{utc(r.due).slice(-5)}<small>{utc(r.due).slice(8,10)}/{utc(r.due).slice(5,7)}</small></span><ChevronRight/>
 </button>)}
 {!shown.length&&<div className="empty7"><Inbox/>{t('Không tìm thấy hồ sơ.','No matches.')}<button className="link" onClick={()=>{scope('all');select('');search('');reset()}}>{t('Xóa bộ lọc','Clear filters')}</button></div>}
 {shown.length>0&&<div className="bar7 foot7"><span>{first+1}–{first+slice.length} / {count(shown.length)}</span><button className="tool" aria-label={t('Trước','Previous')} disabled={!page} onClick={()=>{pick('');flip(page-1)}}><ChevronLeft/></button><button className="tool" aria-label={t('Sau','Next')} disabled={first+8>=shown.length} onClick={()=>{pick('');flip(page+1)}}><ChevronRight/></button></div>}
 </section>
 <section className="proof7">{detail||<small>{t('Chọn một hồ sơ để xem bằng chứng.','Select a case to inspect evidence.')}</small>}</section></div>
 {modal&&<Dialog title={({import:t('Nhập hồ sơ','Import cases'),source:t('Nguồn và quy tắc','Source and rules'),history:t('Các đợt đã lưu','Saved runs'),detail:t('Bằng chứng','Evidence'),confirm:t('Xác nhận quyết định','Confirm decision')} as Any)[modal]} close={close}>
 {modal==='detail'&&detail}
 {modal==='import'&&uploadForm}
 {modal==='history'&&(!runs.length?<p>{t('Chưa có đợt lưu.','No saved runs.')}</p>:runs.map(r=><button key={r.id} className="choice" disabled={busy} onClick={()=>perform(async()=>show(await api('cases/runs/'+r.id)))}>#{r.id} · {utc(r.cutoff)} UTC · {r.actor}</button>))}
 {modal==='source'&&<div className="form7"><h3>CISA KEV · {source.version}</h3>
 <p>{t('Chỉ đối chiếu mã CVE đã có trong hồ sơ, theo ngày thêm UTC. Đây là danh mục tĩnh. Hạn CISA để tham khảo. Hạn nội bộ xác định việc đến hạn.','Static catalog joined by supplied CVE and UTC addition date. Only the internal deadline controls due status.')}</p>
 <p>{t('Xác nhận phải khớp người phụ trách và không sớm hơn lần giao. Số đếm có thể giao nhau. Nhận việc chưa chứng minh đã khắc phục.','Acceptance requires the assigned owner and a time at or after assignment. Counts can overlap. Ownership does not prove remediation.')}</p>
 <small>SHA-256 · KEV</small><code>{source.sha256}</code><small>{t('Dấu băm đầu vào','Input digest')}</small><code>{data.digest}</code></div>}
 {modal==='confirm'&&<><p>{row.id} · {actions[choice]} · {me?.name}</p><p>{t('Lưu một lần vào đợt này. Ticket nguồn giữ nguyên.','Record once in this run. Source tickets remain unchanged.')}</p>
 <button className="primary" disabled={busy} onClick={()=>perform(async()=>{await api('cases/decide',{run:data.run,ref:row.id,action:choice});set(await api('cases/runs/'+data.run));open('');reset()})}>{t('Ghi nhận','Record')}</button></>}
 {alert}</Dialog>}
 </>
}
