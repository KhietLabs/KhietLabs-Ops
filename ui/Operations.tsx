import React,{useState,useEffect} from 'react'
import {Globe2,ChevronLeft,ChevronRight,Clock3,Sun,Moon,RotateCcw,ArrowRight,ArrowUpRight,Signal,SlidersHorizontal,Plus,Trash2,Check,MapPin,ArrowRightLeft,ShieldCheck,Database,FileInput,Network,Download,CalendarDays,Info,Upload} from 'lucide-react'
import {Any,api,clock,readPart} from './types'
import {Dialog} from './Forms'
import {Fleet,Signals} from './Regional'
import './regional.css'
import {Cases} from './Cases'
import {Adjust,Week} from './Continuity'
import './p7.css'
import {Relay} from './Relay'
type Text=(vi:string,en:string)=>string
type Props={t:Text,info:Any,me?:Any,label:(x:string)=>string,visit:(key:string)=>void,demo:()=>Promise<void>,team:()=>void,screen:string,show:(s:string)=>void}
function fmt(v:string){return v.slice(8,10)+'/'+v.slice(5,7)+' '+v.slice(11,16)}
function min(n:number){return Math.floor(n/60)+'h '+String(n%60).padStart(2,'0')+'m'}
function size(n:number){return 100*n/1440+'%'}
function Metrics({rows}:{rows:any[][]}){
 return <div className="opsNumbers">{rows.map(([name,val,hint])=><div key={name}><span>{name}</span><strong>{val}</strong><small>{hint}</small></div>)}</div>
}
function Rota({t,info,me,show}:Props){
 const [weekly,week]=useState(false),[adjust,adjusting]=useState(false)
 const [data,set]=useState<Any>(),[delta,shift]=useState(0),[live,toggle]=useState(false),[tick,reload]=useState(0)
 const [error,fail]=useState(''),[draft,edit]=useState<Any[]>(),[saving,save]=useState(false)
 useEffect(()=>{if(!live)return;const id=setInterval(()=>reload(n=>n+1),60000);return()=>clearInterval(id)},[live])
 useEffect(()=>{let keep=true;fail('')
 api(info.id+'/rota?delta='+delta+'&live='+live+'&week='+weekly).then(res=>{if(keep)set(res)}).catch(e=>{if(keep)fail(e.message)})
 return()=>{keep=false}},[info.id,delta,live,tick,weekly])
 const patch=(i:number,k:string,v:string)=>edit(draft!.map((r,j)=>i===j?{...r,[k]:v}:r))
 const savePlan=async()=>{save(true)
 try{await api('rota',{sites:draft,version:data!.version});edit(undefined);reload(x=>x+1)}
 catch(e){fail((e as Error).message)}finally{save(false)}}
 if(!data)return <p role="status">{error||'…'}</p>
 const editor=draft&&<Dialog title={t('Lịch trực hằng ngày','Daily coverage')} close={()=>{edit(undefined);fail('');reload(n=>n+1)}}>
 <p>{t('Mỗi dòng là một kíp. Dùng tên múi giờ IANA và giờ địa phương. Giờ kết thúc nhỏ hơn giờ bắt đầu nghĩa là qua đêm.','Use IANA time zones and local hours. Earlier end times indicate overnight shifts.')}</p>
 <div className="editRows">{draft.map((r,i)=><div key={i}>{['site','zone','start','stop'].map((k,j)=><label key={k}>{[t('Mã','Site'),t('Múi giờ','Time zone'),t('Vào','Start'),t('Ra','End')][j]}<input type={j<2?'text':'time'} value={r[k]} maxLength={j===0?14:72} onChange={e=>patch(i,k,e.target.value)}/></label>)}<button disabled={draft.length===1} className="tool" onClick={()=>edit(draft.filter((_,j)=>j!==i))} aria-label={t('Bỏ kíp','Remove shift')}><Trash2/></button></div>)}</div>
 {error&&<p className="error" role="alert">{error==='conflict'?t('Lịch đã thay đổi. Đóng và mở lại để cập nhật.','Schedule changed. Close and reopen to refresh.'):error==='override_site'?t('Hủy điều chỉnh trước khi bỏ kíp.','Undo overrides before removing a site.'):t('Kiểm tra mã kíp, múi giờ và giờ trực.','Check site codes, zones and hours.')} · {error}</p>}
 <div className="line"><button className="outline" disabled={draft.length>=16} onClick={()=>edit([...draft,{site:'',zone:'Asia/Tokyo',start:'09:00',stop:'17:00'}])}><Plus/>{t('Thêm kíp','Add shift')}</button><button className="push primary" id="saveRoster" onClick={savePlan} disabled={saving}><Check/>{t('Lưu lịch','Save schedule')}</button></div>
 </Dialog>
 if(data.empty)return <section className="empty9"><CalendarDays/><h1>{t('Thiết lập lịch trực','Set up coverage')}</h1>
 <p>{t('Chưa có kíp trực tại đơn vị. Trưởng ca hoặc quản trị có thể đặt giờ và múi giờ cho từng trạm.','No schedules yet. A lead or administrator can add local shifts and time zones.')}</p>
 {['lead','admin'].includes(me?.role)&&<button className="primary" id="plan" onClick={()=>edit([{site:'',zone:'Asia/Ho_Chi_Minh',start:'08:00',stop:'17:00'}])}><Plus/>{t('Tạo lịch trực','Create schedule')}</button>}{editor}</section>
 const local=(n:number)=>new Date(Date.parse(data.origin)+60000*n).toISOString()
 const online=data.sites.filter((s:Any)=>s.on)
 const next=data.sites.flatMap((s:Any)=>s.spans.filter(([a]:number[])=>a>360).map(([a]:number[])=>[s.site,a])).sort((a:any,b:any)=>a[1]-b[1])[0]
 const time=data.at.slice(11,16)
 const colors=['jade','azure','iris','sunset']
 return <>
 <div className="opsTitle"><div><h1>{t('Điều phối liên vùng','Regional coverage')}</h1>
 <div className="opsMeta"><CalendarDays/>{fmt(data.at)} UTC · {live?t('Theo giờ máy','System time'):t('Theo giờ chốt','At shift cutoff')} {delta!==0&&' · '+(delta>0?'+':'−')+min(Math.abs(delta))}</div></div>
 <div className="opsToolbar"><div className="switch5"><button aria-pressed={!live} onClick={()=>{toggle(false);shift(0)}}>{t('Mốc chốt','Cutoff')}</button><button aria-pressed={live} onClick={()=>{toggle(true);shift(0)}}>{t('Hiện tại','Now')}</button></div>
 <button className="outline" id="week7" aria-pressed={weekly} onClick={()=>{if(!weekly)shift(0);week(!weekly)}}><CalendarDays/>{weekly?t('24 giờ','24 hours'):t('7 ngày','7 days')}</button>
 {(!me||['admin','lead'].includes(me.role))&&<><button className="outline" id="adjust7" onClick={()=>adjusting(true)}><Clock3/>{t('Đổi ca','Override')}{data.exceptions.length?' · '+data.exceptions.length:''}</button><button id="plan" className="outline" onClick={()=>edit(data.sites.map(({site,start,stop,zone}:Any)=>({site,start,stop,zone})))}><SlidersHorizontal/>{t('Chỉnh lịch','Edit schedule')}</button></>}</div></div>
 {error&&!draft&&<p role="alert">{error}</p>}
 {weekly&&data.week.length>0?<Metrics rows={[
 [t('Trạm tham gia','Sites'),data.sites.length,t('Lịch theo UTC','UTC schedule')],
 [t('Ngày thiếu kíp','Days with gaps'),data.week.filter((d:Any)=>d.uncovered).length+' / 7',t('Có ít nhất một khoảng trống','At least one uncovered minute')],
 [t('Giờ giao nhau','Overlap'),min(data.week.reduce((n:number,d:Any)=>n+d.overlap,0)),t('Trong 7 ngày','Over 7 days')],
 [t('Giờ trống','Uncovered'),min(data.week.reduce((n:number,d:Any)=>n+d.uncovered,0)),t('Trong 7 ngày','Over 7 days')]]}/>:<Metrics rows={[
 [t('Đang trong ca','On duty'),online.length+' / '+data.sites.length,online.map((r:Any)=>r.site).join(' · ')||t('Không có kíp','No coverage')],
 [t('Bắt đầu tiếp theo','Next shift'),next?next[0]:'—',next?fmt(local(next[1]))+' UTC':'—'],
 [t('Giờ giao nhau','Overlapping shifts'),min(data.overlap),t('Ít nhất hai kíp','At least two teams')],
 [t('Chưa có kíp trực','Uncovered'),<span className={data.uncovered?'warn':'ok'}>{min(data.uncovered)}</span>,t('Trong 24 giờ hiển thị','Over the visible 24 hours')]]}/>}
 {adjust&&<Adjust data={data} t={t} close={()=>{adjusting(false);reload(x=>x+1)}}/>}
 {weekly?<Week data={data} t={t} jump={minutes=>{shift(Math.min(10080,Math.max(-10080,delta+minutes)));week(false)}}/>:<section className="scheduleBox">
 <div className="schedHead"><h2>{t('Lịch trực 24 giờ','24-hour roster')}</h2><div className="stepper">
 <button className="tool" disabled={delta<=-10080} onClick={()=>shift(Math.max(-10080,delta-60))} aria-label="−1h"><ChevronLeft/></button>
 <button className="link" onClick={()=>shift(0)}><RotateCcw/>{t('Đặt lại','Reset')}</button>
 <button className="tool" disabled={delta>=10080} onClick={()=>shift(Math.min(10080,delta+60))} aria-label="+1h"><ChevronRight/></button></div></div>
 <div className="schedule">
 <div className="schedRow axis"><small>{t('ĐỊA ĐIỂM · GIỜ ĐỊA PHƯƠNG','SITE · LOCAL TIME')}</small><div className="zoneTrack">{Array.from({length:9},(_,i)=><button key={i} onClick={()=>shift(Math.min(10080,Math.max(-10080,delta+i*180-360)))} className={i===2?'axisNow':''} style={{left:size(i*180)}}>{local(i*180).slice(11,16)}</button>)}</div><small>UTC</small></div>
 {data.sites.map((r:Any,i:number)=><div key={r.site} className={'schedRow '+colors[i%4]}>
 <div className="city"><span className="siteSymbol">{Number(r.local.slice(11,13))>=6&&Number(r.local.slice(11,13))<18?<Sun/>:<Moon/>}</span><div><b>{r.site}{r.adjusted?' *':''}</b><small>{r.zone==='Asia/Ho_Chi_Minh'?t('Việt Nam','Vietnam'):r.zone.split('/').at(-1).replaceAll('_',' ')}</small></div><div className="cityClock"><b>{r.local.slice(11,16)}</b><small>{r.local.slice(8,10)}/{r.local.slice(5,7)}</small></div></div>
 <div className="zoneTrack" aria-label={r.zone+' '+r.start+' – '+r.stop} title={r.zone+' · '+r.start+' – '+r.stop}>
 {data.gaps.map(([x,y]:number[])=><i key={x} className="slotGap" style={{left:size(x),width:size(y-x)}}/>)}
 {r.spans.map(([x,y]:number[])=><i className={'slot '+(r.on?'active':'')} key={x} style={{left:size(x),width:size(y-x)}}>{y-x>300?<span>{r.adjusted?t('Đã điều chỉnh','Adjusted'):r.start+' – '+r.stop}</span>:''}</i>)}
 <i className="zoneMark"/></div>
 <div className={'siteFlag '+(r.on?'ok':'muted')}><i/>{r.on?t('Trong ca','On duty'):t('Ngoài ca','Off duty')}</div></div>)}
 <div className="schedRow overlap"><span>{t('Giao ca','Overlap')}</span><div className="zoneTrack">{data.shared.map(([x,y]:number[])=><i key={x} className="slot" style={{left:size(x),width:size(y-x)}} title={fmt(local(x))+' – '+fmt(local(y))+' UTC'}/>)}<i className="zoneMark"/></div><small>≥ 2</small></div>
 </div>
 <div className="rosterNote"><Clock3/>{data.exceptions.length>0&&t('* Có điều chỉnh · ','* Includes overrides · ')}{data.version===0?t('Lịch mẫu','Sample schedule'):t('Lịch nội bộ','Saved plan')} · {t('Giờ trên dải màu là giờ địa phương. Trục chung dùng UTC.','Colored labels use local hours. The shared axis uses UTC.')} {data.gaps.length>0&&<b className="warn">{t('Khoảng trống','Gap')} {data.gaps.map(([a,b]:number[])=>fmt(local(a))+' – '+fmt(local(b))).join(', ')} UTC</b>}</div>
 </section>}
 <div className="opsBottom"><div><span className="muted">{t('Ca đang xem','Current shift')}</span><b>{info.name} · {clock(info.cutoff)} ICT</b></div><div><span className="muted">{t('Việc chưa quyết định','Undecided')}</span><b>{info.pending}</b></div><div><span className="muted">{t('Thiếu chứng cứ','Gaps')}</span><b>{info.gap_ids}</b></div>
 <button className="primary" onClick={()=>show('relay')}><ArrowRightLeft/>{t('Chuyển bản tin','Transfer briefing')}</button></div>
 {editor}
 </>
}
function Workload({t,me}:Props){
 const [data,update]=useState<Any>(),[selection,pick]=useState(0),[range,span]=useState(90),[metric,choose]=useState('work')
 const [busy,load]=useState(false),[user,local]=useState(false),[error,fail]=useState('')
 async function inspect(f?:File){
  load(true);fail('')
  try{
   const r=f?await api('tickets/analyze',{data:await readPart(f)}):await api('tickets')
   update(r);pick(r.cuts.findIndex((x:Any)=>x.work===r.peak));local(!!f)
  }catch(e){fail((e as Error).message)}finally{load(false)}
 }
 useEffect(()=>{if(!me?.business)inspect()},[])
 const cuts:Any[]=data?.cuts||[],current=cuts[selection],start=Math.min(Math.max(0,cuts.length-range),Math.max(0,selection-Math.floor(range/2)))
 const sample=cuts.slice(start,start+range),peak=Math.max(1,...sample.map(c=>c[metric]))
 const num=(n:number)=>n.toLocaleString(t('vi-VN','en-US'))
 return <>
 <div className="opsTitle"><div><h1>{t('Tồn đọng qua ca','Shift backlog')}</h1><div className="opsMeta"><Database/>{user?t('CSV tại máy','Local CSV'):me?.business?'ServiceNow · CSV / ZIP':'ServiceNow · UCI 498'} {data&&' · '+data.start.slice(0,10)+' → '+cuts.at(-1)!.time.slice(0,10)}</div></div>
 <div className="opsToolbar">{!me?.business&&user&&<button className="link" onClick={()=>inspect()} disabled={busy}>UCI 498</button>}
 <label className="outline fileBtn"><FileInput/>{t('Đọc CSV / ZIP','Load CSV / ZIP')}<input type="file" accept=".csv,.zip" disabled={busy} onChange={e=>{const f=e.target.files?.[0];if(f)inspect(f);e.target.value=''}}/></label></div></div>
 {error&&<p className="error" role="alert">{t('Chưa đọc được tệp theo mẫu UCI 498','Cannot read UCI 498 format')} · {error}</p>}
 {busy&&<p role="status">{t('Đang đối chiếu lịch sử ticket…','Processing ticket history…')}</p>}
 {data&&current&&!busy&&<>
 <Metrics rows={[[t('Ticket','Tickets'),num(data.tickets),num(data.rows)+t(' cập nhật',' updates')],[t('Phân công lại','Reassigned'),num(data.rerouted),t('Ít nhất một lần','At least once')],[t('Quay về nhóm trước','Returned to prior group'),num(data.returned),t('Theo lịch sử nhóm','By group history')],[t('Mở lại','Reopened'),num(data.reopened),t('Theo bộ đếm của nguồn','From source counter')]]}/>
 <div className="workGrid"><section className="scheduleBox"><div className="schedHead"><h2>{t('Khối lượng theo mốc','Work at cutoff')}</h2>
 <select aria-label={t('Chỉ số','Metric')} value={metric} onChange={e=>choose(e.target.value)}>{[['work',t('Chưa xử lý xong','Unresolved')],['unowned',t('Chưa rõ người nhận','Owner unknown')],['urgent',t('Ưu tiên 1–2','Priority 1–2')],['changed',t('Đổi nhóm','Group changes')]].map(([k,v])=><option value={k} key={k}>{v}</option>)}</select>
 <select value={range} aria-label={t('Khoảng nhìn','Range')} onChange={e=>span(+e.target.value)}><option value="21">{t('7 ngày','7 days')}</option><option value="90">{t('30 ngày','30 days')}</option></select></div>
 <div className="bars6">{[0,.25,.5,.75,1].map(p=><div key={p} style={{bottom:100*p+'%'}}><span>{num(Math.round(p*peak))}</span></div>)}
 {sample.map((v,i)=><button key={v.time} aria-pressed={i+start===selection} aria-label={fmt(v.time)+' · '+v[metric]} title={fmt(v.time)+' · '+v[metric]} onClick={()=>pick(start+i)}><i style={{height:100*v[metric]/peak+'%'}}/>{i%Math.ceil(range/5)===0&&<time>{fmt(v.time).slice(0,5)}</time>}</button>)}</div>
 <div className="range6"><button className="tool" onClick={()=>pick(Math.max(0,selection-range))} aria-label="−"><ChevronLeft/></button><input aria-label={t('Chọn mốc giờ','Select cutoff')} type="range" min={0} max={cuts.length-1} value={selection} onChange={e=>pick(+e.target.value)}/><button className="tool" onClick={()=>pick(Math.min(cuts.length-1,selection+range))} aria-label="+"><ChevronRight/></button></div>
 <div className="schedHead"><small>{selection+1} / {cuts.length} {t('mốc','cuts')}</small><button className="link" onClick={()=>{choose('work');pick(cuts.findIndex(c=>c.work===data.peak))}}>{t('Đến đỉnh tồn','Peak backlog')} <ArrowUpRight/></button></div></section>
 <section className="scheduleBox workCut"><div className="schedHead"><h2>{fmt(current.time)} · {current.time.slice(0,4)}</h2><button className="tool" disabled={!selection} onClick={()=>pick(selection-1)} aria-label="−8h"><ChevronLeft/></button><button className="tool" disabled={selection===cuts.length-1} onClick={()=>pick(selection+1)} aria-label="+8h"><ChevronRight/></button></div>
 <small>{t('Giờ nguồn · Chưa rõ múi giờ','Source time · Zone unknown')} {!current.complete&&t('· Mốc lẻ','· Partial')}</small>
 {Object.entries({work:t('Chưa xử lý xong','Unresolved'),unowned:t('Chưa rõ người nhận','Owner unknown'),urgent:t('Ưu tiên 1–2','Priority 1–2'),uncertain:t('Trạng thái chưa rõ','Unknown state'),changed:t('Đổi nhóm trong kỳ','Group changed'),first:t('Ghi nhận mới','Newly seen'),updates:t('Cập nhật trong kỳ','Updates')}).map(([k,v])=><p key={k}>{v}<b className={k===metric?'ok':''}>{num(current[k])}</b></p>)}</section></div>
 {current.after8?<section className="outcome7"><div><h2>{t('Sau 8 giờ','Eight hours later')}</h2><small>{t('Cùng nhóm ticket tại hai mốc','Same cohort at two cutoffs')}</small></div>
 <div><b>{num(current.after8.still)} / {num(current.work)}</b><small>{t('Vẫn tồn','Still open')}</small></div>
 <div><b>{num(current.after8.out)}</b><small>{t('Ra khỏi tồn','No longer open')}</small></div>
 <div><b>{num(current.after8.gained)} / {num(current.unowned)}</b><small>{t('Từ chưa rõ sang có người nhận, còn mở','Newly assigned, still open')}</small></div></section>:<p className="rosterNote">{t('Chưa đủ 8 giờ tiếp theo để đối chiếu.','Less than eight hours of follow-up.')}</p>}
 <p className="rosterNote"><Info/>{t('Mỗi 8 giờ, lấy trạng thái cuối đã biết. Loại các ticket đã giải quyết hoặc đã đóng. Quay về nhóm cũ cần đối chiếu thêm.','Every 8 hours, take the last known state. Resolved and closed records are excluded. Group returns require context.')}</p>
 {!user&&<small>Amaral, Fantinato & Peres · UCI Machine Learning Repository · DOI 10.24432/C57S4H · CC BY 4.0 · {t('Đã tổng hợp','Aggregated')}</small>}
 </>}
 </>
}
function Triage({info,t,me,visit,demo}:Props){
 const [data,set]=useState<Any>(),[error,fail]=useState(''),[rev,load]=useState(0),[waiting,pause]=useState(false)
 const [filter,choose]=useState('all')
 const rows:Any[]=data?.items||[]
 const evidence:Any={actor:t('Tài khoản','Actor'),device_ref:t('Thiết bị','Device'),trace_ref:t('Truy vết','Trace'),session_ref:t('Phiên','Session')}
 useEffect(()=>{let mounted=true;api(info.id+'/triage').then(r=>{if(mounted)set(r)}).catch(e=>fail(e.message));return()=>{mounted=false}},[info.id,rev])
 const decide=async(r:Any,decision:string)=>{pause(true);fail('')
 try{await api(info.id+'/triage',{left:r.left.id,right:r.right.id,decision});load(rev+1)}
 catch(e){fail((e as Error).message)}finally{pause(false)}}
 return <><div className="opsTitle"><div><h1>{t('Liên hệ đăng nhập','Sign-in relationships')}</h1>
 <div className="opsMeta"><ShieldCheck/>{info.name} · {data?.logins??'…'} {t('lượt có đủ thông tin','eligible sign-ins')} · {data?.split??0} {t('đã tách','isolated')}</div></div>
 {!me?.business&&me?.role!=='viewer'&&<button className="outline" id="lab6" onClick={demo}>{t('Mở ca SOC mẫu','Open sample SOC shift')}<ArrowRight/></button>}</div>
 <p className="rosterNote"><Info/>{t('Cùng thiết bị có thể là máy dùng chung. Kết luận chỉ lưu cho từng cặp, không đổi dữ liệu gốc hay điều kiện nhận ca.','Devices can be shared. Pair decisions do not alter original records or sign-off rules.')}</p>
 {error&&<p className="error" role="alert">{error}</p>}
 {data?.limited&&<p className="warn">{t('Đã chạm giới hạn rà soát. Tách ca để kiểm tra tiếp.','Review limit reached. Split the input to continue.')}</p>}
 {data?.items.length===0&&<div className="opsEmpty"><Network/><h2>{t('Chưa có cặp phù hợp trong ca','No matching pairs for this shift')}</h2><p>{t('Chọn ca có nhật ký đăng nhập để xem liên hệ.','Choose a shift with sign-in records.')}</p></div>}
 {rows.length>0&&<div className="pairTabs">{[['all',t('Tất cả','All'),rows.length],['verify',t('Cần xác minh','To verify'),rows.filter(r=>r.reason==='device_review'&&!r.review).length],['done',t('Đã kết luận','Reviewed'),rows.filter(r=>r.review).length]].map(([k,v,n])=><button key={k} aria-pressed={filter===k} onClick={()=>choose(String(k))}>{v} · {n}</button>)}</div>}
 {rows.filter(r=>filter==='all'||(filter==='done'?!!r.review:r.reason==='device_review'&&!r.review)).map((r:Any)=><section className="link6" key={r.left.id+'-'+r.right.id}><div className="pair6">
 <div><b className={r.reason==='device_review'?'warn':'ok'}>{({device_review:t('Cần xác minh thiết bị','Review device'),trace_ref:t('Trùng mã truy vết','Same trace'),session_ref:t('Cùng phiên','Same session'),entity:t('Cùng dịch vụ','Same service')} as Any)[r.reason]}</b>
 <small>{t('Cách nhau ','Gap ')}{r.seconds} {t('giây','seconds')}</small></div>
 {[r.left,r.right].map((v:Any)=><div key={v.id}><button className="link" onClick={()=>visit(v.id)}>{v.id}<ArrowUpRight/></button><small>{v.service.toUpperCase()} · {clock(v.at)} ICT</small></div>)}
 <div>{r.review?<><b>{r.review.decision==='linked'?t('Có liên hệ','Related'):t('Tách biệt','Separate')}</b><small>{r.review.actor} · {clock(r.review.stamp,true)}</small></>:!data?.locked&&(!me||['lead','admin'].includes(me.role))?<div className="opsToolbar"><button className="outline" disabled={waiting} onClick={()=>decide(r,'separate')}>{t('Tách biệt','Separate')}</button><button className="outline" disabled={waiting} onClick={()=>decide(r,'linked')}>{t('Có liên hệ','Related')}</button></div>:<small>{t('Chỉ xem','Read only')}</small>}</div>
 </div><div className="pairProof">{Object.keys(evidence).map(k=><span key={k} className={r.matches.includes(k)?'ok':'muted'}>{r.matches.includes(k)?<Check/>:'–'} {evidence[k]} · {r.matches.includes(k)?t('trùng','match'):t('thiếu','missing')}</span>)}</div></section>)}
 {filter!=='all'&&rows.length>0&&!rows.some(r=>filter==='done'?r.review:r.reason==='device_review'&&!r.review)&&<p className="muted">{t('Chưa có cặp trong bộ lọc này.','No pairs in this filter.')}</p>}</>
}
export default function Operations(props:Props){
 const {t,show,screen}=props
 return <article className="analysis ops6"><div className="opsContent">
 <nav className="opsNav">{[['fleet',t('Trung tâm','Control')],['gnoc',t('Lịch trực','Roster')],['tickets',t('Ticket','Tickets')],['signals',t('Đăng nhập','Sign-ins')],['triage',t('Liên hệ','Links')],['cases',t('Khắc phục SOC','Remediation')],['relay',t('Chuyển ca','Exchange')]].map(([key,name],i)=>{const Icon=[MapPin,Globe2,Database,Signal,Network,ShieldCheck,ArrowRightLeft][i];if(props.me?.business&&!props.info.id&&['gnoc','relay','triage'].includes(key))return null;return <button key={key} id={'ops-'+key} aria-pressed={screen===key} onClick={()=>show(key)}><Icon/>{name}</button>})}</nav>
 {screen==='fleet'?<Fleet {...props}/>:screen==='signals'?<Signals {...props}/>:screen==='cases'?<Cases {...props}/>:screen==='tickets'?<Workload {...props}/>:screen==='triage'?<Triage key={props.info.id} {...props}/>:screen==='relay'?<Relay {...props}/>:<Rota {...props}/>}
 </div></article>
}
