import React,{useState,useRef,useEffect} from 'react'
import {X,ClipboardCheck,Save,CheckCircle2,History,FileInput,Download,Info,UserRound,ArrowRight,ShieldCheck,FileText,FileDown} from 'lucide-react'
import {Any,Detail,api,inputTime,ict,readPart,clock} from './types'
import {Labels} from './Evidence'
export function Dialog({close,title,children}:{close:()=>void;title:string;children:React.ReactNode}){
 const ref=useRef<HTMLDialogElement>(null)
 useEffect(()=>{let d=ref.current!,f=document.activeElement as HTMLElement;d.showModal();return()=>{d.close();f?.focus({preventScroll:true})}},[])
 return <dialog ref={ref} aria-labelledby="modal-title" onCancel={close} onClick={e=>{if(e.target===ref.current)close()}}><div className="modal"><div className="sub"><h2 id="modal-title">{title}</h2><button onClick={close} className="icon" aria-label="Esc"><X/></button></div>{children}</div></dialog>
}
type Props=Labels&{info:Any;d:Detail;save:(p:Any)=>Promise<void>;open:()=>void}
export function Decision({t,label,info,d,save,open}:Props){
 const [busy,setBusy]=useState(false)
 const [op,setOp]=useState(crypto.randomUUID())
 const locked=!!(info.child||info.ack)
 const v=d.decision
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault(); if(busy)return
  const data=Object.fromEntries(new FormData(e.currentTarget))
  setBusy(true)
  try{await save({choice:data.choice,owner:data.owner,note:data.note,due:ict(data.date+'T'+data.time),eid:d.id,op,revision:d.revision});setOp(crypto.randomUUID())}finally{setBusy(false)}
 }
 return <div className="decision">
 <div className="sub"><h3><ClipboardCheck/>{t('Quyết định','Decision')}</h3>{v&&<span className="tag clear"><CheckCircle2 size={14}/>{t('Đã lưu','Saved')}</span>}</div>
 <form onSubmit={submit}><fieldset disabled={locked||busy}>
 <label>{t('Hướng xử lý','Disposition')}<select name="choice" defaultValue={v?.choice||'handover'}>{['handover','verify','escalate','resolved'].map(k=><option key={k} value={k} disabled={k==='resolved'&&!info.eligible_for_review}>{label(k)}</option>)}</select></label>
 <label>{t('Người nhận','Assigned to')}<input name="owner" autoComplete="off" required pattern="[A-Za-z0-9][A-Za-z0-9_.:\-]{0,95}" maxLength={96} placeholder={t('Mã người nhận, ví dụ desk-b','Operator code, e.g. desk-b')} defaultValue={v?.owner||''}/></label>
 <label>{t('Hạn tiếp theo · ICT','Next check · ICT')}<div className="dueFields"><input name="date" type="date" min={inputTime(info.cutoff).slice(0,10)} required defaultValue={inputTime(v?.due||info.cutoff,v?0:15).slice(0,10)}/><input name="time" aria-label="HH:mm" pattern="([01][0-9]|2[0-3]):[0-5][0-9]" placeholder="HH:mm" required defaultValue={inputTime(v?.due||info.cutoff,v?0:15).slice(11)}/></div></label>
 <label>{t('Ghi chú bàn giao','Handover note')}<textarea name="note" required maxLength={1000} rows={4} placeholder={t('Đã kiểm tra gì? Ca sau cần làm gì?','What was checked? What is next?')} defaultValue={v?.note||''}/></label>
 {!locked&&<button className="primary" id="save" type="submit"><Save/>{busy?t('Đang lưu…','Saving…'):t('Lưu quyết định','Save decision')}</button>}
 </fieldset></form>
 <p className="small"><ShieldCheck size={16}/>{locked?t('Bản ghi đã khóa khi chuyển hoặc nhận ca.','Locked after transfer or receipt.'):t('Lưu cục bộ. Không thay đổi ticket gốc.','Local only. Source tickets stay unchanged.')}</p>
 <div className="footerNote"><button className="link" onClick={open}><History size={16}/>{t('Lịch sử xử lý','Decision history')} ({d.history.length})<ArrowRight size={15}/></button></div></div>
}
export function ImportForm({t,send}:{t:Labels['t'];send:(v:Any)=>Promise<void>}){
 const [busy,set]=useState(false),[replay,toggle]=useState(false)
 const [error,err]=useState('')
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();const data=new FormData(e.currentTarget)
  set(true);err('')
  try{
    const parts=await Promise.all(['source','register','receipt','context'].map(f=>readPart(data.get(f) as File)))
    const args:Any={parts}
    for(let k of ['scope','adapter','name','event_source','ticket_source','filter_id'])args[k]=data.get(k)||null
    for(let k of ['observed','ticket_time','replay'])args[k]=data.get(k)||null
    await send(args)
  }catch(e){err((e as Error).message)}finally{set(false)}
 }
 return <form className="import" onSubmit={submit}><p>{t('Chọn tệp cục bộ, tối đa 16 MiB mỗi tệp. Một nguồn vẫn có thể lập nháp. Không nhập mật khẩu hoặc log thô.','Local files up to 16 MiB each. One source allows a draft. Exclude passwords and raw logs.')}</p>
 <div className="two"><label>{t('Mã ca','Shift ID')}<input required name="name" placeholder="shift-01"/></label><label>{t('Phạm vi','Scope')}<input name="scope" required placeholder="lab"/></label></div>
 <label>{t('Định dạng sự kiện','Event adapter')}<select name="adapter"><option value="zabbix">Zabbix</option><option value="statuspage">Statuspage</option></select></label>
 <div className="two">{['source','register','receipt','context'].map((k,i)=><label key={k}>{[t('Sự kiện','Events'),'Ticket',t('Biên nhận v1','Receipt v1'),t('Nhật ký bổ sung','Context')][i]} · {i===1?'CSV':'JSON'}<input type="file" name={k} accept={i===1?'.csv':'.json'}/></label>)}</div>
 <p>{t('Ghi giờ xuất thực tế kèm múi giờ ISO 8601. Đối chiếu định danh với hướng dẫn nguồn độc lập khi có biên nhận.','Enter actual export times with ISO 8601 offsets. Confirm receipt identifiers independently.')}</p>
 <div className="two">{['observed','ticket_time','event_source','ticket_source','filter_id'].map((k,i)=><label key={k}>{[t('Giờ xuất sự kiện','Event time'),t('Giờ xuất ticket','Ticket time'),t('Nguồn sự kiện','Event source'),t('Nguồn ticket','Ticket source'),t('Bộ lọc','Filter ID')][i]}<input name={k} placeholder={['2026-12-14T14:00:00Z','2026-12-14T14:00:00Z','monitor.lab','register.lab','handover.v1'][i]}/></label>)}</div>
 <label className="check"><input type="checkbox" checked={replay} onChange={e=>toggle(e.target.checked)}/>{t('Mô phỏng tại thời điểm cố định','Simulate at a fixed time')}</label>
 {replay&&<label>{t('Mốc chốt mô phỏng','Simulated cutoff')}<input required name="replay" placeholder="2026-12-14T14:00:00Z"/></label>}
 {error&&<p className="error" role="alert">{t('Kiểm tra tệp, cấu trúc và giờ. Mã lỗi','Check files, schema and clocks. Error')} · {error}</p>}
 <button type="submit" className="primary" disabled={busy}><FileInput/>{busy?'…':error?t('Thử lại','Retry'):t('Nhập và đối soát','Import and review')}</button></form>
}
export function ExportPane({t,info,en}:{t:Labels['t'];info:Any;en:boolean}){
 const [privateCopy,set]=useState(false),[lang,choose]=useState(en?'en':'vi')
 return <div className="export"><p>{t('Biên bản ghi mốc chốt, độ bao phủ, lý do, người nhận và thời hạn. Chỉ người trực có thể xác nhận nhận ca.','Includes cutoff, coverage, reasons, assignments and due times. Only the operator can acknowledge receipt.')}</p>
 <label>{t('Ngôn ngữ báo cáo','Report language')}<select onChange={e=>choose(e.target.value)} value={lang}><option value="vi">Tiếng Việt</option><option value="en">English</option></select></label>
 <label className="check"><input checked={privateCopy} type="checkbox" onChange={e=>set(e.target.checked)}/>{t('Bản nội bộ có mã thật, người nhận và ghi chú','Private copy with original IDs, owners and notes')}</label>
 <p className={privateCopy?'error':'small'}><Info/>{privateCopy?t('Chỉ dùng trong phạm vi được phép.','For authorized internal use only.'):t('Mặc định dùng bí danh và lược bỏ ghi chú.','Aliases are used and notes omitted by default.')}</p>
 <div className="two">{['md','pdf'].map(ext=><a key={ext} id={'export-'+ext} className="button primary" href={'/api/'+info.id+'/export/'+ext+'?lang='+lang+'&private='+privateCopy} download><FileDown/>{ext==='md'?'Markdown':'PDF · A4'}</a>)}</div></div>
}

