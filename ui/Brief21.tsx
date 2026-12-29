import React,{useEffect,useState,useRef} from 'react'
import {ArrowRight,RefreshCw,ChevronLeft,ChevronRight,CornerDownRight,CheckCheck,ArrowUpRight} from 'lucide-react'
import {api,Any} from './types'
import {Dialog} from './Forms'
import './brief21.css'
import {Closeout22} from './Closeout22'
type T=(vi:string,en:string)=>string
const priority:Any={critical:'P1',major:'P2',minor:'P3',none:'P4'}
export default function Brief21({t,close,visit,write,refresh,lead,initialReview=false}:{initialReview?:boolean,t:T,lead:boolean,close:()=>void,visit:(id:string)=>void,write:boolean,refresh:()=>void}){
 const [view,show]=useState<Any>(),[keys,select]=useState<string[]>([]),[person,assign]=useState(''),[note,type]=useState('')
 const [busy,wait]=useState(false),[error,fail]=useState(''),[notice,say]=useState(''),[confirm,check]=useState(false)
 const [report,setReport]=useState(initialReview)
 const seq=useRef(0)
 const names:Any={inbox:t('Gửi cho tôi','For me'),send:t('Tôi phụ trách','Mine'),pending:t('Đang chờ nhận','Sent'),unowned:t('Thiếu người trực','Unstaffed')}
 const scope=view?.scope,send=scope==='send',active=write&&(scope==='inbox'||send)
 const selected:Any[]=view?.rows.filter((r:Any)=>keys.includes(r.id))||[]
 async function read(tab:string,page=1,auto=false){
   const id=++seq.current
   wait(true);fail('');check(false);select([])
   try{
     let d=await api('watch/brief?scope='+tab+'&page='+page)
     if(auto&&!d.counts.inbox){
       const next=['send','pending','unowned'].find(x=>d.counts[x])
       if(next)d=await api('watch/brief?scope='+next)
     }
     if(id===seq.current){show(d);if(!d.people.includes(person))assign('')}
   }catch{if(id===seq.current){show(undefined);fail(t('Không tải được danh sách. Hãy thử lại.','Failed to load. Please retry.'))}}
   finally{if(id===seq.current)wait(false)}
 }
 useEffect(()=>{read('inbox',1,true);return()=>{seq.current++}},[])
 async function save(){
   if(!view||!confirm||busy||!selected.length||!active)return
   wait(true);fail('');say('')
   try{
     const payload:Any={action:send?'offer':'accept',items:selected.map(({id,rev})=>({id,rev}))}
     if(send){payload.target=person;payload.note=note.trim()}
     const result=await api('watch/brief',payload)
     say(send?t('Đã gửi '+result.count+' việc cho '+person+'. Bạn vẫn phụ trách đến khi được xác nhận.','Sent '+result.count+' to '+person+'. You retain responsibility until accepted.'):t('Bạn đã nhận '+result.count+' việc. Hạn kiểm tra được giữ nguyên.','You accepted '+result.count+'. Deadlines are unchanged.'))
     type('');assign('');refresh();await read(send?'pending':'send')
   }catch(e){
     const stale=(e as Error).message==='conflict'
     await read(scope,view.page);refresh()
     fail(stale?t('Hồ sơ đã thay đổi. Chưa giao việc nào trong lượt này. Hãy chọn lại.','Records changed. Nothing applied. Select again.'):t('Chưa xác nhận được kết quả. Kiểm tra danh sách mới và quyền của người nhận.','Check the updated list and recipient permissions.'))
   }finally{wait(false)}
 }
 function move(tab:string,n=1){say('');read(tab,n)}
 const line=(r:Any)=>{
   const now=view?.now||0
   const late=r.due<=now
   const mins=Math.max(1,Math.ceil(Math.abs(r.due-now)/60))
   const at=new Date((r.due+25200)*1000).toISOString().slice(11,16)
   const missing=r.target&&!send&&scope!=='inbox'&&!view?.people.includes(r.target)
   return <div key={r.id} className="item21" data-selected={keys.includes(r.id)}>
    <label>{active&&!confirm&&<input type="checkbox" aria-label={r.title} checked={keys.includes(r.id)} disabled={busy} onChange={()=>select(keys.includes(r.id)?keys.filter(k=>k!==r.id):[...keys,r.id])}/>}
    <span className={'priority21 '+r.severity}>{priority[r.severity]}</span>
    <span><b>{r.title}</b><small>{r.site||'—'} · {r.owner||t('Chưa nhận','Unassigned')}{r.target?' → '+r.target:''}</small>{missing&&<small className="over21">{t('Người nhận đã bị khóa. Mở việc để rút bàn giao.','Recipient unavailable. Open to withdraw.')}</small>}{r.note&&<span className="last21">{r.note}</span>}</span></label>
    <small className={late?'over21':''}>{at} ICT<br/>{late?t('Quá ','Late '):t('Còn ','In ')}{mins}{t(' ph',' min')}</small>
    {!confirm&&<button disabled={busy} aria-label={t('Mở ','View ')+r.title} onClick={()=>visit(r.id)}><ArrowUpRight/></button>}
   </div>
 }
 if(report)return <Dialog page title={t('Rà soát cuối ca','End-of-shift review')} close={close}><div className="brief21"><Closeout22 t={t} lead={lead} visit={visit} back={()=>{setReport(false);move(scope||'inbox')}}/></div></Dialog>
 return <Dialog page title={t('Bàn giao ca trực','Shift handover')} close={()=>{if(!busy)close()}}>
 <div className="brief21" aria-busy={busy}>
 {view&&!confirm&&write&&<button disabled={busy||keys.length>0} className="open22" id="open22" onClick={()=>setReport(true)}>{t('Rà soát cuối ca','End-of-shift review')}<ArrowRight/></button>}
 {view&&!confirm&&<div className="choices21">{Object.keys(names).map(k=><button disabled={busy} key={k} id={'brief-'+k} aria-pressed={scope===k} onClick={()=>move(k)}>{names[k]} <b>{view.counts[k]}</b></button>)}</div>}
 {error&&<p role="alert">{error}</p>}{notice&&<p role="status">{notice}</p>}
 {!view?<button disabled={busy} onClick={()=>read('inbox',1,true)}>{busy?'…':t('Thử lại','Retry')}</button>:<>
 {confirm?<div className="confirm21"><strong>{send?t('Gửi cho ','Send to ')+person:t('Xác nhận tiếp nhận','Accept handover')}</strong><p>{send?note:t('Bạn sẽ phụ trách các việc bên dưới. Hạn kiểm tra không đổi.','You will own the following items. Deadlines are unchanged.')}</p></div>:
 <div className="sub21"><span>{t('Toàn phòng trực','All sites')} · {view.counts[scope]} {t('việc','items')} · {view.late} {t('quá hạn','overdue')}</span>
  <button aria-label={t('Tải lại','Refresh')} disabled={busy} onClick={()=>move(scope,view.page)}><RefreshCw/></button></div>}
 <div className="list21">{(confirm?selected:view.rows).map(line)}
 {!view.rows.length&&<p>{t('Không có việc trong mục này.','No incidents in this view.')}</p>}</div>
 {!confirm&&view.rows.length>0&&<div className="sub21">
 {active?<label><input type="checkbox" checked={keys.length===view.rows.length} disabled={busy} onChange={()=>select(keys.length===view.rows.length?[]:view.rows.map((r:Any)=>r.id))}/>{t('Chọn trang này','Select page')}</label>:<span/>}
 {view.pages>1&&<div><button disabled={busy||view.page===1} aria-label={t('Trang trước','Previous')} onClick={()=>move(scope,view.page-1)}><ChevronLeft/></button>{view.page} / {view.pages}<button aria-label={t('Trang sau','Next')} disabled={busy||view.page===view.pages} onClick={()=>move(scope,view.page+1)}><ChevronRight/></button></div>}</div>}
 {active&&view.rows.length>0&&<>
 {send&&!confirm&&(view.people.length?<div className="fields21">
 <label>{t('Người nhận','Recipient')}<select id="person21" value={person} onChange={e=>assign(e.target.value)}><option value="">{t('Chọn đồng nghiệp','Choose a teammate')}</option>{view.people.map((p:string)=><option key={p}>{p}</option>)}</select></label>
 <label>{t('Việc cần làm tiếp','Next step')}<textarea id="note21" maxLength={320} rows={2} placeholder={t('Ghi bước kiểm tra tiếp theo…','Next check…')} value={note} onChange={e=>type(e.target.value)}/></label></div>:<p>{t('Cần thêm người trực trong mục Nhóm để bàn giao.','Add a second operator under Team to hand over work.')}</p>)}
 <div className="sub21"><span>{confirm?<button disabled={busy} onClick={()=>check(false)}><CornerDownRight/>{t('Quay lại','Back')}</button>:t('Đã chọn ','Selected ')+keys.length+' / '+view.rows.length}</span>
 {confirm?<button className="primary" id="send21" disabled={busy} onClick={save}><CheckCheck/>{send?t('Gửi bàn giao','Offer handoff'):t('Nhận việc','Accept')} · {keys.length}</button>:
 <button className="primary" id="review21" disabled={busy||!keys.length||(send&&(!person||note.trim().replace(/\s+/g,' ').length<4))} onClick={()=>{say('');check(true)}}>{t('Xem lại','Review')}<ArrowRight/></button>}</div>
 </>}
 </>}
 </div></Dialog>
}
