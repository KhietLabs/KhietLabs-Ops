import React,{useState,useEffect} from 'react'
import {ArrowRightLeft,ShieldCheck,Check,Download,Upload,KeyRound,ArrowRight,LockKeyhole,RefreshCw,Info} from 'lucide-react'
import {Any,api,clock} from './types'
type Text=(vi:string,en:string)=>string
function saveMessage(r:Any){
 const url=URL.createObjectURL(new Blob([r.packet],{type:'application/octet-stream'}))
 const a=document.createElement('a')
 a.href=url;a.download='brief-'+r.ref.slice(0,10)+'.klh';a.click()
 setTimeout(()=>URL.revokeObjectURL(url),30000)
}
export function Relay({t,me,info,label,team}:{t:Text,me?:Any,info:Any,label:(s:string)=>string,team:()=>void}){
 const [data,set]=useState<Any>(),[error,fail]=useState(''),[busy,lock]=useState(false),[current,pick]=useState(''),[showConfig,configure]=useState(false)
 const allowed=me&&['admin','lead'].includes(me.role)
 const admin=me?.role==='admin'
 async function reload(){set(await api('team/relay'))}
 async function perform(task:()=>Promise<any>){lock(true);fail('');try{await task();await reload()}catch(e){fail((e as Error).message)}finally{lock(false)}}
 const send=async(path:string,args:Any)=>perform(async()=>{const r=await api('team/'+path,args);if(r.packet)saveMessage(r);if(r.ref)pick(r.ref)})
 useEffect(()=>{if(allowed)reload().catch(e=>fail(e.message))},[allowed])
 const form=(e:React.FormEvent<HTMLFormElement>)=>{e.preventDefault();return Object.fromEntries(new FormData(e.currentTarget))}
 const item=data?.items.find((r:Any)=>r.ref===current)||data?.items[0]
 const peers=data?.peers.filter((r:Any)=>r.active)||[]
 const errors:Any={peer_unknown:t('Nơi gửi chưa được tin cậy hoặc đã thu hồi.','Unknown or revoked site.'),replayed:t('Bản tin này đã được nhập.','Duplicate briefing.'),recipient:t('Sai nơi nhận.','Wrong recipient.'),receipt_invalid:t('Biên nhận không khớp hoặc đã xử lý.','Unmatched or duplicate receipt.'),packet:t('Không xác minh được nguồn, nội dung hoặc nơi nhận.','Unverified sender, content or destination.'),packet_age:t('Kiểm tra thời hạn 24 giờ và đồng hồ hai máy.','Check the 24-hour limit and system clocks.'),conflict:t('Thao tác trùng hoặc dữ liệu đã đổi.','Conflict or duplicate.')}
 return <>
 <div className="opsTitle"><div><h1>{t('Chuyển bản tin giữa các trạm','Station exchange')}</h1>
 <div className="opsMeta"><LockKeyhole/>{t('Tệp mã hóa · Ký theo trạm · Hạn nhập 24 giờ','Encrypted file · Station signature · 24-hour window')}</div></div>
 {allowed&&<div className="opsToolbar"><button className="tool" aria-label={t('Làm mới','Refresh')} disabled={busy} onClick={()=>perform(async()=>{})}><RefreshCw/></button>
 {admin&&data?.site&&<button id="peerAdmin" className="outline" onClick={()=>configure(!showConfig)}><KeyRound/>{showConfig?t('Về hộp thư','Inbox'):t('Trạm tin cậy','Trusted sites')}</button>}</div>}</div>
 {error&&<p className="error" role="alert">{errors[error]||t('Kiểm tra tệp và thông tin trạm.','Check the file and station settings.')} · {error}</p>}
 {!allowed?<div className="opsEmpty"><ShieldCheck/><h2>{t('Dành cho trưởng ca và quản trị','Lead or administrator required')}</h2><p>{t('Dùng kho nhóm để quản lý khóa và xác nhận bản tin trên từng máy Windows.','Use the team vault to manage keys and confirm briefings on each Windows machine.')}</p>
 {!me&&<button className="primary" onClick={team}>{t('Mở không gian nhóm','Open team workspace')}<ArrowRight/></button>}</div>:data&&!data.site?
 <section className="scheduleBox setupStation"><h2>{t('Đặt mã trạm cho nhóm này','Assign a station ID')}</h2>
 {admin?<form id="stationForm" onSubmit={e=>send('station',form(e))}><p>{t('Mỗi kho có một mã cố định và khóa ký riêng. Chỉ trao đổi khóa công khai qua kênh đã xác minh.','Each vault has a fixed code and its own signing key. Exchange only public keys over a verified channel.')}</p>
 <div className="opsToolbar"><input aria-label={t('Mã trạm','Station ID')} name="site" maxLength={14} required placeholder="HAN"/><button className="primary" disabled={busy}>{t('Khởi tạo trạm','Create station')}</button></div></form>:<p>{t('Quản trị viên cần cấu hình trạm.','Ask the administrator to set up this station.')}</p>}</section>:data&&showConfig&&admin?
 <section className="scheduleBox setupStation"><h2>{data.site} · {t('Khóa công khai','Public key')}</h2>
 <code className="pub6">{data.pub}</code>
 <p>{t('Đối chiếu trực tiếp cả 64 ký tự với quản trị của trạm đối tác trước khi lưu. Mã trạm đã thu hồi không được dùng lại.','Verify all 64 characters with the other administrator before saving. Revoked IDs cannot be reused.')}</p>
 <form id="trustForm" onSubmit={e=>{const el=e.currentTarget;send('trust',{...form(e),active:true});el.reset()}}>
 <div className="opsToolbar"><input aria-label={t('Trạm khác','Peer ID')} name="site" maxLength={14} required placeholder="TYO"/><input aria-label={t('Khóa đối tác','Peer public key')} name="pub" required minLength={64} maxLength={64} pattern="[a-f0-9]{64}" placeholder={t('Khóa công khai của trạm','Peer public key')}/><button className="primary" disabled={busy}>{t('Thêm trạm','Trust site')}</button></div></form>
 {data.peers.map((r:Any)=><details key={r.site}><summary>{r.site} · {r.active?t('Đã tin cậy','Trusted'):t('Đã thu hồi','Revoked')}</summary><code className="pub6">{r.pub}</code>{!!r.active&&<button className="outline" disabled={busy} onClick={()=>send('trust',{...r,active:false})}>{t('Thu hồi vĩnh viễn','Revoke permanently')}</button>}</details>)}
 </section>:data&&<>
 <section className="relayActions"><b>{data.site} · {info.name}</b>
 <form onSubmit={e=>send('offer',{...form(e),sid:info.id})}>
 <select name="peer" aria-label={t('Trạm đích','Destination')} disabled={!peers.length} required>{!peers.length&&<option value="">{t('Chưa có trạm tin cậy','No trusted site')}</option>}{peers.map((r:Any)=><option key={r.site}>{r.site}</option>)}</select>
 <button className="primary" disabled={busy||!peers.length||!!info.child||!!info.ack||!info.current_policy} id="issuePacket"><Download/>{t('Tạo bản tin','Create briefing')}</button></form>
 <label className="outline fileBtn"><Upload/>{t('Nhập tệp .klh','Import .klh')}<input type="file" accept=".klh" disabled={busy} onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)perform(async()=>{
  if(f.size>262144)throw Error('packet_size')
  const r=await api('team/receive',{data:await f.text()});pick(r.ref)
 })}}/></label></section>
 <p className="rosterNote"><Info/>{t('Chuyển tệp qua kênh nội bộ được phép. Gồm tối đa 100 ngoại lệ với bí danh, lý do, hạn và mã người ký. Biên nhận chỉ xác nhận đã đọc bản tin.','Transfer through an approved channel. Contains up to 100 pseudonymous exceptions with reasons, deadlines and signer ID. A receipt only acknowledges reading.')}</p>
 {item?<div className="mail6"><div className="inbox6">{data.items.map((r:Any)=><button key={r.ref} aria-pressed={item.ref===r.ref} onClick={()=>pick(r.ref)}><b>{r.doc.sender} → {r.doc.recipient}</b><span className={r.accepted?'ok':'warn'}>{r.accepted?t('Đã nhận','Received'):t('Chờ nhận','Pending')}</span><small>{clock(r.doc.sent,true)} ICT · {r.ref.slice(0,8)}</small></button>)}</div>
 <section className="scheduleBox"><div className="schedHead"><h2>{item.doc.sender} → {item.doc.recipient} {item.doc.demo&&t('· Mô phỏng','· Demo')}</h2>
 {item.side==='in'&&!item.accepted?<button className="primary" disabled={busy} id="returnReceipt" onClick={()=>send('confirm',{ref:item.ref})}><Check/>{t('Đã đọc · Tạo biên nhận','Read · Create receipt')}</button>:<button className="outline" disabled={busy} onClick={()=>send('repeat',{ref:item.ref})}><Download/>{t('Tải lại','Download again')}</button>}</div>
 <p className="muted">{item.doc.author} · {t('Giờ chốt','Cutoff')} {clock(item.doc.cutoff,true)} ICT · {item.doc.sources}/2 {t('nguồn','sources')}</p>
 {item.accepted&&<p className="ok" id="ack6">{t('Người xác nhận','Acknowledged by')} {item.operator} · {clock(item.accepted,true)} ICT</p>}
 <p className="inboxCounts"><b>{item.doc.pending}</b> {t('chờ quyết định','undecided')} · <b>{item.doc.gaps}</b> {t('thiếu chứng cứ','gaps')} {item.doc.omitted>0&&' · '+item.doc.omitted+t(' ngoại lệ ngoài bản tin',' omitted')}</p>
 {item.doc.cases.map((r:Any)=><div className="case6" key={r.alias}><code>{r.alias}</code><span>{label(r.reason)} {r.decided?'✓':''}</span><span>{clock(r.due,true)}</span></div>)}</section></div>:<div className="opsEmpty"><ArrowRightLeft/><h2>{t('Chưa có bản tin','Inbox empty')}</h2><p>{t('Hai quản trị viên cần thêm khóa công khai của nhau trước lần chuyển đầu tiên.','Both administrators must register each other’s public keys before the first transfer.')}</p></div>}
 </>}
 </>
}
