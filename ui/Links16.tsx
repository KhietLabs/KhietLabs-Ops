import React,{useEffect,useRef,useState} from 'react'
import {Activity,ArrowLeft,ChevronDown,ChevronRight,KeyRound,Pause,Play,Plus,RefreshCw,ShieldCheck,Unplug,WifiOff} from 'lucide-react'
import {Dialog} from './Forms'
import {api,Any} from './types'
import './links16.css'

type T=(vi:string,en:string)=>string
const type:Any={zabbix:'Zabbix',wazuh:'Wazuh 4',wcs:'Wazuh WCS'}
const time=(n:number)=>n?new Date(n*1000).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',hour:'2-digit',minute:'2-digit',second:'2-digit',day:'2-digit',month:'2-digit'}):'—'
function issue(k:string,t:T){
 const notes:Any={
  source_policy:t('Kiểm tra MFA, quyền quản trị và chính sách ghi của trạm.','Check MFA, admin access and station write policy.'),
  source_storage:t('Chưa lưu được lần đọc. Kiểm tra kho dữ liệu.','Read could not be saved. Check vault health.'),
  watch_site:t('Mã trạm gồm chữ A–Z, chữ số, dấu chấm, gạch ngang hoặc gạch dưới.','Use A–Z, digits, dots, dashes or underscores.'),
  source_tls:t('Không xác thực được máy chủ. Kiểm tra tên miền và CA.','Verify host name and CA certificate.'),
  source_ca:t('Cần một chứng chỉ CA dạng PEM.','Use one PEM CA certificate.'),
  source_offline:t('Không có phản hồi. Kiểm tra địa chỉ và đường truyền.','No response. Check network and URL.'),
  source_auth:t('Kiểm tra định dạng thông tin xác thực.','Check credential format.'),
  source_rpc:t('Zabbix từ chối truy vấn. Kiểm tra token và quyền đọc.','Check Zabbix token and read access.'),
  source_address:t('Kiểm tra đường dẫn HTTPS. Không đặt khóa trong URL.','Use the HTTPS endpoint without credentials.'),
  source_size:t('Vượt giới hạn đọc. Thu hẹp phạm vi tại nguồn.','Narrow the query window or scope.'),
  source_timeout:t('Nguồn phản hồi chậm. Mốc đọc đã lưu được giữ nguyên.','Slow source. Last checkpoint retained.'),
  source_incomplete:t('Thiếu kết quả. Dữ liệu cũ được giữ nguyên.','Partial results. Previous data retained.'),
  source_limit:t('Nguồn giới hạn tần suất. Chờ lần đọc sau.','Rate limited. Wait for the next poll.'),
  source_denied:t('Nguồn từ chối. Kiểm tra tài khoản và quyền đọc.','Access denied. Check read permissions.'),
  source_local:t('Cần nhập lại thông tin kết nối trên máy này.','Enter credentials on this computer again.'),
  source_busy:t('Đang đọc nguồn. Thử lại sau.','Busy. Try again shortly.'),
  source_capacity:t('Đã đủ 24 nguồn.','Limit of 24 sources reached.'),
  conflict:t('Nguồn đã thay đổi hoặc trùng mã. Mở lại từ danh sách.','Source changed or already registered. Reopen it from the list.')
 }
 return notes[k]||t('Không đọc được dữ liệu. Kiểm tra cấu hình và phiên bản API.','Check your settings and API version.')
}
export default function Links16({t,admin,view,refresh,expanded,toggle,online}:{t:T,admin:boolean,view:(s:string,k:string)=>void,refresh:()=>void,expanded:boolean,toggle:()=>void,online:number}){
 const [entries,set]=useState<Any[]>([]),[open,show]=useState(false),[form,edit]=useState<Any|null>(null)
 const [kind,select]=useState('zabbix'),[out,preview]=useState<Any|null>(null),[busy,lock]=useState(false)
 const [error,warn]=useState(''),[pending,confirm]=useState(''),[failed,fail]=useState(false),[message,say]=useState('')
 const seq=useRef(0)
 async function load(){
   const id=++seq.current
   try{const r=await api('watch/links');if(id===seq.current){set(r.items);fail(false)}}
   catch{if(id===seq.current)fail(true)}
 }
 useEffect(()=>{load();const id=setInterval(()=>{if(!document.hidden)load()},open?8000:20000);return()=>{seq.current++;clearInterval(id)}},[open])
 const state:Any={catchup:t('Đang đọc bù','Catching up'),online:t('Đang nhận','Online'),paused:t('Tạm dừng','Paused'),stale:t('Dữ liệu cũ','Stale'),error:t('Gián đoạn','Interrupted')}
 const onlineCount=entries.filter(x=>x.status==='online').length
 const bad=entries.filter(x=>['stale','error'].includes(x.status))
 function reset(x:Any|null=null){warn('');say('');confirm('');preview(null);edit(x);select(x?.kind||'zabbix')}
 function close(){if(!busy){show(false);reset()}}
 async function run(x:Any,action:string){
   if(busy)return
   if(action==='revoke'&&x.id!==pending){confirm(x.id);return}
   lock(true);warn('');say('');confirm('')
   try{
     const r=await api('watch/control',{id:x.id,rev:x.rev,action})
     if(action==='pull'&&r.ok){say(x.site+' · '+r.received+t(' mục đọc · ',' read · ')+r.changes+t(' thay đổi',' changes'));refresh()}
   }catch(e){warn(issue((e as Error).message,t))}
   finally{await load();lock(false)}
 }
 async function submit(e:React.FormEvent<HTMLFormElement>){
   e.preventDefault()
   if(busy||!form)return
   const fields=new FormData(e.currentTarget),file=fields.get('ca') as File
   const save=!!out
   lock(true);warn('')
   try{
     if(file.size>16384)throw Error('source_ca')
     const ca=file.size?(await file.text()).trim():''
     if(file.size&&(!ca.startsWith('-----BEGIN CERTIFICATE-----')||ca.includes('PRIVATE KEY')))throw Error('source_ca')
     const r=await api('watch/configure',{site:fields.get('site'),url:fields.get('url'),kind,period:Number(fields.get('period')),user:fields.get('user')||'',secret:fields.get('pass'),ca,rev:form.rev||0,save})
     if(save){reset();say(r.site+' · '+t('Đã bật đồng bộ','Polling enabled'));await load();refresh()}
     else preview(r)
   }catch(e){warn(issue((e as Error).message,t));preview(null)}
   finally{lock(false)}
 }
 const go=(x:Any)=>{close();view(x.site,x.kind==='wcs'?'wazuh':x.kind)}
 return <>
  <div className="rail16">
   <button id="links16" onClick={()=>{reset();show(true)}} className={failed||bad.length?'problem16':''}>
    {failed||bad.length?<WifiOff/>:<Activity/>}{t('Kết nối trực tiếp','Direct feeds')}
    <b>{failed?'?':entries.length?onlineCount+'/'+entries.length:admin?'+':'0'}</b></button>
   <div className="short16">{!entries.length?<span>{t('Zabbix và Wazuh qua HTTPS','Zabbix and Wazuh over HTTPS')}</span>:
    [...bad,...entries.filter(x=>!bad.includes(x))].slice(0,3).map(x=><button className={x.status} key={x.id} title={type[x.kind]+' · '+state[x.status]} onClick={()=>go(x)}><i/>{x.site}<small>{x.status==='online'?type[x.kind]:state[x.status]}</small></button>)}</div>
   <button id="public16" aria-expanded={expanded} onClick={toggle}>{t('Công khai','Public')} · {online}/2<ChevronDown/></button>
  </div>
  {open&&<Dialog title={form?(form.id?t('Cập nhật kết nối','Update connection'):t('Thêm nguồn trực tiếp','Add a live feed')):t('Kết nối trực tiếp','Direct feeds')} close={close}>
   <div className="links16">
    {failed&&<p role="alert">{t('Chưa cập nhật được trạng thái nguồn.','Unable to update status.')}</p>}
    {error&&<p role="alert">{error}</p>}{message&&<p role="status">{message}</p>}
    {!form?<><div className="top16"><div><strong>{onlineCount} / {entries.length}</strong> {t('nguồn đang nhận','feeds online')} · ICT</div>
     {admin&&<button className="wmain" id="add16" disabled={busy} onClick={()=>reset({})}><Plus/>{t('Thêm nguồn','Add feed')}</button>}</div>
     {!entries.length&&<div className="empty16"><ShieldCheck/><strong>Zabbix · Wazuh Indexer</strong>
       <span>{admin?t('Dùng tài khoản chỉ đọc. Kiểm tra dữ liệu trước khi bật đồng bộ.','Use read-only access. Preview before enabling.'):t('Quản trị viên có thể cấu hình nguồn cho trạm.','An administrator can connect a feed.')}</span></div>}
     {entries.map(x=><section className={'item16 '+x.status} key={x.id}>
      <div><button className="go16" disabled={busy} onClick={()=>go(x)}>{x.site}<ChevronRight/><strong>{type[x.kind]}</strong></button>
       <span className="status16"><i/>{x.running?t('Đang đọc','Reading'):state[x.status]}</span></div>
      <div className="values16"><span>{t('Lần nhận cuối','Last success')}<b>{time(x.seen)}</b></span>
       <span>{t('Đọc / đổi','Read / changed')}<b>{x.error?'—':x.received+' / '+x.changes}</b></span>
       <span>{t('Thời gian đọc','Read time')}<b>{x.latency} ms</b></span>
       <div className="spark16" role="img" aria-label={t('12 lần đọc gần nhất','Last 12 polls')}>{Array.from({length:12},(_,i)=>x.recent[11-i] as Any|undefined).map((r,i)=>
       <i key={i} className={!r?'sampleEmpty16':r.error?'sampleFailed16':''} style={{height:(r?Math.min(28,7+Math.sqrt(r.latency)/2):6)+'px'}} title={r?time(r.stamp)+' · '+(r.error?issue(r.error,t):r.latency+' ms'):''}/>)}</div></div>
      {x.error&&<p role="alert">{issue(x.error,t)}</p>}
      <div className="controls16"><small>{x.period/60} {t('phút / lần','min interval')}{x.pages>0?' · '+x.pages+t(' trang',' pages'):''}</small>
       {admin&&<>{!!x.enabled&&<button disabled={busy||x.running} data-pull={x.site} onClick={()=>run(x,'pull')}><RefreshCw/>{t('Đọc ngay','Poll')}</button>}
       {x.error!=='source_local'&&<button disabled={busy} data-pause={x.site} onClick={()=>run(x,x.enabled?'pause':'resume')}>{x.enabled?<Pause/>:<Play/>}{x.enabled?t('Dừng','Pause'):t('Tiếp tục','Resume')}</button>}
       <button disabled={busy} onClick={()=>reset(x)}><KeyRound/>{t('Cấu hình','Configure')}</button>
       {x.error!=='source_local'&&<button disabled={busy} aria-label={t('Ngắt kết nối ','Disconnect ')+x.site} title={t('Ngắt kết nối','Disconnect')} onClick={()=>run(x,'revoke')}><Unplug/></button>}</>}</div>
       {pending===x.id&&<div className="confirm16">{t('Xóa khóa cục bộ và giữ sự cố đã ghi?','Forget the local key and retain incidents?')}<button disabled={busy} onClick={()=>confirm('')}>{t('Hủy','Cancel')}</button><button disabled={busy} onClick={()=>run(x,'revoke')}>{t('Ngắt kết nối','Disconnect')}</button></div>}
     </section>)}
     <small>{t('Đồng bộ khi KhietLabs đang chạy. Tạm dừng nguồn vẫn giữ các sự cố đã ghi.','Polling runs while KhietLabs is running. Pausing retains incidents.')}</small>
    </>:<form id="setup16" onSubmit={submit} autoComplete="off" onChange={()=>{preview(null);warn('')}}>
      <fieldset disabled={busy}><div className="pair16">
       <label>{t('Nguồn dữ liệu','Data source')}<select id="kind16" value={kind} disabled={!!form.id} onChange={e=>select(e.target.value)}>{Object.keys(type).map(k=><option value={k} key={k}>{type[k]}</option>)}</select></label>
       <label>{t('Mã trạm','Site code')}<input name="site" defaultValue={form.site} readOnly={!!form.id} required maxLength={32} placeholder="HN-01"/></label></div>
       <label>{t('Địa chỉ HTTPS','HTTPS endpoint')}<input required name="url" key={kind} type="url" readOnly={!!form.id} defaultValue={form.url} maxLength={300} placeholder={kind==='zabbix'?'https://zabbix.example/api_jsonrpc.php':'https://indexer.example:9200'}/></label>
       <small>{kind==='zabbix'?t('problem.get · Vấn đề đang mở và vừa phục hồi.','problem.get · Open and recently resolved problems.'):t('Đọc mức cao trở lên. Lần đầu lấy 60 phút gần nhất.','High and critical only. First read covers 60 minutes.')}</small>
       <div className={kind==='zabbix'?'':'pair16'}>
        {kind!=='zabbix'&&<label>{t('Tài khoản chỉ đọc','Read-only user')}<input name="user" required maxLength={120} autoComplete="off"/></label>}
        <label>{kind==='zabbix'?'API token':t('Mật khẩu','Password')}<input key={kind} name="pass" type="password" autoComplete="new-password" required maxLength={4096}/></label></div>
       <div className="pair16"><label>{t('Chu kỳ đọc','Poll every')}<select name="period" defaultValue={form.period||300}>{[60,300,900].map(n=><option value={n} key={n}>{n/60} {t('phút','min')}</option>)}</select></label>
       <label>{t('CA riêng nếu có','Private CA if needed')}<input type="file" accept=".pem,.crt" name="ca"/></label></div>
       <small><ShieldCheck/> {t('Khóa được bảo vệ bằng tài khoản Windows sau khi bật.','Windows account protection is applied when enabled.')}</small>
       {out&&<div id="preview16"><b>{out.received} {t('mục đọc','read')} · {out.pages} {t('trang','pages')} · {out.add} {t('mới','new')} · {out.recover} {t('phục hồi','recovered')}</b>{out.preview.map((r:Any)=><span key={r.ref}>{r.title}</span>)}</div>}
       <div className="top16"><button type="button" onClick={()=>reset()}><ArrowLeft/>{t('Quay lại','Back')}</button>
        <button type="submit" className="wmain" id="save16">{busy?t('Đang đọc…','Reading…'):out?t('Bật đồng bộ','Enable polling'):t('Kiểm tra kết nối','Test connection')}</button></div>
      </fieldset></form>}
   </div></Dialog>}
 </>
}
