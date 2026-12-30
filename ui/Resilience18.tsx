import React,{useState,useEffect,useRef} from 'react'
import {Activity,ArrowUpRight,Check,Clock3,DatabaseBackup,FileClock,Monitor,Network,PenLine,Plus,RefreshCw,Server,ShieldCheck,ShieldOff} from 'lucide-react'
import {Dialog} from './Forms'
import {Any,api} from './types'
import './resilience18.css'
import Wan24 from './Wan24'
import Webhooks from './Webhooks'
import Availability19 from './Availability19'
type T=(vi:string,en:string)=>string
function date(v:number){return v?new Date((v+25200)*1000).toISOString().replace(/^(\d+)-(\d+)-(\d+)T(\d+:\d+:\d+).*/,'$3/$2 · $4'):'—'}
export default function Resilience18({t,go}:{t:T,go:(s:string)=>void}){
 const [d,set]=useState<Any>(),[tab,switchTab]=useState('policy'),[job,choose]=useState<Any>(),[err,fail]=useState(''),[busy,wait]=useState(false),[msg,say]=useState('')
 const seq=useRef(0)
 async function load(){
   const n=++seq.current
   try{
     const [policy,infra,access]=await Promise.all(['contracts','resilience','devices'].map(k=>api('watch/'+k)))
     if(seq.current===n){set({policy,infra,access,stamp:Date.now()/1000});fail('')}
   }catch{if(seq.current===n)fail(t('Không đọc được trạng thái. Hãy tải lại.','Could not load status. Refresh the page.'))}
 }
 useEffect(()=>{load();return()=>{seq.current++}},[])
 useEffect(()=>{
   if(job||busy)return
   const timer=setInterval(()=>{if(!document.hidden)load()},30000)
   return()=>clearInterval(timer)
 },[job,busy])
 function edit(kind:string,item?:Any){choose({kind,item});say('');fail('')}
 async function save(e:React.FormEvent<HTMLFormElement>){
   e.preventDefault()
   if(busy||!job)return
   const f=new FormData(e.currentTarget),{item,kind}=job
   const password=f.get('password')
   wait(true);fail('')
   try{
     if(kind==='revoke'){
       await api('watch/devices',{password,name:item.name,revision:item.revision})
       say(t('Đã thu hồi thiết bị và kết thúc các phiên của thiết bị.','Device and its sessions revoked.'))
     }else if(kind==='interval'){
       await api('team/continuity',{password,action:'interval',interval:Number(f.get('interval'))})
       say(t('Đã đổi chu kỳ sao lưu.','Backup interval updated.'))
     }else{
       const targets=[1,2,3,4].map(i=>Number(f.get('p'+i)))
       if(kind!=='reset'&&targets.some((x,i)=>i&&targets[i-1]>x)){fail(t('Thời hạn phải tăng dần từ P1 đến P4.','Targets must not decrease from P1 through P4.'));return}
       const res=await api('watch/contracts',{revision:item?.revision||0,site:item?.site||f.get('site'),customer:f.get('customer')||'',reason:f.get('reason'),targets:kind==='reset'?d!.policy.defaults:targets,reset:kind==='reset'})
       say(t('Đã lưu phiên bản ','Saved version ')+res.revision+t(' · '+(item?.site||f.get('site')),' · '+(item?.site||f.get('site'))))
     }
     choose(undefined);await load()
   }catch(e){
     const code=(e as Error).message
     fail(code==='conflict'?t('Dữ liệu vừa thay đổi. Đóng, tải lại và kiểm tra phiên bản.','Data changed. Close and reload.'):code==='reauth'?t('Sai mật khẩu xác nhận.','Password check failed.'):t('Chưa lưu. Kiểm tra quyền và các trường vừa nhập.','Could not save. Check permissions and fields.'))
   }finally{wait(false)}
 }
 if(!d)return <p role="status">{err||'…'}</p>
 const {guard,remote,latest,fault}=d.infra,{access,policy}=d
 const profiles:Any[]=policy.current.filter((x:Any)=>!!x.customer)
 const enabled=access.devices.filter((x:Any)=>!x.revoked).length
 const current=guard.enabled&&d.stamp-guard.checked<20
 const status=current?t('Đang giám sát','Supervised'):guard.enabled?t('Cần kiểm tra','Stale'):t('Chưa bật','Off')
 const tabs=[['wan','WAN'],['webhook','Webhook'],['availability',t('Giám sát 24/7','Availability')],['policy',t('SLA khách hàng','Customer SLA')],['server',t('Dự phòng','Recovery')],['device',t('Máy trạm','Devices')],['history',t('Lịch sử SLA','SLA history')]]
 const buttons=(k:string)=>{switchTab(k);fail('');say('')}
 const device=job?.kind==='revoke',interval=job?.kind==='interval',reset=job?.kind==='reset'
 return <div role="main" className="r18">
  <div className="top18"><div><small><ShieldCheck/>{t('QUẢN TRỊ CỤC BỘ','LOCAL ADMIN')}</small><h1>{t('Độ tin cậy vận hành','Service reliability')}</h1></div>
   <button onClick={()=>load()}><RefreshCw/>{date(d.stamp).slice(-8)} ICT</button></div>
  <div className="overview18">
   {[[<Server/>,t('Máy chủ','Server'),status,'server'],[<DatabaseBackup/>,t('Bản sao gần nhất','Latest replica'),fault?t('Lỗi ghi','Write error'):latest?date(latest):t('Chưa có','None'),'server'],
    [<Monitor/>,t('Thiết bị được phép','Trusted devices'),access.enabled?enabled+' / '+access.devices.length:t('Chưa mở cổng','Port closed'),'device'],
    [<Clock3/>,t('Trạm có SLA riêng','Custom SLA sites'),profiles.length,'policy']].map(([icon,title,value,key],i)=>
     <button key={i} onClick={()=>buttons(String(key))}><span>{icon}{title}</span><strong>{value}</strong></button>)}
  </div>
  <div className="tabs18">{tabs.map(([k,v])=><button key={k} id={'tab18-'+k} aria-pressed={tab===k} onClick={()=>buttons(k)}>{v}</button>)}</div>
  {msg&&<p role="status"><Check/>{msg}</p>}{!job&&err&&<p role="alert">{err}</p>}
  {tab==='wan'&&<Wan24 t={t}/>}
  {tab==='webhook'&&<Webhooks t={t}/>}
  {tab==='availability'&&<Availability19 stamp={d.stamp} go={go} t={t}/>}
  {tab==='policy'&&<>
    <div className="head18"><div><h2>{t('Thời hạn tiếp nhận','First response targets')}</h2><span>{t('Tính từ lúc phát sinh. Thay đổi chỉ áp dụng cho hồ sơ mới.','From event time. Changes apply to new records only.')}</span></div>
      <button id="create18" className="primary" onClick={()=>edit('contract')}><Plus/>{t('Thêm SLA','Add SLA')}</button></div>
    <div className="grid18">
     <div className="target18 header18"><span>{t('Khách hàng / Trạm','Customer / Site')}</span>{[1,2,3,4].map(v=><span key={v}>P{v} · {t('phút','min')}</span>)}<span/></div>
     {[...policy.current,{customer:t('Mặc định','Default'),targets:policy.defaults}].map((x:Any)=><div key={x.site||'*'} className="target18">
      <div><b>{x.customer||t('Mặc định','Default')}</b><small>{x.site?x.site+' · v'+x.revision:t('Các trạm còn lại','All remaining sites')}</small></div>
      {x.targets.map((n:number,i:number)=><strong key={i}><small>P{i+1}</small>{n}</strong>)}
      {x.site&&<div className="action18"><button data-edit={x.site} onClick={()=>edit('contract',x)}><PenLine/>{t('Sửa','Edit')}</button>{x.customer&&<button data-reset={x.site} onClick={()=>edit('reset',x)}>{t('Đặt lại','Reset')}</button>}</div>}
     </div>)}
    </div>
    {!profiles.length&&<p>{t('Tạo SLA đầu tiên bằng đúng mã trạm đã dùng khi nhập cảnh báo. Một khách hàng có thể có nhiều trạm.','Use the site ID from your alert source. A customer may have several sites.')}</p>}
  </>}
  {tab==='server'&&<div className="infra18">
    <div><h2><Activity/>{t('Phục hồi tại máy','Host recovery')}</h2>
     <dl><dt>{t('Giám sát tiến trình','Process monitor')}</dt><dd>{status}</dd>
     <dt>{t('Lần khởi động lại','Restarts')}</dt><dd>{guard.restarts??'—'}</dd>
     <dt>{t('Bản sao sau khi ghi','Committed replica')}</dt><dd>{date(latest)}</dd>
     <dt>{t('Ảnh chụp định kỳ','Scheduled snapshot')}</dt><dd>{d.infra.backup?date(Date.parse(d.infra.backup)/1000):'—'}</dd></dl>
     <p>{current?t('Tự khởi động lại khi tiến trình thoát bất thường. Giữ nguyên cổng và yêu cầu đăng nhập lại.','Restarts after an abnormal exit on the same port. Sign in again.'):t('Dừng phiên cũ rồi mở MO-BEN-BI.cmd trên máy chủ.','Stop the existing instance, then start MO-BEN-BI.cmd on the host.')}</p></div>
    <div><h2><Network/>{t('Trung tâm dự phòng','Standby center')}</h2>
      <dl><dt>{t('Vai trò','Role')}</dt><dd>{remote.role==='primary'?t('Máy chính','Primary'):remote.role==='standby'?t('Dự phòng','Standby'):t('Chưa ghép','Unpaired')}</dd>
      <dt>{t('Chu kỳ truyền','Copy interval')}</dt><dd>{remote.interval/60} {t('phút','min')}</dd>
      <dt>{t('Trạng thái truyền','Replication')}</dt><dd>{remote.error?t('Lỗi','Error'):remote.send||remote.receive?t('Đã bật','Enabled'):t('Đang tắt','Off')}</dd>
      <dt>{t('Sao lưu gần nhất','Latest transfer')}</dt><dd>{remote.last?date(Date.parse(remote.last)/1000):'—'}</dd></dl>
      <div className="action18"><button onClick={()=>go('network')}>{t('Kết nối và dự phòng','Pairing and recovery')}<ArrowUpRight/></button>{remote.role==='primary'&&<button onClick={()=>edit('interval')}>{t('Đổi chu kỳ','Set interval')}</button>}</div></div>
   </div>}
  {tab==='device'&&<>
   <div className="head18"><div><h2>{t('Thiết bị truy cập qua mTLS','mTLS access')}</h2>
    <span>{access.enabled?t('Hạn chứng thư · ','Certificate expiry · ')+date(access.expires)+' ICT':t('Chỉ truy cập tại máy chủ. Hồ sơ máy trạm chưa được bật.','Local access only. Device access is disabled.')}</span></div></div>
   {!access.enabled&&<p>{t('Thiết lập bằng THIET-LAP-CONG-TAC.cmd, sau đó mở MO-CONG-TAC.cmd trên mạng riêng.','Configure THIET-LAP-CONG-TAC.cmd, then use MO-CONG-TAC.cmd on your private network.')}</p>}
   {access.devices.map((x:Any)=><div key={x.name} className="unit18"><Monitor/><b>{x.name}</b><span>{x.revoked?t('Đã thu hồi · ','Revoked · ')+date(x.revoked):t('Truy cập gần nhất · ','Last seen · ')+date(x.seen)}</span>
     {!x.revoked&&<button data-revoke={x.name} onClick={()=>edit('revoke',{...x,revision:access.revision})}><ShieldOff/>{t('Thu hồi','Revoke')}</button>}</div>)}
  </>}
  {tab==='history'&&<><h2>{t('25 thay đổi gần nhất','25 latest changes')}</h2>
   {!policy.history.length&&<p>{t('Chưa thay đổi SLA.','No SLA changes yet.')}</p>}
   {policy.history.map((x:Any)=><div key={x.revision} className="history18"><FileClock/><div><b>{x.site} · {x.customer||t('Mặc định','Default')} · v{x.revision}</b><small>{x.actor} · {date(x.stamp)} ICT</small></div><span>{x.targets.join(' / ')} {t('phút','min')}</span><span>{x.reason}</span></div>)}</>}
  {job&&<Dialog close={()=>{if(!busy){choose(undefined);fail('')}}} title={device?t('Thu hồi thiết bị','Revoke device'):interval?t('Chu kỳ dự phòng','Replication interval'):reset?t('Dùng SLA mặc định','Use default targets'):t('Thời hạn theo trạm','Site response targets')}>
   <form id="edit18" onSubmit={save}>
   {device?<p>{job.item.name} · {t('Mọi phiên của thiết bị sẽ bị ngắt. Cần cấp chứng thư mới để kết nối lại.','All device sessions will end. Reconnection requires a new certificate.')}</p>:interval?
    <label>{t('Chu kỳ gửi','Interval')}<select name="interval" defaultValue={remote.interval}>{[60,300,900].map(n=><option value={n} key={n}>{n/60} {t('phút','min')}</option>)}</select></label>:reset?
    <p>{job.item.site} · {t('Dùng lại mức 5 / 15 / 30 / 60 phút cho hồ sơ mới.','Use the default targets for new work.')}</p>:<>
    <label>{t('Khách hàng','Customer')}<input name="customer" defaultValue={job.item?.customer} required maxLength={48} autoComplete="off"/></label>
    <label>{t('Mã trạm','Site ID')}<input name="site" readOnly={!!job.item} defaultValue={job.item?.site} required maxLength={44} autoComplete="off"/></label>
    <div className="mins18">{(job.item?.targets||policy.defaults).map((n:number,i:number)=><label key={i}>P{i+1} · {t('phút','min')}<input type="number" name={'p'+(i+1)} min="1" max="10080" required defaultValue={n}/></label>)}</div></>}
    {device||interval?<label>{t('Mật khẩu quản trị','Administrator password')}<input name="password" type="password" required autoComplete="current-password"/></label>:<label>{t('Lý do thay đổi','Reason for change')}<input name="reason" required minLength={4} maxLength={200}/></label>}
    {err&&<p role="alert">{err}</p>}<button disabled={busy} type="submit" className="primary">{busy?'…':device?t('Xác nhận thu hồi','Confirm revocation'):t('Lưu thay đổi','Save changes')}</button>
   </form>
  </Dialog>}
 </div>
}
