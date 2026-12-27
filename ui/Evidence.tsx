import React,{useEffect,useRef,useState} from 'react'
import {Activity,Ticket,BookOpen,ArrowUpRight,ArrowRight,ChevronsRight,Plus,Minus,Undo2,History,TriangleAlert,GitFork,GitMerge,Clock3,CheckCircle2,ShieldQuestion} from 'lucide-react'
import {Any,Detail,clock,keyOf,Row} from './types'
type Text=(a:string,b:string)=>string
export type Labels={t:Text;label:(k:string,action?:boolean)=>string}
export function relative(time:string,cutoff:string,t:Text){
 if(!time)return t('Chưa có hạn','No deadline')
 const n=Math.round((Date.parse(time)-Date.parse(cutoff))/60000)
 const v=Math.abs(n),u=v<60?v+t(' phút',' min'):Math.floor(v/60)+t(' giờ',' h')+(v%60?' '+v%60+t(' phút',' min'):'')
 return n===0?t('Đến hạn','Due now'):n<0?t('Trễ ','Late ')+u:t('Còn ','In ')+u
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
   if(x)a.push({at:Date.parse(x),lane,text:title,key,raw:x,due,alert,known:lab&&!due?Date.parse(arrival||x):key.startsWith('series.')?Math.max(Date.parse(x),Date.parse(arrival||x)):cut})
 }
 add(f.opened,d.event?0:2,t('Ghi nhận','Observed'),'opened')
 add(f.recovered,0,t('Phục hồi','Recovery'),'recovered')
 add(f.notice_due,0,t('Hạn thông báo','Notice due'),'notice_due',true,d.reasons.includes('notice_overdue'))
 add(f.ack,2,t('Đã gửi','Sent'),'ack')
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
export function Evidence({d,info,t,label,open,group,replay,seek}:Labels&{d:Detail;info:Any;open:(x:string)=>void;group:()=>void;replay:number|null;seek:(n:number|null)=>void}){
 const [zoom,magnify]=useState(1),[mark,pick]=useState(''),[pan,move]=useState(0)
 const chart=useRef<HTMLDivElement>(null)
 const f=d.facts,cut=Date.parse(info.cutoff),minute=60000,all=points(d,info,t)
 const history=replay!==null, cursor=replay??cut
 const visible=all.filter(v=>v.known<=cursor&&(!history||!v.due))
 const span=60*minute/zoom
 const center=history?Math.min(cut,cut+Math.min(0,Math.ceil((cursor-cut+span*.45)/(span*.5)))*span*.5):cut+pan
 const start=center-span/2,finish=start+span
 const pos=(x:number)=>(x-start)/span*100
 const fmt=(x:number)=>clock(new Date(x).toISOString())
 const ticks=Array.from({length:7},(_,i)=>start+span*i/6)
 const selected=visible.find(v=>mark===v.key)
 const changes=d.series.filter(x=>Date.parse(x.cutoff)<=cursor&&(['noc','security'].includes(info.family)||Date.parse(x.arrival)<=cursor)).slice(0,4)
 const [head,sub]=heading(d,info,t,label)
 const trouble=d.reasons.includes('notice_overdue')||d.needs.includes('notice')
 const lost=d.reasons.includes('carry_missing')||d.needs.includes('prior_missing')
 function target(v:Point){
    pick(v.key)
    if(!history&&(pos(v.at)<12||pos(v.at)>88))move(v.at-cut)
    requestAnimationFrame(()=>chart.current?.scrollIntoView({block:'nearest'}))
 }
 const go=(value:number)=>{pick('');move(0);seek(value>=cut?null:value);if(value>=cut)requestAnimationFrame(()=>document.getElementById('replay')?.focus({preventScroll:true}))}
 const name=[t('Sự kiện','Event'),'Ticket',t('Nhật ký','Journal')]
 const earliest=cut-24*60*minute
 const historyOnly=info.family!=='noc'&&info.family!=='security'
 const latest=changes[0]
 const alert=d.status==='action',verify=d.status==='verify'
 const Mark=alert?TriangleAlert:verify?ShieldQuestion:CheckCircle2
 return <div className="case">
 {history?<><div className="line"><span className="blue"><History/> {t('Xem lại','Replay')} · {fmt(cursor)} ICT</span><button className="link push" id="present" onClick={()=>go(cut)}><Undo2/>{t('Về hiện tại','Present')}</button></div><h1>{t('Dữ kiện đã biết lúc ','Known at ')}{fmt(cursor)}</h1><p className="intro">{historyOnly?t('Tệp nhập không có lịch sử đến theo từng trường. Chỉ hiện ảnh chụp đã có.','Field arrival times unavailable. Only known snapshots are shown.'):t('Tua ca mô phỏng. Chỉ hiện mốc đã ghi nhận, ẩn các kết luận ở giờ chốt.','Simulation. Later facts and cutoff conclusions are hidden.')}</p></>:<>
 <div className="line crumb"><span className={'status '+d.status}><Mark/>{alert?t('Cần xử lý','Action required'):verify?t('Cần xác minh','Verify'):t('Theo dõi','Monitor')}</span><code id="eid">#{d.id}</code><span className="muted">/</span><code>{d.tickets[0]?.ticket_id||'—'}</code><button className="link push" id="raw" onClick={()=>open('raw')}>{t('Bản ghi nguồn','Source records')}<ArrowUpRight/></button></div>
 <h1>{head}</h1><p className="intro">{sub}</p>
 {d.needs.length>0&&<p className="warning">{d.needs.map(k=>label(k)).join(' · ')}</p>}
 {(d.peers.length>0||d.split)&&<div className="groupNote"><GitMerge/>{d.split?t('Đã tách khỏi nhóm','Split from group'):t('Cùng bí danh, dịch vụ, trong 5 phút với ','Same alias and service within 5 min of ')+d.peers.join(', ')}<button id="group" className="link push" disabled={info.child||info.ack} onClick={group}>{d.split?<Undo2/>:<GitFork/>}{d.split?t('Hoàn tác','Undo'):t('Tách nhóm','Split')}</button></div>}
 </>}
 <div className="line timelineHead"><h3>{t('Diễn biến','Timeline')}</h3><small>ICT</small><span className="push legend"><i/>{t('Đã ghi nhận','Observed')}<i/>{t('Hạn dự kiến','Deadline')}</span>
 <div className="zoom"><button id="minus" aria-label="−" disabled={zoom<=0.125} onClick={()=>magnify(zoom/2)}><Minus/></button><button title={t('Đặt lại','Reset')} onClick={()=>{magnify(1);move(0);go(cut)}}>{60/zoom}{t(' ph',' min')}</button><button id="plus" aria-label="+" disabled={zoom>=2} onClick={()=>magnify(zoom*2)}><Plus/></button></div></div>
 <div className="graph" ref={chart}><div className="laneNames">{[Activity,Ticket,BookOpen].map((I,j)=><div key={j}><I/><div>{name[j]}<small>{j===0?info.adapter:j===1?history?'':d.tickets[0]?.ticket_id||'—':t('Bàn giao','Handover')}</small></div></div>)}</div>
 <div className="plot">
 {pos(cut)<100&&<div className="future" style={{left:Math.max(0,pos(cut))+'%'}}/>}
 {ticks.map((val,i)=><div className="tick" key={i} style={{left:i*100/6+'%'}}>{Math.abs(pos(cursor)-i*100/6)>10&&Math.abs(pos(cut)-i*100/6)>9&&<time>{fmt(val)}</time>}</div>)}
 {[0,1,2].map(lane=>{
    const pts=visible.filter(v=>v.lane===lane&&pos(v.at)>=0&&pos(v.at)<=100)
    const missing=!history&&((lost&&lane<2)||(trouble&&lane===2)||(!info.coverage[lane===1?'tickets':'events'].complete&&lane<2))
    const used:number[]=[]
    return <div key={lane} className="track">
    {missing&&pts.length===0&&<div className="absence">{lost?t('Thiếu bản ghi','No matching record'):trouble&&lane===2?t('Thiếu biên nhận gửi','Receipt missing'):t('Thiếu nguồn','Source gap')}</div>}
    {lane===0&&!history&&f.opened&&f.notice_due&&<><i className="duration" style={{left:Math.min(100,Math.max(0,pos(Date.parse(f.opened))))+'%',right:(100-Math.min(100,Math.max(0,pos(Date.parse(f.notice_due)))))+'%'}}/>{trouble&&<i className="duration overdue" style={{left:Math.min(100,Math.max(0,pos(Date.parse(f.notice_due))))+'%',right:Math.max(0,100-pos(cut))+'%'}}/>}</>}
    {lane===1&&pts.filter(v=>v.key.includes('applied')).slice(1).map((v,i,arr)=>{
       const earlier=pts.filter(x=>x.key.includes('applied'))[i]
       return <span className="transferLink" key={v.key} style={{left:pos(earlier.at)+'%',width:pos(v.at)-pos(earlier.at)+'%'}}/>
    })}
    {pts.map((v,i)=>{
       const x=pos(v.at),same=pts.filter(y=>y.at===v.at),sel=mark===v.key
       if(same[0]!==v)return null
       const narrow=used.some(p=>Math.abs(x-p)<(v.alert?6:14))
       if(!narrow)used.push(x)
       return <button className={'point '+(v.due?'dueMark ':'')+(!history&&v.alert?'late ':'')+(sel?'marked ':'')+(v.key.includes('.applied')?'transfer ':'')+(x<8?'edgeL':x>91?'edgeR':'')} key={i} style={{left:x+'%'}} onClick={()=>target(v)} title={v.text+' · '+fmt(v.at)} aria-label={v.text+' '+fmt(v.at)}><i/>{!narrow&&<><b>{same.length>1?same.length+t(' mốc',' records'):v.key==='notice_due'?<><span className="wideLabel">{v.text}</span><span className="shortLabel">{t('Báo tin','Notice')}</span></>:v.text}</b><time>{fmt(v.at)}</time></>}</button>
    })}
    </div>})}
 {pos(cut)>=0&&pos(cut)<=100&&<div className="cut" style={{left:pos(cut)+'%'}}><b>{fmt(cut)}{!history&&' '+t('Chốt','Cut')}</b></div>}
 {history&&<div className="pointer" style={{left:pos(cursor)+'%'}}><b>{fmt(cursor)}</b></div>}
 <input id="scrub" aria-label={t('Tua lại theo phút','Replay by minute')} type="range" min={Math.round(Math.max(earliest,start)/minute)} max={Math.round(Math.max(cut,finish)/minute)} step="1" value={Math.round(cursor/minute)} onChange={e=>go(Number(e.target.value)*minute)} onKeyDown={e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();go(e.key==='Home'?Math.max(earliest,start):e.key==='End'?cut:Math.max(earliest,cursor+(e.key==='ArrowLeft'?-minute:minute)))}}}/>
 </div></div>
 <div className="line under"><button className="link" id="replay" onClick={()=>go(history||pan?cut:cut-5*minute)}><History/>{history||pan?t('Về hiện tại','Back to cutoff'):t('Tua lại 5 phút','Replay 5 min')}</button><small>{history?fmt(cursor):t('Kéo vạch hoặc dùng ← →','Drag or use ← →')}</small><button className="link push" onClick={()=>open('points')}>{visible.length} {t('mốc','records')}<ChevronsRight/></button></div>
 {selected&&<div className="excerpt"><b>{selected.text}</b><code>{selected.key}　{selected.raw}</code></div>}
 {history?<div className="change"><h3>{t('Có thể xác minh','Available evidence')}</h3>{visible.slice(-6).map(v=><button key={v.key} onClick={()=>target(v)} className="changeRow"><time>{fmt(v.at)}</time><b>{v.text}</b>{v.key}</button>)}{latest&&<p>{t('Bản xuất','Snapshot')} {clock(latest.cutoff,true)} · {latest.owner||'—'}</p>}{!visible.length&&!latest&&<p>{t('Chưa có bằng chứng tại mốc này.','No evidence at this time.')}</p>}</div>:
 <div className="change"><div className="line"><h3>{lost?t('Đối chiếu với ca trước','Previous shift comparison'):t('Thay đổi trong ca','Shift changes')}</h3><button className="link push" id="history" onClick={()=>open('history')}>{t('Lịch sử','History')} ({d.series.length})<ArrowUpRight/></button></div>
 {lost&&d.series[1]&&<button className="changeRow" onClick={()=>{const v=visible.find(x=>x.key.startsWith('series.')&&x.raw===(d.delta?.seen||d.series[1].cutoff));if(v)target(v);else open('history')}}><time>{clock(d.delta?.seen||d.series[1].cutoff)}</time><b>{t('Thấy gần nhất','Last seen')}</b><span>{d.series[1].scope} · {d.series[1].counts.join(' / ')}　→　{d.series[0].scope} · {d.series[0].counts.join(' / ')}</span><ArrowUpRight/></button>}
 {visible.filter(v=>!(v.key.endsWith('.applied')&&v.text===f.accepted&&v.at===Date.parse(f.accepted_at))&&v.key!=='opened'&&!v.key.startsWith('series.')).slice(0,5).map(v=><button key={v.key} className={'changeRow '+(mark===v.key?'chosen':'')} onClick={()=>target(v)}><time className={v.alert?'red':''}>{clock(v.raw,true).slice(0,10)!==clock(info.cutoff,true).slice(0,10)&&<small>{clock(v.raw,true).slice(0,5)} </small>}{fmt(v.at)}</time><b>{v.text}</b><span>{v.key==='notice_due'?(f.ack?t('Đã có biên nhận','Receipt available'):t('Chưa có biên nhận gửi','No delivery receipt')):v.key==='accepted_at'?t('Biên nhận chuyển giao','Handover receipt'):v.key.includes('applied')?(v.alert?t('Gán ngược sau khi đã nhận','Reverted after receipt'):t('Cập nhật phân công','Assignment applied')):v.key.includes('.at')?t('Lệnh đến muộn','Delayed request')+' · '+f.assignments[Number(v.key.split('.')[1])].owner:v.lane===1?d.tickets[Number(v.key.split('.')[1])]?.ticket_id+'　·　'+(d.tickets[Number(v.key.split('.')[1])]?.owner||label('missing_owner')):v.key}</span><ArrowUpRight/></button>)}
 {d.tickets.filter(x=>x.state!=='open'||!x.next_check_utc).map(x=><button key={x.ticket_id} className="changeRow" onClick={()=>open('raw')}><time>—</time><b>{x.ticket_id}</b><span>{x.state==='closed'?t('Đã đóng','Closed'):label('missing_next_check')} · {x.owner||'—'}</span><ArrowUpRight/></button>)}
 {!d.tickets.length&&!f.parent&&<button className="changeRow" onClick={()=>open('raw')}><time>{fmt(cut)}</time><b>{t('Lúc chốt','At cutoff')}</b><span>{lost?t('Chưa có bằng chứng đóng','Closure evidence missing'):t('Chưa có ticket tương ứng','No matching ticket')}</span><ArrowUpRight/></button>}
 <div className="nextStep"><ArrowRight/>{Array.from(new Set((d.reasons.length?d.reasons:d.needs.length?['verify']:d.proof.length?d.proof:['clear']).map(x=>label(x,true)))).join(' ')}</div>
 </div>}
 </div>
}
export {points}
