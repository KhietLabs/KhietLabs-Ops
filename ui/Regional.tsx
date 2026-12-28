import './regional16.css'
import React,{useEffect,useRef,useState} from 'react'
import {ArrowRight,ArrowUpRight,Check,ChevronLeft,ChevronRight,Clock3,Database,FileInput,Globe2,History,Info,LockKeyhole,Radio,RefreshCw,ShieldCheck,SlidersHorizontal} from 'lucide-react'
import {api,Any,readPart} from './types'
import {Dialog} from './Forms'
import {utc} from './Cases'
import {Wan} from './Control10'

type Props={t:(vi:string,en:string)=>string,me?:Any,team:()=>void,show:(v:string)=>void}
const num=(n:number)=>n.toLocaleString(document.documentElement.lang==='vi'?'vi-VN':'en-US')
function Totals({items}:{items:[string,string,string][]}){
 return <div className="numbers8">{items.map(([title,n,note])=><div key={title}><small>{title}</small><strong>{n}</strong><small>{note}</small></div>)}</div>
}
function Trace({values}:{values:number[]}){
 const hi=Math.max(1,...values),m=Math.min(...values,0)
 const pts=values.map((v,i)=>[100-(values.length-1-i)*4,28-24*(v-m)/(hi-m)].join(',')).join(' ')
 return <svg className="trace8" viewBox="0 0 104 32" aria-hidden="true"><path d="M0 28 H104" stroke="var(--line)" fill="none"/><polyline points={pts} fill="none" stroke="currentColor" strokeWidth="2"/><circle r="3" cx="100" cy={28-24*values.at(-1)!/hi}/></svg>
}
export function Fleet({t,me,team,show,info}:Props & {info?:Any}){
 const [d,set]=useState<Any>(),[id,pick]=useState(''),[error,fail]=useState(''),[busy,load]=useState(false)
 const [draft,edit]=useState<Any>(),[issue,say]=useState('')
 const [drill,exercise]=useState<Any|null>(null)
 const stamp=useRef(0)
 async function refresh(){
  const n=++stamp.current
  try{const v=await api('fleet');if(n===stamp.current){set(v);fail('')}}
  catch(ex){if(n===stamp.current){set(undefined);fail((ex as Error).message)}}
 }
 useEffect(()=>{refresh();const x=setInterval(()=>{if(!document.hidden)refresh()},3000);return()=>{clearInterval(x);stamp.current++}},[])
 const name:Any={local:t('Tại trạm','Local rules'),mfa:t('Bắt buộc MFA','MFA required'),readonly:t('Chỉ đọc','Read only'),blocked:t('Ngắt kết nối','Blocked')}
 const health:Any={monitor:t('Chỉ gửi báo cáo','Reporting only'),online:t('Trực tuyến','Online'),late:t('Trễ nhịp','Delayed'),offline:t('Mất tín hiệu','Offline'),waiting:t('Chưa có tin','Waiting'),blocked:t('Đã chặn','Blocked')}
 const hint:Any={mfa:t('Yêu cầu xác thực hai bước khi ghi và xuất báo cáo ca.','Require two factors to write or export shift reports.'),readonly:t('Tạm dừng ghi nghiệp vụ. Vẫn có thể xem và quản lý xác thực.','Pause operational writes. Reading and account recovery remain available.'),
 local:t('Tôn trọng chính sách của kho tại trạm.','Apply the local vault policy.'),
 blocked:t('Từ chối báo cáo mới, trạm chuyển chỉ đọc khi nhận từ chối hoặc hết hạn.','Reject reports. The station becomes read-only on refusal or expiry.')}
 const status=(v:string)=><span className={'health8 '+v}><i/>{health[v]}</span>
 if(!d)return <p role="status">{error||'…'} {error&&<button className="link" onClick={refresh}>{t('Thử lại','Retry')}</button>}</p>
 if(d.kind!=='hub')return <section className="scheduleBox off8"><Globe2/><h1>{t('Trung tâm liên trạm','Station control')}</h1>
 {d.kind==='agent'?<><div className="bar7">{d.site} · {status(d.error==='monitor'?'monitor':d.health)} · {name[d.mode]} · v{d.version}</div><Wan d={d} t={t}/><p>{hint[d.mode]}</p>{d.error&&d.error!=='monitor'&&<p role="alert">{t('Lần gửi gần nhất thất bại. Kiểm tra trung tâm.','Last upload failed. Check the hub.')}</p>}</>:
 d.kind==='locked'?<><p>{t('Dùng tài khoản trưởng ca hoặc quản trị của nhóm đã cấu hình và bật xác thực hai bước.','Sign in as an enrolled team lead or admin with MFA.')}</p><button className="primary" onClick={team}>{t('Mở nhóm','Open team')}</button></>:
 <><p>{t('Phiên này chạy độc lập. Dùng cấu hình và chứng thư trạm của đơn vị để kết nối trung tâm.','Standalone session. Use your site configuration and certificates to connect.')}</p>{!me?.business&&<button className="outline" onClick={()=>show('gnoc')}>{t('Xem lịch trực','Open roster')}<ArrowRight/></button>}</>}</section>
 const sites:Any[]=d.sites
 const selected=sites.find(r=>r.site===id)||sites[0],counts=selected.counts
 const online=sites.filter(r=>r.health==='online')
 const capable=online.filter(x=>x.counts?.opened!=null)
 const remaining=drill?Math.max(0,Math.ceil((drill.until-Date.now())/1000)):0
 const total=(key:string)=>online.reduce((n,r)=>n+r.counts[key],0)
 const applied=(r:Any)=>!r.monitoring&&r.mode!=='blocked'&&r.health==='online'&&r.version===r.applied
 const choose=(r:Any)=>{pick(r.site);say('')}
 async function save(){
  if(!draft)return
  load(true)
  try{await api('fleet/control',draft);edit(undefined);await refresh()}
  catch(ex){say((ex as Error).message==='conflict'?t('Phiên bản thay đổi. Đóng rồi thử lại.','Policy changed. Close and retry.'):(ex as Error).message)}
  finally{load(false)}
 }
 return <div className="fleet8">
 <div className="opsTitle"><div><h1>{t('Trung tâm liên trạm','Station control')}</h1>
 <div className="opsMeta"><span className="example7">{d.lab?t('Diễn tập cục bộ','Local exercise'):t('Kho quản trị','Management vault')}</span><LockKeyhole/> mTLS 1.3 · {d.interval}s</div></div>
 <div className="opsToolbar"><button className="outline" onClick={refresh}><RefreshCw/>{t('Cập nhật','Refresh')}</button>{(!me?.business||info?.id)&&<button className="primary" onClick={()=>show('gnoc')}>{t('Lịch trực','Roster')}<ArrowUpRight/></button>}</div></div>
 <Wan d={d} t={t}/>
 <Totals items={[[t('Đang kết nối','Connected'),online.length+' / '+sites.length,t('Trạm đúng nhịp','On-time stations')],[t('Chờ quyết định','Undecided'),num(total('pending')),t('Ca nhập gần nhất','Latest imported shift')],[t('Cần rà soát SOC','SOC to review'),num(total('flags')-total('reviewed')),t('Đợt gần nhất mỗi trạm','Latest run per station')],[t('Đã áp dụng','Confirmed'),sites.filter(applied).length+' / '+sites.length,t('Đúng phiên bản chính sách','Current policy version')]]}/>
 {d.lab&&<div className="drill16"><div><b>{t('Diễn tập mất tín hiệu','Signal loss drill')} · {selected.site}</b>
 <span>{remaining&&drill?drill.site+' · '+t('Tự nối lại sau ','Resumes in ')+remaining+'s':t('Ngừng báo cáo 15 giây. Trễ sau 6 giây, mất tín hiệu sau 9 giây.','Pause reports for 15s. Late after 6s, offline after 9s.')}</span></div>
 <button id="interrupt16" className="outline" disabled={busy||remaining>0||selected.health!=='online'} onClick={async()=>{
 load(true)
 try{const r=await api('fleet/exercise?site='+encodeURIComponent(selected.site),{});exercise({site:selected.site,until:Date.now()+r.seconds*1000})}
 catch{fail('unavailable')}finally{load(false)}
 }}><Radio/>{t('Ngắt thử','Pause signal')}</button></div>}
 {capable.length>0&&<div className="summary16">{[[t('Sự cố mở','Open incidents'),'opened'],[t('Quá hạn','Overdue'),'late'],[t('Chưa nhận','Unassigned'),'unowned'],[t('Nguồn cần kiểm tra','Feeds to check'),'impaired']].map(([label,key])=><div key={key}><b>{capable.reduce((n,x)=>n+x.counts[key],0)}</b>{label}</div>)}<small>{capable.length} / {sites.length} {t('trạm có số liệu mới','current sites')}</small></div>}
 <div className="grid8">
 <section className="board8">
 <div className="head8"><h2>{t('Trạng thái trạm','Network status')}</h2><small><Radio/>{t('Chỉ cộng trạm đúng nhịp','On-time stations only')}</small></div>
 <div className="node8 labels8"><span>{t('Trạm','Site')}</span><span>{t('Lần nhận cuối','Last report')}</span><span>{t('Tồn ca','Pending')}</span><span>{t('Chính sách','Policy')}</span></div>
 {sites.map(r=><button key={r.site} className="node8" onClick={()=>choose(r)} aria-pressed={r===selected}>
 <span><b>{r.site}</b>{status(r.health)}</span>
 <span>{r.age===null?'—':r.age+'s'}<small>{r.observed?utc(r.observed).slice(11)+' UTC':'—'}</small></span>
 <span className="spark8">{r.counts?.pending??'—'}{r.trail&&<Trace values={r.trail}/>}</span>
 <span>{name[r.mode]}<small>{r.monitoring?t('Chỉ báo cáo','Reporting only'):applied(r)?t('Đã nhận','Confirmed'):r.mode==='blocked'?t('Từ chối tại trung tâm','Refused by hub'):t('Chờ đồng bộ','Not confirmed')} · v{r.version}</small></span><ChevronRight/></button>)}
 <small className="note8">{d.lab?t('Ba tiến trình mô phỏng. Số liệu thử thay đổi theo nhịp gửi.','Three local processes with simulated counts.'):t('Trạm trễ hoặc mất kết nối vẫn hiển thị bản tin cũ để tra cứu.','Late and offline sites show their last known values.')}</small>
 <div className="head8"><h2>{t('Lịch sử chính sách','Policy changes')}</h2><small>{t('Từ chối bản tin','Refused reports')} · {d.denied}</small></div>
 {d.history.slice(0,6).map((r:Any)=><div className="change8" key={r.site+'-'+r.version}><b>{r.site}</b><span>{name[r.mode]} · v{r.version}</span><small>{r.actor} · {utc(r.stamp)} UTC</small></div>)}
 {!d.history.length&&<p className="note8">{t('Chưa có thay đổi chính sách.','No policy changes yet.')}</p>}</section>
 <section className="panel8"><div className="head8"><h2>{selected.site}</h2>{status(selected.health)}</div>
 {counts&&selected.health!=='online'&&<div className="detailStale16">{t('Số liệu cuối trước gián đoạn. Đã loại khỏi tổng trực tuyến.','Last report before interruption. Excluded from online totals.')}</div>}
 {counts?.opened!=null&&<>{[[t('Sự cố đang mở','Open incidents'),counts.opened],[t('Quá hạn','Overdue'),counts.late],[t('Chưa nhận','Unassigned'),counts.unowned],[t('Nguồn cần kiểm tra','Sources to check'),counts.impaired+' / '+counts.sources]].map(([k,v])=><div key={k} className="fact8"><span>{k}</span><b>{v}</b></div>)}</>}
 {counts&&<>{[ [t('Thiếu bằng chứng','Evidence gaps'),counts.gaps],[t('Đã rà soát SOC','SOC reviewed'),counts.reviewed+' / '+counts.flags],[t('Tài khoản có MFA','Accounts with MFA'),counts.factors+' / '+counts.users],[t('Bản tin phiên này','Reports this session'),selected.samples] ].map(([k,v])=><div key={k} className="fact8"><span>{k}</span><b>{v}</b></div>)}</>}
 <div className="policy8"><ShieldCheck/><b>{name[selected.mode]}</b><p>{hint[selected.mode]}</p><small>{t('Phiên bản đã nhận','Last confirmed version')} · {selected.applied?'v'+selected.applied:'—'}</small></div>
 {d.canEdit&&<button id="edit8" className="primary" onClick={()=>{say('');edit({site:selected.site,mode:selected.mode,version:selected.version})}}><SlidersHorizontal/>{t('Đổi chính sách','Change policy')}</button>}
 {selected.demo&&<small className="note8">{t('Ca mẫu hoặc chưa có ca nhập thật.','Sample shift or no live shift imported.')}</small>}</section></div>
 {draft&&<Dialog title={draft.site+' · '+t('Chính sách trạm','Station policy')} close={()=>edit(undefined)}>
 <div className="radio8">{Object.keys(name).map(k=><label key={k}><input type="radio" name="policy" value={k} checked={draft.mode===k} onChange={()=>edit({...draft,mode:k})}/><span><b>{name[k]}</b><small>{hint[k]}</small></span></label>)}</div>
 <p>{t('Hiệu lực từ lần đồng bộ kế tiếp. Khi quá hạn kết nối, trạm chuyển sang chỉ đọc.','Effective at next sync. The station switches to read-only on expiry.')}</p>
 {issue&&<p className="error" role="alert">{issue}</p>}<button id="apply8" disabled={busy||draft.mode===selected.mode} className="primary" onClick={save}><Check/>{t('Áp dụng cho','Apply to')} {draft.site}</button></Dialog>}
 </div>
}

export function Signals({t,me,show,team}:Props){
 const [d,set]=useState<Any>(),[data,keep]=useState<Any>(),[error,fail]=useState(''),[modal,open]=useState(''),[busy,load]=useState(false)
 const [at,pick]=useState(0),[offset,move]=useState(0),[kind,type]=useState('ssh'),[list,history]=useState<Any[]>([])
 const [filter,only]=useState('all'),[query,search]=useState('')
 const lead=me&&['admin','lead'].includes(me.role)
 function update(r:Any,source?:Any){set(r);keep(source);pick(r.peak);move(0);only('all');search('');open('')}
 async function action(job:()=>Promise<void>){load(true);fail('');try{await job()}catch(e){fail((e as Error).message)}finally{load(false)}}
 async function initial(){await action(async()=>update(await api('signals')))}
 useEffect(()=>{initial()},[])
 async function upload(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault()
  const f=new FormData(e.currentTarget)
  await action(async()=>{
    const input={kind,data:await readPart(f.get('file') as File),year:Number(f.get('year')||2000),threshold:Number(f.get('threshold')),minutes:Number(f.get('minutes'))}
    update(await api('signals/inspect',input),input)
  })
 }
 const alert=error&&<p className="error" role="alert">{t('Không thể thực hiện','Could not complete')} · {error}</p>
 if(!d)return <div role="status">{error||'…'} {error&&<button onClick={initial}>{t('Thử lại','Retry')}</button>}</div>
 const uploadForm=<form className="form7" id="file8" onSubmit={upload}>
 <p>{t('Chỉ dùng bản xuất được phép. Loại dữ liệu định danh, khóa và thông tin bí mật trước khi nhập.','Use authorized, de-identified exports without secrets.')}</p>
 <label>{t('Nguồn','Format')}<select name="kind" value={kind} onChange={e=>type(e.target.value)}><option value="ssh">OpenSSH · log / tar.gz</option><option value="entra">Entra ID · JSON</option><option value="windows">Windows 4624 / 4625 · JSON</option></select></label>
 <label>{t('Tệp tối đa 16 MiB','Up to 16 MiB')}<input type="file" name="file" required/></label>
 {kind==='ssh'&&<label>{t('Năm của dòng đầu','First year')}<input name="year" type="number" defaultValue="2000" min="1970" max="2099" required/></label>}
 <div className="fields7"><label>{t('Số lỗi tối thiểu','Minimum failures')}<input name="threshold" type="number" required defaultValue="5" min="2" max="50"/></label>
 <label>{t('Cửa sổ (phút)','Minutes')}<input name="minutes" type="number" defaultValue="10" min="1" max="60" required/></label></div>
 <button className="primary" disabled={busy}>{busy?t('Đang đọc…','Reading…'):t('Phân tích tại máy','Analyze locally')}</button></form>
 if(d.origin==='empty')return <section className="empty9">
 <ShieldCheck/><h1>{t('Giám sát đăng nhập','Sign-in review')}</h1>
 <p>{t('Chưa có bản tổng hợp trong kho nhóm. Dùng bản xuất OpenSSH, Entra ID hoặc Windows 4624/4625 đã loại định danh.','No sign-in summaries yet. Import a de-identified OpenSSH, Entra ID or Windows 4624/4625 export.')}</p>
 {me?.role!=='viewer'&&<button className="primary" id="upload8" onClick={()=>open('import')}><FileInput/>{t('Đọc nhật ký','Load events')}</button>}
 {modal==='import'&&<Dialog title={t('Đọc nhật ký','Load events')} close={()=>{if(!busy)open('')}}>{uploadForm}{alert}</Dialog>}</section>
 const ssh=d.kind==='ssh',stats=d.stats,bins:number[][]=d.series
 const time=(v:number)=>{const z=new Date(v*1000).toISOString();return z.slice(8,10)+'/'+z.slice(5,7)+' '+z.slice(11,16)}
 const label=({sample:t('Dữ liệu mô phỏng','Simulated'),research:t('Loghub · Nghiên cứu','Loghub · Research'),file:t('Tệp cục bộ','Local file'),vault:t('Đợt đã lưu','Saved run')+' #'+d.run} as Any)[d.origin]
 const n=bins.length,group=Math.max(1,Math.ceil(n/100)),max=bins[d.peak][0]||1
 const current=bins[at],since=d.base+at*d.step
 const groups=Array.from({length:Math.ceil(n/group)},(_,i)=>{
   const start=i*group
   const rows=bins.slice(start,start+group)
   const high=Math.max(...rows.map(a=>a[0]))
   return {index:start+rows.findIndex(a=>a[0]===high),value:high,empty:rows.every(a=>!a[0]&&!a[1])}
 })
 const items:Any[]=d.events.filter((r:Any)=>(filter==='all'||filter===r.reason||filter==='open'&&!d.reviews?.[r.id])&&r.id.toLowerCase().includes(query.trim().toLowerCase()))
 const event=d.events.find((r:Any)=>r.id===modal)
 const focus=(r:Any)=>pick(Math.floor((r.at-d.base)/d.step))
 const title=(r:Any)=>r.reason==='after'?t('Thành công sau chuỗi lỗi','Success after failures'):t('Nhiều lần thất bại','High failure volume')
 const verdicts:Any={investigate:t('Điều tra','Investigate'),expected:t('Đã giải thích','Expected'),uncertain:t('Thiếu bằng chứng','Insufficient evidence')}
 function close(){if(!busy){fail('');open('')}}
 return <div className="signal8">
 <div className="opsTitle"><div><h1>{t('Giám sát đăng nhập','Sign-in review')}</h1>
 <div className="opsMeta"><span className="example7">{label}</span>{ssh?'OpenSSH':d.kind==='windows'?'Windows':'Entra ID'} · {time(d.start)} → {time(d.end)} {ssh?t('giờ nguồn','source time'):'UTC'}</div></div>
 <div className="opsToolbar">{me&&<button className="outline" id="signalRuns" disabled={busy} onClick={()=>action(async()=>{history(await api('signals/runs'));open('history')})}><History/>{t('Lịch sử','History')}</button>}
 <button className="outline" onClick={()=>open('method')}><Info/>{t('Cách tính','Method')}</button>
 {me?.role!=='viewer'&&<button className="primary" id="upload8" onClick={()=>{fail('');open('import')}}><FileInput/>{t('Đọc nhật ký','Load events')}</button>}</div></div>
 {!modal&&alert}
 {stats.partial||stats.malformed||stats.omitted?<p className="warn">{t('Chưa đầy đủ','Partial input')} · {stats.partial?'nextLink · ':''}{stats.malformed} {t('dòng sai','invalid')} · {stats.omitted} {t('ngoài danh sách','omitted')}</p>:null}
 {data&&<div className="preview7 bar7"><button className="outline" id="save8" disabled={busy||!!stats.partial||!!stats.malformed||!!stats.omitted} onClick={()=>me?action(async()=>{const r=await api('signals/register',{...data,digest:d.digest});update(await api('signals/runs/'+r.run))}):team}>{me?t('Lưu số liệu tổng hợp','Save summary'):t('Vào nhóm để lưu','Team sign-in')}</button><small>{t('Chưa lưu · Không ghi log gốc','Preview · Raw log excluded')}</small><button className="link" onClick={initial}>{t('Về dữ liệu đầu','Reset')}</button></div>}
 <Totals items={[[t('Dòng đã đọc','Input rows'),num(stats.rows),num(stats.other)+t(' dòng khác',' other rows')],[t('Thất bại','Unsuccessful'),num(stats.failed),num(stats.unlinked)+t(' kết quả thiếu liên kết',' outcomes without keys')],[t('Thành công','Successful'),num(stats.success),num(d.chains)+t(' sau chuỗi lỗi',' after failure runs')],[t('Cần rà soát','Review queue'),num(d.flagged-Object.keys(d.reviews||{}).length),num(d.flagged-d.chains)+t(' khung có ≥ 1.000 lỗi',' windows with ≥ 1,000 failures')]]}/>
 <div className="grid8 signalGrid8">
 <section className="board8">
 <div className="head8"><h2>{t('Lần xác thực thất bại','Failed authentication')}</h2><button className="link" onClick={()=>pick(d.peak)}>{t('Đến đỉnh','Peak')} · {num(max===1?bins[d.peak][0]:max)}<ArrowUpRight/></button></div>
 <div className="hist8">{groups.map(({index,value,empty},i)=>
 <button key={i} aria-label={time(d.base+index*d.step)+' · '+value} title={time(d.base+index*d.step)+' · '+value} aria-pressed={Math.floor(at/group)===i} onClick={()=>pick(index)}><i className={empty?'none8':value>=1000?'high8':''} style={{height:value?Math.max(2,100*value/max)+'%':'2px'}}/></button>)}</div>
 <div className="time8">{[0,.25,.5,.75,1].map(k=><small key={k}>{time(d.base+Math.round(k*(n-1))*d.step).slice(0,n*d.step>86400*4?5:11)}</small>)}</div>
 <div className="bar7 key8"><span>{t('Dưới ngưỡng','Below threshold')}</span><span>≥ 1.000</span><small>{t('Mỗi cột lấy đỉnh của','Maximum of')} {group} × {d.step/60} {t('phút','min')}</small></div>
 </section>
 <section className="panel8 summary8"><div className="head8"><h2>{time(since)}</h2><div className="stepper"><button className="tool" aria-label="−" disabled={!at} onClick={()=>pick(at-1)}><ChevronLeft/></button><button className="tool" aria-label="+" disabled={at===n-1} onClick={()=>pick(at+1)}><ChevronRight/></button></div></div>
 <small>{d.step/60} {t('phút','min')} · {ssh?t('Chưa rõ múi giờ','Zone unknown'):'UTC'}</small>
 {[t('Thất bại','Failed'),t('Thành công','Success'),t('Mục cần xem','Review items')].map((name,i)=><div className="fact8" key={name}>{name}<b>{num(current[i])}</b></div>)}
 <input aria-label={t('Chọn khung','Select window')} type="range" min={0} max={n-1} value={at} onChange={e=>pick(+e.target.value)}/>
 {!current[0]&&!current[1]&&<small>{t('Không có kết quả xác thực trong khung.','No authentication outcomes in this window.')}</small>}</section></div>
 <div className="head8 listHead8"><h2>{t('Hàng chờ kiểm tra','Review queue')} · {items.length}</h2>
 <div className="bar7"><input className="alias8" aria-label={t('Mã mục','Item ID')} placeholder={t('Tìm mã','Find ID')} value={query} onChange={e=>{search(e.target.value);move(0)}}/>
 <select value={filter} aria-label={t('Loại','Type')} onChange={e=>{only(e.target.value);move(0)}}><option value="all">{t('Tất cả','All')}</option><option value="volume">{t('Lượng lỗi','Volume')}</option><option value="after">{t('Sau chuỗi lỗi','After failures')}</option>{d.run&&<option value="open">{t('Chưa kết luận','Open')}</option>}</select></div></div>
 {items.slice(offset,offset+8).map(r=><button key={r.id} className="event8" onClick={()=>{focus(r);open(r.id)}}><b>{r.id}</b><span>{title(r)}</span><span>{time(r.at)}</span><span>{num(r.n)} {t('lỗi','failures')}</span><small>{d.reviews?.[r.id]?verdicts[d.reviews[r.id].verdict]:t('Xem căn cứ','Evidence')}</small><ArrowRight/></button>)}
 {!items.length&&<p className="note8">{t('Không có mục theo bộ lọc này.','No matching items.')}</p>}
 <div className="bar7 foot7"><span>{t('Chỉ là gợi ý kiểm tra.','Review leads only.')}</span><button className="tool" disabled={!offset} onClick={()=>move(offset-8)} aria-label="−8"><ChevronLeft/></button><button className="tool" disabled={offset+8>=items.length} onClick={()=>move(offset+8)} aria-label="+8"><ChevronRight/></button></div>
 {modal&&<Dialog title={event?event.id+' · '+title(event):modal==='history'?t('Bản đã lưu','Saved summaries'):modal==='import'?t('Đọc nhật ký','Import events'):t('Nguồn và cách tính','Source and method')} close={close}>
 {modal==='import'&&uploadForm}
 {modal==='method'&&<div className="form7"><p>{t('Đếm lần thành công sau ít nhất','Count success after at least')} {d.threshold} {t('lần lỗi của cùng tài khoản và nguồn trong','failures for the same account and source within')} {d.minutes} {t('phút. Thành công đặt lại chuỗi.','minutes. Success resets the sequence.')}</p>
 <p>{t('Mỗi khung từ 1.000 lỗi tạo một mục rà soát. Khung trống có thể do thiếu nhật ký. Không suy ra xâm nhập từ tần suất.','Every bin with 1,000 or more failures is queued. Empty windows can reflect missing records. Volume alone does not establish compromise.')}</p>
 {d.origin==='research'&&<small>Loghub · Zhu, He, He, Liu & Lyu · ISSRE 2023 · Zenodo 8196385 · {t('Chỉ nghiên cứu. Không rõ năm và múi giờ.','Research only. Year and time zone unknown.')}</small>}<small>SHA-256</small><code>{d.digest}</code></div>}
 {modal==='history'&&(!list.length?<p>{t('Chưa có dữ liệu.','No saved runs.')}</p>:list.map(v=><button key={v.id} className="choice" onClick={()=>action(async()=>update(await api('signals/runs/'+v.id)))}>#{v.id} · {utc(v.stamp)} UTC · {v.actor}</button>))}
 {event&&<><h3>{time(event.at)} · {num(event.n)} {t('lỗi','failures')}</h3>
 <p className="origin8">{event.reason==='after'?<>{t('Bản ghi lỗi đầu tiên','First failure record')} #{event.firstRow} · {time(event.first)}<br/>{t('Bản ghi thành công','Successful record')} #{event.row} · {time(event.at)}</>:<>{time(event.at)} → {time(event.at+d.step)} · {ssh?t('giờ nguồn','source time'):'UTC'}</>}</p>
 <p>{event.reason==='after'?t('Cùng tài khoản và nguồn có nhiều lần lỗi trước thành công. Đối chiếu thay đổi mật khẩu và phiên đăng nhập.','Verify password changes and session records for this account and source.'):t('Đối chiếu mức tải thường lệ, tình trạng nguồn và lịch bảo trì.','Check baseline traffic, feed status and maintenance windows.')}</p>
 {d.reviews?.[event.id]?<p className="ok">{verdicts[d.reviews[event.id].verdict]} · {d.reviews[event.id].ref} · {d.reviews[event.id].actor}</p>:
 d.run&&lead?<form className="form7" id="decision8" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);action(async()=>{await api('signals/decide',{run:d.run,alias:event.id,...Object.fromEntries(f.entries())});update(await api('signals/runs/'+d.run))})}}>
 <label>{t('Phân loại','Verdict')}<select name="verdict">{Object.keys(verdicts).map(k=><option key={k} value={k}>{verdicts[k]}</option>)}</select></label>
 <label>{t('Mã ticket đối chiếu','Ticket reference')}<input name="ref" required minLength={2} maxLength={40}/></label><button disabled={busy} className="primary">{t('Lưu kết luận một lần','Save once')}</button></form>:
 <small>{t('Ghi kết luận trên đợt đã lưu bằng quyền trưởng ca hoặc quản trị.','Use a saved run and lead or admin role to record a review.')}</small>}</>}
 {alert}</Dialog>}
 </div>
}
