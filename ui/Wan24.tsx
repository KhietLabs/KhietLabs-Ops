import React,{useEffect,useState,useRef} from 'react'
import {Network,Download,Play,Globe2,ArrowRight} from 'lucide-react'
import {api} from './types'
import './wan24.css'
type T=(vi:string,en:string)=>string
type Row={ms?:number,ok:boolean,edge?:string,error?:string}
type Reading={v:number,started:number,host:string,running:boolean,rows:Row[],wait:number,ok:number,attempts:number,failed:number,expected:number,edges:string[],median:number|null,p95:number|null,previous:null|{median:number|null,started:number}}
export default function Wan24({t}:{t:T}){
 const [data,show]=useState<Reading>(),[busy,setBusy]=useState(false),[error,fail]=useState(false)
 const lock=useRef(false)
 async function poll(begin=false){
   if(lock.current)return
   lock.current=true
   try{
     if(begin)setBusy(true)
     show(await api('watch/wan24',begin?{}:undefined));fail(false)
   }catch{fail(true)}
   finally{lock.current=false;setBusy(false)}
 }
 useEffect(()=>{poll()},[])
 useEffect(()=>{
   if(!data?.running&&!data?.wait&&!error)return
   const tick=setTimeout(()=>poll(),data?.running?720:error?5000:1000)
   return()=>clearTimeout(tick)
 },[data,error,busy])
 const value=(x?:number|null)=>x==null?'—':x.toFixed(1)+' ms'
 const time=(v:number)=>new Date((v+25200)*1000).toISOString().slice(0,19).replace('T',' ')+' ICT'
 const save=()=>{
   const a=document.createElement('a')
   a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
   a.download='KhietLabs-WAN-'+data?.started+'.json'
   a.click();setTimeout(()=>URL.revokeObjectURL(a.href),20000)
 }
 const items=data?.rows||[],max=Math.max(1,...items.map(r=>r.ms||0))
 const running=busy||!!data?.running
 return <section className="wan24" aria-busy={running}>
  <div className="wanIntro"><div><h2>{t('Đường truyền từ máy chủ','Server connection')}</h2>
  <p>{t('Đo sáu kết nối HTTPS mới từ máy chủ của đội đến Cloudflare. Chỉ gửi mã ngẫu nhiên, không gửi sự cố hay khóa.','Measure six fresh HTTPS connections to Cloudflare. Only a random challenge is sent.')}</p></div>
  <div className="wanAct">
    <button id="saveWan24" disabled={!data?.attempts||running} onClick={save}><Download/>JSON</button>
    <button id="startWan24" disabled={!data||running||!!data.wait} onClick={()=>poll(true)}><Play/>{running?t('Đang đo','Measuring'):data?.wait?t('Đo lại sau ','Retry in ')+data.wait+'s':t('Đo WAN','Measure')}</button>
  </div></div>
  {error&&<p role="alert">{t('Chưa đọc được kết quả. Kiểm tra phiên quản trị.','Unable to read results. Check your admin session.')} <button onClick={()=>poll()}>{t('Thử lại','Retry')}</button></p>}
  <div className="wanLink"><b><Network/>{t('Máy chủ','Host')}</b><span/><ArrowRight/><b><Globe2/>Cloudflare {data?.edges.join(' · ')}</b></div>
  <div className="wanGrid">
   <div><div className="wanTitle">{t('Thời gian phản hồi','Response time')}<small>{data?.started?time(data.started):t('Chưa đo','Not measured')}</small></div>
   <div className="bars24">{Array.from({length:6},(_,i)=>{
     const r=items[i]
     return <div key={i} className={r&&!r.ok?'lost24':''}><small>0{i+1}</small><div><i style={{width:((r?.ms||0)/max*100)+'%'}}/></div><b>{!r?'—':r.ok?value(r.ms):r.error}</b></div>
   })}</div></div>
   <div className="wanStats" aria-live="polite">
    <div>{t('Phản hồi hợp lệ','Valid replies')}<strong id="replies24">{data?.ok||0} / 6</strong></div>
    <div>{t('Trung vị','Median')}<strong>{value(data?.median)}</strong></div>
    <div>P95<strong>{value(data?.p95)}</strong></div>
    <div>{t('Lỗi','Failures')}<strong>{data?.failed||0}</strong></div>
    {data?.previous&&<small>{t('Trung vị lần trước','Previous median')} · {value(data.previous.median)}</small>}
   </div>
  </div>
  <p>{t('Tính cả thời gian thiết lập kết nối. P95 của sáu mẫu bằng mẫu hợp lệ chậm nhất. Đây là một đường Internet đến máy chủ biên, chưa kiểm chứng liên lạc giữa các chi nhánh. Kết quả giữ trong bộ nhớ đến khi thoát.','Includes connection setup. P95 of six samples is the slowest valid reply. One Internet path to the edge only. No branch connectivity guarantee. Results stay in memory until exit.')}</p>
 </section>
}
