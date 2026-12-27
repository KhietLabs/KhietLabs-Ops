import React,{useEffect,useRef,useState} from 'react'
import {Activity,Ticket,BookOpen,ArrowUpRight,ArrowRight,ChevronsRight,Plus,Minus,Undo2,History,TriangleAlert,GitFork,GitMerge,Clock3,CheckCircle2,ShieldQuestion} from 'lucide-react'
import {Impact} from './Desk'
import {Any,Detail,clock,keyOf,Row} from './types'
type Text=(a:string,b:string)=>string
export type Labels={t:Text;label:(k:string,action?:boolean)=>string}
export function relative(time:string,cutoff:string,t:Text){
 if(!time)return t('Chưa có hạn','No deadline')
 const n=Math.round((Date.parse(time)-Date.parse(cutoff))/60000)
 const v=Math.abs(n),u=v<60?v+t(' phút',' min'):Math.floor(v/60)+t(' giờ',' h')+(v%60?' '+v%60+t(' phút',' min'):'')
 return n===0?t('Đến hạn','Due now'):n<0?t('Quá hạn ','Overdue ')+u:t('Còn ','In ')+u
}
export function heading(d:Detail,info:Any,t:Text,label:Labels['label']){
 const f=d.facts,issue=(x:string)=>d.reasons.includes(x),has=(x:string)=>d.proof.includes(x),tk=d.tickets.find(x=>x.state==='open')
 if(issue('notice_overdue')){
  const n=Math.floor((Date.parse(info.cutoff)-Date.parse(f.notice_due))/60000)
  return [n?t('Đã quá hạn thông báo '+n+' phút','Carrier notice is '+n+' min overdue'):t('Đã đến hạn thông báo','Carrier notice due now'),t('Chưa có biên nhận gửi. ','No receipt of delivery. ')+(tk?.next_check_utc?t('Hạn kiểm tra kỹ thuật ','Technical check ')+relative(tk.next_check_utc,info.cutoff,t).toLowerCase()+'.':t('Chưa có hạn kỹ thuật.','No technical deadline.'))]
 }
 if(issue('assignment_rollback'))return [t('Phân công đã đổi về ','Assignment reverted to ')+tk?.owner,t('Đã có biên nhận của ','Accepted by ')+f.accepted+' · '+clock(f.accepted_at)+t('. Kiểm tra thay đổi đến muộn.','. Review the delayed update.')]
 if(issue('carry_missing'))return [t('Việc tồn vắng ở cả hai bản xuất','Carry-over absent from both exports'),t('Chưa có bằng chứng đóng. Đối chiếu phạm vi và lần xuất hiện gần nhất.','Closure not established. Review scope and last observation.')]
 if(has('parent_covers'))return [label('parent_covers'),t('Sự kiện cha #','Parent #')+f.parent+t(' còn hiệu lực tới ',' covers this case until ')+clock(f.parent_until)+' ICT.']
 if(f.kind==='login')return [label('login'),label(keyOf(d))+' · '+label('login',true)]
 return [label(keyOf(d)),label(d.needs.length&&!d.reasons.length?'verify':keyOf(d),true)]
}
type Point={at:number;known:number;lane:number;text:string;key:string;raw:string;due:boolean;alert:boolean}
function points(d:Detail,info:Any,t:Text){
 const f=d.facts,a:Point[]=[],cut=Date.parse(info.cutoff)
 // Only the scripted lab feed carries explicit event-arrival semantics. Imports
 // provide a single observed snapshot. A source timestamp alone is not arrival.
 const lab=info.family==='noc'||info.family==='security'
 function add(x:string,lane:number,title:string,key:string,due=false,alert=false,arrival?:string){
   if(x)a.push({at:Date.parse(x),lane,text:title,key,raw:x,due,alert,known:f.publications&&(key.startsWith('publications.')||key==='opened'||key==='recovered')?Date.parse(x):lab&&due&&f.opened&&f.kind==='carrier'&&key==='notice_due'?Date.parse(f.opened):lab&&!due?Date.parse(arrival||x):key.startsWith('series.')?Math.max(Date.parse(x),Date.parse(arrival||x)):cut})
 }
 add(f.opened,0,t('Ghi nhận','Observed'),'opened')
 add(f.recovered,0,t('Phục hồi','Recovery'),'recovered')
 add(f.notice_due,0,t('Hạn thông báo','Notice due'),'notice_due',true,d.reasons.includes('notice_overdue'))
 add(f.ack,2,t('Biên nhận','Receipt'),'ack')
 const states:Record<string,string>={investigating:t('Điều tra','Investigating'),identified:t('Đã xác định','Identified'),monitoring:t('Theo dõi','Monitoring'),resolved:t('Đã xử lý','Resolved'),postmortem:t('Tổng kết','Postmortem')}
 for(const [i,[stamp,state]] of (f.publications||[]).entries())add(stamp,2,states[state],'publications.'+i)
 add(f.accepted_at,2,f.accepted||t('Tiếp nhận','Accepted'),'accepted_at')
 for(const [i,x] of (f.assignments||[]).entries()){
  if(x.applied!==x.at)add(x.at,1,t('Tạo lệnh','Requested'),'assignments.'+i+'.at',false,false,x.applied)
  add(x.applied,1,x.owner,'assignments.'+i+'.applied',false,d.reasons.includes('assignment_rollback')&&x.owner!==f.accepted)
 }
 for(const [i,x] of d.tickets.entries())if(x.state==='open')add(x.next_check_utc,1,t('Kiểm tra','Check'),'tickets.'+i+'.next_check_utc',true,Date.parse(x.next_check_utc)<=cut)
 add(f.parent_accept,2,t('Liên kết','Linked'),'parent_accept')
 add(f.parent_until,2,t('Hết hiệu lực','Expires'),'parent_until',true)
 add(f.approved_at,2,t('Duyệt','Approved'),'approved_at')
 add(f.follow_until,2,t('Theo dõi','Follow up'),'follow_until',true)
 for(const [i,x] of d.series.slice(1).entries())if(x.present||x.ticket)add(x.cutoff,2,t('Ca trước','Prior shift'),'series.'+(i+1)+'.cutoff',false,false,lab?x.cutoff:x.arrival)
 return a.sort((a,b)=>a.at-b.at)
}
import {Archive,ShieldCheck,CornerDownRight,FileSearch,ScanLine,ChevronRight,ArrowRightLeft,MoveRight,MousePointer2,CalendarClock,ReceiptText,RotateCcw,TimerReset,ArrowLeftRight,ShieldAlert,Check,UserRound,ZoomIn,ZoomOut,SquareArrowOutUpRight,X} from 'lucide-react'
export function Fold({size=26}:{size?:number}){
 return <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden><path stroke="currentColor" strokeWidth="3.7" strokeLinejoin="round" d="M5 3V29M5 18H10L23 5H29"/><path stroke="#78c5ff" strokeWidth="3.7" strokeLinejoin="round" d="M14 19H19L26 27H30"/></svg>
}
function prescription(d:Detail,t:Text,label:Labels['label']){
 const k=keyOf(d)
 if(k==='notice_overdue'||k==='notice_late')return [t('Kiểm tra biên nhận','Check receipt'),t('Đối chiếu sổ gửi với đầu mối nhà mạng trước khi chuyển ca.','Check the carrier delivery log before handover.')]
 if(k==='assignment_rollback')return [t('Xem lần đổi người nhận','Review reassignment'),t('Xác nhận người trực tiếp nhận sau lệnh gán ngược.','Verify ownership after the delayed reassignment.')]
 if(k==='carry_missing'||k==='prior_missing')return [t('Đối chiếu ca trước','Compare previous shift'),t('Tìm biên nhận đóng hoặc xác minh lại phạm vi xuất.','Verify closure or recheck the export scope.')]
 return [t('Kiểm tra bản ghi','Inspect records'),label(d.needs.length?'verify':k,true)]
}
export function Evidence({d,info,t,label,open,group,visit,readOnly,replay,seek,decide,show,after,jump,back,canBack}:Labels&{readOnly:boolean;visit:(id:string)=>void;d:Detail;info:Any;open:(x:string)=>void;group:()=>void;replay:number|null;seek:(n:number|null)=>void;decide:(c?:string)=>void;show:boolean;after:boolean;jump:()=>void;back:()=>void;canBack:boolean}){
 const [zoom,scale]=useState(()=>d.facts.publications?Math.max(0.0625,1/Math.pow(2,Math.max(0,Math.ceil(Math.log2(Math.max(1,(Date.parse(info.cutoff)-Date.parse(d.facts.opened))/1680000)))))):1),[inspect,pick]=useState(''),[hover,peek]=useState(''),[windowAt,move]=useState<number|null>(null)
 const f=d.facts,cut=Date.parse(info.cutoff),m=60000,at=replay??cut,past=replay!==null
 const fmt=(x:number)=>clock(new Date(x).toISOString()),lab=['noc','security'].includes(info.family)
 const events=points(d,info,t).filter(x=>x.known<=at)
 const tk=d.tickets.find(v=>v.state==='open')||d.tickets[0],k=keyOf(d)
 const gone=!past&&['carry_missing','prior_missing'].includes(k),change=!past&&k==='assignment_rollback'
 const route=prescription(d,t,label),due=events.find(x=>x.key==='notice_due'),ack=events.find(x=>x.key==='ack')
 const last=d.series.slice(1).find(v=>(v.present||v.ticket)&&(!past||(lab?Date.parse(v.cutoff):Math.max(Date.parse(v.arrival),Date.parse(v.cutoff)))<=at))
 const overtime=due&&!ack&&due.at<at&&f.notice_record
 const showDue=!!(due&&f.notice_record&&!ack)
 const h=heading(d,info,t,label)
 let title=h[0],delta='',summary=h[1]
 if(showDue){
   const n=Math.floor(Math.abs(at-due!.at)/m)
   title=due!.at<at?t('Quá hạn thông báo','Notice overdue by'):due!.at===at?t('Đến hạn thông báo','Notice due now'):t('Còn thời gian thông báo','Notice due in')
   delta=due!.at===at?'':(n||'<1')+t(' phút',' min')
   const next=events.find(x=>x.key.startsWith('tickets.'))
   summary=(due!.at<=at?t('Chưa thấy biên nhận gửi','No receipt found'):t('Hạn thông báo ','Notice due ')+fmt(due!.at))+(next?' · '+t('Hạn kỹ thuật ','Technical check ')+fmt(next.at):'')
 }else if(past){
   const current=events.filter(x=>!x.due&&x.at<=at).at(-1)
   title=current?t('Dữ kiện lúc ','Evidence at ')+fmt(at):t('Chưa có dữ kiện tại mốc này','No evidence at this time')
   summary=(lab||f.publications)?(current?current.text+' · '+fmt(current.at):t('Chỉ hiện bản ghi đã đến.','Only received records are shown.')):t('Không có lịch sử đến từng trường. Chỉ xem được lần nhập đã nhận.','Only snapshots received by this time are available.')
 }else if(gone){
   title=t('Việc tồn mất dấu ở cả hai nguồn','Carry-over absent from both sources')
   summary=(last?t('Lần cuối thấy ','Last seen ')+clock(last.cutoff)+' · ':'')+t('Chưa thấy bằng chứng đóng việc','No closure evidence')
 }else if(change){
   title=t('Phân công đã quay về ','Assignment reverted to ')+tk?.owner
   summary=f.accepted+t(' nhận lúc ',' accepted at ')+clock(f.accepted_at)+' · '+t('Gán ngược lúc ','Reverted at ')+clock(f.assignments.map((v:Any)=>v.applied).sort((a:string,b:string)=>Date.parse(a)-Date.parse(b)).at(-1))
 }else if(!d.facts.kind&&title===label(k))summary=d.needs.length?d.needs.map(x=>label(x)).join(' · '):t('Đối chiếu tại ','Reviewed at ')+clock(info.cutoff)+' ICT · '+(tk?.ticket_id||t('Không có ticket','No ticket'))
 if(f.publications&&!past){
   title=d.event?.closed?t('Đã có tin đóng sự cố','Closure published'):t('Sự cố đang mở khi chốt','Incident open at cutoff')
   summary=t('Tin đầu lúc ','First publication ')+clock(f.opened,true)+' · '+f.publications.length+t(' cập nhật',' updates')
 }
 const selected=events.find(x=>x.key===(hover||inspect))
 const span=m*60/zoom
 const center=windowAt??(past&&at<cut-span*.47?at:cut)
 const start=center-span/2,end=start+span
 const pos=(n:number)=>(n-start)*100/span,pct=(x:number)=>x+'%'
 const visible=(n:number)=>n>=start&&n<=end
 const now=pos(at)
 const project=(x:Point)=>x.key==='notice_due'||x.key==='ack'?1:x.lane===1?2:x.lane===2?1:0
 const lane=[t('Sự kiện','Event'),change?t('Bàn giao','Handover'):gone?t('Lịch sử','History'):due?t('Thông báo','Notice'):t('Nhật ký','Journal'),'Ticket']
 const trackText=[info.adapter==='zabbix'?'Zabbix':'Statuspage',past?'':change?t('Người nhận','Owner'):gone?t('Ca trước','Previous'):due?t('Nhà mạng','Carrier'):t('Sổ ca','Shift log'),past?'':tk?.ticket_id||'—']
 const hot=(x:Point)=>x.due?x.at<=at&&(!ack||x.key!=='notice_due'):!past&&x.alert
 const legend=(x:Point)=>x.key==='opened'?t('Ghi nhận','Observed'):x.key==='notice_due'?t('Hạn gửi','Notice due'):x.key.startsWith('tickets.')?t('Hạn kỹ thuật','Tech check'):x.text
 function go(value:number|null){move(null);pick('');peek('');seek(value===null||value>=cut?null:Math.max(cut-86400000,value))}
 function select(v:Point){pick(v.key);if(!visible(v.at)||pos(v.at)<5||pos(v.at)>95)move(v.at)}
 const details=useRef<HTMLDivElement>(null)
 function reveal(){
    const pt=due||events.find(x=>x.alert&&x.key.includes('applied'))||events.find(x=>x.key.startsWith('series.'))||events[0]
    if(pt)select(pt)
    open(gone?'compare':change?'assign':due?'receipt':'raw')
 }
 const lanes=[Activity,change?ArrowLeftRight:gone?History:ReceiptText,Ticket]
 return <div className={'case'+(f.publications?' archivedCase':'')}>
 <div className="line crumb">{past?<><History/><b>{t('Xem lại','Replay')}　{fmt(at)} ICT</b><button id="present" className="push link" onClick={()=>go(null)}><RotateCcw/>{t('Về giờ chốt','Back to cutoff')}</button></>:<>
 {canBack&&<button className="tool" id="previousCase" title={t('Việc vừa xem','Go back')} onClick={back}><Undo2/></button>}
 <code id="eid">#{d.id}</code><span>/</span><span>{f.kind==='carrier'?t('Thông báo nhà mạng','Carrier notice'):f.kind==='login'?t('Truy cập','Access'):change?t('Phân công','Assignment'):gone?t('Tồn ca','Carry-over'):t('Đối soát','Review')}</span>
 <button id="raw" className="ticketLink" onClick={()=>open('raw')}><Ticket/>{tk?.ticket_id||t('Bản ghi nguồn','Source records')}<ArrowUpRight/></button>
 {f.site&&<span className="site">{f.site} · {f.service_name}</span>}<Impact t={t} value={f.impact}/>
 <button id="history" className="link push" onClick={()=>open('history')}><History/>{t('Lịch sử','History')} {d.series.length>1&&'('+d.series.length+')'}</button></>}</div>
 <div className="lead"><div><h1>{title}{delta&&<> <em className={overtime?'red':''}>{delta}</em></>}</h1>
 <p className="intro">{!past&&d.submissions.some(v=>v.allowed)&&<strong>{t('Lúc chốt','At cutoff')} · </strong>}{summary}</p></div>
 {!past&&<div className="identity"><UserRound/><div><small>{d.decision?t('Đã giao tại máy','Assigned locally'):t('Phụ trách','Assigned to')}</small><strong title={d.decision?.owner||tk?.owner}>{d.decision?.owner||tk?.owner||t('Chưa giao','Unassigned')}</strong></div></div>}</div>
 {!past&&((d.gaps||[]).filter(k=>!d.submissions.some(v=>v.allowed&&v.kind===k)).includes('classification')||d.needs.length>0)&&<div className="alertInfo"><ShieldQuestion/>{[...d.needs,...(d.gaps||[]).filter(x=>x==='classification')].map(x=>label(x)).join(' · ')}</div>}
 {!past&&d.submissions.length>0&&<button className="link supplement" onClick={()=>open('proofs')}><ShieldCheck/>{d.submissions.find(v=>v.allowed)?t('Sau đối soát','After review')+' · '+d.submissions.filter(v=>v.allowed).map(v=>label(v.kind)+' '+clock(v.occurred)).join(', ')+' · '+t('Đã duyệt','Verified'):t('Xem trạng thái chứng từ','Check supplements')}</button>}
 {!past&&(d.peers.length>0||d.split)&&<div className="groupNote"><GitMerge/>{d.split?t('Đã tách khỏi nhóm','Split from group'):<div className="cluster">{t('Cùng thực thể','Same entity')}{d.connections.map(v=><button className="link" key={v.id} onClick={()=>visit(v.id)}>{v.id} · {v.method==='entity'?t('cùng dịch vụ','same service'):v.method} · {v.seconds}s<ArrowUpRight/></button>)}</div>}<button id="group" className="link push" disabled={readOnly||info.child||info.ack} onClick={group}>{d.split?<Undo2/>:<GitFork/>}{d.split?t('Hoàn tác','Undo'):t('Tách nhóm','Split')}</button></div>}
 <div className="timelineHead line"><h2>{t('Dòng thời gian','Timeline')}</h2><span className="zone">ICT</span>
 <div className="line push scale">{!past&&<button id="replay" onClick={()=>go(past?null:cut-10*m)}><TimerReset/>{past?t('Về giờ chốt','Cutoff'):t('Xem lại','Replay')}</button>}<div className="zoom"><button id="minus" title={t('Thu nhỏ','Zoom out')} disabled={zoom<=.0625} onClick={()=>scale(zoom/2)}><Minus/></button><button id="resetView" title={t('Đặt lại','Reset')} onClick={()=>{go(null);scale(1)}}>{60/zoom}{t(' ph',' min')}</button><button id="plus" title={t('Phóng to','Zoom in')} disabled={zoom>=2} onClick={()=>scale(zoom*2)}><Plus/></button></div></div></div>
 <div className="graph">
 <div className="axes"><div className="axisLabel">{t('NGUỒN','SOURCE')}</div>{lanes.map((I,j)=><div className="laneName" key={j}><I/><div>{lane[j]}<small>{trackText[j]}</small></div></div>)}</div>
 <div className="plot" onPointerMove={ev=>{const rc=ev.currentTarget.getBoundingClientRect(),x=100*(ev.clientX-rc.left)/rc.width;ev.currentTarget.style.setProperty('--cursor',x+'%');const el=ev.currentTarget.querySelector('.crosshair span');if(el)el.textContent=fmt(start+x*span/100)}}><div className="crosshair"><span/></div>
 {pos(cut)<100&&<div className="future" style={{left:pct(Math.max(0,pos(cut)))}}/>}
 {Array.from({length:13},(_,i)=>{const x=100*i/12;return <span key={i} style={{left:pct(x)}} className={'rule '+(i%2?'minor':'major')}>{i%2===0&&Math.abs(now-x)>10&&<time>{fmt(start+i*span/12)}</time>}</span>})}
 {[0,1,2].map(j=>{
   const list=events.filter(v=>project(v)===j&&visible(v.at))
   const actual=list.filter(v=>!v.due)
   const mark=events.find(v=>v.key===(j===0?'opened':j===1?'notice_due':'tickets.0.next_check_utc'))
   const line=(a:number,b:number,cls:string)=>a<b&&a<=end&&b>=start&&<span className={'interval '+cls} style={{left:pct(Math.max(0,pos(a))),right:pct(100-Math.min(100,pos(b)))}}/>
   return <div key={j} className="track">
    {j===0&&!gone&&mark&&(past||!d.event?.closed||!!f.recovered)&&line(mark.at,events.find(v=>v.key==='recovered')?.at||at,'active')}
    {j===1&&overtime&&due&&line(due.at,at,'over')}
    {j===2&&mark&&mark.at>at&&line(at,mark.at,'plan')}
    {j===2&&change&&actual.length>1&&line(actual[0].at,actual[actual.length-1].at,'assigned')}
    {!past&&!gone&&!events.some(v=>project(v)===j)&&<div className="absent noStamp">{t('Chưa có mốc từ nguồn','No timestamp provided')}</div>}
    {!past&&gone&&j!==1&&!list.length&&<div className="absent"><ScanLine/>{t('Không có trong bản xuất','Absent from export')}</div>}
    {list.map((v,i)=>{
       const x=pos(v.at),bad=hot(v),tight=i>0&&Math.abs(x-pos(list[i-1].at))<12
       const side=x<9?'first':x>90?'last':x>now-10&&x<now?'before':''
       const note=v.key==='notice_due'&&showDue
       return <button key={v.key} aria-label={legend(v)+' · '+fmt(v.at)} className={'point '+side+(v.due?' dueMark':'')+(bad?' late':'')+(selected?.key===v.key?' selected':'')+(tight?' tight':'')} style={{left:pct(x)}} onMouseEnter={()=>peek(v.key)} onMouseLeave={()=>peek('')} onFocus={ev=>{if(ev.currentTarget.matches(':focus-visible'))peek(v.key)}} onBlur={()=>peek('')} onClick={()=>select(v)}>
       <i/>{(!tight||bad)&&<><b>{legend(v)}</b><time>{fmt(v.at)}</time></>}{note&&due!.at<=at&&<span className="pinNote"><ShieldQuestion/>{t('Thiếu biên nhận','Receipt missing')}</span>}</button>
    })}
   </div>
 })}
 {visible(at)&&<div className={'seam'+(past?' amber':'')} style={{left:pct(now)}}><b><Fold size={16}/>{fmt(at)} <span>{past?t('Xem lại','Replay'):t('Chốt ca','Cutoff')}</span></b></div>}
 <input id="scrub" type="range" aria-label={t('Xem lại theo phút','Replay by minute')} aria-valuetext={fmt(at)+' ICT'} min={Math.floor(start/m)} max={Math.floor(end/m)} value={Math.min(Math.floor(end/m),Math.max(Math.floor(start/m),Math.floor(at/m)))} onChange={ev=>go(Number(ev.target.value)*m)} onKeyDown={ev=>{if(['ArrowLeft','ArrowRight','End','Home'].includes(ev.key)){ev.preventDefault();go(ev.key==='Home'?start:ev.key==='End'?null:at+(ev.key==='ArrowLeft'?-m:m))}}}/>
 </div></div>
 <div className="under line" ref={details}>{selected?<><code>{selected.key} · {selected.raw}</code><span>{selected.due?t('Hạn theo kế hoạch','Scheduled deadline'):t('Đã ghi nhận','Observed')}</span><button className="tool push" title={t('Đóng','Close')} onClick={()=>{pick('');peek('')}}><X/></button></>:<>
 <span><i className="dot"/>{t('Đã ghi nhận','Observed')}</span><span><i className="rhomb"/>{t('Hạn dự kiến','Scheduled')}</span>{overtime&&<span><i className="sampleOverdue"/>{t('Quá hạn','Overdue')}</span>}
 {due&&!past&&<code className="traceKey">notice_due · {due.raw}</code>}<button className="link push" onClick={()=>open('points')}>{events.length} {t('mốc','points')}<ChevronRight/></button></>}</div>
 {selected&&<div className="explain">{info.policy} · {selected.key==='notice_due'?t('Đối chiếu hạn với biên nhận đã đến.','Compare due time with the receipt.'):legend(selected)} {past?t('Kiểm tra thời điểm ghi nhận.','Check arrival time.'):route[1]}</div>}
 {!past&&<div className="nextStep"><div><h2>{t('Cần làm tiếp','Next action')}</h2><p>{route[1]}</p></div>
 <div className="line buttons"><button className="primary" id="investigate" onClick={reveal}><FileSearch/>{route[0]}</button>
 {!readOnly&&!show&&<button className="outline" id="decide" onClick={()=>decide()}>{info.child||info.ack?t('Xem quyết định','Decision'):d.draft?t('Tiếp tục nháp','Resume draft'):d.decision?t('Sửa quyết định','Edit decision'):t('Ghi quyết định','Decide')}<ChevronRight/></button>}
 {!readOnly&&!d.needs.length&&(d.gaps||[]).some(k=>!d.submissions.some(v=>v.kind===k&&v.allowed!==0))&&!info.ack&&!info.child&&<button className="link" id="attach" onClick={()=>open('proofs')}><ShieldCheck/>{t('Bổ sung','Attach')}</button>}
 {after&&<button className="link" id="nextCase" onClick={jump}>{t('Việc tiếp theo','Next case')}<ArrowRight/></button>}</div></div>}
 {past&&<div className="nextStep"><p>{lab?t('Đang xem dữ liệu mô phỏng đã đến tại mốc chọn.','Simulation shows only records received by this time.'):summary}</p></div>}
 </div>
}
export {points}
