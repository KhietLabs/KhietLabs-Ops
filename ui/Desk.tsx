import React,{useEffect,useRef,useState} from 'react'
import {Any,Detail,api,clock,keyOf,Row} from './types'
import {Labels,points,relative,Fold} from './Evidence'
import {Activity,ArrowRight,ArrowUpRight,BookOpen,Braces,Check,ChevronDown,ChevronRight,Clock3,Command,Database,Download,FileClock,FileInput,FilePlus2,Filter,GitCompareArrows,History,Inbox,Layers3,LockKeyhole,Network,PanelLeft,PanelRight,Plus,Radio,Search,Settings2,ShieldCheck,ShieldQuestion,Ticket,UsersRound,X} from 'lucide-react'

export function Impact({value,t}:{value?:string;t:Labels['t']}){
 const levels:Any={critical:t('Nghiêm trọng','Critical'),high:t('Cao','High'),medium:t('Vừa','Medium'),low:t('Thấp','Low')}
 return value?<span className={'impact '+value} title={t('Ảnh hưởng','Impact')}><i/><i/><i/>{levels[value]}</span>:null
}
export function Rail({t,popup,mode,change,soc,me,count}:{t:Labels['t'];popup:(k:string)=>void;mode:string;change:(k:string)=>void;soc:()=>void;me?:Any;count:number}){
 const nav=(name:string,label:string,I:any,fn?:()=>void)=><button key={name} aria-label={label} title={label} className={'nav-'+name} aria-current={mode===name} onClick={fn||(()=>popup(name))}><I/>{name==='proofs'&&count>0&&<span/>}<small>{label}</small></button>
 return <nav className="rail">
 <a className="monogram" href="/overview.html" title="KhietLabs Ops"><Fold/></a>
 {nav('room',t('Điều tra','Investigate'),Layers3,()=>change('room'))}
 {nav('brief',t('Giao ca','Brief'),BookOpen,()=>change('brief'))}
 {nav('cross',t('Đối chiếu','Compare'),GitCompareArrows,()=>change('cross'))}
 {nav('proofs',t('Duyệt','Review'),ShieldCheck)}
 <hr/>{me?.role!=='viewer'&&nav('soc','SOC',Network,soc)}
 {nav('coverage',t('Nguồn','Sources'),Database)}
 {me?.role!=='viewer'&&nav('import',t('Nhập','Import'),FileInput)}
 {(!me||['lead','admin'].includes(me.role))&&nav('export',t('Xuất','Export'),Download)}
 <div className="railEnd"/>
 {nav('commands',t('Lệnh','Commands'),Command)}
 {nav('team',me?.name||t('Nhóm','Team'),UsersRound)}
 </nav>
}

export function Comparison({info,items,current,t,label,visit}:Labels&{info:Any;items:Row[];current:string;visit:(id:string)=>void}){
 const [chosen,set]=useState<string[]>(()=>Array.from(new Set([current,...items.map(r=>r.id)].filter(Boolean))).slice(0,4))
 const [rows,fill]=useState<Detail[]>([]),[range,scale]=useState(80),[error,fail]=useState(''),[at,seek]=useState(0)
 const [manual,id]=useState(''),[hint,hover]=useState('')
 const tag=(x:Any)=>x.id+'/'+x.key
 useEffect(()=>{let active=true;fail('')
 Promise.all(chosen.map(v=>api(info.id+'/item?eid='+encodeURIComponent(v)))).then(d=>active&&fill(d)).catch(e=>active&&fail(e.message))
 return()=>{active=false}},[chosen,info.id])
 const cut=Date.parse(info.cutoff),cursor=cut+at*60000
 const fmt=(n:number)=>clock(new Date(n).toISOString())
 const records=rows.filter(r=>chosen.includes(r.id)).flatMap(r=>points(r,info,t).filter(x=>x.known<=cursor).map(x=>({...x,id:r.id}))).sort((a,b)=>a.at-b.at)
 const add=(key:string)=>{if(key&&!chosen.includes(key)&&chosen.length<8){set([...chosen,key]);id('')}}
 const left=cut-range*60000*.75,pct=(n:number)=>(n-left)*100/(range*60000)
 return <article className="cross">
 <div className="line"><h1>{t('Đối chiếu hồ sơ','Compare records')}</h1><select aria-label={t('Khoảng thời gian','Time span')} value={range} className="push" onChange={e=>{scale(+e.target.value);seek(0)}}>{[30,60,80,120,480,1440].map(n=><option key={n} value={n}>{n} {t('phút','min')}</option>)}</select></div>
 <p>{t('Đặt tối đa 8 hồ sơ trong cùng ca lên một trục giờ. Mốc tương lai là hạn dự kiến.','Align up to 8 records from the same shift. Future points show scheduled deadlines.')}</p>
 <div className="line chips">{chosen.map(k=><button key={k} onClick={()=>set(chosen.filter(v=>v!==k))}>#{k}<X/></button>)}
 {chosen.length<8&&<form className="line" onSubmit={e=>{e.preventDefault();add(manual.trim().replace(/^#/,''))}}>
 <input maxLength={96} list="recordList" aria-label="ID" value={manual} onChange={e=>id(e.target.value)} placeholder={t('Thêm ID','Add ID')}/><datalist id="recordList">{items.filter(r=>!chosen.includes(r.id)).map(r=><option key={r.id}>{r.id}</option>)}</datalist>
 <button className="tool" title={t('Thêm','Add')}><Plus/></button></form>}</div>
 {error&&<p className="error">{t('Kiểm tra ID vừa thêm.','Check the last ID.')} · {error}</p>}
 <div className="line mxLegend"><i className="dot"/>{t('Đã ghi nhận','Observed')}<i className="rhomb"/>{t('Hạn dự kiến','Scheduled')}<strong className="push">{records.length} {t('mốc','points')}</strong></div>
 <div className="matrix" onMouseLeave={()=>hover('')}>
 <div className="mxHead"><span>ICT</span><div>{[0,25,50,75,100].map(v=><time key={v} style={{left:v+'%'}}>{fmt(left+v*range*600)}</time>)}</div></div>
 {rows.filter(r=>chosen.includes(r.id)).map(r=><div key={r.id} className={'mxRow '+(hint.startsWith(r.id+'/')?'hot':'')}>
 <button onClick={()=>visit(r.id)}><span>#{r.id}<small>{r.facts.service_name||r.facts.service||''}</small></span><ArrowUpRight/></button>
 <div>{[0,25,50,75,100].map(v=><i key={v} style={{left:v+'%'}}/>)}<b style={{left:pct(cursor)+'%'}}/>
 {records.filter(x=>x.id===r.id&&pct(x.at)>=0&&pct(x.at)<=100).map((x,i,items)=><button key={x.key} onFocus={()=>hover(tag(x))} onBlur={()=>hover('')} onMouseEnter={()=>hover(tag(x))} onMouseLeave={()=>hover('')} aria-label={'#'+x.id+' · '+x.text+' · '+fmt(x.at)} title={x.text+' · '+fmt(x.at)} onClick={()=>visit(x.id)} style={{left:pct(x.at)+'%',top:i%2?'68%':'34%'}} className={'datum '+(x.due?'deadline ':'')+(x.alert&&at===0?'late ':'')+(pct(x.at)>83?'last ':'')+(hint===tag(x)?'hot ':'')+(hint===tag(x)||!hint&&(i===0&&(!items[i+2]||pct(items[i+2].at)-pct(x.at)>17)||x.alert&&at===0)?'show':'')}><span>{fmt(x.at)} · {x.text}</span></button>)}</div></div>)}
 </div>
 <div className="line replayAll"><History/><input aria-label={t('Mốc xem','Cursor')} min={-range*.75} max={0} step={.5} type="range" value={at} onChange={e=>seek(+e.target.value)}/><time>{fmt(cursor)} ICT</time><button className="link" onClick={()=>seek(0)}>{t('Về giờ chốt','Cutoff')}</button></div>
 <h2>{t('Trình tự bằng chứng','Evidence sequence')} · {records.length}</h2>
 {records.map(x=><button key={x.id+x.key} onMouseEnter={()=>hover(tag(x))} onMouseLeave={()=>hover('')} className={'crossLog '+(hint===tag(x)?'hot':'')} onClick={()=>visit(x.id)}><time>{clock(x.raw)}<small>{clock(x.raw,true).slice(0,5)}</small></time><code>#{x.id}</code><span>{x.text}</span><span>{x.due?t('Hạn','Deadline'):t('Đã ghi nhận','Observed')}</span><ArrowUpRight/></button>)}
 {!records.length&&<div className="blank"><FileClock/>{t('Chưa có dữ kiện ở mốc này','No evidence at this time')}</div>}
 </article>
}

export function Stream({d,info,t,label,visit,open}:Labels&{d:Detail;info:Any;visit:(id:string)=>void;open:(k:string)=>void}){
 const log=points(d,info,t)
 const source=(key:string)=>key==='accepted_at'?t('Biên nhận giao ca','Handover receipt'):key.endsWith('.applied')?t('Áp dụng phân công','Assignment applied'):key.startsWith('assignments.')?t('Yêu cầu phân công','Assignment request'):key.startsWith('series.')?t('Ca trước','Previous shift'):key==='ack'?t('Sổ gửi thông báo','Delivery log'):key.startsWith('tickets.')?t('Phiếu xử lý','Work ticket'):t('Nhật ký','Journal')
 const count=d.submissions.length
 return <section className="sourceStream">
 <div className="line streamTitle"><h2>{t('Bản ghi','Records')}</h2><span>{log.length}</span><button className="tool push" onClick={()=>open('raw')} title={t('Dữ liệu gốc','Source data')}><Braces/></button></div>
 <div className="streamList">
 {log.map((x,i)=>{const I=x.key==='notice_due'?Radio:x.key.startsWith('tickets')?Ticket:x.key.startsWith('assignments')?UsersRound:x.key.startsWith('series')?History:Activity
 return <button key={x.key} className={'sourceItem '+(x.alert?'alarm':x.due?'plan':'')} onClick={()=>open(x.key==='notice_due'||x.key==='ack'?'receipt':x.key.startsWith('assignments')&&d.facts.accepted?'assign':x.key.startsWith('series')?'history':'raw')}>
 <I/><div><div className="line"><strong>{x.text}</strong><time className="push">{clock(x.raw)}</time></div>
 <small title={x.key}>{x.key==='notice_due'&&!d.facts.ack?t('Chưa thấy biên nhận','No receipt yet'):x.due?t('Hạn dự kiến','Scheduled'):x.key==='opened'?info.adapter==='zabbix'?'Zabbix':'Statuspage':source(x.key)}</small></div></button>})}
 {!log.length&&<p>{t('Nguồn chưa cung cấp mốc.','Source times unavailable.')}</p>}
 </div>
 {d.connections.length>0&&<><h3>{t('Cùng thực thể','Same entity')}</h3>{d.connections.map(x=><button className="sourceItem" key={x.id} onClick={()=>visit(x.id)}><Network/><div><strong>{x.id} · {x.service}</strong><small>{x.method==='entity'?t('Cùng dịch vụ','Same service'):x.method} · {x.seconds}s</small></div></button>)}</>}
 <div className="streamEnd"><h3>{t('Hồ sơ nguồn','Source file')}</h3>
 <dl><dt>{t('Khu vực','Site')}</dt><dd>{d.facts.site||info.scope}</dd><dt>{t('Dịch vụ','Service')}</dt><dd>{d.facts.service_name||d.facts.service||'—'}</dd><dt>{t('Chính sách','Policy')}</dt><dd>{info.policy}</dd></dl>
 <button className="outline" onClick={()=>open('proofs')}><FilePlus2/>{t('Chứng từ bổ sung','Supplements')} {count>0&&count}</button></div>
 </section>
}
export function Palette({t,open,change,items,visit,label}:Labels&{open:(v:string)=>void;change:(v:string)=>void;items:Row[];visit:(v:string)=>void}){
 const [q,set]=useState('')
 const commands=[['room',t('Điều tra','Investigate')],['cross',t('Đối chiếu nhiều hồ sơ','Compare records')],['brief',t('Bản giao ca','Briefing')],['proofs',t('Duyệt chứng từ','Review evidence')],['team',t('Tài khoản và nhóm','Accounts and teams')],['handoff',t('Bàn giao ca','Hand over')],['import',t('Nhập dữ liệu','Import')],['export',t('Xuất báo cáo','Export')],...items.map(v=>['#'+v.id,'#'+v.id+' · '+label(keyOf(v))])]
 const filtered=commands.filter(r=>r[1].toLowerCase().includes(q.toLowerCase()))
 const launch=(k:string)=>k.startsWith('#')?visit(k.slice(1)):['room','cross','brief'].includes(k)?change(k):open(k)
 return <><input autoFocus id="commandField" aria-label={t('Tìm lệnh','Find command')} placeholder={t('Nhập lệnh hoặc ID trong trang…','Find command or ID on this page…')} value={q} onChange={e=>set(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&filtered.length)launch(filtered[0][0])}}/>
 {filtered.map(([k,v])=><button className="choice" key={k} onClick={()=>launch(k)}>{v}<ChevronRight className="push"/></button>)}{!filtered.length&&<p>{t('Không có kết quả','No matches')}</p>}</>
}
