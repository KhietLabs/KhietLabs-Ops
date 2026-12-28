import React,{useEffect,useState,useRef} from 'react'
import {Dialog} from './Forms'
import {Any,api,readPart,clock} from './types'
import {ArrowRight,FileInput,CheckCheck} from 'lucide-react'
type T=(a:string,b:string)=>string

export function reason15(k:string,t:T){
 if(/^watch_(row|line)_/.test(k))return t('Kiểm tra định dạng mục số ','Check the format of record ')+k.split('_')[2]
 const msg:Any={conflict:t('Dữ liệu vừa đổi. Xem lại trước khi lưu.','Data changed. Preview again.'),
   watch_site:t('Dùng tên trạm ngắn gồm chữ, số, dấu cách hoặc . / _ -','Use letters, numbers, spaces or . / _ -'),
   watch_collision:t('Trùng mã với nội dung khác hoặc trạm khác. Kiểm tra nguồn.','Conflicting record or site. Check the export.'),
   watch_limit:t('Cần từ 1 đến 2.000 sự kiện.','Expected 1 to 2,000 events.'),
   file_size:t('Chọn tệp có dữ liệu, tối đa 4 MiB.','Choose a non-empty file up to 4 MiB.'),
   watch_run:t('Chọn đợt SOC đã lưu.','Select a saved run.'),analysis_busy:t('Đang đọc nguồn khác. Thử lại sau.','Source busy. Try again.')}
 return msg[k]||t('Không thể đọc dữ liệu. Kiểm tra nguồn, quyền và định dạng JSON.','Check the source, permissions and JSON format.')
}
export default function Import15({t,site,close,saved,go}:{t:T,site:string,close:()=>void,saved:(s:string,k:string,p:Any)=>void,go:(s:string)=>void}){
 const [kind,choose]=useState('zabbix'),[runs,show]=useState<Any[]>([]),[preview,view]=useState<Any>(),[busy,wait]=useState(false),[error,fail]=useState('')
 const inputs=useRef<Any>({})
 useEffect(()=>{if(kind==='auth')api('signals/runs').then(show).catch(()=>fail(t('Không thể đọc kho SOC','Cannot read SOC runs')))},[kind])
 const op:Any={add:t('Mở mới','New'),archive:t('Lưu lịch sử','History'),unchanged:t('Bỏ qua','Skip'),recover:t('Đã phục hồi','Recovered')}
 const changes=preview?preview.add+preview.archive+preview.recover:0
 async function sample(){
   wait(true);fail('')
   try{
     const now=Math.floor(Date.now()/1000)
     const titles=['Mất kết nối tuyến chính','Mất kết nối tuyến chính','Mất kết nối tuyến chính','Độ trễ kênh dự phòng','Dung lượng sắp đầy','Nguồn điện đã phục hồi']
     const rows=titles.map((name,i)=>({eventid:String(now*10+i),clock:String(now-[840,732,595,186,45,240][i]),
       name:'[Mẫu P17] '+name,objectid:String(now*10+Math.max(2,i)),severity:String([5,5,5,4,3,3][i]),
       r_clock:i===5?String(now-30):'0'}))
     const file=new File([JSON.stringify(rows)],'p17.json')
     inputs.current={kind:'zabbix',site:'LAB P17',data:await readPart(file)}
     view(await api('watch/import',inputs.current))
   }catch(e){fail(reason15((e as Error).message,t))}
   finally{wait(false)}
 }
 async function submit(e:React.FormEvent<HTMLFormElement>){
   e.preventDefault()
   const f=new FormData(e.currentTarget)
   wait(true);fail('')
   try{
     if(!preview){
       const file=f.get('file') as File
       if(kind!=='auth'&&(!file?.size||file.size>4*1024*1024))throw Error('file_size')
       inputs.current={kind,site:f.get('site'),...(kind==='auth'?{run:Number(f.get('run'))}:{data:await readPart(file)})}
       view(await api('watch/import',inputs.current))
     }else{
       const r=await api('watch/import',{...inputs.current,digest:preview.digest})
       saved(r.site,kind,r)
     }
   }catch(e){fail(reason15((e as Error).message,t));view(undefined)}
   finally{wait(false)}
 }
 return <Dialog title={t('Nhập vào phòng trực','Import into watch')} close={()=>{if(!busy)close()}}>
 <form onSubmit={submit} className="form14 imp15">
  <fieldset disabled={busy||!!preview} hidden={!!preview}>
   <label>{t('Nguồn dữ liệu','Source')}<select id="kind15" value={kind} onChange={e=>{choose(e.target.value);fail('')}}>
     <option value="zabbix">Zabbix · problem.get</option><option value="wazuh">Wazuh · Alerts / WCS</option><option value="auth">SOC · {t('Đăng nhập cần rà','Sign-ins to review')}</option></select></label>
   <label>{t('Mã trạm hoặc đơn vị','Site or team')}<input name="site" placeholder="HN-01" autoComplete="off" maxLength={44} defaultValue={site} required/></label>
   {kind==='auth'?runs.length?<label>{t('Đợt đã lưu','Saved run')}<select name="run" required>{runs.map(r=><option key={r.id} value={r.id}>#{r.id} · {clock(r.stamp,true)} · {r.actor}</option>)}</select></label>:
    <button type="button" className="link" onClick={()=>go('signals')}>{t('Đến SOC để lưu đợt đăng nhập','Open SOC to save a run')} <ArrowRight/></button>:
    <label>{t('Tệp JSON của trạm','Site JSON file')}<input key={kind} required type="file" name="file" accept=".json,.jsonl,.ndjson,.txt"/></label>}
   <small>{kind==='auth'?t('Bỏ qua các mục đã xác nhận bình thường. Kiểm tra nguyên nhân trước khi kết luận.','Expected events are skipped. Review findings before drawing conclusions.'):
     t('Tối đa 2.000 mục, 4 MiB. Xử lý trên máy. Tên cảnh báo, mã và thời gian được giữ lại. Hãy kiểm tra thông tin nhạy cảm trước khi lưu.','Up to 2,000 records, 4 MiB. Local only. Titles, IDs and times are retained. Review sensitive content before saving.')}</small>
   {kind==='zabbix'&&<button type="button" id="sample17" onClick={sample}>{t('Xem thử 6 cảnh báo mẫu · LAB P17','Preview 6 samples · LAB P17')}</button>}
  </fieldset>
  {preview&&<>{preview.site==='LAB P17'&&<small>{t('Dữ liệu diễn tập. Chỉ lưu trong kho thử.','Training data. Save only to a test vault.')}</small>}<b>{preview.site} · {preview.records} {t('mục','records')}</b>
  <div className="tot15">{Object.keys(op).map(k=><span key={k}>{op[k]} <b>{preview[k]}</b></span>)}</div>
  {(preview.repeats+preview.skipped)>0&&<small>{t('Trùng trong tệp','Repeated in file')} {preview.repeats} · {t('Đã xác nhận bình thường','Expected')} {preview.skipped}</small>}
  <div className="results15">{preview.items.map((r:Any,i:number)=><div key={i}><b>{op[r.op]}</b> <span>{r.title} · {r.ref}</span></div>)}</div>
  {preview.recover>0&&<small>{t('Sự cố phục hồi tại nguồn vẫn cần người trực xác nhận trước khi đóng.','Upstream recovery still requires operator closure.')}</small>}
  <button type="button" disabled={busy} onClick={()=>{view(undefined);fail('')}}>{t('Chọn lại','Back')}</button></>}
  {error&&<p role="alert">{error}</p>}
  <button id="importSubmit15" disabled={busy||!!preview&&!changes||kind==='auth'&&!runs.length} className="primary" type="submit">{preview?<CheckCheck/>:<FileInput/>}{busy?'…':preview?changes?t('Lưu ','Save ')+changes+t(' thay đổi',' changes'):t('Không có thay đổi','No changes'):t('Xem trước','Preview')}</button>
 </form></Dialog>
}
