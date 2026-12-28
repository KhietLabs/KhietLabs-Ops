import React,{useState,useEffect,useRef} from 'react'
import {Activity,ArrowRight,ArrowUpRight,Building2,CheckCircle2,Clock3,CreditCard,FileUp,Globe2,LockKeyhole,Monitor,RefreshCw,ShieldCheck,Users,WifiOff} from 'lucide-react'
import {Any,api,clock} from './types'
import {Dialog} from './Forms'
import './control10.css'
import './deploy11.css'
import {Delivery} from './Delivery'

type T=(vi:string,en:string)=>string
const seconds=(s:number)=>s<60?s+' s':Math.floor(s/60)+' min'
const ms=(v?:number)=>v==null?'—':v===0?'<0.1 ms':v+' ms'

export function Wan({d,t}:{d:Any,t:T}){
 const a=d.wan,h=d.ha
 if(!a&&!h)return null
 const connected=a?d.health==='online':h.ready
 const good=connected&&!d.error
 const primary=t('Trung tâm chính','Primary hub'),standby=t('Trung tâm dự phòng','Standby hub')
 const title=a?(a.path==='primary'?primary:a.path==='standby'?standby:t('Đợi kết nối','Waiting for connection')):h.role==='primary'?primary:standby
 const reason:Any={monitor:t('Tiếp tục báo cáo · Đã khóa ghi','Still reporting · Writes locked'),trust:t('Kiểm tra chứng thư và dấu vân tay máy chủ.','Check certificates and server pins.'),policy:t('Quyền bị từ chối hoặc chính sách đã cũ.','Access denied or policy stale.'),transport:t('Chưa liên lạc được với trung tâm.','Hub unreachable.')}
 const note=a?reason[d.error]||(!a.standby?t('Một tuyến','Single route'):t('Hai tuyến đã cấu hình','Two routes configured')):h.role==='primary'?
    (h.pending?t('Chờ xác nhận chính sách','Awaiting policy acknowledgement'):good?t('Dự phòng đã nhận chính sách','Policy acknowledged by standby'):t('Chậm đồng bộ chính sách','Policy sync delayed')):
    (good?t('Đang nhận chính sách · Không cho phép sửa','Receiving policies · Editing disabled'):t('Hết hiệu lực · Dừng cấp quyền ghi','Stale · Write leases suspended'))
 const values=a?[[t('Gần nhất','Latest'),ms(a.ms)],['P50',ms(a.p50)],['P95',ms(a.p95)],[t('Đổi tuyến','Switches'),a.switches],[t('Mất tuyến chính','Primary misses'),a.misses],[t('Quyền còn','Lease left'),seconds(d.remaining)]]:
    [[t('Đồng bộ lần cuối','Last sync'),h.age==null?'—':seconds(h.age)],...(h.role==='primary'?[[t('Khứ hồi','Round trip'),ms(h.ms)],[t('Lỗi đồng bộ','Sync errors'),h.failures]]:[[t('Hiệu lực còn','Validity left'),seconds(h.remaining)]])]
 return <section className={'wan10 '+(a?'station10 ':'')+(good?'':'warning10')}>
  <div className="status10">{good?<Activity/>:<WifiOff/>}<div><strong>{title}</strong><small>{note}</small></div></div>
  {d.certificate&&<div className={'cert10 '+(d.certificate.warn?'expiring10':'')}><small>{t('Hạn chứng thư','Certificate expiry')}</small><b>{d.certificate.expires} UTC</b></div>}
  {a&&<div className="trend10"><small>{t('Thời gian gửi và nhận phản hồi','Request round trip')} · {a.samples} {t('mẫu','samples')} · {d.interval}s</small>
    <div aria-hidden="true">{a.series.map((n:number,i:number)=><i key={i} style={{height:Math.max(4,100*n/Math.max(1,...a.series))+'%'}}/>)}</div></div>}
  <div className="wanFacts10">{values.map(([k,v])=><div key={k}><small>{k}</small><b>{v}</b></div>)}</div>
  {a&&<button className="link report10" onClick={()=>{
    const result={at:new Date().toISOString(),interval:d.interval,leaseSeconds:d.remaining,health:d.health,mode:d.mode,transport:'mTLS 1.3',...a}
    const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}))
    const link=document.createElement('a')
    link.href=url;link.download='KhietLabs-WAN-'+Date.now()+'.json';link.click()
    setTimeout(()=>URL.revokeObjectURL(url),15000)
  }}>{t('Tải số đo đường truyền','Export link metrics')}<ArrowRight/></button>}
 </section>
}

type AdminProps={t:T,d:Any,refresh:()=>Promise<void>,go:(s:string)=>void,team:()=>void}
export function Control({t,d,refresh,go,team}:AdminProps){
 const [info,set]=useState<Any>(),[busy,wait]=useState(false),[notice,say]=useState(''),[error,fail]=useState('')
 const [target,choose]=useState<Any>(),[review,inspect]=useState<Any>()
 const [online,setOnline]=useState<number>()
 const file=useRef<HTMLInputElement>(null)
 const current=useRef(0)
 const reload=async()=>{
  const n=++current.current
  try{const r=await api('team/admin');if(n===current.current){set(r);fail('')}}
  catch{if(n===current.current){fail(t('Không tải được dữ liệu quản trị.','Could not load admin data.'));set(undefined)}}
 }
 useEffect(()=>{reload();const timer=setInterval(()=>{if(!document.hidden)reload()},15000);return()=>{current.current++;clearInterval(timer)}},[])
 const run=async(fn:()=>Promise<string>)=>{
  say('');wait(true)
  try{const text=await fn();await Promise.all([refresh(),reload()]);say(text)}
  catch(e){
   const msg=(e as Error).message
   const reasons:Any={bill_scope:t('Chứng từ thuộc giấy phép khác hoặc đã áp dụng.','Document is for another license or already applied.'),bill_offer:t('Báo giá đã hết hạn.','Offer has expired.'),bill_duplicate:t('Đơn đã ghi nhận hoặc thông tin không khớp.','Duplicate or inconsistent order.'),bill_pending:t('Còn đơn chưa được đối soát.','An order is awaiting reconciliation.'),session_missing:t('Phiên đã kết thúc.','Session no longer active.')}
   say(reasons[msg]||t('Thao tác bị từ chối. Kiểm tra chữ ký, quyền ghi và định dạng tệp.','Request refused. Check signature, write policy and file format.'))
  }finally{wait(false)}
 }
 const load=async(f:File)=>{
  if(!f.size||f.size>8192)throw Error('size')
  const document=await f.text()
  inspect({...await api('team/preview',{document}),document})
  return ''
 }
 const accept=async()=>{
  if(!review)throw Error('bill_missing')
  const document=review.document
  inspect(undefined)
  const result=await api('team/billing',{document})
  return result.kind==='cancelled'?t('Đã đóng đơn. Quyền sử dụng được giữ nguyên.','Order closed. Entitlement unchanged.'):result.kind==='receipt'?t('Đã xác minh biên nhận và cập nhật quyền sử dụng.','Receipt verified. Entitlement updated.'):t('Đã xác minh báo giá. Kiểm tra số tiền trước khi mở payOS.','Offer verified. Review amount before opening payOS.')
 }
 const saveReceipt=async(code:number)=>{
  const receipt=await api('team/receipt?code='+code)
  const url=URL.createObjectURL(new Blob([JSON.stringify(receipt,null,2)],{type:'application/json'}))
  const a=document.createElement('a');a.href=url;a.download='KhietLabs-'+code+'.json';a.click()
  setTimeout(()=>URL.revokeObjectURL(url),15000)
  return t('Đã xuất biên nhận có chữ ký.','Signed receipt exported.')
 }
 const g=d.license
 const sessions:Any[]=info?.sessions||[]
 const orders:Any[]=info?.orders||[]
 const active=orders.find(r=>r.order!==online&&r.status==='pending'&&r.until*1000>Date.now())
 const n=info?.network
 const overview:Any={inactive:t('Độc lập','Standalone'),hub:t('Trung tâm','Hub'),agent:t('Trạm','Station')}
 const net=n?.ha?(n.ha.ready?t('Đã đồng bộ','Synchronized'):t('Chờ đồng bộ','Sync pending')):n?.wan?(n.health==='online'?t('Trực tuyến','Connected'):t('Ngoại tuyến','Offline')):overview[n?.kind]
 const stats=[[Users,t('Tài khoản','Active seats'),d.users+' / '+g.seats,team],[ShieldCheck,t('Đã bật MFA','MFA coverage'),d.factors+' / '+d.users,team],[Globe2,t('Liên trạm','Station network'),net||'—',()=>go('fleet')],[Clock3,t('Sao lưu gần nhất','Last backup'),d.snapshot?clock(d.snapshot)+' ICT':t('Chưa sao lưu','Pending'),()=>go('home')]]
 const money=(amount:number)=>new Intl.NumberFormat('vi-VN').format(amount)+' ₫'
 const date=(v:number)=>clock(new Date(v*1000).toISOString(),true)+' ICT'
 const duration=(x:string)=>x||t('Không thời hạn','Perpetual')
 const readonly=d.restriction==='readonly'
 return <div role="main" className="home9 control10">
 <div className="title9"><div><div className="org9"><Building2/>{g.customer} · {g.team}</div><h1>{t('Quản trị đơn vị','Organization settings')}</h1></div>
 <div><button className="outline" disabled={busy} onClick={()=>{say('');reload();refresh()}}><RefreshCw/>{t('Cập nhật','Refresh')}</button><button className="primary" onClick={team}><Users/>{t('Thành viên','Members')}</button></div></div>
 <div className="stats9">{stats.map(([Icon,label,value,act]:any[])=><button key={label} onClick={act}><span><Icon/>{label}<ArrowUpRight className="push"/></span><strong>{value}</strong></button>)}</div>
 {error&&<p role="alert">{error}</p>}{notice&&<p role="status" className="result10">{notice}</p>}
 <Delivery d={d} t={t} readonly={!!readonly} onOrder={setOnline} updated={async()=>{await Promise.all([reload(),refresh()])}}/>
 {info&&<div className="cols9 admin10">
 <section><div className="line10"><h2><Monitor/>{t('Phiên đăng nhập','Sessions')} · {sessions.length}</h2>
 {sessions.length>1&&<button className="link" disabled={busy||readonly} onClick={()=>choose({id:'others'})}>{t('Đóng các phiên khác','End other sessions')}</button>}</div>
 <div className="sessionList10">{sessions.map(r=><div className="session10" key={r.id}>
 <div className="avatar10">{r.name.slice(0,2).toUpperCase()}</div><div><b>{r.name}</b><small>{r.mfa?t('Đã xác thực MFA','MFA verified'):t('Đang thiết lập','Enrolling')} · {seconds(r.age)}</small></div>
 <div><small>{t('Không hoạt động','Inactive')}</small>{seconds(r.idle)}</div>
 {r.current?<span className="ok10"><CheckCircle2/>{t('Phiên này','Current')}</span>:<button className="outline" disabled={busy||readonly} onClick={()=>choose(r)}>{t('Thu hồi','Revoke')}</button>}
 </div>)}</div>
 <p className="note10"><LockKeyhole/>{t('Tự khóa sau 30 phút không thao tác. Mỗi phiên kéo dài tối đa 8 giờ.','Sessions expire after 30 minutes idle or 8 hours in total.')}</p>
 <h2><Activity/>{t('Kết nối trung tâm','Hub connectivity')}</h2>
 {n.ha||n.wan?<Wan d={n} t={t}/>:<p className="note10">{n.kind==='hub'?t('Trung tâm chính đang hoạt động độc lập.','Primary running without standby.'):t('Kho đang hoạt động tại máy. Để quản lý nhiều trạm, cấu hình mạng riêng và chứng thư của đơn vị.','Local vault. Configure private routes and organizational certificates to manage stations.')}</p>}
 <div className="jump11"><button id="network11" className="outline" onClick={()=>go('network')}><Globe2/>{t('Kết nối và dự phòng','Connectivity and recovery')}</button>
 <button className="link" onClick={()=>go('fleet')}>{t('Điều phối trạm','Station control')}<ArrowRight/></button></div></section>
 <section className="state9 billing10"><h2><CreditCard/>{t('Gói và thanh toán','Plan and billing')}</h2>
 <div className="plan10"><strong>{g.edition==='business'?'Business':t('Nội bộ','Internal')}</strong><span>{duration(g.expires)}</span></div>
 <div className="pair9"><span>{t('Tài khoản còn trống','Available seats')}</span><b>{g.seats-d.users} / {g.seats}</b></div><progress value={d.users} max={g.seats}/>
 {active&&<article className="offer10"><small>payOS · #{active.order}</small><strong>{money(active.amount)}</strong><p>{active.seats} {t('tài khoản','seats')} · {duration(active.expires)}</p>
 <small>{t('Hạn thanh toán','Pay by')} {date(active.until)}</small>
 <a className="primary" target="_blank" rel="noopener noreferrer" href={active.url}>{t('Mở payOS','Open payOS')}<ArrowUpRight/></a></article>}
 <p className="note10">{online?t('Đơn trực tuyến sẽ tự cập nhật. Chỉ nhập tệp cho đơn ngoại tuyến.','Online orders update automatically. Use file import only for offline orders.'):active?t('Sau khi chuyển tiền, nhập biên nhận đã ký do nhà cung cấp gửi để cập nhật gói.','After payment, import the signed receipt from your provider.'):t('Nhập báo giá để xem số tiền và liên kết chuyển khoản. Chỉ biên nhận đã xác minh mới cập nhật gói.','Import a signed offer or receipt. Only verified receipts update your plan.')}</p>
 <input type="file" hidden ref={file} accept=".json,application/json" onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)run(()=>load(f))}}/>
 <button id="bill10" className="outline" disabled={busy||readonly} onClick={()=>file.current?.click()}><FileUp/>{t('Nhập chứng từ ngoại tuyến','Import offline document')}</button>
 <h2>{t('Đơn gần đây','Recent orders')}</h2>
 {!orders.length&&<small>{t('Chưa có đơn nào.','No orders yet.')}</small>}
 {orders.map(row=><div className="pair9 billrow11" key={row.order}><span>#{row.order} · {row.status==='paid'?t('Đã trả','Paid'):row.status==='cancelled'?t('Đã đóng','Closed'):row.status==='pending'?t('Chờ trả','Pending'):t('Hết hạn','Expired')}</span><b>{money(row.amount)}</b>
 {row.status==='paid'&&<button id={'receipt-'+row.order} disabled={busy} className="link" onClick={()=>run(()=>saveReceipt(row.order))}>{t('Tải biên nhận','Save receipt')}<ArrowUpRight/></button>}</div>)}
 </section></div>}
 {review&&<Dialog title={review.kind==='receipt'?t('Xác nhận biên nhận','Confirm receipt'):review.kind==='cancelled'?t('Xác nhận đóng đơn','Confirm closure'):t('Kiểm tra báo giá','Review offer')} close={()=>inspect(undefined)}>
 <div className="billview11"><div className="ok10"><CheckCircle2/>{t('Chữ ký hợp lệ','Verified signature')}</div>
 {[[t('Đơn vị','Organization'),review.customer],[t('Đơn hàng','Order'),'#'+review.order],[t('Số tiền','Amount'),money(review.amount)],[t('Tài khoản','Seats'),review.seats],[t('Hiệu lực đến','Valid through'),duration(review.expires)]].map(([name,value])=><div key={name} className="pair9 row11"><span>{name}</span><b>{value}</b></div>)}
 <p>{review.kind==='offer'?t('Chưa chuyển tiền. Sau khi lưu, bạn có thể mở payOS để kiểm tra người nhận và thanh toán.','No payment made. Save to open payOS and verify the recipient.'):review.kind==='receipt'?t('Áp dụng quyền sử dụng mới cho kho trên máy này.','Apply the new entitlement to this vault.'):t('Đơn đã đóng. Gói hiện tại được giữ nguyên.','This order is closed. Your plan stays unchanged.')}</p>
 <button id="accept11" className="primary" disabled={busy} onClick={()=>run(accept)}>{review.kind==='offer'?t('Lưu báo giá','Save offer'):t('Xác nhận','Confirm')}</button></div></Dialog>}
 {target&&<Dialog title={t('Thu hồi phiên đăng nhập','Revoke sessions')} close={()=>choose(undefined)}>
 <p>{target.name?t('Kết thúc phiên đã chọn của ','End selected session for ')+target.name+'?':t('Đăng xuất tất cả các phiên khác, kể cả của quản trị viên?','Sign out all other sessions, including administrators?')}</p>
 <button className="primary" onClick={()=>{choose(undefined);run(async()=>{const r=await api('team/revoke',{id:target.id});return t('Đã thu hồi ','Sessions revoked · ')+r.ended})}}>{t('Xác nhận thu hồi','Confirm revocation')}</button></Dialog>}
 </div>
}
