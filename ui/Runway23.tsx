import React,{useState,useEffect,useMemo} from 'react'
import {ArrowRight,ArrowLeft,RotateCcw,Check,Clock3,ArrowUpRight,UserRound,RefreshCw} from 'lucide-react'
import {level,project,advice,Snap} from './slots23'
import './runway23.css'
type T=(vi:string,en:string)=>string
type Props={t:T,read:()=>Promise<Snap>,offer?:(id:string,rev:number,target:string,note:string)=>Promise<unknown>,close?:()=>void,visit?:(id:string)=>void,trial?:boolean,buy?:()=>void}
const time=(v:number)=>new Date(1000*(v+25200)).toISOString().slice(11,16)
const fmt=(v:number)=>new Date(1000*(v+25200)).toISOString().slice(0,10).split('-').reverse().join('/')
export function scenario():Snap{
 const now=Date.UTC(2026,11,14,13,30)/1000
 const rows=[
  ['HN','Mất tín hiệu tuyến chính','critical','Minh',6,'Zabbix'],
  ['ĐN','Độ trễ cụm máy chủ tăng','major','Minh',8,'Zabbix'],
  ['HCM','Đăng nhập ngoài giờ','major','Khoa',12,'Wazuh'],
  ['HN','Đối chiếu lưu lượng dự phòng','major','Minh',14,'Zabbix'],
  ['HCM','Dung lượng ổ đĩa vượt ngưỡng','minor','Linh',19,'Zabbix'],
  ['ĐN','Kiểm tra đồng bộ nhật ký','minor','Khoa',24,'Wazuh']
 ].map(([site,title,severity,owner,due,src],i)=>({id:'S'+(381+i),site:String(site),title:String(title),severity:String(severity),owner:String(owner),due:now+Number(due)*60,src:String(src),rev:1,target:''}))
 return {now,rows,me:'Minh',people:['Minh','Linh','Khoa'],total:rows.length}
}
export function Runway23({t,read,offer,close,visit,trial=false,buy}:Props){
 const [snap,put]=useState<Snap|undefined>(trial?scenario:undefined),[duration,setDuration]=useState(5),[range,setRange]=useState(30)
 const [selected,pick]=useState(trial?'S382':''),[person,assign]=useState(''),[note,write]=useState(''),[status,say]=useState(''),[busy,wait]=useState(false)
 const [sent,done]=useState(false),[review,confirm]=useState(false),[idx,index]=useState(0),[age,elapsed]=useState(0)
 const reset=()=>{assign('');say('');write('');confirm(false)}
 const load=async()=>{wait(true);reset();try{put(await read());pick('');index(0);elapsed(0)}catch{put(undefined);say(t('Không tải được. Hãy thử lại.','Could not load. Retry.'))}finally{wait(false)}}
 useEffect(()=>{if(!trial)load()},[])
 useEffect(()=>{if(trial)return;const tm=setInterval(()=>elapsed(x=>x+1),1000);return()=>clearInterval(tm)},[])
 const now=snap?.now||0
 const base=useMemo(()=>snap?project(snap,duration,range,new Map()):[],[snap,range,duration])
 const proposal=useMemo(()=>snap?advice(snap,duration,range):undefined,[snap,range,duration])
 const choice=base.find(x=>x.id===selected)||base[0]
 const rows=useMemo(()=>snap&&person&&choice?project(snap,duration,range,new Map([[choice.id,person]])):base,[snap,base,choice,person,duration,range])
 const item=rows.find(x=>x.id===choice?.id)
 const late=rows.filter(x=>x.late).length,initial=base.filter(x=>x.late).length
 const can=item&&item.owner===snap?.me&&!item.target&&!!(trial||offer)
 const limit=snap&&snap.total>snap.rows.length
 const pageCount=Math.max(1,Math.ceil(rows.length/8)),current=Math.min(idx,pageCount-1)
 const focus=(id:string)=>{reset();pick(id);index(Math.max(0,Math.floor(base.findIndex(x=>x.id===id)/8)))}
 const controls=()=>{if(matchMedia('(max-width:930px)').matches)requestAnimationFrame(()=>document.querySelector('.decision23')?.scrollIntoView({block:'nearest'}))}
 const jump=()=>{if(!proposal)return;focus(proposal.id);assign(proposal.person);write(trial?'Kiểm tra độ trễ và cập nhật kết quả vào phiếu trực.':'')}
 const submit=async()=>{
  if(!snap||!item||!person||!can||busy||!note.trim()||limit)return
  if(trial){
   if(!review){confirm(true);return}
   put({...snap,rows:snap.rows.map(r=>r.id===item.id?{...r,owner:person,rev:r.rev+1}:r)})
   const message=person+' đã nhận việc. Hạn '+time(item.due)+' ICT được giữ nguyên.'
   reset();done(true);say(message);return
  }
  if(!offer||age>=120)return
  if(!review){confirm(true);return}
  wait(true)
  try{
    await offer(item.id,item.rev,person,note.trim())
    await load();say(t('Đã gửi. Bạn vẫn phụ trách tới khi đồng nghiệp nhận.','Sent. Ownership stays with you until acceptance.'))
  }catch{say(t('Chưa xác nhận được. Làm mới để kiểm tra phiên bản và quyền.','Unconfirmed. Refresh to check the current version and permissions.'));confirm(false)}
  finally{wait(false)}
 }
 const pct=(n:number)=>Math.min(100,Math.max(0,n*100/range))+'%'
 const retry=()=>{reset();put(scenario());pick('S382');index(0);done(false);setDuration(5);setRange(30)}
 const view=rows.slice(current*8,current*8+8)
 return <div className={'run23'+(trial?' sample23':'')} aria-busy={busy}>
 <div className="head23">
  <div>{close&&<button className="quiet23" onClick={close} disabled={busy}><ArrowLeft/>{t('Phòng trực','Watch')}</button>}<h2>{trial?'Ca trực Hà Nội · 20:30':t('Dự báo trễ hẹn','Deadline forecast')}</h2>
  <span>{trial?'Dữ liệu mẫu · Nhấn vào từng việc để thử':snap?fmt(now)+' · '+time(now)+' ICT · '+t('Toàn bộ trạm','All sites'):''}</span></div>
  <div className="knobs23">
   <label>{t('Mỗi việc','Per check')}<select id="effort23" disabled={busy||review} value={duration} onChange={e=>{setDuration(+e.target.value);reset()}}>{[3,5,8,10].map(n=><option value={n} key={n}>{n} {t('phút','min')}</option>)}</select></label>
   <label>{t('Khoảng dự báo','Horizon')}<select id="range23" disabled={busy||review} value={range} onChange={e=>{setRange(+e.target.value);pick('');index(0);reset()}}>{[15,30,60].map(n=><option value={n} key={n}>{n} {t('phút','min')}</option>)}</select></label>
   <button className="quiet23" disabled={busy} onClick={trial?retry:load} id="reset23">{trial?<RotateCcw/>:<RefreshCw/>}{trial?'Làm lại':t('Làm mới','Refresh')}</button>
  </div>
 </div>
 {limit&&<p role="alert">{t('Chỉ hiện 2.000 việc đến hạn sớm nhất. Tạm khóa gợi ý khi thiếu dữ liệu.','Only first 2,000 checks loaded. Suggestions disabled.')}</p>}
 {age>=120&&<p role="alert">{t('Dữ liệu đã quá hai phút. Làm mới trước khi gửi.','Snapshot over two minutes old. Refresh before sending.')}</p>}
 {status&&<p className="notice23" role="status">{status}</p>}
 {snap&&<><button className="mobile23" onClick={controls}>{t('Nguy cơ trễ','At risk')} <b>{late} / {rows.length}</b> · {t('Xem phân công','Assignments')} ↓</button>
 <div className="body23">
 <section className="matrix23">
 <div className="axes23"><b>{rows.length} {t('việc cần kiểm tra','checks')}</b><div>{[0,1,2,3].map(i=><time key={i}>{time(now+i*range*20)}</time>)}</div></div>
 {!view.length&&<div className="empty23">{t('Không có việc đến hạn trong khoảng này.','No checks due in this period.')}</div>}
 {view.map(x=><button className="lane23" key={x.id} aria-pressed={item?.id===x.id} disabled={busy||review} onClick={()=>{focus(x.id);controls()}}>
  <span className="name23"><b className={'badge23 '+x.severity}>{level(x)}</b><span><strong>{x.title}</strong><small>{x.site} · {x.proposed||t('Chưa giao','Unassigned')} {x.target&&' → '+x.target}</small></span></span>
  <span className={'track23 '+(x.late?'risk23':'')+(x.owner!==x.proposed?' moved23':'')}>
   <span className="grid23"/><i style={{left:pct(x.begin),width:pct(Math.max(0,Math.min(x.end,range)-x.begin))}}/>
   <span className="deadline23" style={{left:pct(x.limit)}}/>
   <span className="lag23">{x.missing?t('Thiếu người','Unstaffed'):x.late?'+'+Math.ceil(x.end-x.limit)+' '+t('ph','m'):time(x.due)}</span>
  </span>
 </button>)}
 <div className="legend23"><span><i/>{t('Thời gian dự kiến','Planned')}</span><span><i/>{t('Có rủi ro','At risk')}</span><span><i/>{t('Hạn kiểm tra','Deadline')}</span>
 {pageCount>1&&<span><button disabled={!current||busy||review} onClick={()=>focus(base[(current-1)*8].id)} aria-label={t('Trang trước','Previous')}><ArrowLeft/></button>{current+1}/{pageCount}<button disabled={current+1===pageCount||busy||review} onClick={()=>focus(base[(current+1)*8].id)} aria-label={t('Trang sau','Next')}><ArrowRight/></button></span>}</div>
 </section>
 <div className="decision23" tabIndex={-1}>
 <div className="score23" aria-live="polite"><span>{person?t('Nếu được nhận','If accepted'):t('Nguy cơ trễ','At risk')}</span>
 <strong id="score23">{person&&<><del>{initial}</del><ArrowRight/></>}<em className={late?'risk23':''}>{late}</em> / {rows.length}</strong></div>
 {proposal&&!person&&!review&&<button className="suggest23" id="auto23" disabled={busy} onClick={jump}>{t('Gợi ý chuyển việc','Simulate a move')}<ArrowRight/></button>}
 {item&&<>
 <h3>{item.title}</h3>
 <div className="due23"><Clock3/>{t('Hạn','Due')} {fmt(item.due)} · {time(item.due)} ICT</div>
 <div className="due23"><UserRound/>{item.owner||t('Chưa có người nhận','Unassigned')}{item.target?' → '+item.target+t(' (chờ nhận)',' (pending)'):''}</div>
 {can&&!limit&&!review&&<label>{t('Thử chuyển cho','Try moving to')}<select id="assign23" value={person} disabled={busy} onChange={e=>{assign(e.target.value);say('');if(trial)write('Kiểm tra lại và báo trưởng ca khi có thay đổi.')}}>
 <option value="">{t('Giữ nguyên','Keep owner')}</option>{snap.people.filter(x=>x!==snap.me).map(x=><option key={x}>{x}</option>)}</select></label>}
 {person&&can&&<>
 {review?<p>{trial?'Đã gửi đề nghị. Bạn đang đóng vai '+person+'.':t('Xác nhận gửi cho ','Confirm sending to ')+person+'?'}<br/>{note}</p>:
 <label>{t('Bước tiếp theo','Next action')}<textarea id="instruction23" maxLength={320} rows={2} value={note} onChange={e=>write(e.target.value)}/></label>}
 <button id="offer23" className="go23" disabled={busy||note.trim().length<4||(!trial&&age>=120)} onClick={submit}>
 {review?(trial?'Nhận việc với vai '+person:t('Xác nhận gửi','Confirm send')):trial?'Gửi bàn giao':t('Xem lại đề nghị','Review proposal')}{review?<Check/>:<ArrowRight/>}</button>
 <button className="quiet23" disabled={busy} onClick={reset}>{t('Bỏ phương án','Discard preview')}</button>
 </>}
 {!can&&<p>{item.target?t('Đang đợi xác nhận. Chủ cũ vẫn giữ trách nhiệm.','Waiting for acceptance.'):t('Chỉ có thể đề nghị chuyển việc bạn phụ trách.','Only your own checks may be offered.')}</p>}
 {visit&&<button className="quiet23" disabled={busy} onClick={()=>visit(item.id)}>{t('Xem hồ sơ','View incident')}<ArrowUpRight/></button>}
 </>}
 {sent&&buy&&<button className="go23" onClick={buy}>Dùng với dữ liệu của đội <ArrowRight/></button>}
 </div></div>
 <details className="explain23"><summary>{t('Cách tính và giới hạn','How this estimate works')}</summary>
 <p>{t('Mỗi người kiểm tra lần lượt từ hạn gần nhất, bắt đầu cùng lúc. Mỗi việc dùng số phút bạn chọn. Thiếu người hoặc xong sau hạn được tính có rủi ro. Gợi ý thử chuyển một việc của bạn cho tài khoản đang hoạt động, tối đa 300 việc. Kiểm tra lịch trực, quyền và chuyên môn trước khi gửi. Ước tính này không phải số liệu SLA thực tế.','Each person works one check at a time in deadline order, starting together. Unstaffed or late checks count as risks. Suggestions test moving one of your checks among enabled accounts, up to 300 checks. Confirm availability and qualifications. This is an estimate, not measured SLA.')}</p></details>
 </>}
 </div>
}
