import React,{useState,useEffect} from 'react'
import {api,auth,Any,switchSpace,clock} from './types'
import {Team} from './Access'
import {Dialog,ImportForm} from './Forms'
import {Fold} from './Evidence'
import {ArrowRight,ArrowUpRight,Building2,ShieldCheck,Activity,KeyRound,LockKeyhole,FileInput,UserRoundCheck,Globe2,Users,LogOut,DatabaseBackup,Check,RefreshCw,Sun,Moon,HardDrive,ChevronRight,Clock3,Download,Network,BookOpen,Ticket} from 'lucide-react'
import './business.css'
import './work23.css'
import {Menu,LayoutDashboard,Radio,CalendarClock,Settings2} from 'lucide-react'
const Resilience=React.lazy(()=>import('./Resilience18'))
const Deployment=React.lazy(()=>import('./Deployment'))
const Watch=React.lazy(()=>import('./Watch14'))
import {Control} from './Control10'
const Operations=React.lazy(()=>import('./Operations'))
type T=(vi:string,en:string)=>string
const initial=location.hash.match(/^#activate-([0-9a-f]{64})$/)?.[1]||''
if(initial)history.replaceState(null,'',location.pathname)
function Mark(){return <span className="mark9"><Fold size={34}/><strong>KhietLabs <em>Ops</em></strong></span>}
function Lines(){
 return <svg viewBox="0 0 740 340" className="lines9" fill="none" aria-hidden="true">
 {Array.from({length:13},(_,i)=><path key={i} d={'M '+(20+58*i)+' 0v340'} stroke="#ffffff" strokeOpacity=".14" strokeDasharray="3 6"/>)}
 {[[0,4,9],[1,7,10],[3,6,11],[4,9,12],[2,5,8]].map(([x,y,z],i)=><g key={i} transform={'translate(20 '+(35+65*i)+')'}>
 <path d="M0 0h696" stroke="#85a6fc" strokeOpacity=".45"/>
 <rect x={58*x} y="-12" width={58*(y-x)} height="24" rx="6" fill={i===2?'#ff9952':'#7199ff'}/>
 <rect x={58*y+6} y="-12" width={58*(z-y)-6} height="24" rx="6" fill="#385be0"/>
 <circle cx={58*z} r="6" fill="#e7efff"/></g>)}
 <path d="M484 0v340" stroke="#fff" strokeWidth="2"/></svg>
}
function Access({cfg,d,t,en,lang}:{cfg:Any,d?:Any,t:T,en:boolean,lang:()=>void}){
 const [error,fail]=useState(''),[busy,wait]=useState(false),[seed,key]=useState(''),[recovery,save]=useState('')
 const enrollment=!!d?.identity,create=cfg.setup
 const errorText:Any={activation:t('Mở tệp MO-KHIETLABS.html trên máy chủ để thiết lập lần đầu.','Use MO-KHIETLABS.html on the host for setup.'),otp_invalid:t('Mã không hợp lệ hoặc đã dùng. Hãy đợi mã tiếp theo.','Invalid or used code. Wait for a new one.'),otp_required:t('Nhập mã xác thực hiện tại.','Enter a current code.'),rate_limited:t('Thử lại sau một phút.','Try again in a minute.'),identifier:t('Tên tài khoản dùng ký tự Latin không dấu và không có khoảng trắng.','Use a name without accents or spaces.'),different:t('Hai mật khẩu chưa khớp.','Passwords do not match.')}
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault()
  const f=Object.fromEntries(new FormData(e.currentTarget))
  wait(true);fail('')
  try{
   if(enrollment){
     const r=await api('team/factor',{password:f.password,otp:f.otp,seed})
     sessionStorage.klTeam=r.token;save(r.recovery);key('')
   }else{
     if(create&&f.password!==f.confirm)throw Error('different')
     const r=await api('team/login',{team:cfg.team,name:f.name,password:f.password,otp:f.otp||'',create,activation:initial})
     switchSpace(r.token)
   }
  }catch(ex){fail((ex as Error).message)}finally{wait(false)}
 }
 const heading=recovery?t('Lưu mã khôi phục','Save recovery code'):enrollment?t('Kết nối ứng dụng xác thực','Connect an authenticator'):create?t('Thiết lập quản trị','Set up administrator'):t('Đăng nhập','Sign in')
 return <div className="entry9">
 <section className="intro9"><Mark/><div><h1>{t('Điều hành ca trực','Shift operations')}</h1><p>{t('Kiểm tra sự kiện, xác nhận người nhận và theo dõi công việc giữa các trạm.','Review events, verify ownership and track work between sites.')}</p></div><Lines/>
 <footer><HardDrive/>{t('Dữ liệu lưu tại đơn vị','On-premises data')}<span/><ShieldCheck/>{t('Xác thực hai bước','Two-step verification')}</footer></section>
 <section className="sign9"><div className="top9"><span className="mini9"><Mark/></span><button className="outline" onClick={lang}>{en?'VI':'EN'}</button></div>
 <div className="auth9"><div className="org9"><Building2/>{cfg.customer}</div><h2>{heading}</h2>
 {recovery?<><p>{t('Cất mã dùng một lần ở nơi an toàn, tách khỏi mật khẩu. Sau khi dùng mã, hãy thiết lập lại ứng dụng xác thực trước khi rời phiên.','Store the one-time recovery code separately from your password. Using it requires re-enrollment.')}</p><code className="secret">{recovery}</code><button id="done9" className="primary" onClick={()=>location.reload()}><Check/>{t('Đã cất mã, vào làm việc','Saved, open workspace')}</button></>:create&&!initial?<p>{t('Để tạo tài khoản đầu tiên, mở MO-KHIETLABS.html trong thư mục dữ liệu của bản chạy này trên máy quản trị.','For initial setup, open MO-KHIETLABS.html in the data directory on the host.')}</p>:
 <form id="signin9" onSubmit={submit}>
 {enrollment?<><p>{t('Dùng mục thêm khóa thủ công trong ứng dụng xác thực. Chọn TOTP, 6 số, 30 giây.','Use manual entry in your authenticator. Choose TOTP, 6 digits, 30 seconds.')}</p>
 {!seed?<button type="button" id="seed9" className="outline" disabled={busy} onClick={async()=>{wait(true);try{key((await api('team/seed',{})).seed)}catch{fail('seed')}finally{wait(false)}}}><KeyRound/>{t('Hiện khóa thiết lập','Show setup key')}</button>:<code className="secret">{seed}</code>}</>:
 <label>{t('Tài khoản','Username')}<input name="name" required maxLength={60} autoComplete="username" placeholder={create?'ops-admin':t('Tên đăng nhập','Account name')}/></label>}
 <label>{t('Mật khẩu','Password')}<input required type="password" name="password" minLength={12} maxLength={256} placeholder={t('Tối thiểu 12 ký tự','At least 12 characters')} autoComplete={create?'new-password':'current-password'}/></label>
 {create?<label>{t('Nhập lại mật khẩu','Confirm password')}<input type="password" name="confirm" required minLength={12} maxLength={256} autoComplete="new-password"/></label>:
 <label>{enrollment?t('Mã từ ứng dụng','Authenticator code'):t('Mã xác thực hoặc khôi phục','Authenticator or recovery code')}<input name="otp" required={enrollment} maxLength={enrollment?6:32} autoComplete="one-time-code" placeholder="000000"/>{!enrollment&&<small>{t('Để trống nếu là lần đầu đăng nhập.','Leave blank on first sign-in.')}</small>}</label>}
 {error&&<p role="alert" className="error">{errorText[error]||t('Không thể đăng nhập. Kiểm tra thông tin và mã xác thực.','Check your credentials and code.')}</p>}
 <button id="enter9" className="primary" disabled={busy||enrollment&&!seed}>{busy?'…':enrollment?t('Xác nhận','Confirm'):create?t('Tạo tài khoản quản trị','Create administrator'):t('Vào làm việc','Sign in')}<ArrowRight/></button>
 </form>}
 {enrollment&&!recovery&&<button className="link" onClick={logout}><LogOut/>{t('Đăng xuất','Sign out')}</button>}
 <div className="secure9"><LockKeyhole/>{t('Kho nhóm trên Windows','Windows team vault')} · {cfg.team}</div></div></section></div>
}
async function logout(){try{await api('team/logout',{})}finally{switchSpace()}}
function Backups({t,done}:{t:T,done:()=>void}){
 const [error,fail]=useState(''),[busy,wait]=useState(false)
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();const f=new FormData(e.currentTarget)
  if(f.get('password')!==f.get('verify')){fail(t('Hai mật khẩu chưa khớp.','Passwords do not match.'));return}
  wait(true)
  try{
   const r=await fetch('/api/team/portable',{method:'POST',headers:{...auth(),'content-type':'application/json','x-shift':'1'},body:JSON.stringify({password:f.get('password')})})
   if(!r.ok)throw Error()
   const url=URL.createObjectURL(await r.blob()),a=document.createElement('a')
   a.href=url;a.download='KhietLabs-'+new Date().toISOString().slice(0,10)+'.klb';a.click();setTimeout(()=>URL.revokeObjectURL(url),20000)
   done()
  }catch{fail(t('Xuất thất bại. Kiểm tra phiên, quyền ghi và ổ đĩa.','Export failed. Check session, policy and disk.'))}finally{wait(false)}
 }
 return <form id="export9" className="auth9" onSubmit={submit}>
 <p>{t('Mã hóa toàn bộ kho để phục hồi trên máy khác. Tệp chứa cả thông tin xác thực. Cất mật khẩu riêng, không gửi tệp qua kênh công khai.','Encrypt the entire vault for another host. Includes authentication data. Protect the password separately and keep the file private.')}</p>
 <label>{t('Mật khẩu sao lưu · từ 16 ký tự','Backup password · 16 characters minimum')}<input type="password" name="password" autoComplete="new-password" minLength={16} maxLength={256} required/></label>
 <label>{t('Xác nhận mật khẩu','Confirm password')}<input type="password" name="verify" autoComplete="new-password" required/></label>
 {error&&<p role="alert" className="error">{error}</p>}<button className="primary" disabled={busy}><Download/>{t('Tải bản mã hóa','Download encrypted backup')}</button></form>
}
export function Office({cfg,desk}:{cfg:Any,desk:React.ReactNode}){
 const [d,update]=useState<Any>(),[en,english]=useState(localStorage.lang==='en'),[dark,night]=useState(localStorage.theme==='dark')
 const [menu23,toggleMenu23]=useState(false)
 const [mode,screen]=useState(location.hash.slice(1).split('/')[0]||'watch'),[modal,open]=useState(''),[message,say]=useState(''),[busy,wait]=useState(false)
 const t:T=(a,b)=>en?b:a
 const lang=()=>english(!en)
 useEffect(()=>{document.documentElement.lang=localStorage.lang=en?'en':'vi';document.documentElement.dataset.theme=localStorage.theme=dark?'dark':'light'},[en,dark])
 const refresh=async()=>{try{update(await api('office'))}catch{say(t('Không thể tải trạng thái.','Could not load status.'))}}
 useEffect(()=>{
   if(!sessionStorage.klTeam)return
   refresh()
   let last=Date.now(),sent=last
   const touch=()=>{last=Date.now()}
   const check=async()=>{
     if(Date.now()-last>1800000){await logout();return}
     if(document.hidden)return
     try{
      const r=await fetch('/api/office',{headers:{...auth(),'x-active':last>sent?'1':'0'}})
      if(r.status===401){switchSpace();return}
      if(r.ok){sent=Date.now();const x=await r.json();update(prev=>prev?.identity.mfa===x.identity.mfa?x:prev)}
     }catch{}
   }
   const timer=setInterval(check,60000)
   window.addEventListener('keydown',touch);window.addEventListener('pointerdown',touch);window.addEventListener('focus',check)
   return()=>{clearInterval(timer);window.removeEventListener('keydown',touch);window.removeEventListener('pointerdown',touch);window.removeEventListener('focus',check)}
 },[])
 if(!sessionStorage.klTeam||d&&!d.identity.mfa)return <Access cfg={cfg} d={d} t={t} en={en} lang={lang}/>
 if(!d)return <p role="status">{message||'…'}</p>
 const me=d.identity,admin=me.role==='admin',can=me.role!=='viewer',license=d.license,shift=d.shift
 if(me.shared)return <div className="office9"><div className="header9"><Mark/><span className="customer9">{license.customer}</span>
 <button className="tool push" id="theme" aria-label={t('Giao diện','Theme')} onClick={()=>night(!dark)}>{dark?<Sun/>:<Moon/>}</button>
 <button className="tool" id="language" onClick={lang}>{en?'VI':'EN'}</button>
 <span>{me.name}</span><button className="tool" id="exit9" onClick={logout} aria-label={t('Đăng xuất','Sign out')}><LogOut/></button></div>
 <React.Suspense fallback={<p>…</p>}><Watch t={t} me={me} go={()=>{}} blocked={d.expired||d.restriction==='readonly'}/></React.Suspense></div>
 if(['brief','cross','room'].includes(mode)&&shift)return <>{desk}</>
 const ops=['fleet','signals','cases','gnoc','tickets','relay','triage']
 const opsMode=ops.includes(mode)&& (!!shift||['fleet','signals','cases','tickets'].includes(mode))
 function go(k:string){toggleMenu23(false);say('');open('');if(k==='room'&&shift){location.assign('/?view='+Date.now()+'#room/'+shift.id);return}history.replaceState(null,'','#'+k);screen(k);if(k==='home')refresh()}
 const text:Any={admin:t('Quản trị','Admin'),lead:t('Trưởng ca','Lead'),operator:t('Trực ca','Operator'),viewer:t('Chỉ xem','Read only')}
 const role=text[me.role]
 const managing=admin&&['admin','network','reliability'].includes(mode)
 const items=[
  [Activity,t('Ca trực gần nhất','Latest shift'),shift?shift.name:t('Chưa nhập ca','No shifts yet'),shift?shift.pending+' '+t('việc chờ quyết định','pending decisions'):t('Sự kiện và ticket','Events and tickets'),shift?'room':'import'],
  [ShieldCheck,t('Đăng nhập cần rà','Sign-ins to review'),d.signals??'—',d.signals==null?t('Chưa có nhật ký','Awaiting sign-in logs'):t('Đợt mới nhất','Most recent run'),'signals'],
  [Ticket,t('Khắc phục SOC','Remediation'),d.cases??'—',d.cases==null?t('Chưa có hồ sơ','No cases yet'):t('Chưa quyết định','Undecided'),'cases'],
  [Network,t('Điều phối trạm','Station control'),({agent:t('Trạm','Agent'),inactive:t('Độc lập','Standalone'),hub:t('Trung tâm','Hub'),locked:t('Hạn chế','Restricted')} as Any)[d.network],t('Trạng thái kết nối','Connection status'),'fleet']]
 const labels:Any={team:t('Không gian nhóm','Team workspace'),import:t('Nhập ca trực','Import shift'),backup:t('Sao lưu chuyển máy','Portable backup')}
 const work=async()=>{wait(true);try{await api('team/snapshot',{});await refresh();say(t('Đã tạo và kiểm tra bản sao tại máy.','Local snapshot created and verified.'))}catch(e){say((e as Error).message)}finally{wait(false)}}
 const log:Any={'network.issue':t('Yêu cầu tạo hồ sơ mạng','Profile issue requested'),'network.install':t('Yêu cầu cài hồ sơ','Pairing requested'),'recovery.enable':t('Yêu cầu bật sao lưu','Replication requested'),'recovery.verify':t('Yêu cầu kiểm tra bản sao','Verification requested'),'billing.cancelled':t('Đã đóng đơn','Order closed'),rota:t('Lập lịch trực','Schedule updated'),'billing.offer':t('Nhập báo giá','Offer imported'),'billing.receipt':t('Đã xác nhận thanh toán','Payment confirmed'),'session.revoke':t('Thu hồi phiên','Sessions revoked'),login:t('Đăng nhập','Sign-in'),factor:t('Bật xác thực hai bước','MFA enrolled'),'backup.local':t('Sao lưu tại máy','Local snapshot'),'backup.portable':t('Xuất bản mã hóa','Portable backup'),'signals.save':t('Lưu tổng hợp đăng nhập','Sign-in summary'),'signals.review':t('Ghi kết luận SOC','SOC review'),import:t('Nhập ca','Import'),setup:t('Tạo kho','Setup')}
 return <div className="office9">
 <div className="header9"><button id="sections23" aria-expanded={menu23} aria-controls="sectionsNav23" aria-label={t('Điều hướng','Navigation')} onClick={()=>toggleMenu23(v=>!v)}><Menu/></button><button onClick={()=>go('home')}><Mark/></button><div className="divider9"/><span className="customer9">{license.customer}</span>
 <button className="tool push" id="theme" aria-label={t('Giao diện','Theme')} onClick={()=>night(!dark)}>{dark?<Sun/>:<Moon/>}</button>
 <button className="tool" id="language" onClick={lang}>{en?'VI':'EN'}</button><button id="team" onClick={()=>open('team')}><UserRoundCheck/>{me.name}</button>
 <button className="tool" id="exit9" onClick={logout} aria-label={t('Đăng xuất','Sign out')}><LogOut/></button></div>
 <nav id="sectionsNav23" data-open={menu23} className="links9" onClick={()=>toggleMenu23(false)}><button id="watchNav14" aria-current={mode==='watch'} onClick={()=>go('watch')}><Radio aria-hidden="true"/>{t('Phòng trực','Watch')}</button><button id="home9" aria-current={!opsMode&&!managing&&mode!=='watch'} onClick={()=>go('home')}><LayoutDashboard aria-hidden="true"/>{t('Tổng quan','Overview')}</button>
 <button id="shift9" disabled={!can&&!shift} onClick={()=>shift?go('room'):open('import')}><CalendarClock aria-hidden="true"/>{t('Ca trực','Shifts')}</button>
 <button id="soc9" aria-current={['signals','cases','triage'].includes(mode)} onClick={()=>go('signals')}><ShieldCheck aria-hidden="true"/>SOC</button>
 <button id="gnoc9" aria-current={opsMode&&!['signals','cases','triage'].includes(mode)} onClick={()=>go('fleet')}><Globe2 aria-hidden="true"/>GNOC</button>
 {admin&&<button id="reliability18" aria-current={mode==='reliability'} onClick={()=>go('reliability')}><Activity aria-hidden="true"/>{t('Độ tin cậy','Reliability')}</button>}<button id="people9" onClick={()=>open('team')}><Users aria-hidden="true"/>{t('Nhóm','Team')}</button>{admin&&<button id="admin10" aria-current={managing&&mode!=='reliability'} onClick={()=>go('admin')}><Settings2 aria-hidden="true"/>{t('Quản trị','Admin')}</button>}</nav>
 {(d.expired||d.restriction==='readonly'||d.backupError)&&<div className="notice9" role="alert">{d.expired?t('Giấy phép hết hạn. Quản trị viên có thể nhập biên nhận để gia hạn.','License expired. An administrator can import a renewal receipt.'):d.restriction==='readonly'?t('Chỉ đọc theo chính sách trạm.','Station is read-only.'):t('Sao lưu tự động thất bại. Kiểm tra ổ đĩa.','Automatic backup failed. Check storage.')}</div>}
 {mode==='watch'?<React.Suspense fallback={<p>…</p>}><Watch t={t} me={me} go={go} blocked={d.expired||d.restriction==='readonly'}/></React.Suspense>:admin&&mode==='reliability'?<React.Suspense fallback={<p>…</p>}><Resilience t={t} go={go}/></React.Suspense>:admin&&mode==='network'?<React.Suspense fallback={<p>…</p>}><Deployment t={t} go={go}/></React.Suspense>:managing?<Control t={t} d={d} refresh={refresh} go={go} team={()=>open('team')}/>:opsMode?<React.Suspense fallback={<p>…</p>}><Operations t={t} me={me} team={()=>open('team')} label={x=>x} screen={mode} show={go} info={shift?{...shift,id:shift.id}: {}} visit={id=>{location.assign('/?view='+Date.now()+'#room/'+shift.id+'/'+encodeURIComponent(id))}} demo={async()=>{}}/></React.Suspense>:
 <div className="home9">
 <div className="title9"><div><div className="org9"><LockKeyhole/>{role} · {license.team}</div><h1>{t('Tổng quan vận hành','Operations overview')}</h1></div>
 <div><button className="outline" disabled={busy} onClick={refresh}><RefreshCw/>{t('Cập nhật','Refresh')}</button>{can&&<button className="primary" id="import9" onClick={()=>open('import')}><FileInput/>{t('Nhập ca','Import shift')}</button>}</div></div>
 <div className="stats9">{items.map(([Icon,title,value,note,route]:any[])=><button key={route} disabled={route==='import'&&!can} onClick={()=>route==='import'?open('import'):go(route)}>
 <span><Icon/>{title}<ArrowUpRight className="push"/></span><strong>{value}</strong><small>{note}</small></button>)}</div>
 <div className="cols9"><section>
 <h2><BookOpen/>{t('Công việc trong ca','Shift work')}</h2>
 {[[t('Đối chiếu sự kiện và ticket','Reconcile events and tickets'),shift?t('Mở hồ sơ mới nhất','Open latest record'):'Zabbix · Jira · CSV',shift?'room':'import'],[t('Rà soát xác thực','Review sign-ins'),'OpenSSH · Entra ID · Windows','signals'],[t('Kiểm tra bàn giao SOC','Check remediation handoffs'),'CISA KEV · JSON','cases'],[t('Theo dõi tồn đọng','Track backlog'),'ServiceNow · CSV / ZIP','tickets']].map(([title,desc,route])=><button key={route} className="row9" disabled={route==='import'&&!can} onClick={()=>route==='import'?open('import'):go(route)}><b>{title}</b><small>{desc}</small><ChevronRight/></button>)}
 {d.log&&<><h2><Clock3/>{t('Hoạt động gần đây','Recent activity')}</h2>{d.log.map((r:Any,i:number)=><div className="log9" key={i}><time>{clock(r.stamp)} ICT</time><b>{log[r.action]||r.action}</b><span>{r.actor}</span></div>)}</>}
 </section>
 <section className="state9"><h2><ShieldCheck/>{t('Bảo vệ kho nhóm','Vault security')}</h2>
 <div className="pair9"><span>{t('Xác thực hai bước','MFA enrollment')}</span><b>{d.factors} / {d.users}</b></div>
 <progress max={d.users} value={d.factors}/>
 <div className="pair9"><span>{t('Mã hóa tại máy','Host protection')}</span><b>Windows DPAPI</b></div>
 <div className="pair9"><span>{t('Sao lưu gần nhất','Last snapshot')}</span><b>{d.snapshot?clock(d.snapshot,true)+' ICT':t('Chưa sao lưu','Pending')}</b></div>
 {admin&&<div className="buttons9"><button className="outline" id="snap9" disabled={busy} onClick={work}><DatabaseBackup/>{t('Sao lưu ngay','Back up now')}</button><button className="link" id="transfer9" onClick={()=>open('backup')}>{t('Chuyển máy','Transfer')}<ArrowUpRight/></button></div>}
 {message&&<p role="status">{message}</p>}
 <h2><Building2/>{t('Quyền sử dụng','Subscription')}</h2>
 <div className="pair9"><span>{license.customer}</span><b>{license.edition==='internal'?t('Nội bộ','Internal'):'Business'}</b></div>
 <div className="pair9"><span>{t('Tài khoản đang dùng','Active seats')}</span><b>{d.users} / {license.seats}</b></div>
 <div className="pair9"><span>{t('Hiệu lực đến','Valid through')}</span><b>{license.expires||t('Không thời hạn','Perpetual')}</b></div>
 <button className="link" onClick={()=>open('team')}><Users/>{admin?t('Quản lý tài khoản','Manage accounts'):t('Tài khoản của tôi','My account')}<ChevronRight/></button></section></div></div>}
 {modal&&<Dialog title={labels[modal]} close={()=>{open('');refresh()}}>
 {modal==='team'&&<Team t={t} me={me} change={()=>refresh()}/>}
 {modal==='backup'&&admin&&<Backups t={t} done={()=>{open('');refresh();say(t('Đã tạo tệp mã hóa. Kiểm tra thư mục tải xuống.','Backup generated. Check your downloads.'))}}/>}
 {modal==='import'&&can&&<ImportForm business team={me.team} t={t} label={x=>x} send={async args=>{const res=await api('import',args);location.assign('/?view='+Date.now()+'#room/'+res.id)}}/>}
 </Dialog>}</div>
}
