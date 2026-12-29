import React,{useEffect,useRef,useState} from 'react'
import {ArrowUpRight,ChevronLeft,ChevronRight,Download,RefreshCw,ArrowLeft} from 'lucide-react'
import {Any,api} from './types'
import './closeout22.css'
type T=(vi:string,en:string)=>string
const time=(n:number)=>new Date((n+25200)*1000).toISOString().slice(0,16).replace('T',' ')
const priority:Any={critical:'P1',major:'P2',minor:'P3',none:'P4'}
const plain=(x:string)=>x.replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g,' ')
export function Closeout22({t,lead,back,visit}:{t:T,lead:boolean,back:()=>void,visit:(id:string)=>void}){
 const [data,set]=useState<Any>(),[busy,wait]=useState(true),[error,fail]=useState(false),[notes,show]=useState(false)
 const seq=useRef(0)
 const labels:Any={all:t('Đang mở','Open'),missing:t('Thiếu người','Unstaffed'),late:t('Quá hạn','Overdue'),soon:t('Trong 15 ph','Next 15m'),pending:t('Chờ nhận','Pending'),critical:'P1'}
 async function load(site='',group='all',page=1){
   const id=++seq.current
   wait(true);fail(false)
   try{
     const state=await api('watch/closeout?'+new URLSearchParams({site,group,page:String(page)}))
     if(seq.current===id)set(state)
   }catch{if(seq.current===id){set(undefined);fail(true)}}finally{if(seq.current===id)wait(false)}
 }
 useEffect(()=>{load();return()=>{seq.current++}},[])
 const who=(r:Any)=>(r.owner||t('Chưa giao','Unassigned'))+(r.target?' → '+r.target+t(' (chờ nhận)',' (pending)'):'')
 const flags=(r:Any)=>[r.missing&&labels.missing,r.late&&labels.late,r.soon&&labels.soon,r.stage==='escalated'&&t('Đã báo trưởng ca','Escalated')].filter(Boolean).join(' · ')
 function download(){
   if(!lead||!data||busy||!data.rows.length)return
   const lines=['KhietLabs Ops 19.2 · '+t('Biên bản ca','Shift snapshot')+' · '+time(data.now)+' ICT',
   (data.site||t('Mọi trạm','All sites'))+' · '+labels[data.group]+' · '+t('Trang ','Page ')+data.page+'/'+data.pages+' · '+data.rows.length+'/'+data.counts[data.group],
   Object.keys(labels).map(k=>labels[k]+' '+data.counts[k]).join(' | '),
   t('Các nhóm có thể giao nhau. Chỉ liệt kê trang đang xem. Kiểm tra lại trước khi giao.','Groups overlap. Current page only. Refresh before handing over.')]
   data.rows.forEach((r:Any,i:number)=>lines.push('',(i+1)+'. '+priority[r.severity]+' · '+plain(r.site)+' · '+plain(r.title),
    plain(who(r))+' | '+time(r.due)+' ICT | '+flags(r),...(notes&&r.note?[plain(r.note)]:[])))
   const link=document.createElement('a')
   link.href=URL.createObjectURL(new Blob(['\ufeff'+lines.join('\r\n')],{type:'text/plain;charset=utf-8'}))
   link.download='KhietLabs-'+data.now+'-'+data.page+'.txt';link.click()
   setTimeout(()=>URL.revokeObjectURL(link.href),30000)
 }
 return <div className="review22" aria-busy={busy}>
  <div className="sub21"><button id="back22" onClick={back}><ArrowLeft/>{t('Giao ca','Handover')}</button>
  {data&&<span>{time(data.now)} ICT</span>}
  <button onClick={()=>load(data?.site,data?.group,data?.page)} disabled={busy} aria-label={t('Làm mới','Refresh')}><RefreshCw/></button></div>
  {error&&<p role="alert">{t('Chưa tải được. Bấm làm mới để thử lại.','Could not load. Refresh to retry.')}</p>}
  {data&&<>
  <div className="tiles22">{Object.keys(labels).map(k=><button id={'filter22-'+k} key={k} disabled={busy} aria-pressed={data.group===k} onClick={()=>load(data.site,k)}>
    <strong>{data.counts[k]}</strong>{labels[k]}</button>)}</div>
  <div className="sub21"><select disabled={busy} id="site22" value={data.site} aria-label={t('Trạm','Site')} onChange={e=>load(e.target.value,data.group)}>
   <option value="">{t('Mọi trạm','All sites')}</option>{[...new Set<string>([data.site,...data.sites].filter(Boolean))].map(v=><option key={v}>{v}</option>)}</select>
   <span>{t('Hạn kiểm tra','Check due')} · ICT</span></div>
  <div className="list21" key={data.group+data.site+data.page}>
    {!data.rows.length&&<p>{t('Không có việc trong nhóm này.','No items in this group.')}</p>}
    {data.rows.map((r:Any)=><button key={r.id} disabled={busy} className="line22" onClick={()=>visit(r.id)}>
     <span className={'priority21 '+r.severity}>{priority[r.severity]}</span>
     <span><strong>{r.title}</strong><small>{r.site||'—'} · {who(r)}</small>{flags(r)&&<small className={r.late||r.missing?'warn22':''}>{flags(r)}</small>}{notes&&r.note&&<small>{r.note}</small>}</span>
     <time>{time(r.due).slice(11)}<small>{time(r.due).slice(5,10).split('-').reverse().join('/')}</small></time><ArrowUpRight/></button>)}
  </div>
  <div className="sub21"><span>{t('Các nhóm có thể giao nhau.','Groups may overlap.')}</span>
   <div><button aria-label={t('Trang trước','Previous')} disabled={busy||data.page===1} onClick={()=>load(data.site,data.group,data.page-1)}><ChevronLeft/></button>
   {data.page} / {data.pages}<button aria-label={t('Trang sau','Next')} disabled={busy||data.page===data.pages} onClick={()=>load(data.site,data.group,data.page+1)}><ChevronRight/></button></div></div>
  {lead&&<><div className="sub21"><label><input id="notes22" type="checkbox" checked={notes} onChange={e=>show(e.target.checked)}/>{t('Kèm ghi chú','Include notes')}</label>
  <button id="save22" className="primary" onClick={download} disabled={busy||!data.rows.length}><Download/>{t('Lưu trang này','Save page')} · TXT</button></div>
  <small>{t('Tệp có tên người trực và sự cố. Chỉ lưu trong nội bộ.','Contains staff names and incidents. Keep internal.')}</small></>}
  </>}
 </div>
}
