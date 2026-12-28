import React,{useEffect,useState} from 'react'
import {Activity,ArrowLeft,ArrowRight,CheckCircle2,DatabaseBackup,Download,Eye,EyeOff,FileUp,Globe2,HardDrive,LockKeyhole,Monitor,Network,RefreshCw,Server,ShieldCheck,TriangleAlert} from 'lucide-react'
import {api,Any,clock} from './types'
import {Wan} from './Control10'
import './deploy11.css'

type T=(vi:string,en:string)=>string
const identity=(n:string,t:T)=>n==='PRIMARY'?t('Trung tâm chính','Primary hub'):n==='STANDBY'?t('Máy dự phòng','Standby hub'):n
function Topology({a,b,sites,live,t}:{a:string,b:string,sites:string[],live?:Any,t:T}){
 const active=live?.kind==='hub'||live?.kind==='agent'
 const dual=active?(live.ha||live.wan?.standby):!!b
 const rows=live?.sites||[],count=rows.length
 const label=active?(count?rows.filter((r:Any)=>r.health==='online').length+' / '+count+' '+(live.ha?.role==='standby'?t('qua dự phòng','via standby'):t('trực tuyến','online')):live.site):sites.slice(0,2).join(' · ')+(sites.length>2?' +'+(sites.length-2):'')
 return <div className="diagram11">
 <div className="band11"><span><Network/>{active?t('Mạng đang chạy','Current network'):t('Sơ đồ dự kiến','Planned topology')}</span><small>mTLS 1.3</small></div>
 <div className="map11">
 <svg viewBox="0 0 500 210" preserveAspectRatio="none" fill="none" aria-hidden="true">
 <path d="M86 105 H192 Q234 105 234 63 V58 Q234 42 252 42 H408" stroke="#51e0c2" strokeWidth="2"/>
 <path d="M86 105 H192 Q234 105 234 147 V152 Q234 168 252 168 H408" stroke={dual?'#76bdff':'#415269'} strokeDasharray="5 6" strokeWidth="1.75"/>
 <circle cx="192" cy="105" r="5" fill="#5ae7d7"/><circle cx="282" cy="42" r="4" fill="#5ae7d7"/>
 </svg>
 <div className="node11 nSite11"><Monitor/><b>{t('Trạm','Site')}</b><small>{label||t('Chưa đặt tên','Unnamed')}</small></div>
 <div className="node11 nMain11"><Server/><b>{t('Trung tâm','Primary')}</b><small>{active?(live.ha?.role==='primary'?t('Máy này','This device'):live.wan?.path==='primary'?t('Đang dùng','Active'):t('Tuyến chính','Main route')):a||t('Chưa có IP','No IP')}</small></div>
 <div className={'node11 nSpare11 '+(dual?'':'dim11')}><HardDrive/><b>{t('Dự phòng','Standby')}</b><small>{active?(dual?(live.ha?.role==='standby'?t('Máy này','This device'):live.ha?.ready?t('Đã đồng bộ','In sync'):live.wan?.path==='standby'?t('Đang dùng','Active'):t('Đã cấu hình','Configured')):t('Chưa bật','Off')):b||t('Tùy chọn','Optional')}</small></div>
 </div>
 </div>
}

function download(x:Any){
 const bytes=Uint8Array.from(atob(x.file),c=>c.charCodeAt(0))
 const url=URL.createObjectURL(new Blob([bytes],{type:'application/octet-stream'}))
 const a=document.createElement('a');a.href=url;a.download='KhietLabs-'+x.label+'.kln';a.click()
 setTimeout(()=>URL.revokeObjectURL(url),15000)
}
function Packages({kit,t,clear}:{kit:Any,t:T,clear:()=>void}){
 const [shown,show]=useState(''),[confirm,ask]=useState(false)
 useEffect(()=>{
  const hide=()=>{if(document.hidden)show('')}
  const warn=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=''}
  window.addEventListener('beforeunload',warn);document.addEventListener('visibilitychange',hide)
  return()=>{window.removeEventListener('beforeunload',warn);document.removeEventListener('visibilitychange',hide)}
 },[])
 return <div className="packs11">
 <h2><ShieldCheck/>{t('Hồ sơ đã mã hóa','Encrypted profiles')}</h2>
 <p>{t('Mỗi máy dùng đúng một tệp và mã riêng. Gửi mã qua kênh khác. Lưu hết trước khi rời trang vì mã chỉ hiện trong phiên này.','One file and code per host. Send codes separately. Save them now before leaving this screen.')}</p>
 {kit.profiles.map((x:Any)=><div key={x.label} className="pack11">
 <div><strong>{identity(x.label,t)}</strong><small>{x.label}.kln · SHA-256 {x.sha256.slice(0,12)}…</small></div>
 <div className="ctas11"><button type="button" className="link" onClick={()=>show(shown===x.label?'':x.label)}>{shown===x.label?<EyeOff/>:<Eye/>}{shown===x.label?t('Ẩn mã','Hide'):t('Xem mã','Reveal')}</button>
 <button className="outline saveKit11" type="button" onClick={()=>download(x)}><Download/>{t('Tải tệp','Download')}</button></div>
 {shown===x.label&&<code>{x.code}</code>}</div>)}
 <small>{t('Chứng thư hết hạn','Certificates expire')} · {kit.expires} UTC</small>
 <button className="primary" type="button" onClick={()=>confirm?clear():ask(true)}>{confirm?t('Đã cất mã, đóng danh sách','Saved codes, close list'):t('Sang bước cài đặt','Continue to installation')}<ArrowRight/></button>
 </div>
}
export default function Deployment({t,go}:{t:T,go:(v:string)=>void}){
 const [data,set]=useState<Any>(),[err,fail]=useState(''),[message,say]=useState(''),[busy,wait]=useState(false)
 const [mode,select]=useState('create'),[kit,pack]=useState<Any>(),[a,main]=useState(''),[b,spare]=useState(''),[names,name]=useState('')
 const [action,choose]=useState(''),[timer,tick]=useState(0)
 const change=(s:string)=>{select(s);fail('');say('');choose('')}
 async function reload(){
  try{const response=await api('team/continuity');set(response);tick(Date.now())}
  catch{fail(t('Không đọc được trạng thái. Hãy cập nhật lại.','Unable to load state. Please refresh.'))}
 }
 useEffect(()=>{reload();const id=setInterval(()=>{if(!document.hidden)reload()},15000);return()=>clearInterval(id)},[])
 const sites=names.trim().toUpperCase().split(/[\s,]+/).filter(Boolean)
 const labels:Any={enable:t('Bật sao lưu tự động','Enable automatic copies'),receive:t('Cho phép nhận bản sao','Allow incoming backups'),verify:t('Kiểm tra bản sao','Verify recovery copy'),pause:t('Tạm dừng sao lưu','Pause replication'),copy:t('Gửi bản sao ngay','Send a copy now')}
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();const form=e.currentTarget,f=new FormData(form)
  const password=f.get('password')
  wait(true);fail('');say('')
  try{
   if(mode==='create'){
    const result=await api('team/kits',{password,primary:a.trim(),standby:b.trim(),sites,port:Number(f.get('port'))})
    pack(result)
   }else if(mode==='join'){
    const file=f.get('profile') as File
    if(!file?.size||file.size>65536)throw Error('kit_invalid')
    const content=btoa(Array.from(new Uint8Array(await file.arrayBuffer()),n=>String.fromCharCode(n)).join(''))
    await api('team/connect',{password,content,label:String(f.get('label')).trim().toUpperCase(),code:String(f.get('code')).trim()})
    say(t('Đã lưu hồ sơ. Dừng phiên này rồi mở lại MO-KHIETLABS.cmd để kết nối.','Profile installed. Stop this instance and restart MO-KHIETLABS.cmd to connect.'))
   }else{
    const phrase=f.get('phrase')||''
    if(action==='enable'&&phrase!==f.get('repeat'))throw Error('backup_password')
    await api('team/continuity',{action,password,phrase})
    say(action==='verify'?t('Đã kiểm tra mật khẩu, tính toàn vẹn và tổ chức của bản sao.','Passphrase, integrity and organization verified.'):t('Đã cập nhật cấu hình và trạng thái sao lưu.','Backup settings and status updated.'))
    choose('')
   }
   form.reset()
  }catch(ex){
   const m=(ex as Error).message
   const errors:Any={kit_exists:t('Máy đã có cấu hình. Không ghi đè.','This host is already configured.'),kit_label:t('Tên máy không khớp hồ sơ.','Device label does not match.'),kit_invalid:t('Kiểm tra tệp .kln, mã mở và tổ chức.','Check profile, code and organization.'),kit_fields:t('Kiểm tra IP riêng, cổng và mã trạm. Hai trung tâm cần IP khác nhau.','Check private addresses, port and site codes. Hubs require different IPs.'),reauth:t('Mật khẩu quản trị không đúng.','Incorrect administrator password.'),rate_limited:t('Hãy thử lại sau một phút.','Try again in one minute.'),backup_password:t('Dùng mật khẩu sao lưu riêng, ít nhất 16 ký tự, nhập hai lần giống nhau.','Enter a separate passphrase of at least 16 characters twice.'),replica_failed:t('Chưa gửi được. Kiểm tra đồng bộ chính sách, quyền nhận, dung lượng và kết nối.','Could not send. Check sync, receiver permission, quota and connectivity.'),backup:t('Sai mật khẩu hoặc tệp không còn nguyên vẹn.','Incorrect passphrase or damaged file.')}
   fail(errors[m]||t('Không thể hoàn thành. Kiểm tra quyền và dữ liệu đã nhập.','Could not finish. Check permissions and input.'))
  }finally{
   form.querySelectorAll<HTMLInputElement>('input[type=password]').forEach(x=>x.value='')
   wait(false);await reload()
  }
 }
 const n=data?.network,connected=n&&n.kind!=='inactive',pending=data?.installed&&!connected
 const selected=pending?'recovery':mode
 useEffect(()=>{if(connected||pending)select('recovery')},[connected,pending])
 const sender=data?.role==='primary'
 const running=sender?data?.send:data?.receive
 const prompt=mode==='recovery'?labels[action]:mode==='create'?t('Tạo hồ sơ mã hóa','Create encrypted profiles'):t('Cài hồ sơ máy này','Install on this device')
 const pick=(s:string)=>{fail('');say('');choose(s)}
 return <div className="home9 deploy11">
 <div className="title9"><div><button className="link back11" onClick={()=>go('admin')}><ArrowLeft/>{t('Quản trị đơn vị','Organization settings')}</button><h1>{t('Kết nối và dự phòng','Connectivity and recovery')}</h1></div>
 <div><button className="outline" onClick={reload} disabled={busy}><RefreshCw/>{t('Cập nhật','Refresh')}</button>{connected&&<button className="primary" onClick={()=>go('fleet')}>GNOC <ArrowRight/></button>}</div></div>
 <div className="grid11">
 <section className="form11">
 {!connected&&!pending&&!kit&&<div className="modes11">{[['create',t('Tạo bộ kết nối','Create profiles')],['join',t('Nhập hồ sơ','Import profile')]].map(([key,title])=><button id={'mode-'+key} key={key} aria-pressed={mode===key} onClick={()=>change(key)}>{title}</button>)}</div>}
 {message&&<div role="status" className="feedback11"><CheckCircle2/>{message}</div>}
 {err&&<div role="alert" className="feedback11 alert11"><TriangleAlert/>{err}</div>}
 {!data?<p>…</p>:kit?<Packages kit={kit} t={t} clear={()=>{pack(undefined);change(connected?'recovery':'join')}}/>:pending?<><h2><CheckCircle2/>{t('Hồ sơ đã cài đặt','Profile installed')}</h2><p>{t('Khởi động lại ứng dụng để nạp kết nối. Không mở cổng giao diện trên Internet.','Restart to activate the profile. Keep the user interface private.')}</p></>:
 <form id="profile11" key={selected+action} onSubmit={submit} autoComplete="off">
 {connected&&selected==='create'&&<button type="button" className="link" onClick={()=>change('recovery')}><ArrowLeft/>{t('Trở về trạng thái','Back to status')}</button>}
 {selected==='create'?<>
 <h2><Globe2/>{t('Mạng riêng của đơn vị','Private network')}</h2>
 <p>{t('Tạo một lần tại máy quản trị. Nhập IP trung tâm trên mạng nội bộ hoặc VPN, kể cả IP Tailscale.','Generate once on the admin host. Use the hub’s private network or VPN address.')}</p>
 <div className="fields11"><label>{t('IP trung tâm chính','Primary IP')}<input name="main" required value={a} onChange={e=>main(e.target.value)} placeholder="10.10.1.20" maxLength={15}/></label>
 <label>{t('IP dự phòng · tùy chọn','Standby IP · optional')}<input name="reserve" value={b} onChange={e=>spare(e.target.value)} placeholder="10.20.1.20" maxLength={15}/></label></div>
 <div className="fields11 codes11"><label>{t('Mã các trạm','Site codes')}<input name="sites" maxLength={240} required placeholder="HAN, TYO" value={names} onChange={e=>name(e.target.value.toUpperCase())}/></label>
 <label>{t('Cổng mTLS','mTLS port')}<input name="port" type="number" min={1024} max={65535} required defaultValue={8743}/></label></div>
 <small>{t('Tối đa 16 trạm. Mỗi mã gồm 2–14 ký tự, bắt đầu bằng chữ cái, chỉ dùng A–Z, 0–9 và dấu gạch ngang.','Up to 16 sites. Codes start with a letter and contain 2–14 letters, digits or hyphens.')}</small>
 </>:selected==='join'?<>
 <h2><FileUp/>{t('Ghép thiết bị','Pair this device')}</h2>
 <p>{t('Kiểm tra tên hồ sơ và mã mở với người quản trị qua kênh riêng. Chỉ nhập đúng tệp dành cho máy này.','Confirm the profile and code independently with your administrator. Import only the file assigned to this host.')}</p>
 <label>{t('Tệp kết nối','Profile file')}<input name="profile" type="file" accept=".kln" required/></label>
 <label>{t('Tên trên tệp','Device label')}<input name="label" placeholder="PRIMARY / STANDBY / HAN" required maxLength={14}/></label>
 <label>{t('Mã mở riêng','Profile code')}<input type="password" name="code" autoComplete="off" minLength={16} maxLength={64} required/></label>
 </>:<>
 <h2><DatabaseBackup/>{t('Bản sao ngoài máy','Off-host recovery')}</h2>
 {data.role==='single'?<p>{t('Chuyển bản sao tự động cần hai trung tâm. Dùng Sao lưu chuyển máy trong Tổng quan để xuất thủ công.','Automatic copies require paired hubs. Use Overview to export a portable backup.')}</p>:<>
 <p>{sender?t('Máy chính mã hóa toàn bộ kho và gửi thay đổi mỗi '+data.interval/60+' phút. Bật nhận ở máy dự phòng trước.','The primary encrypts the vault and sends changes every '+data.interval/60+' minutes. Enable reception on standby first.'):t('Chỉ nhận từ trung tâm đã ghép. Bản sao gồm tài khoản và dữ liệu ca. Kiểm tra định kỳ bằng mật khẩu riêng.','Only paired hubs can send copies. Backups include accounts and shift data. Verify regularly with a separate passphrase.')}</p>
 {[[t('Vai trò máy này','Local role'),sender?t('Trung tâm chính','Primary'):t('Dự phòng','Standby')],[t('Tự động','Automatic'),running?t('Đang bật','Enabled'):t('Đã tắt','Off')],[sender?t('Lần gửi cuối','Last sent'):t('Lần nhận cuối','Last received'),data.last?clock(data.last,true)+' ICT':'—'],...(!sender?[[t('Kiểm tra toàn vẹn','Integrity check'),data.verified?clock(data.verified,true)+' ICT':t('Chưa kiểm tra','Unverified')],[t('Dung lượng tệp','File size'),data.size?Math.ceil(data.size/1024)+' KiB':'—']]:[])].map(([k,v])=><div className="pair9 row11" key={k}><span>{k}</span><b>{v}</b></div>)}
 {data.error&&<p className="alert11">{t('Lần truyền gần nhất gặp lỗi. Kiểm tra đầu nhận.','Last transfer failed. Check the receiver.')}</p>}
 <div className="ctas11">{(running?['pause',sender?'copy':data.filename?'verify':'']:[sender?'enable':'receive',!sender&&data.filename?'verify':'']).filter(Boolean).map(k=><button className="outline" type="button" key={k} id={'choose-'+k} onClick={()=>pick(k)}>{labels[k]}</button>)}</div>
 {action==='enable'&&<p>{t('Cất mật khẩu riêng ngoài máy. Mất mật khẩu sẽ không thể khôi phục.','Store the passphrase separately. Recovery requires it.')}</p>}
 {['enable','verify'].includes(action)&&<label>{t('Mật khẩu bản sao','Backup passphrase')}<input name="phrase" type="password" autoComplete="new-password" required minLength={16} maxLength={256}/></label>}
 {action==='enable'&&<label>{t('Nhập lại mật khẩu bản sao','Confirm passphrase')}<input name="repeat" type="password" autoComplete="new-password" required minLength={16} maxLength={256}/></label>}
 </>}
 </>}
 {selected==='recovery'&&n?.kind==='hub'&&data.role!=='standby'&&!action&&<button className="link" type="button" onClick={()=>change('create')}>{t('Tạo bộ hồ sơ thay thế','Generate replacement profiles')}<ArrowRight/></button>}
 {prompt&&<><label>{t('Xác nhận mật khẩu quản trị','Confirm administrator password')}<input name="password" autoComplete="current-password" type="password" required minLength={12} maxLength={256}/></label>
 <button id="submit11" className="primary" disabled={busy||data.busy}><LockKeyhole/>{busy?'…':prompt}</button></>}
 </form>}
 </section>
 <div className="visual11"><Topology a={a} b={b} sites={sites} live={selected==='create'?undefined:n} t={t}/>
 {connected?<Wan d={n} t={t}/>:<div className="steps11">{[[t('Tạo bộ kết nối','Generate profiles'),t('Dùng một hồ sơ riêng cho mỗi máy.','Use one profile per device.')],[t('Chuyển tệp và mã','Transfer file and code'),t('Gửi tệp .kln và mã mở qua hai kênh khác nhau.','Send .kln and unlock code separately.')],[t('Khởi động lại','Restart the app'),t('Mở máy dự phòng trước, sau đó máy chính và các trạm.','Start standby, primary, then sites.')]].map(([title,body],i)=><div key={title}><span>{i+1}</span><div><b>{title}</b><small>{body}</small></div></div>)}</div>}
 {timer>0&&<small className="foot11"><Activity/>{t('Cập nhật lúc','Updated')} {clock(new Date(timer).toISOString())} ICT</small>}</div>
 </div></div>
}
