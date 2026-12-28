import React,{useEffect,useRef,useState} from 'react'
import {ArrowUpRight,Check,CloudOff,FileKey2,KeyRound,RefreshCw,ShieldCheck,Undo2} from 'lucide-react'
import {Any,api,clock} from './types'
import {Dialog} from './Forms'
import './delivery.css'

type Labels=(vi:string,en:string)=>string
type Props={t:Labels,d:Any,readonly:boolean,updated:()=>Promise<void>,onOrder:(code?:number)=>void}
const endpoint='team/delivery'
const money=(n:number)=>new Intl.NumberFormat('vi-VN').format(n)+' ₫'
const time=(n:number)=>clock(new Date(n*1000).toISOString(),true)+' ICT'

export function Delivery({t,d,readonly,updated,onOrder}:Props){
 const [s,set]=useState<Any>(),[modal,show]=useState<Any>(),[busy,wait]=useState(false),[error,warn]=useState('')
 const input=useRef<HTMLInputElement>(null)
 const version=useRef(0),previous=useRef('')
 const callback=useRef(updated)
 callback.current=updated
 function receive(data:Any){
   set(data)
   onOrder(data.order)
   const id=data.order+'-'+data.phase
   if(previous.current&&previous.current!==id&&['active','pending','closed'].includes(data.phase))void callback.current()
   previous.current=id
 }
 useEffect(()=>{
   let live=true,timer:number
   async function read(){
     let ms=5000
     if(!document.hidden){
       const rev=++version.current
       try{
         const data=await api(endpoint)
         if(live&&rev===version.current){receive(data);if(data.requesting||['processing','connecting'].includes(data.phase))ms=1800}
       }catch{if(live&&rev===version.current)set(undefined)}
     }
     if(live)timer=window.setTimeout(read,ms)
   }
   read()
   return()=>{live=false;version.current++;clearTimeout(timer)}
 },[])
 async function act(action:string,document='',approval=''){
   if(busy)return
   warn('');wait(true);version.current++
   try{
     const data=await api(endpoint,{action,document,approval})
     if(action==='preview')show({...data,document,kind:'pair'})
     else{receive(data);show(undefined)}
   }catch(e){
     show(undefined)
     const msg=(e as Error).message
     const messages:Any={channel_expired:t('Lời mời đã hết hạn. Hãy yêu cầu tệp mới.','Invitation expired. Request another file.'),
       channel_scope:t('Tệp thuộc đơn vị hoặc giấy phép khác.','This invitation belongs to another license.'),
       quote_changed:t('Báo giá đã thay đổi. Kiểm tra lại trước khi duyệt.','The quote changed. Review it again.'),
       paired:t('Máy đã ghép. Để đổi khóa, chọn lời mời mới của cùng kênh.','Select a renewed invitation for this channel.')}
     warn(messages[msg]||t('Không thể xác nhận. Kiểm tra tệp, chữ ký và quyền quản trị.','Check the file, signature and administrator privileges.'))
   }finally{wait(false)}
 }
 const phase=s?.phase
 const active=phase==='active',quote=phase==='quote',pending=phase==='pending',paid=s?.paid||active
 const issues:Any={
   unreachable:t('Mất kết nối với bên bán. Hệ thống sẽ thử lại. Nếu đã chuyển, đừng thanh toán lần nữa.','Seller offline. Retrying automatically. Do not pay again.'),
   certificate:t('Chứng thư máy bán không khớp. Liên hệ nhà phát hành.','The seller certificate did not match. Contact your provider.'),
   channel_denied:t('Quyền kết nối đã hết hạn hoặc đã cấp cho máy khác. Yêu cầu tệp ghép mới.','Access expired or assigned elsewhere. Obtain a new invitation.'),
   central_readonly:t('Đang chờ trung tâm cho phép ghi.','Waiting for write access.'),
   local_config:t('Không đọc được cấu hình. Kiểm tra tài khoản Windows.','Check the Windows account used for pairing.')}
 const issue=s?.issue&&(issues[s.issue]||t('Cần bên bán kiểm tra đối soát. Đừng chuyển thêm tiền.','Seller review required. Do not pay again.'))
 const states:Any={
   unpaired:t('Nhận bản quyền tự động','Automatic license delivery'),
   connecting:t('Đang xác minh máy bán','Verifying the provider'),
   idle:t('Đã kết nối với nhà phát hành','Connected to provider'),
   quote:paid?t('Đã thanh toán · Chờ kích hoạt','Paid · Ready to activate'):t('Báo giá cần xác nhận','Review your quote'),
   processing:paid?t('Đang nhận bản quyền','Retrieving license'):t('Đang tạo liên kết payOS','Preparing payOS checkout'),
   pending:t('Chờ thanh toán','Awaiting payment'),active:t('Đã kích hoạt bản quyền','License activated'),
   closed:t('Đã đóng đơn · Giữ nguyên gói','Order closed · Plan unchanged'),expired:t('Báo giá đã hết hạn','Quote expired')}
 const isPair=phase==='unpaired'||['channel_denied','certificate'].includes(s?.issue)
 const progress=active?3:paid?2:pending?1:0
 const terms=(r:Any)=><div className="terms12"><b>{money(r.amount)}</b>
   <span>{r.seats} {t('tài khoản','seats')} · {r.expires?t('Đến hết ','Through ')+r.expires.split('-').reverse().join('/')+' UTC':t('Vĩnh viễn','Perpetual')}</span></div>
 return <section className="delivery12" data-phase={phase} aria-label={t('Phân phối bản quyền','License delivery')}>
   <div className="intro12">
    <span className="seal12">{issue?<CloudOff/>:active?<ShieldCheck/>:<KeyRound/>}</span>
    <div><small>KhietLabs Business {s?.order?' · #'+s.order:''}</small>
    <h2 aria-live="polite">{states[phase]||t('Chưa có trạng thái kết nối','Connection status unavailable')}</h2>
    {!s?.order&&<p>{isPair?t('Ghép máy một lần bằng tệp .klpay từ bên bán.','Pair once using the provider’s .klpay file.'):s?.host}</p>}
    {s?.order&&<p>{active?(s.acknowledged?t('Đã gửi xác nhận cho bên bán.','Delivery confirmed.'):t('Đang gửi xác nhận…','Sending confirmation…')):pending&&s.payBy?t('Thanh toán trước ','Pay before ')+time(s.payBy):quote?t('Xác nhận trước ','Confirm before ')+time(s.until):s.host}</p>}</div>
   </div>
   {s?.order&&terms(s)}
   <div className="actions12">
     <input ref={input} id="invite12" type="file" hidden accept=".klpay" onChange={async e=>{
       const f=e.target.files?.[0];e.target.value=''
       if(!f)return
       if(f.size>8192||!f.size){warn(t('Tệp ghép không hợp lệ.','Invalid invitation.'));return}
       try{await act('preview',await f.text())}catch{warn(t('Không đọc được tệp.','Unable to read file.'))}
     }}/>
     {isPair&&<button className="outline" id="pair12" disabled={busy||readonly} onClick={()=>input.current?.click()}><FileKey2/>{t('Ghép máy','Pair device')}</button>}
     {s?.catalog&&!issue&&<button id="plan12" className="primary" disabled={busy||readonly||s.requesting} onClick={()=>act('request','',s.catalog.id)}>{s.requesting?t('Đang lấy báo giá…','Fetching quote…'):t('Yêu cầu báo giá','Request quote')}</button>}
     {s&&quote&&!issue&&<button id="review12" className="primary" disabled={readonly||busy||s.until*1000<Date.now()} onClick={()=>show({...s,kind:'quote'})}>{paid?t('Nhận bản quyền','Get license'):t('Xem báo giá','Review quote')}</button>}
     {s&&pending&&s.url&&s.payBy*1000>Date.now()&&!issue&&<a id="pay12" className="primary" target="_blank" rel="noopener noreferrer" href={s.url}>{t('Mở payOS','Open payOS')}<ArrowUpRight/></a>}
     {s&&phase!=='unpaired'&&<button className="outline" id="refresh12" aria-label={t('Kiểm tra lại','Check again')} title={t('Kiểm tra lại','Check again')} disabled={busy||s.busy||readonly} onClick={()=>act('refresh')}><RefreshCw/></button>}
   </div>
   {s?.order&&!['closed','expired'].includes(phase)&&<div className="steps12">
    {[t('Báo giá','Quote'),t('Thanh toán','Payment'),t('Kích hoạt','Activation')].map((name,i)=><div key={name} className={i<progress?'done12':i===progress?'now12':''}><span>{i<progress?<Check/>:i+1}</span>{name}</div>)}
   </div>}
   {s?.catalog&&<p className="hint12">{t('Tùy chọn nâng cấp','Available upgrade')} · {[s.catalog.extra?'+'+s.catalog.extra+t(' tài khoản',' seats'):'',s.catalog.days?'+'+s.catalog.days+t(' ngày',' days'):'',money(s.catalog.price)].filter(Boolean).join(' · ')}</p>}
   {pending&&!issue&&!s?.url&&<p className="message12">{t('Đã quá hạn thanh toán. Đang chờ bên bán xác nhận.','Payment deadline passed. Awaiting confirmation.')}</p>}
   {(error||issue)&&<p className="message12" role="alert">{error||issue}</p>}
   {pending&&!issue&&s?.url&&<p className="hint12">{t('Chỉ chuyển một lần. Máy sẽ tự kích hoạt sau khi bên bán xác minh đủ tiền.','Pay once. Activation follows verified settlement.')}</p>}
   {modal&&<Dialog close={()=>show(undefined)} title={modal.kind==='pair'?t('Ghép máy nhận bản quyền','Pair this device'):modal.paid?t('Kích hoạt bản quyền','Activate license'):t('Xác nhận báo giá','Approve quote')}>
    <div className="confirm12">
     <strong>{d.license.customer} · {d.license.team}</strong>
     {modal.kind==='pair'?<><p>{modal.host} · {modal.port}</p><p>{t('Máy này sẽ tự kiểm tra báo giá và tải biên nhận qua HTTPS. Mỗi đơn mới cần quản trị viên duyệt.','This device will fetch offers and receipts over HTTPS. Each new order requires approval.')}</p></>:<>
       {terms(modal)}<p>#{modal.order} · {modal.host}</p>
       <p>{modal.paid?t('Đơn đã thanh toán. Chỉ nhận biên nhận và cập nhật quyền sử dụng.','Already paid. Only the signed receipt and license will be applied.'):t('Bước này tạo liên kết payOS. Bạn tự xác nhận chuyển tiền trong ứng dụng ngân hàng.','This creates a payOS link. Authorize payment in your banking app.')}</p></>}
     <div className="actions12"><button className="outline" onClick={()=>show(undefined)}><Undo2/>{t('Quay lại','Back')}</button>
     <button className="primary" id="confirm12" disabled={busy||readonly} onClick={()=>modal.kind==='pair'?act('pair',modal.document):act('approve','',modal.approval)}>{modal.kind==='pair'?t('Xác nhận ghép','Pair device'):modal.paid?t('Kích hoạt','Activate'):t('Tạo liên kết payOS','Create payOS link')}</button></div>
    </div></Dialog>}
 </section>
}
