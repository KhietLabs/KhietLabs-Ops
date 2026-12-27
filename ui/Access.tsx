import React,{useState,useEffect} from 'react'
import {Any,api,switchSpace,download,clock,inputTime,ict,Detail} from './types'
import {Labels} from './Evidence'
import {ArrowUpRight,Check,FilePlus,KeyRound,LockKeyhole,LogOut,Plus,ShieldCheck,UserRoundPlus,X} from 'lucide-react'
type T=Labels['t']
const values=(form:HTMLFormElement)=>Object.fromEntries(new FormData(form).entries())
function reason(code:string,t:T){
 return ({
  seats:t('Đã dùng hết số tài khoản. Hãy vô hiệu hóa tài khoản không còn sử dụng.','All seats are in use.'),
  station_required:t('Tạo mã trạm tại GNOC trước khi ký.','Set a station ID in GNOC first.'),
  otp_required:t('Nhập mã từ ứng dụng xác thực.','Enter your authenticator code.'),
  otp_invalid:t('Mã hết hạn hoặc đã dùng. Hãy dùng mã mới.','Use a fresh authenticator code.'),
  receipt_required:t('Cần JSON biên nhận từ nguồn độc lập.','A separate JSON receipt is required.'),
  receipt_format:t('Sai cấu trúc biên nhận.','Invalid receipt format.'),
  receipt_mismatch:t('Mã hoặc thời gian không khớp chứng từ.','Reference or timestamp mismatch.'),
  receipt_scope:t('Biên nhận thuộc phạm vi khác.','Receipt scope mismatch.'),
  receipt_outcome:t('Kết quả chứng từ không phù hợp.','Incompatible receipt outcome.'),
  login:t('Kiểm tra mã nhóm, tên và mật khẩu.','Check the team, name and password.'),
  password_length:t('Cần ít nhất 12 ký tự.','Use at least 12 characters.'),
  team_exists:t('Mã nhóm đã tồn tại. Hãy đăng nhập.','Team exists. Sign in instead.'),
  second_person:t('Cần một người khác duyệt chứng từ.','A second person must review this evidence.'),
  reimport:t('Cần nhật ký nguồn mới cho trường hợp này.','Reimport the source journal for this case.'),
  proof_time:t('Kiểm tra giờ mở, giờ chốt và mốc thấy gần nhất.','Check opening, cutoff and last seen times.'),
  duplicate_reference:t('Mã chứng từ đã được dùng.','Reference already used.'),
  role:t('Tài khoản không có quyền thực hiện thao tác này.','Your role does not allow this action.'),
  same_password:t('Chọn mật khẩu mới khác mật khẩu hiện tại.','Choose a different password.'),
  vault_locked:t('Windows không mở được kho này. Kiểm tra tài khoản Windows và bản sao lưu.','Check this Windows account and the vault backup.'),
  rate_limited:t('Đợi một phút trước khi thử lại.','Wait one minute and try again.'),
  vault_busy:t('Kho đang được mở ở phiên khác.','Workspace is open in another process.'),
  windows_required:t('Kho nhóm yêu cầu Windows.','Team vaults need Windows.'),
  member_exists:t('Tên đã tồn tại.','Name is taken.'),
  team_id:t('Mã nhóm gồm 2–40 ký tự Latin, số và dấu gạch nối.','Use 2–40 letters, digits and hyphens.'),
  identifier:t('Mã dùng chữ không dấu và số, không có khoảng trắng.','Use an ASCII code without spaces.')
 } as Record<string,string>)[code]||t('Chưa thể thực hiện','Could not complete')+' · '+code
}
export function Team({me,t,change}:{me?:Any;t:T;change:(v:Any)=>void}){
 const [seed,setup]=useState(''),[recovery,save]=useState('')
 const [tab,set]=useState(me?'members':'signin'),[list,fill]=useState<Any[]>([]),[error,fail]=useState(''),[busy,run]=useState(false)
 const [guard,policy]=useState<boolean>()
 const admin=me?.role==='admin',create=tab==='create'
 const title=(role:string)=>({admin:t('Quản trị','Admin'),lead:t('Trưởng ca','Lead'),operator:t('Trực ca','Operator'),viewer:t('Chỉ xem','Viewer')} as Any)[role]
 const read=()=>{if(me&&(admin||tab==='activity'&&me.role==='lead'))api('team/'+tab).then(fill).catch(e=>fail(e.message))}
 useEffect(()=>{fill([]);read()},[tab])
 useEffect(()=>{if(admin)api('team/controls').then(r=>policy(r.enabled)).catch(x=>fail(x.message))},[admin])
 async function action(fn:()=>Promise<void>){run(true);fail('');try{await fn()}catch(x){fail((x as Error).message)}finally{run(false)}}
 const problem=error&&<div className="error" role="alert">{reason(error,t)}</div>
 const credentials=<><label>{t('Tài khoản','Account')}<input required name="name" maxLength={60} autoComplete="username" placeholder="ops-linh"/></label>
 <label>{t('Mật khẩu · tối thiểu 12 ký tự','Password · 12 characters minimum')}<input required name="password" minLength={12} maxLength={256} autoComplete={me||create?'new-password':'current-password'} type="password"/></label></>
 if(!me)return <><div className="seg"><button aria-pressed={!create} onClick={()=>set('signin')}>{t('Đăng nhập','Sign in')}</button><button id="newTeam" aria-pressed={create} onClick={()=>set('create')}>{t('Tạo nhóm','Create team')}</button></div>
 <p>{t('Tách riêng dữ liệu từng nhóm trên máy này. Kho dùng DPAPI của tài khoản Windows hiện tại. Mỗi người sử dụng một tài khoản riêng.','Each group has a separate vault on this computer, protected with Windows DPAPI. Use an individual account per person.')}</p>
 <form id="access" onSubmit={e=>{e.preventDefault();const v=values(e.currentTarget);action(async()=>{const r=await api('team/login',{...v,create});switchSpace(r.token)})}}>
 <label>{t('Mã nhóm','Team ID')}<input name="team" placeholder="noc-east" minLength={2} maxLength={40} required/></label>
 {credentials}{!create&&<label>{t('Mã xác thực hoặc mã khôi phục nếu đã bật','Authenticator or recovery code if enabled')}<input name="otp" maxLength={32} autoComplete="one-time-code"/></label>}{problem}<button className="primary" disabled={busy}><KeyRound/>{create?t('Tạo kho và tài khoản quản trị','Create vault and admin'):t('Vào nhóm','Sign in')}</button></form>
 <p className="muted">{t('Chế độ mô phỏng dùng dữ liệu riêng và không cần đăng nhập. Không nhập dữ liệu sản xuất.','The public demo uses a separate store. Use synthetic data only.')}</p></>
 return <><div className="line"><ShieldCheck/><strong>{me.name} · {me.team}</strong><span>{title(me.role)}</span>
 <button className="link push" id="logout" onClick={()=>action(async()=>{await api('team/logout',{});switchSpace()})}><LogOut/>{t('Đăng xuất','Sign out')}</button></div>
 <p>{t('Phiên hết hạn sau 30 phút không hoạt động hoặc tối đa 8 giờ. Kho chỉ mở được trong cùng tài khoản Windows.','Session ends after 30 idle minutes or 8 hours. The vault is bound to this Windows user.')}</p>
 {!me.business&&admin&&guard!==undefined&&<details className="conditional" id="guard7"><summary>{t('Chính sách xác thực','Authentication policy')} · {guard?t('Bắt buộc','Required'):t('Tùy chọn','Optional')}</summary>
 <p>{t('Yêu cầu xác thực hai bước khi ghi dữ liệu và tải bản sao lưu, báo cáo hoặc nhật ký. Vẫn cho phép xem, đổi mật khẩu và thiết lập xác thực.','Require MFA to write data or download backups, reports or logs. Reading, password changes and MFA enrollment stay available.')}</p>
 {!me.mfa?<small>{t('Bật xác thực hai bước trước khi đổi chính sách.','Enable MFA first.')}</small>:<button id="policy7" disabled={busy} className="outline" onClick={()=>action(async()=>{const r=await api('team/controls',{enabled:!guard});policy(r.enabled)})}>{guard?t('Cho phép tùy chọn','Make optional'):t('Bắt buộc cho nhóm','Require for team')}</button>}</details>}
 {me.business?<p className="ok">{t("Xác thực hai bước bắt buộc","MFA required")}</p>:<details className="conditional" id="securityFactor"><summary>{t('Xác thực hai bước','Two-step verification')} · {me.mfa?t('Đã bật','Enabled'):t('Chưa bật','Off')}</summary>
 {recovery?<><p>{t('Cất riêng mã khôi phục dùng một lần. Dùng mã này khi đăng nhập sẽ tắt xác thực hai bước.','Store this one-time recovery code securely. Signing in with it disables two-step verification.')}</p><code className="secret">{recovery}</code>
 <button className="link" onClick={()=>save('')}>{t('Tôi đã lưu mã','I saved the code')}</button></>:<>
 {!me.mfa&&!seed&&<button id="beginOtp" className="link" onClick={()=>action(async()=>setup((await api('team/seed',{})).seed))}>{t('Tạo khóa cho ứng dụng xác thực','Set up authenticator')}</button>}
 {seed&&<><p>{t('Nhập khóa này vào ứng dụng xác thực. Chọn TOTP, 6 số, 30 giây. Không gửi khóa cho người khác.','Enter this key into an authenticator app. Use TOTP, 6 digits, 30 seconds. Keep this key private.')}</p><code className="secret">{seed}</code></>}
 {(seed||me.mfa)&&<form id="factor" onSubmit={e=>{e.preventDefault();const el=e.currentTarget;const v=values(el);action(async()=>{const r=await api('team/factor',{...v,seed});el.reset();setup('');save(r.recovery||'');change({...me,mfa:!!r.recovery,recovered:false})})}}>
 <label>{t('Mật khẩu hiện tại','Password')}<input required name="password" type="password" autoComplete="current-password"/></label>
 <label>{t('Mã mới từ ứng dụng','Fresh authenticator code')}<input name="otp" required pattern="[0-9]{6}" inputMode="numeric" autoComplete="one-time-code"/></label>
 <button className="outline" disabled={busy}>{me.mfa?t('Tắt xác thực hai bước','Disable two-step verification'):t('Xác nhận bật','Enable')}</button>
 </form>}</>}
 </details>}
 <details className="conditional"><summary>{t('Đổi mật khẩu','Change password')}</summary>
 <form id="passwordChange" onSubmit={e=>{e.preventDefault();const v=values(e.currentTarget);action(async()=>{await api('team/password',v);switchSpace()})}}>
 <label>{t('Mật khẩu hiện tại','Current password')}<input name="current" autoComplete="current-password" required minLength={12} type="password"/></label>
 <label>{t('Mật khẩu mới · tối thiểu 12 ký tự','New password · min 12 characters')}<input name="password" autoComplete="new-password" type="password" required minLength={12} maxLength={256}/></label>
 <button className="outline" disabled={busy}>{t('Lưu và đăng xuất mọi phiên','Save and sign out all sessions')}</button></form></details>
 {(admin||me.role==='lead')&&<div className="seg">{admin&&<button onClick={()=>set('members')} aria-pressed={tab==='members'}>{t('Thành viên','Members')}</button>}<button onClick={()=>set('activity')} aria-pressed={tab==='activity'}>{t('Nhật ký','Activity')}</button></div>}
 {admin&&tab==='activity'&&<div className="line" style={{flexWrap:'wrap'}}>
 <button className="outline" id="seal7" disabled={!me.mfa||busy} onClick={()=>action(async()=>{
 const packet=await api('team/seal')
 const url=URL.createObjectURL(new Blob([JSON.stringify(packet)],{type:'application/json'}))
 const a=document.createElement('a');a.href=url;a.download='audit-'+packet.body.site+'-'+Date.now()+'.json';a.click()
 setTimeout(()=>URL.revokeObjectURL(url),15000)
 })}><ShieldCheck/>{t('Tải nhật ký có chữ ký','Signed audit log')}</button>
 <small>{t('Cần xác thực hai bước và mã trạm. Cất bản đã ký ngoài máy.','Requires MFA and station ID. Archive off device.')}</small>
 </div>}
 {admin&&tab==='activity'&&<button className="link" onClick={()=>action(()=>download('/api/team/audit','audit.json'))}>{t('Tải nhật ký nội bộ','Export internal log')}</button>}
 {tab==='activity'?list.map((r,i)=><div key={i} className="log">{clock(r.stamp,true)} · {r.actor} · {r.action} {r.sid&&'#'+r.sid} {r.eid&&' / '+r.eid}</div>):admin&&<>
 {list.map(r=><div className="line log" key={r.name}><b>{r.name}{!!r.mfa&&<ShieldCheck className="ok"/>}</b>{r.role!=='admin'&&r.active?<select className="rolePick" aria-label={r.name} value={r.role} disabled={busy} onChange={e=>{const role=e.target.value;if(confirm(t('Đổi quyền và kết thúc các phiên của tài khoản này?','Change role and revoke all sessions for this account?')))action(async()=>{await api('team/role',{name:r.name,role});read()})}}>{['viewer','operator','lead'].map(k=><option key={k} value={k}>{title(k)}</option>)}</select>:<span>{title(r.role)}</span>}{r.role!=='admin'&&(r.active?<button className="link push" onClick={()=>{if(confirm(t('Khóa tài khoản và hủy phiên?','Disable account and end sessions?')))action(async()=>{await api('team/disable',{name:r.name});read()})}}>{t('Khóa','Disable')}</button>:<small>{t('Đã khóa','Disabled')}</small>)}</div>)}
 <form id="addUser" onSubmit={e=>{e.preventDefault();const el=e.currentTarget;action(async()=>{await api('team/add',values(el));el.reset();read()})}}>{credentials}
 <label>{t('Quyền','Role')}<select name="role">{['viewer','operator','lead'].map(k=><option key={k} value={k}>{title(k)}</option>)}</select></label>
 <div className="line"><button className="primary" disabled={busy}><UserRoundPlus/>{t('Thêm người','Add member')}</button><button type="button" className="link" onClick={()=>action(()=>download('/api/team/backup','team-'+me.team+'.klo'))}><LockKeyhole/>{t('Sao lưu kho','Back up vault')}</button></div></form></>}{problem}</>
}

export function ProofDesk({d,info,me,t,label,refresh,visit}:Labels&{d:Detail|null;info:Any;me?:Any;refresh:()=>void;visit:(id:string)=>void}){
 const [list,fill]=useState<Any[]>([]),[error,fail]=useState(''),[busy,run]=useState(false)
 const read=()=>api(info.id+'/submissions').then(fill).catch(e=>fail(e.message))
 useEffect(()=>{read()},[info.id])
 const locked=info.ack||info.child||!info.current_policy
 const keys=(d?.gaps||[]).filter(k=>(k==='delivery'&&d?.facts.notice_record&&!d?.facts.ack||k==='closure'&&!d?.event&&!d?.tickets.length||k==='classification'&&!d?.facts.kind&&!d?.facts.required?.length&&!d?.needs.length)&&!list.some(x=>x.eid===d?.id&&x.kind===k&&x.allowed!==0))
 const kinds:Any={delivery:t('Biên nhận gửi','Notice receipt'),closure:t('Chứng từ đóng','Closure receipt'),classification:t('Sổ xác định việc thông thường','Routine classification register')}
 const person=(k:string)=>me?<input name={k} type="hidden" value={me.name}/>:<label>{k==='author'?t('Mã người nộp','Submitted by'):t('Mã người duyệt khác','Second reviewer')}<input name={k} required maxLength={60}/></label>
 async function send(path:string,data:Any){run(true);fail('');try{await api(info.id+'/'+path,data);await read();refresh()}catch(x){fail((x as Error).message)}finally{run(false)}}
 return <><p>{t('Giữ nguyên ảnh chụp lúc chốt. Chứng từ được duyệt bổ sung vào hồ sơ. Cần người khác đối chiếu bản gốc trước khi duyệt.','The cutoff snapshot stays intact. A second person checks each reference before approval.')}</p>
 {!me&&<p className="warn">{t('Đang mô phỏng bằng bí danh. Chỉ kho nhóm mới kiểm tra tài khoản.','Simulation uses aliases. Sign in for account checks.')}</p>}
 {!locked&&me?.role!=='viewer'&&d&&keys.length>0&&<form id="proofForm" onSubmit={e=>{e.preventDefault();const v=values(e.currentTarget);send('submit',{...v,eid:d.id,occurred:ict(String(v.occurred))})}}>
 <h3>#{d.id} · {t('Nộp chứng từ','Submit reference')}</h3>
 <label>{t('Loại chứng từ','Type')}<select name="kind">{keys.map(k=><option key={k} value={k}>{kinds[k]}</option>)}</select></label>
 <div className="two"><label>{t('Mã tham chiếu','Reference')}<input name="reference" required minLength={5} placeholder="REF-…" maxLength={96}/></label>
 <label>{t('Giờ ghi trên chứng từ','Event time')} · ICT<input type="datetime-local" name="occurred" max={inputTime(info.cutoff)} required/></label></div>
 {person('author')}<button disabled={busy} className="primary"><FilePlus/>{t('Gửi duyệt','Submit for review')}</button></form>}
 {error&&<p role="alert" className="error">{reason(error,t)}</p>}
 <h3>{t('Chứng từ trong ca','Shift references')} · {list.length}</h3>
 {!list.length&&<p>{t('Chưa có chứng từ bổ sung. Mở hồ sơ còn thiếu để nộp.','No supplements yet. Open a case with missing evidence to submit.')}</p>}
 {list.map(x=><section key={x.id} className="log"><button className="link" onClick={()=>visit(x.eid)}>#{x.eid} · {kinds[x.kind]} <ArrowUpRight/></button><p>{x.reference} · {clock(x.occurred,true)} ICT · {x.author}</p>{x.digest&&<small>SHA-256 · {x.digest.slice(0,20)}</small>}
 {x.allowed===null?(!locked&&(!me||['lead','admin'].includes(me.role))&&me?.name!==x.author?<form className="verdict" onSubmit={e=>{e.preventDefault();send('review',{...values(e.currentTarget),submission:x.id,allowed:(e.nativeEvent as SubmitEvent).submitter?.id==='approve-'+x.id})}}>
 {person('reviewer')}{info.family==='import'&&<label>{t('Dán JSON biên nhận v1 khi duyệt. Đối chiếu nguồn và nội dung trước khi gửi.','Paste v1 receipt JSON for approval. Check provenance before submitting.')}<textarea name="evidence" maxLength={12000} rows={4} autoComplete="off" placeholder="version, source, scope, eid, kind, reference, occurred, outcome"/></label>}<label className="check"><input type="checkbox" required/>{t('Đã đối chiếu chứng từ gốc','I checked the original reference')}</label>
 <div className="line"><button className="outline" disabled={busy}><X/>{t('Từ chối','Reject')}</button><button id={'approve-'+x.id} className="primary" disabled={busy}><Check/>{t('Duyệt','Approve')}</button></div></form>:<span className="warn">{t('Chờ người khác duyệt','Pending second review')}</span>):<b>{x.allowed?t('Đã duyệt','Approved'):t('Đã từ chối','Rejected')} · {x.reviewer} · {clock(x.stamp,true)}</b>}</section>)}</>
}
