import React,{useEffect,useRef,useState} from 'react'
import {Pin,PinOff,Save,X,ShieldCheck,Check,AlertCircle,RotateCcw} from 'lucide-react'
import {Any,Detail,api,inputTime,ict} from './types'
import type {Labels} from './Evidence'

type Entry={id:string;value:Record<string,string>;version:number;tick:number;stored:number;run?:Promise<void>;error?:string}
const cache=new Map<string,Entry>()
function persist(e:Entry,sid:number,d:Detail){
 if(e.run)return e.run
 e.run=(async()=>{
   e.error=''
   while(e.stored<e.tick){
     const n=e.tick
     try{
       let reply=await api(sid+'/draft',{eid:d.id,version:e.version,revision:d.revision,values:{...e.value}})
       e.version=reply.version;e.stored=n
     }catch(err){e.error=(err as Error).message;break}
   }
 })().finally(()=>{e.run=undefined})
 return e.run
}
window.addEventListener('beforeunload',ev=>{if([...cache.values()].some(x=>x.stored<x.tick)){ev.preventDefault();ev.returnValue=true}})
export function Panel({d,info,t,label,close,pin,toggle,done,choice}:Labels&{d:Detail;info:Any;close:()=>void;pin:boolean;toggle:()=>void;done:()=>void;choice:string}){
 const key=[info.id,d.id,d.revision].join('|')
 const v=d.decision,dt=inputTime(v?.due||info.cutoff,v?0:15)
 const [entry]=useState<Entry>(()=>{
   let c=cache.get(key)
   if(!c||(!c.run&&!c.error&&c.stored===c.tick&&c.version<(d.draft?.version||0))){
      c={id:key,value:{choice:v?.choice||'handover',owner:v?.owner||'',note:v?.note||'',date:dt.slice(0,10),time:dt.slice(11),...d.draft?.values},version:d.draft?.version||0,tick:0,stored:0}
      cache.set(key,c)
   }
   return c
 })
 const [busy,set]=useState(false),[,render]=useState(0),[err,error]=useState('')
 const update=()=>render(i=>i+1)
 const locked=!!(info.ack||info.child)
 const first=useRef<HTMLSelectElement>(null)
 function change(k:string,value:string){
    if(locked)return
    entry.value={...entry.value,[k]:value};entry.tick++;error('');update()
    persist(entry,info.id,d).then(update)
 }
 useEffect(()=>{if(choice&&entry.value.choice!==choice)change('choice',choice);if(!pin)first.current?.focus({preventScroll:true})},[])
 function field(k:string){return {name:k,value:entry.value[k],onChange:(e:React.ChangeEvent<HTMLInputElement|HTMLTextAreaElement|HTMLSelectElement>)=>change(k,e.target.value)}}
 async function submit(ev:React.FormEvent){
   ev.preventDefault()
   if(busy||locked)return
   set(true)
   try{
     await persist(entry,info.id,d)
     if(entry.error)return
     const {choice,owner,date,time,note}=entry.value
     await api(info.id+'/save',{op:crypto.randomUUID(),revision:d.revision,draft_version:entry.version,eid:d.id,owner,note,choice,due:ict(date+'T'+time)})
     entry.version=0;cache.delete(key);done()
   }catch(e){error((e as Error).message)}finally{set(false);update()}
 }
 const problem=entry.error||err
 return <section className="panel" aria-label={t('Quyết định','Decision')}><div className="line"><h2>{t('Quyết định','Decision')}</h2><button className="tool push" id="pin" onClick={toggle} aria-pressed={pin} title={t('Ghim ngăn','Pin panel')}>{pin?<PinOff/>:<Pin/>}</button><button className="tool" onClick={close} aria-label={t('Đóng','Close')}><X/></button></div>
 <p className="muted">#{d.id} · {d.ticket||d.tickets[0]?.ticket_id||'—'} · {label(d.reasons[0]||d.needs[0]||'clear')}</p>
 <form onSubmit={submit}><fieldset disabled={busy||locked}><label>{t('Hướng xử lý','Disposition')}<select {...field('choice')} ref={first}>{['handover','verify','escalate','resolved'].map(k=><option key={k} value={k} disabled={k==='resolved'&&!info.eligible_for_review}>{label(k)}</option>)}</select></label>
 <label>{t('Người nhận tiếp theo','Next owner')}<input {...field('owner')} maxLength={96} required autoComplete="off" placeholder="desk-b"/></label>
 <div><label>{t('Hạn tiếp theo · ICT','Next check · ICT')}</label><div className="due"><input {...field('date')} aria-label={t('Ngày','Date')} type="date" min={inputTime(info.cutoff).slice(0,10)} required/><input {...field('time')} aria-label="HH:mm" pattern="([01][0-9]|2[0-3]):[0-5][0-9]" required/></div></div>
 <label>{t('Ghi chú bàn giao','Handover note')}<textarea {...field('note')} required rows={4} maxLength={1000} placeholder={t('Ca sau cần làm gì?','What is next?')}/></label>
 {!locked&&<button id="save" className="primary"><Save/>{t('Lưu quyết định','Save decision')}</button>}</fieldset></form>
 {problem?<div role="alert" className="error"><AlertCircle/>{problem==='conflict'?t('Có thay đổi ở tab khác. Sao chép ghi chú rồi tải lại.','Changed in another tab. Copy your note, then reload.'):problem==='due'?t('Hạn phải sau mốc chốt.','Choose a time after cutoff.'):problem==='identifier'?t('Mã người nhận chỉ dùng ASCII, không có khoảng trắng.','Use ASCII owner codes without spaces.'):t('Chưa lưu. ','Unsaved. ')+problem}
 <button className="link" onClick={()=>{if(problem==='conflict'){if(confirm(t('Bỏ thay đổi chưa lưu và đọc lại bản trên máy?','Discard unsaved changes and reload?'))){cache.delete(key);location.reload()}}else persist(entry,info.id,d).then(update)}}><RotateCcw/>{t('Thử lại','Retry')}</button></div>:<div role="status" className="autosave"><Check/>{locked?t('Đã khóa','Locked'):entry.tick!==entry.stored?t('Đang lưu nháp…','Saving draft…'):entry.version?t('Đã lưu nháp cục bộ','Draft saved locally'):t('Tự lưu nháp khi nhập','Drafts save as you type')}</div>}
 <p className="muted"><ShieldCheck size={15}/> {t('Chỉ lưu trên máy. Ghi nháp không chuyển việc hoặc sửa ticket.','Local only. Drafts do not transfer work or modify tickets.')}</p></section>
}
