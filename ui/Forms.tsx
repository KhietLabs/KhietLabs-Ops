import React,{useState,useRef,useEffect} from 'react'
import {X,ClipboardCheck,Save,CheckCircle2,History,FileInput,Download,Info,UserRound,ArrowRight,ShieldCheck,FileText,FileDown} from 'lucide-react'
import {download,Any,Detail,api,inputTime,ict,readPart,clock} from './types'
import type {Labels} from './Evidence'
export function Dialog({close,title,children}:{close:()=>void;title:string;children:React.ReactNode}){
 const ref=useRef<HTMLDialogElement>(null)
 useEffect(()=>{let d=ref.current!,f=document.activeElement as HTMLElement;d.showModal();return()=>{d.close();f?.focus({preventScroll:true})}},[])
 return <dialog ref={ref} aria-labelledby="modal-title" onCancel={close} onClick={e=>{if(e.target===ref.current)close()}}><div className="modal"><div className="sub"><h2 id="modal-title">{title}</h2><button onClick={close} className="icon" aria-label="Esc"><X/></button></div>{children}</div></dialog>
}
export function ImportForm({t,send,team}:{team?:string;t:Labels['t'];send:(v:Any)=>Promise<void>}){
 const [busy,set]=useState(false),[replay,toggle]=useState(false)
 const [error,err]=useState('')
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();const data=new FormData(e.currentTarget)
  set(true);err('')
  try{
    const parts=await Promise.all(['source','register','receipt','context'].map(f=>readPart(data.get(f) as File)))
    const args:Any={parts}
    for(let k of ['org','scope','adapter','name','event_source','ticket_source','filter_id'])args[k]=data.get(k)||null
    for(let k of ['observed','ticket_time','replay'])args[k]=data.get(k)||null
    await send(args)
  }catch(e){err((e as Error).message)}finally{set(false)}
 }
 return <form className="import" onSubmit={submit}><p>{t('Chọn tệp cục bộ, tối đa 16 MiB mỗi tệp. Một nguồn vẫn có thể lập nháp. Không nhập mật khẩu hoặc log thô.','Local files up to 16 MiB each. One source allows a draft. Exclude passwords and raw logs.')}</p>
 <label>{t('Tổ chức','Organization')}<input name="org" defaultValue={team} readOnly={!!team} required placeholder="org-01"/></label><div className="two"><label>{t('Mã ca','Shift ID')}<input required name="name" placeholder="shift-01"/></label><label>{t('Phạm vi','Scope')}<input name="scope" required placeholder="lab"/></label></div>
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
 const [failed,error]=useState(false)
 const [privateCopy,set]=useState(false),[lang,choose]=useState(en?'en':'vi')
 return <div className="export"><p>{t('Biên bản ghi mốc chốt, độ bao phủ, lý do, người nhận và thời hạn. Chỉ người trực có thể xác nhận nhận ca.','Includes cutoff, coverage, reasons, assignments and due times. Only the operator can acknowledge receipt.')}</p>
 <label>{t('Ngôn ngữ báo cáo','Report language')}<select onChange={e=>choose(e.target.value)} value={lang}><option value="vi">Tiếng Việt</option><option value="en">English</option></select></label>
 <label className="check"><input checked={privateCopy} type="checkbox" onChange={e=>set(e.target.checked)}/>{t('Bản nội bộ có mã thật, người nhận và ghi chú','Private copy with original IDs, owners and notes')}</label>
 <p className={privateCopy?'error':'small'}><Info/>{privateCopy?t('Chỉ dùng trong phạm vi được phép.','For authorized internal use only.'):t('Mặc định dùng bí danh và lược bỏ ghi chú.','Aliases are used and notes omitted by default.')}</p>
 {failed&&<p className="error">{t('Tải không thành công. Kiểm tra quyền xuất.','Download failed. Check your export role.')}</p>}
 <div className="two">{['md','pdf'].map(ext=><button key={ext} id={'export-'+ext} className="button primary" onClick={()=>download('/api/'+info.id+'/export/'+ext+'?lang='+lang+'&private='+privateCopy,'Shift-'+info.id+(privateCopy?'.private':'')+'.'+ext).catch(()=>error(true))}><FileDown/>{ext==='md'?'Markdown':'PDF · A4'}</button>)}</div></div>
}
