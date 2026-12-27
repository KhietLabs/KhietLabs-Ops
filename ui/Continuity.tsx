import React,{useState} from 'react'
import {Plus,Undo2,ArrowRight} from 'lucide-react'
import {Any,api} from './types'
import {Dialog} from './Forms'
import {utc} from './Cases'

type T=(vi:string,en:string)=>string
const clock=(m:number)=>String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0')
export function Adjust({data,t,close}:{data:Any,t:T,close:()=>void}){
 const [busy,load]=useState(false),[error,fail]=useState('')
 async function send(update:Any){
  load(true);fail('')
  try{await api('exceptions',{version:data.version,revision:data.revision,...update});close()}
  catch(ex){const code=(ex as Error).message
   fail(code==='conflict'?t('Lịch đã thay đổi. Mở lại để cập nhật.','Schedule changed. Reopen to refresh.'):code==='overlap'?t('Đã có ngoại lệ của kíp này trong khoảng đã chọn.','This shift has an overlapping exception.'):t('Kiểm tra giờ bắt đầu và kết thúc.','Check start and end times.')+' · '+code)}
  finally{load(false)}
 }
 const stamp=(n:number)=>utc(new Date(Date.parse(data.at)+60000*n).toISOString()).replace(' ','T')
 return <Dialog title={t('Điều chỉnh ca theo ngày','One-off coverage')} close={close}>
 <form id="override7" className="form7" onSubmit={e=>{
 e.preventDefault()
 const f=new FormData(e.currentTarget)
 send({start:f.get('start')+':00Z',stop:f.get('stop')+':00Z',site:f.get('site'),kind:f.get('kind')})
 }}>
 <p>{t('Áp dụng theo UTC, tối đa 31 ngày. Hết khoảng này lịch thường tự có hiệu lực.','UTC, up to 31 days. The normal schedule resumes afterwards.')}</p>
 <div className="fields7">
 <label>{t('Mã kíp','Shift')}<select name="site">{data.sites.map((r:Any)=><option key={r.site}>{r.site}</option>)}</select></label>
 <label>{t('Điều chỉnh','Change')}<select name="kind"><option value="off">{t('Nghỉ trực','Off duty')}</option><option value="on">{t('Trực bổ sung','Extra duty')}</option></select></label>
 <label>{t('Bắt đầu','Start')} UTC<input type="datetime-local" name="start" defaultValue={stamp(0)} required/></label>
 <label>{t('Kết thúc','End')} UTC<input type="datetime-local" name="stop" defaultValue={stamp(240)} required/></label>
 </div><button className="primary" disabled={busy}><Plus/>{t('Áp dụng','Apply change')}</button></form>
 {error&&<p role="alert" className="error">{error}</p>}
 {data.exceptions.map((r:Any)=><div className="log line" key={r.id}><b>{r.site}</b><span>{r.kind==='on'?t('Trực','On'):t('Nghỉ','Off')} · {utc(r.start)} → {utc(r.stop)} UTC · {r.actor}</span>
 <button disabled={busy} className="link undo7" onClick={()=>send({cancel:r.id})}><Undo2/>{t('Hủy','Undo')}</button></div>)}
 </Dialog>
}
export function Week({data,t,jump}:{data:Any,t:T,jump:(n:number)=>void}){
 const week:Any[]=data.week
 if(!week.length)return <p role="status">…</p>
 const total=week.reduce((n,d)=>n+d.uncovered,0)
 return <section className="scheduleBox week7">
 <div className="schedHead"><h2>{t('Phủ ca trong tuần','Weekly coverage')}</h2><b className={total?'warn':'ok'}>{t('Thiếu kíp','Uncovered')} · {Math.floor(total/60)}h {total%60}m</b></div>
 <div className="legend7"><span>{t('Ngày UTC','UTC day')}</span><div>{[0,6,12,18,24].map(n=><small key={n}>{n}h</small>)}</div><span>{t('Giờ trống','Gaps')}</span></div>
 {week.map(d=>{
 const gaps=d.gaps.map(([a,b]:number[])=>clock(a)+'–'+clock(b)).join(' · ')
 const step=Math.round((Date.parse(d.origin)-Date.parse(data.at))/60000)+(d.gaps.length?d.gaps[0][0]:360)
 return <button key={d.origin} className="weekRow7" disabled={step>10080} onClick={()=>jump(step)} title={gaps}>
 <strong>{utc(d.origin).slice(8,10)}/{utc(d.origin).slice(5,7)}</strong>
 <span className="track7">{['shared','gaps'].map(k=>d[k].map(([a,b]:number[])=><i className={k} key={k+a} style={{left:a/14.4+'%',width:(b-a)/14.4+'%'}}/>))}</span>
 <span className={d.uncovered?'danger7':'ok'}>{d.uncovered?clock(d.uncovered):'—'}<ArrowRight/></span>
 {gaps&&<small>{gaps} UTC</small>}</button>
 })}
 <div className="key7"><span>{t('Một kíp','Single shift')}</span><span>{t('Giao nhau','Overlap')}</span><span>{t('Khoảng trống','Gap')}</span><small>{t('Chọn ngày để xem tại khoảng trống đầu tiên.','Choose a day to inspect its first gap.')}</small></div>
 </section>
}
