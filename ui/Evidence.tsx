import React from 'react'
import {ArrowUpRight,Activity,Ticket,Clock3,CheckCircle2,AlertCircle,ShieldQuestion,ArrowRight,CornerDownRight,BookOpen,Network,FileClock,ScanLine,ShieldAlert} from 'lucide-react'
import {Any,Detail,Row,clock,keyOf} from './types'
type Text=(a:string,b:string)=>string
export type Labels={t:Text;label:(code:string,action?:boolean)=>string}
export function Status({r,t}:{r:Row;t:Text}){
 const I=r.status==='action'?AlertCircle:r.status==='verify'?ShieldQuestion:CheckCircle2
 return <span className={'tag '+r.status}><I size={14}/>{r.status==='action'?t('Cần xử lý','Action required'):r.status==='verify'?t('Cần xác minh','Verify'):t('Theo dõi','Monitor')}</span>
}
export function Icon({r}:{r:Row}){
 const key=keyOf(r)
 const I=r.facts.kind==='login'?ShieldAlert:key.includes('notice')?Clock3:key.includes('carry')?FileClock:key.includes('ticket')?Ticket:key.includes('owner')||key.includes('assignment')?Network:key.includes('recovery')?Activity:r.status==='clear'?CheckCircle2:ScanLine
 return <span className={'symbol '+r.status}><I size={18}/></span>
}
export function timeline(d:Detail,info:Any,t:Text){
 const f=d.facts, ts=d.tickets
 const points:{time:string,name:string,lane:number,late:boolean}[]=[]
 function add(time:string,name:string,lane=0,late=false){if(time)points.push({time,name,lane,late})}
 add(f.opened,t('Ghi nhận','Observed'))
 add(f.recovered,t('Phục hồi','Recovered'))
 add(f.notice_due,t('Hạn báo','Notice due'),0,!!d.reasons.includes('notice_overdue'))
 add(f.ack,t('Đã gửi','Sent'))
 add(f.approved_at,t('Duyệt','Approved'))
 add(f.follow_until,t('Theo dõi','Follow up'),1)
 add(f.parent_accept,t('Nhận nhóm','Group accepted'))
 add(f.parent_until,t('Hết hiệu lực','Expires'),1)
 add(f.accepted_at,t('Nhận việc','Accepted'))
 for(const m of f.assignments||[])add(m.applied,m.owner,1)
 for(const row of ts)if(row.state==='open')add(row.next_check_utc,t('Kiểm tra','Check'),1,new Date(row.next_check_utc)<=new Date(info.cutoff))
 return points.sort((a,b)=>Date.parse(a.time)-Date.parse(b.time))
}
function Trace({d,info,t}:{d:Detail;info:Any;t:Text}){
 const pts=timeline(d,info,t), cut=Date.parse(info.cutoff)
 const times=Array.from(new Set([...pts.map(p=>Date.parse(p.time)),cut])).sort((a,b)=>a-b)
 if(times.length===1)return <p className="emptyTrace"><FileClock/>{t('Không có mốc diễn biến trong dữ liệu nguồn.','No activity timestamps in the source.')}</p>
 return <div className="trace"><div className="axisNames"><span>ICT</span><b><Activity size={16}/>{t('Sự kiện','Event')}</b><b><Ticket size={16}/>Ticket</b></div><div className="trackScroller"><div className="track" style={{gridTemplateColumns:'repeat('+times.length+',minmax(var(--tick,80px),1fr))'}}>
 {[0,1].map(j=><div key={j} className={'baseline l'+j}/>)}
 {times.map((val,i)=><div key={i} className={'tick '+(val===cut?'now':'')}>
 <time title={clock(new Date(val).toISOString(),true)}>{val===cut?t('Chốt ','Cut '):''}{clock(new Date(val).toISOString())}</time>
 {[0,1].map(j=>{let items=pts.filter(p=>p.lane===j&&Date.parse(p.time)===val)
 return <div key={j} className={'pin '+(items.some(p=>p.late)?'late':'')}>{items.length>0&&<><i/><small title={items.map(p=>p.name).join(' · ')}>{items.length===1?items[0].name:items.length+t(' mốc',' entries')}</small></>}</div>})}
 </div>)}
 </div></div></div>
}
export function Evidence({d,info,t,label,source,history,more,offset}:{d:Detail;info:Any;source:()=>void;history:()=>void;more:(offset:number)=>void;offset:number}&Labels){
 const f=d.facts, code=keyOf(d),issue=(x:string)=>d.reasons.includes(x),late=issue('notice_overdue')
 const mins=f.notice_due?Math.floor((Date.parse(info.cutoff)-Date.parse(f.notice_due))/60000):0
 const name=f.kind==='login'?label('login'):label(code)
 const text=late?t('Quá hạn '+mins+' phút. Chưa ghi nhận xác nhận gửi. Hạn kỹ thuật được theo dõi riêng.','Overdue by '+mins+' min. No delivery acknowledgement. The technical check is tracked separately.'):
 issue('assignment_rollback')?t('Đã chuyển cho ','Accepted by ')+f.accepted+t(' nhưng ticket đang ghi ',' but the ticket lists ')+d.tickets[0]?.owner+'.':
 issue('carry_missing')?t('Việc tồn không xuất hiện trong cả hai bản xuất. Chưa có bằng chứng đóng.','Missing from both exports, with no closure evidence.'):
 d.proof.includes('parent_covers')?t('Được bao phủ bởi sự kiện cha #','Covered by parent #')+f.parent+t(' đến ',' until ')+clock(f.parent_until)+' ICT.':null
 return <><div className="eyebrow"><span className="mono">#{d.id}</span><span> / </span><span>{d.alias}</span><Status r={d} t={t}/></div>
 <h1>{name}</h1>
 {text&&<p className="lead">{text}</p>}
 <div className="reasonList">{[...d.reasons,...d.needs,...d.proof].filter(x=>label(x)!==name).map(x=><span key={x} className={'tag '+(d.needs.includes(x)?'verify':d.proof.includes(x)?'clear':'action')}>{d.needs.includes(x)?<ShieldQuestion size={14}/>:d.proof.includes(x)?<CheckCircle2 size={14}/>:<AlertCircle size={14}/>}{label(x)}</span>)}</div>
 <div className="sub"><h3>{t('Đối chiếu bằng chứng','Evidence comparison')}</h3><button className="link" onClick={source} id="raw">{t('Bản ghi gốc','Source records')} <ArrowUpRight size={15}/></button></div>
 <div className="pair"><div className="datarow headings"><span>{t('Nguồn','Source')}</span><span>{t('Trạng thái','Status')}</span><span>{t('Phụ trách','Owner')}</span><span>{t('Hạn · ICT','Due · ICT')}</span></div>
 <div className="datarow"><b><Activity/>{d.event?'#'+d.id:t('Thiếu','Absent')}</b><span className={issue('open_event_only_closed_tickets')||issue('recovery_needs_review')?'bad':''}>{d.event?d.event.closed?t('Phục hồi','Recovered'):t('Đang mở','Active'):'—'}</span><span>{f.accepted||'—'}</span><span className={late?'bad':''}>{f.notice_due?clock(f.notice_due):'—'}{f.notice_due&&<small>{t('Thông báo','Notice')}</small>}</span></div>
 {d.tickets.map((s:Any)=><div className="datarow" key={s.ticket_id}><b className={issue('multiple_open_tickets')?'bad':''}><Ticket/>{s.ticket_id}</b><span className={issue('open_event_only_closed_tickets')?'bad':''}>{s.state==='open'?t('Đang mở','Open'):t('Đã đóng','Closed')}</span><span className={s.state==='open'&&(!s.owner||issue('assignment_rollback'))?'bad':''}>{s.owner||(s.state==='open'?t('Chưa giao','Unassigned'):'—')}</span><span className={s.state==='open'&&(!s.next_check_utc||Date.parse(s.next_check_utc)<=Date.parse(info.cutoff))?'bad':''}>{clock(s.next_check_utc)}{s.state==='open'&&<small>{t('Kỹ thuật','Technical')}</small>}</span></div>)}
 {!d.tickets.length&&<div className="missing"><Ticket size={16}/>{t('Không có ticket tương ứng trong bản xuất','No matching exported ticket')}</div>}
 {d.ticket_count>20&&<div className="sub"><button disabled={offset===0} onClick={()=>more(offset-20)}>←</button>{offset+1} – {offset+d.tickets.length} / {d.ticket_count}<button disabled={offset+20>=d.ticket_count} onClick={()=>more(offset+20)}>→</button></div>}</div>
 <div className="sub"><h3>{t('Diễn biến','Timeline')}</h3><button className="link" onClick={history}><BookOpen size={15}/>{t('Nhật ký','History')} <span>{d.history.length?d.history.length:''}</span></button></div>
 <Trace d={d} info={info} t={t}/>
 <div className="hint"><CornerDownRight size={19}/><div><b>{t('Bước tiếp theo','Next action')}</b><p>{f.kind==='login'?label('login',true)+' ':''}{Array.from(new Set([...(d.reasons.length?d.reasons:d.needs.length?[]:d.proof.length?d.proof:['clear']),...(d.needs.length?['verify']:[])])).map(x=>label(x,true)).join(' ')}</p></div></div>
 </>}

