import React,{useState,useEffect} from 'react'
import {Any,api,clock,ict,inputTime} from './types'
import {Impact} from './Desk'
import {Labels,Fold,relative} from './Evidence'
import {ArrowUpRight,ArrowRight,UserRoundCheck,Check,AlertCircle,Clock3} from 'lucide-react'

export function Gate({info:i,t,label,open}:Labels&{info:Any;open:()=>void}){
 return <div className="checklist">
 <div><span>{t('Dữ liệu cục bộ','Local exports')}</span><b>{i.sources_present}/2 {t('nguồn','sources')}</b></div>
 <div><span>{t('Chứng cứ','Evidence')} · {i.policy}</span><b className={i.evidence_complete?'ok':'warn'}>{!i.current_policy?t('Cần nhập lại','Reimport required'):i.evidence_complete?t('Đủ theo chính sách','Sufficient'):t('Cần bổ sung','Incomplete')}</b></div>
 <div><span>{t('Ca nhận','Receiving shift')}</span><b>{i.ack?i.current_policy?t('Đã xác nhận','Confirmed'):t('Xác nhận cũ','Historical'):i.responsibility?t('Đã nhận có điều kiện','Conditional'):t('Chưa xác nhận','Unconfirmed')}</b></div>
 {!i.evidence_complete&&<button className="link" onClick={open}><AlertCircle/>{Object.entries(i.gate_blocks||{}).map(([k,n])=>label(k)+' × '+n).join(' · ')||t('Kiểm tra phạm vi và nhật ký','Check scope and journal')}<ArrowRight/></button>}
 </div>
}
export function Take({info:i,t,send}:{info:Any;t:Labels['t'];send:(v:Any)=>void}){
 const a=i.responsibility
 if(a)return <div className="conditional"><b>{t('Người nhận việc tồn','Follow-up owner')} · {a.owner}</b><p>{clock(a.due,true)} ICT · {a.reason}</p><small>{t('Ghi tại máy','Recorded locally')} · {clock(a.stamp,true)}</small></div>
 if(!i.can_assume)return null
 return <details className="conditional"><summary id="conditional">{t('Nhận trách nhiệm có điều kiện','Take conditional responsibility')}</summary>
 <p>{t('Theo dõi phần còn thiếu của ca này. Hồ sơ vẫn mở.','Follow up on gaps. The shift stays open.')}</p>
 <form onSubmit={ev=>{ev.preventDefault();const data=new FormData(ev.currentTarget);send({owner:data.get('owner'),due:ict(String(data.get('due'))),reason:data.get('reason')})}}>
 <div className="two"><label>{t('Chủ việc','Owner')}<input name="owner" defaultValue={i.member} readOnly={!!i.member} maxLength={64} required/></label><label>{t('Hạn theo dõi','Follow-up due')} · ICT<input name="due" type="datetime-local" min={inputTime(i.cutoff,1)} required/></label></div>
 <label>{t('Lý do','Reason')}<textarea name="reason" minLength={4} maxLength={500} required/></label>
 <button className="outline" id="assume"><UserRoundCheck/>{t('Nhận việc tồn','Take follow-up')}</button></form></details>
}

export function Brief({info,t,label,jump,fail,review}:Labels&{info:Any;jump:(r:Any)=>void;fail:(v:string)=>void;review:()=>void}){
 const [data,set]=useState<Any>(),[segment,only]=useState('all'),[limit,more]=useState(50),[present,project]=useState(false)
 useEffect(()=>{let live=true;api(info.id+'/brief').then(r=>live&&set(r)).catch(err=>live&&fail(err.message));return()=>{live=false}},[info])
 if(!data||data.info.id!==info.id)return <p className="blank">{t('Đang tổng hợp…','Preparing briefing…')}</p>
 const i=data.info,all:Any[]=data.entries
 const menus:[string,string,(r:Any)=>boolean][]=[
 ['all',t('Cần theo dõi','Watch list'),()=>true],['carry',t('Từ ca trước','Carried'),r=>r.carried],
 ['urgent',t('Đến hạn trong 15 phút','Due within 15 min'),r=>!!r.due&&Date.parse(r.due)-Date.parse(i.cutoff)<=900000],
 ['open',t('Chưa giao','Unassigned'),r=>!r.owner],['impact',t('Ảnh hưởng cao','High impact'),r=>['critical','high'].includes(r.impact)],
 ['gap',t('Thiếu chứng cứ','Evidence gaps'),r=>!!r.gaps.length||!!r.needs.length]]
 const list=all.filter(menus.find(v=>v[0]===segment)![2])
 const display=list.slice(0,limit)
 const date=list[0]?.due
 const reasons=Object.entries(i.gate_blocks||{}).map(([k,v])=>label(k)+' × '+v)
 if(i.coverage_reasons.length)reasons.push(t('Phạm vi chưa đủ','Coverage gaps'))
 if(i.unknown_count)reasons.push(i.unknown_count+t(' hồ sơ cần xác minh',' to verify'))
 if(!i.current_policy)reasons.push(t('Cần nhập lại','Reimport required'))
 return <article className={'digest'+(present?' present':'')}>
 <div className="line mast"><Fold size={23}/><b>{t('Bản giao ca','Shift briefing')}</b><span> / {clock(i.cutoff,true)} ICT</span><button className="link push" id="presentShift" aria-pressed={present} onClick={()=>project(!present)}>{present?t('Thu nhỏ','Compact'):t('Trình chiếu','Present')}</button><button className="link" onClick={review}>{i.policy}<ArrowUpRight/></button></div>
 <div className="briefLead">
 <div><h1>{i.pending+t(' việc chờ quyết định',' awaiting decisions')}</h1>
 <p className={i.evidence_complete?'ok':'warn'}>{reasons.join(' · ')||t('Đủ chứng cứ theo chính sách','Sufficient evidence')}</p>
 {i.responsibility&&<p>{t('Phụ trách việc tồn','Follow-up')} · {i.responsibility.owner} · {clock(i.responsibility.due,true)} ICT</p>}</div>
 <div className="firstDue"><small>{t('Hạn sớm nhất','Earliest deadline')}</small><strong>{clock(date)} {date&&<code>#{list[0].id}</code>}</strong><span className={Date.parse(date)<Date.parse(i.cutoff)?'red':''}>{relative(date,i.cutoff,t)}</span></div></div>
 <div className="line sections">{menus.map(([id,name,test])=><button key={id} id={'segment-'+id} aria-pressed={segment===id} onClick={()=>{only(id);more(50)}}>{name} <b>{all.filter(test).length}</b></button>)}
 <small className="push">{t('Theo hạn sớm nhất · ICT','Earliest first · ICT')}</small></div>
 <div className="entry headings"><span>{t('Hồ sơ','Record')}</span><span>{t('Việc và bằng chứng','Work and evidence')}</span><span>{t('Phụ trách','Owner')}</span><span>{t('Hạn','Due')}</span><span>{t('Quyết định','Decision')}</span></div>
 {display.map(r=><button key={r.id} id={'brief-'+r.id} className="entry" onClick={()=>jump(r)}><code>#{r.id}</code><span>{r.impact&&<Impact value={r.impact} t={t}/>}{r.service&&<b className="service">{r.service} · </b>}{[...new Set<string>([...r.reasons,...r.needs,...r.gaps])].map(k=>label(k)).join(' · ')||t('Tiếp tục theo dõi','Monitor')}{r.carried&&<small> / {t('Ca trước','Carried')}</small>}</span>
 <span>{r.owner||t('Chưa giao','Unassigned')}</span><time className={Date.parse(r.due)<Date.parse(i.cutoff)?'red':''}>{clock(r.due,true).replace('/'+clock(i.cutoff,true).slice(6,10),'')}</time>
 <span>{r.choice?label(r.choice):'—'}{r.next&&<small> · {clock(r.next)}</small>}</span><ArrowUpRight/></button>)}
 {limit<list.length&&<button className="link" onClick={()=>more(n=>n+50)}>{t('Xem thêm','Load more')} · {display.length}/{list.length}</button>}
 {!list.length&&<div className="blank"><Check/>{t('Không có việc trong mục này','No items here')}</div>}
 </article>
}
