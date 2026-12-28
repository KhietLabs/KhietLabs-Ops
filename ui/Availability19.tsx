import React,{useState,useEffect} from 'react'
import {Activity,ArrowUpRight,Download,Server,Radio,TriangleAlert} from 'lucide-react'
import {Any,api} from './types'
import './availability19.css'

type T=(a:string,b:string)=>string
const when=(ts:number)=>new Date((ts+25200)*1000).toISOString().replace(/^(\d+)-(\d+)-(\d+)T(\d+:\d+).*/,'$3/$2 · $4')
export default function Availability19({t,go,stamp}:{t:T,go:(v:string)=>void,stamp:number}){
 const [days,change]=useState(1),[data,put]=useState<Any>(),[failed,warn]=useState(false)
 useEffect(()=>{
   const a=new AbortController()
   api('watch/availability?days='+days,undefined,a.signal).then(x=>{if(!a.signal.aborted){put(x);warn(false)}}).catch(()=>{if(!a.signal.aborted)warn(true)})
   return()=>a.abort()
 },[days,stamp])
 const p=(n:number|null)=>n===null?'—':n.toLocaleString(t('vi-VN','en-US'),{maximumFractionDigits:3})+'%'
 const number=(x:number)=>x.toLocaleString(t('vi-VN','en-US'))
 const labels:Any={up:t('Hoạt động','Online'),down:t('Gián đoạn','Unavailable'),degraded:t('Suy giảm','Degraded'),standby:t('Đang dự phòng','On standby')}
 const [exportError,setExportError]=useState(false)
 async function download(){
   if(!data)return
   setExportError(false)
   try{
   const fresh=await api('watch/availability?days='+days+'&export=true')
   const url=URL.createObjectURL(new Blob([JSON.stringify(fresh,null,2)],{type:'application/json'}))
   const a=document.createElement('a');a.href=url;a.download='KhietLabs-SLO-'+days+'d-'+data.end+'.json';a.click()
   setTimeout(()=>URL.revokeObjectURL(url),2000)
   }catch{setExportError(true)}
 }
 return <div className="slo19">
  <div className="heading19"><div><h2>{t('Mức sẵn sàng dịch vụ','Service availability')}</h2>
  <span>{t('Mục tiêu nội bộ 99,9% · Mỗi phút hoàn tất tính một lần.','Internal goal 99.9% · One result per completed minute.')}</span></div>
  <div className="period19">{[1,7,30].map(n=><button key={n} id={'days19-'+n} onClick={()=>change(n)} aria-pressed={n===days}>{n===1?t('24 giờ','24 h'):n+t(' ngày',' days')}</button>)}
  <button id="export19" title={t('Tải báo cáo JSON','Export JSON')} aria-label={t('Tải báo cáo JSON','Export JSON')} disabled={failed||!data||data.days!==days||data.stale} onClick={download}><Download/></button></div></div>
  {exportError&&<p role="alert">{t('Chưa xuất được báo cáo. Hãy làm mới và thử lại.','Refresh the data and retry the export.')}</p>}
  {failed?<p role="alert">{t('Chưa đọc được số liệu. Kiểm tra kết nối.','Could not refresh. Check the connection.')}</p>:!data||data.days!==days?<p role="status">…</p>:<div data-days19={data.days}>
    {data.stale&&<p role="alert"><TriangleAlert/>{t('Bộ đo chưa gửi mẫu mới.','No fresh observation.')}</p>}
    {data.scope!=='configured'&&<div className="hint19"><Radio/><span>{data.scope==='lab'?t('Trạm diễn tập trên cùng máy.','Local exercise stations.'):t('Chưa ghép trạm. Báo cáo hiện chỉ đo máy chủ này.','No paired stations. Only this server is measured.')}</span><button onClick={()=>go('network')}>{t('Ghép trạm','Pair site')}<ArrowUpRight/></button></div>}
    {data.rows.map((r:Any)=><div className="lane19" key={r.scope+r.name}>
      <div className="title19">{r.name?<Radio/>:<Server/>}<b>{r.name||t('Máy chủ tại chỗ','Local server')}</b>
       <span className={data.stale?'na19':r.current}>{data.stale?'—':labels[r.current]}</span>
       <strong className={r.status}>{r.status==='breach'?t('Vượt thời gian lỗi','Budget exceeded'):data.stale||r.status!=='met'?t('Chưa đủ dữ liệu','Incomplete'):t('Đạt mục tiêu đo','Target met')}</strong></div>
      <div className="numbers19">
       <div><small>{t('Tốt trên mẫu đã đo','Good / observed')}</small><b>{p(r.rate)}</b></div>
       <div><small>{t('Độ phủ thời gian','Coverage')}</small><b>{p(r.coverage)}</b></div>
       <div><small>{t('Phút lỗi / cho phép','Bad / allowed minutes')}</small><b>{number(r.bad)} <span>/ {number(r.budget)}</span></b></div>
       <div><small>{t('Phút chưa đo','Missing minutes')}</small><b>{number(r.missing)}</b></div>
      </div>
      <div className="blocks19">{r.bins.map((b:Any,i:number)=>{
        const hint=when(data.end-days*3600*(24-i))+' ICT · '+(b.up+b.standby)+t(' tốt',' good')+' · '+(b.down+b.degraded)+t(' lỗi',' bad')+' · '+b.missing+t(' thiếu',' missing')
        return <span key={i} title={hint} aria-label={hint} className={b.down+b.degraded?'down':b.missing===days*60?'na19':b.missing?'part19':'up'}/>
      })}</div>
      <div className="axis19"><span>{when(data.end-days*86400)}</span><span>{when(data.end)} ICT</span></div>
      <div className="legend19">{[['up',t('Tốt','Good')],['down',t('Có lỗi','Fault')],['part19',t('Thiếu một phần','Partial')],['na19',t('Chưa đo','Missing')]].map(([key,name])=><span key={key}><i className={key}/>{name}</span>)}</div>
    </div>)}
    <p className="detail19"><Activity/>{t('Mẫu mới nhất','Latest sample')} · {data.stamp?when(data.stamp)+' ICT':'—'}</p>
    <p>{t('Chỉ đánh dấu đạt khi toàn bộ kỳ có dữ liệu và không vượt số phút lỗi. Tuyến dự phòng còn phục vụ được tính là tốt. Đây là kiểm tra máy chủ và tín hiệu trạm.','A pass requires full coverage within the error budget. A serving standby route counts as good. Measures the host and station heartbeat.')}</p>
  </div>}
 </div>
}
