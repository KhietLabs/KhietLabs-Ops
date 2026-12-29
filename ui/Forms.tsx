import React,{useState,useRef,useEffect} from 'react'
import {X,ClipboardCheck,Save,CheckCircle2,History,FileInput,Download,Info,UserRound,ArrowRight,ShieldCheck,FileText,FileDown} from 'lucide-react'
import {download,Any,Detail,api,inputTime,ict,readPart,clock} from './types'
import type {Labels} from './Evidence'
export function Dialog({close,title,children,page=false}:{page?:boolean;close:()=>void;title:string;children:React.ReactNode}){
 const ref=useRef<HTMLDialogElement>(null)
 useEffect(()=>{if(page){const p=document.querySelector<HTMLElement>('.flow23');p?.closest('.office9')?.scrollTo(0,0);p?.focus({preventScroll:true});return}let d=ref.current!,f=document.activeElement as HTMLElement;d.showModal();return()=>{d.close();f?.focus({preventScroll:true})}},[])
 useEffect(()=>{if(!page)return;const key=(e:KeyboardEvent)=>{if(e.key==='Escape')close()};window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)},[page,close])
 if(page)return <section className="flow23" tabIndex={-1} aria-label={title}><div className="sub"><h2>{title}</h2><button onClick={close} className="icon" aria-label="Esc"><X/></button></div>{children}</section>
 return <dialog ref={ref} aria-labelledby="modal-title" onCancel={close} onClick={e=>{if(e.target===ref.current)close()}}><div className="modal"><div className="sub"><h2 id="modal-title">{title}</h2><button onClick={close} className="icon" aria-label="Esc"><X/></button></div>{children}</div></dialog>
}
export function ImportForm({t,send,team,label,business}:{business?:boolean;label:(code:string)=>string;team?:string;t:Labels['t'];send:(v:Any)=>Promise<void>}){
 const [busy,set]=useState(false),[replay,toggle]=useState(false),[jira,format]=useState(false),[preview,inspect]=useState<Any>()
 const [error,err]=useState(''),[sealed,useSealed]=useState(false)
 const revision=useRef(0)
 const describe=(code:string)=>code.split('.').map(x=>x==='events'?t('Sự kiện','Events'):x==='tickets'?'Ticket':label(x)).join(' · ')
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();const data=new FormData(e.currentTarget),attempt=revision.current
  set(true);err('')
  try{
    const parts=sealed?[await readPart(data.get('sealed') as File),null,null,null]:await Promise.all(['source','register','receipt','context'].map(f=>readPart(data.get(f) as File)))
    const args:Any={parts}
    if(jira)Object.assign(args,{ticket_format:'jira',event_field:data.get('mapping'),due_field:data.get('deadline')})
    for(let k of ['org','scope','adapter','name','event_source','ticket_source','filter_id'])args[k]=data.get(k)||null
    for(let k of ['observed','ticket_time','replay'])args[k]=data.get(k)||null
    if(sealed)Object.assign(args,{scope:'capture',adapter:'zabbix',ticket_format:'capture'})
    if((e.nativeEvent as SubmitEvent).submitter?.id==='inspectInput'){const info=await api('import/inspect',args);if(attempt===revision.current)inspect(info);return}
    await send(args)
  }catch(e){err((e as Error).message)}finally{set(false)}
 }
 return <form className="import" onChange={()=>{revision.current++;inspect(undefined);err('')}} onSubmit={submit}><p>{team?t('Kho nhóm trên Windows · Tối đa 16 MiB mỗi tệp. Loại bỏ mật khẩu và log thô.','Windows team vault · 16 MiB per file. Exclude credentials and raw logs.'):t('Vùng mô phỏng lưu dữ liệu chưa mã hóa. Chỉ dùng tệp đã ẩn danh, tối đa 16 MiB mỗi tệp.','Simulation storage is unencrypted. Use de-identified files only, up to 16 MiB each.')}</p>
 <label>{t('Tổ chức','Organization')}<input name="org" defaultValue={team} readOnly={!!team} required placeholder="org-01"/></label><div className="two"><label>{t('Mã ca','Shift ID')}<input required name="name" placeholder="shift-01"/></label>{team&&<label>{t('Cách nhập','Source')}<select id="captureMode" value={sealed?'sealed':'files'} onChange={e=>useSealed(e.target.value==='sealed')}><option value="files">{t('Tệp tách rời','Individual files')}</option><option value="sealed">Zabbix + Jira · .klc</option></select></label>}</div>
 {sealed?<><label>{t('Gói đọc một lần · Windows','One-shot capture · Windows')}<input required name="sealed" type="file" accept=".klc"/></label>
 <p>{t('Dùng capture.cmd trên cùng tài khoản Windows. Phạm vi và giờ lấy từ tệp. Thiếu biên nhận độc lập nên ca chỉ dùng để rà soát.','Use capture.cmd under the same Windows account. Scope and timestamps come from the file. Draft only, no independent receipt.')}</p></>:<>
 <label>{t('Phạm vi','Scope')}<input name="scope" required placeholder="lab"/></label>
 <label>{t('Định dạng sự kiện','Event adapter')}<select name="adapter"><option value="zabbix">Zabbix</option><option value="statuspage">Statuspage</option></select></label>
 <label>{t('Sổ ticket','Ticket format')}<select id="ticketFormat" value={jira?'jira':'csv'} onChange={e=>format(e.target.value==='jira')}><option value="csv">CSV</option><option value="jira">Jira Cloud · JSON</option></select></label>
 {jira&&<div className="two"><label>{t('Trường ID sự kiện','Event field')}<input name="mapping" defaultValue="customfield_10101"/></label><label>{t('Trường hạn kiểm tra','Due field')}<input name="deadline" defaultValue="customfield_10102"/></label></div>}
 <div className="two">{['source','register','receipt','context'].map((k,i)=><label key={k}>{[t('Sự kiện','Events'),'Ticket',t('Biên nhận v1','Receipt v1'),t('Nhật ký bổ sung','Context')][i]} · {i===1&&!jira?'CSV':'JSON'}<input type="file" name={k} accept={i===1&&!jira?'.csv':'.json'}/></label>)}</div>
 <p>{t('Ghi giờ xuất thực tế kèm múi giờ ISO 8601. Đối chiếu định danh với hướng dẫn nguồn độc lập khi có biên nhận.','Enter actual export times with ISO 8601 offsets. Confirm receipt identifiers independently.')}</p>
 <div className="two">{['observed','ticket_time','event_source','ticket_source','filter_id'].map((k,i)=><label key={k}>{[t('Giờ xuất sự kiện','Event time'),t('Giờ xuất ticket','Ticket time'),t('Nguồn sự kiện','Event source'),t('Nguồn ticket','Ticket source'),t('Bộ lọc','Filter ID')][i]}<input name={k} placeholder={['2026-12-14T14:00:00Z','2026-12-14T14:00:00Z','monitor.lab','register.lab','handover.v1'][i]}/></label>)}</div>
 {!business&&<label className="check"><input type="checkbox" checked={replay} onChange={e=>toggle(e.target.checked)}/>{t('Mô phỏng tại thời điểm cố định','Simulate at a fixed time')}</label>}
 {replay&&<label>{t('Mốc chốt mô phỏng','Simulated cutoff')}<input required name="replay" placeholder="2026-12-14T14:00:00Z"/></label>}
 </>}
 {error&&<p className="error" role="alert">{t('Kiểm tra tệp, cấu trúc và giờ. Mã lỗi','Check files, schema and clocks. Error')} · {error}</p>}
 {preview&&<div id="inspectResult" className="conditional"><b>{preview.total_ids} {t('hồ sơ','records')} · {preview.unique_ids} {t('ngoại lệ','exceptions')}</b><p>{preview.eligible_for_review?t('Đạt kiểm tra nguồn','Source checks passed'):t('Thiếu chứng cứ','Gaps')+' · '+[...preview.coverage_reasons,...Object.keys(preview.gate_blocks)].map(describe).join(' / ')}</p><small>{t('Chưa lưu. Chưa tính việc chuyển từ ca trước.','Not saved. Carry-over excluded.')}</small></div>}
 <button id="inspectInput" type="submit" className="outline" disabled={busy}>{t('Kiểm tra tệp','Inspect files')}</button>
 <button type="submit" className="primary" disabled={busy}><FileInput/>{busy?'…':error?t('Thử lại','Retry'):t('Nhập và đối soát','Import and review')}</button></form>
}
export function ExportPane({t,info,en,admin}:{admin:boolean;t:Labels['t'];info:Any;en:boolean}){
 const [failed,error]=useState(false)
 const [privateCopy,set]=useState(false),[lang,choose]=useState(en?'en':'vi')
 return <div className="export"><p>{t('Biên bản ghi mốc chốt, độ bao phủ, lý do, người nhận và thời hạn. Chỉ người trực có thể xác nhận nhận ca.','Includes cutoff, coverage, reasons, assignments and due times. Only the operator can acknowledge receipt.')}</p>
 <label>{t('Ngôn ngữ báo cáo','Report language')}<select onChange={e=>choose(e.target.value)} value={lang}><option value="vi">Tiếng Việt</option><option value="en">English</option></select></label>
 {admin&&<label className="check"><input checked={privateCopy} type="checkbox" onChange={e=>set(e.target.checked)}/>{t('Bản nội bộ có mã thật, người nhận và ghi chú','Private copy with original IDs, owners and notes')}</label>}
 <p className={privateCopy?'error':'small'}><Info/>{privateCopy?t('Chỉ dùng trong phạm vi được phép.','For authorized internal use only.'):t('Mặc định dùng bí danh và lược bỏ ghi chú.','Aliases are used and notes omitted by default.')}</p>
 {failed&&<p className="error">{t('Tải không thành công. Kiểm tra quyền xuất.','Download failed. Check your export role.')}</p>}
 <div className="two">{['md','pdf'].map(ext=><button key={ext} id={'export-'+ext} className="button primary" onClick={()=>download('/api/'+info.id+'/export/'+ext+'?lang='+lang+'&private='+privateCopy,'Shift-'+info.id+(privateCopy?'.private':'')+'.'+ext).catch(()=>error(true))}><FileDown/>{ext==='md'?'Markdown':'PDF · A4'}</button>)}</div></div>
}
