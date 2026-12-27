import React,{useState,useEffect} from 'react'
import {Activity,ArrowLeft,ArrowRight,ArrowUpRight,BarChart3,CalendarDays,ChartNoAxesCombined,Check,ChevronLeft,ChevronRight,Clock3,CloudUpload,Database,Download,FileText,FlaskConical,History,Info,RotateCcw,Timer,TriangleAlert} from 'lucide-react'
import {api,Any,clock,readPart} from './types'
type T=(vi:string,en:string)=>string
const stamp=(day:string)=>day.slice(8,10)+'/'+day.slice(5,7)
function summaryDownload(data:Any,filename:string){
 const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
 const a=document.createElement('a');a.href=url;a.download=filename;a.click()
 setTimeout(()=>URL.revokeObjectURL(url),15000)
}
function FileButton({text,format,send,disabled}:{text:string;format:string;send:(file:File)=>void;disabled:boolean}){
 return <label className="fileBtn outline"><CloudUpload/>{text}<input type="file" aria-label={text} accept={format} disabled={disabled} onChange={ev=>{const file=ev.target.files?.[0];if(file)send(file);ev.target.value=''}}/></label>
}
function Pilot({t}:{t:T}){
 const [r,set]=useState<Any>(),[error,fail]=useState(''),[busy,load]=useState(false)
 async function inspect(f:File){fail('');load(true);set(undefined)
 try{set(await api('pilot',{data:await readPart(f)}))}catch(e){fail((e as Error).message)}finally{load(false)}}
 return <section className="pilot5">
 <h2>{t('Đo hiệu quả bàn giao','Measure handover outcomes')}</h2>
 <p>{t('Ghi một dòng mỗi ca. Cùng mã cặp, kíp, dịch vụ, số việc và số ngoại lệ. Tuần 1 dùng cách hiện tại, tuần 2 dùng ứng dụng.','One row per shift. Match pair ID, crew, service, queue and exception count. Week 1 is the baseline, week 2 is the trial.')}</p>
 <div className="line"><a className="outline" download="pilot.csv" href="/pilot.csv"><Download/>{t('Tải mẫu CSV','CSV template')}</a><FileButton format=".csv" text={t('Phân tích CSV','Analyze CSV')} send={inspect} disabled={busy}/></div>
 {error&&<p role="alert" className="error">{t('Kiểm tra cột và dữ liệu','Check the data and headers')} · {error}</p>}
 {!r?<div className="emptyPilot"><Timer/><h3>{t('Chưa có cặp ca quan sát','No observed shift pairs')}</h3><p>{t('Chỉ báo cáo kết quả từ tệp bạn chọn. Không dùng kết quả mô phỏng để tính thời gian tiết kiệm.','Only observations from your file count. Simulations do not establish time savings.')}</p></div>:<>
 <p>{t('Cặp đủ điều kiện','Matched')} <b>{r.pairs}</b>　{t('Thiếu dữ liệu','Incomplete')} {r.missing}　{t('Khác tải','Mismatch')} {r.mismatch}　{t('Loại có lý do','Excluded')} {r.excluded}</p>
 {r.pairs>0&&<><h2>{t('Trung vị số phút giảm theo từng cặp','Median minutes saved per pair')} · {r.paired_minutes}</h2>
 <div className="pilottable">{[['minutes',t('Số phút trung vị','Median minutes')],['missed',t('Việc bỏ sót','Missed items')],['questions',t('Lần hỏi lại','Follow-up questions')],['valid',t('Ca hợp lệ','Valid shifts')],['blocked',t('Chặn nhầm','False blocks')],['gaps',t('Ca thiếu dữ kiện','Incomplete shifts')]].map(([k,v])=><div className="line" key={k}><span>{v}</span><b className="push">{r.baseline[k]}</b><ArrowRight/><b>{r.trial[k]}</b></div>)}</div>
 <p>{t('Số âm nghĩa là mất nhiều thời gian hơn. Chưa thể kết luận quan hệ nhân quả.','Negative values mean a slower process. Observational comparison only.')}</p></>}
 <button className="link" onClick={()=>summaryDownload(r,'pilot.json')}><Download/>{t('Tải kết quả','Save results')}</button></>}
 </section>
}

export function Analysis({t,en,visit,readOnly}:{t:T;en:boolean;visit:(id:number)=>Promise<void>;readOnly:boolean}){
 const [stats,show]=useState<Any>(),[source,keep]=useState(''),[selected,pick]=useState(''),[metric,choose]=useState('opened'),[range,span]=useState(0)
 const [busy,load]=useState(false),[error,fail]=useState(''),[pilot,switchTo]=useState(false)
 const num=(n:number)=>n.toLocaleString(en?'en-US':'vi-VN')
 async function inspect(file?:File){
   load(true);fail('')
   try{
      const data=file?await readPart(file):null
      const report=await api(file?'archive/analyze':'archive',file?{data}:undefined)
      keep(data||'');show(report);span(0)
      const last=report.days.filter((x:Any)=>x.cuts.some((c:Any)=>c.open)).at(-1)||report.days.at(-1)
      pick(last.day)
   }catch(e){fail((e as Error).message)}finally{load(false)}
 }
 useEffect(()=>{inspect()},[])
 const days:Any[]=stats?.days.slice(-range)||[]
 const day=days.find(x=>x.day===selected)||days.at(-1)
 const peak=Math.max(1,...days.map(x=>x[metric]))
 const ix=days.indexOf(day!)
 const view=(d:Any)=>{pick(d.day)}
 async function open(at:string){
    load(true);fail('')
    try{const r=await api('archive/open',{data:source,at});await visit(r.id)}
    catch(e){fail((e as Error).message)}finally{load(false)}
 }
 return <article className="analysis">
 <div className="analysisTop line">
 <div><div className="line analyticsSource"><Database/>{pilot?t('Quan sát tại chỗ','Local study'):source?t('Statuspage · Tệp tại máy','Statuspage · Local file'):t('Statuspage · Bản tổng hợp công khai','Statuspage · Public archive')}</div>
 <h1>{pilot?t('Đánh giá vận hành','Operations study'):t('Diễn biến sự cố','Incident trends')}</h1></div>
 <div className="push line"><div className="switch5"><button aria-pressed={!pilot} onClick={()=>switchTo(false)}><ChartNoAxesCombined/>{t('Lịch sử','History')}</button><button id="openStudy" aria-pressed={pilot} onClick={()=>switchTo(true)}><Timer/>{t('Đo thử','Pilot')}</button></div>
 {!pilot&&<FileButton format=".json" text={t('Đọc Statuspage','Load Statuspage')} send={inspect} disabled={busy}/>}</div></div>
 {pilot?<Pilot t={t}/>:<>
 {error&&<p role="alert" className="error">{t('Chưa thể đọc tệp hoặc mốc giờ. Dữ liệu trước đó được giữ nguyên.','Could not load file or time. Previous results retained.')} · {error}</p>}
 {!stats||!day?<div className="blank">{busy?'…':null}</div>:<>
 <div className="line analysisMeta"><CalendarDays/>{stamp(stats.days[0].day)} – {clock(stats.at,true)} ICT
 {source&&<button className="link" onClick={()=>inspect()} disabled={busy}><RotateCcw/>{t('Về mẫu công khai','Public archive')}</button>}
 <button className="push link" onClick={()=>summaryDownload(stats,'statuspage-summary.json')}><Download/>{t('Tải tổng hợp','Export summary')}</button></div>
 <div className="analyticsStats">{[
 [t('Sự cố','Incidents'),num(stats.count),num(stats.updates)+t(' cập nhật',' updates')],
 [t('Mở đồng thời nhiều nhất','Peak concurrent'),stats.peak,t('Theo giờ công bố','By publication time')],
 [t('Mốc chốt có sự cố mở','Open at shift change'),stats.open_cuts,t('Mỗi 8 giờ · ICT','Every 8 hours · ICT')],
 [t('Trung vị từ tin đầu đến tin đóng','Median to closure post'),stats.durations?num(stats.durations.median)+' '+t('ph','min'):'—',stats.durations?'P90 · '+num(stats.durations.p90)+' '+t('ph','min')+' · n='+stats.durations.n:'—']
 ].map(([k,v,n])=><div key={k}><small>{k}</small><strong>{v}</strong><span>{n}</span></div>)}</div>
 <div className="analyticsGrid">
 <section className="trendPanel">
 <div className="line"><h2>{t('Theo ngày','By day')}</h2><select className="push" aria-label={t('Chỉ số','Metric')} value={metric} onChange={e=>choose(e.target.value)}>
 <option value="opened">{t('Ghi nhận mới','New reports')}</option><option value="updates">{t('Lần cập nhật','Updates')}</option><option value="peak">{t('Mở đồng thời','Peak concurrent')}</option></select>
 <div className="switch5">{[7,30,0].map(n=><button key={n} disabled={!!n&&n>=stats.days.length} aria-pressed={range===n} onClick={()=>{span(n);if(n&&!stats.days.slice(-n).includes(day))pick(stats.days.at(-1).day)}}>{n?n+t(' ngày',' days'):t('Tất cả','All')}</button>)}</div></div>
 <div className="histogram">
 {[...new Set([0,Math.ceil(peak/3),Math.ceil(2*peak/3),peak])].map(n=><div className="histGrid" style={{bottom:100*n/peak+'%'}} key={n}><span>{n}</span></div>)}
 <div className="histBars">{days.map((d,i)=>{const active=d.day===day.day,has=d.cuts.some((c:Any)=>c.open)
 return <button key={d.day} aria-label={stamp(d.day)+' · '+d[metric]} className={has?'hasOpen':''} aria-pressed={active} title={stamp(d.day)+' · '+d[metric]} onClick={()=>view(d)} onKeyDown={ev=>{if(['ArrowLeft','ArrowRight'].includes(ev.key)){ev.preventDefault();const next=days[i+(ev.key==='ArrowLeft'?-1:1)];if(next){view(next);(ev.currentTarget.parentElement?.children[days.indexOf(next)] as HTMLElement)?.focus()}}}}>
 <i style={{height:100*d[metric]/peak+'%'}}/>{active&&<b style={{bottom:100*d[metric]/peak+'%'}}>{d[metric]}</b>}
 {(i%Math.ceil(days.length/6)===0)&&<time>{stamp(d.day)}</time>}</button>})}</div></div>
 <div className="line chartLegend"><span/>{t('Còn việc lúc chuyển ca','Open at handover')}<small className="push">{days.length} {t('ngày','days')}</small></div>
 </section>
 <section className="cutPanel">
 <div className="line"><h2>{stamp(day.day)}/{day.day.slice(0,4)}</h2>
 <button className="tool push" aria-label="←" disabled={ix===0} onClick={()=>view(days[ix-1])}><ChevronLeft/></button>
 <button className="tool" aria-label="→" disabled={ix===days.length-1} onClick={()=>view(days[ix+1])}><ChevronRight/></button></div>
 <p>{day.opened} {t('mới','new')} · {day.updates} {t('cập nhật','updates')} · {day.closed} {t('đóng','closed')}</p>
 {day.cuts.map((c:Any)=><div className="cutline line" key={c.at}><Clock3/><time>{clock(c.at)}{clock(c.at)==='00:00'?' +1':''}</time>
 <span className={'push '+(c.open?'warn':'muted')}>{c.open?c.open+t(' đang mở',' open'):t('0 đang mở','None open')}</span>
 {!c.complete&&<small>{t('Lẻ','Partial')}</small>}{source&&!readOnly&&<button className="tool openArchive" disabled={busy} title={t('Mở bản dựng lại','Review reconstructed snapshot')} onClick={()=>open(c.at)}><ArrowUpRight/></button>}</div>)}
 <small>{source?t('Mở mốc để tạo bản đối soát bằng mã ẩn danh. Chưa có nguồn ticket.','Open a cutoff to create a pseudonymous review. Ticket source missing.'):t('Chỉ lưu tổng hợp. Đọc tệp gốc nếu cần mở từng ca để đối soát.','Aggregate only. Load a local export to open shifts for review.')}</small></section>
 <section className="impactPanel"><h2>{t('Mức ảnh hưởng cuối kỳ','Final impact')}</h2>
 <div className="distribution">{Object.entries(stats.impact).map(([k,n])=><i className={'impact-'+k} key={k} style={{flex:Number(n)}}/>)}</div>
 <div className="impactList">{Object.entries(stats.impact).map(([k,n])=>Number(n)>0&&<span key={k}><i className={'impact-'+k}/>{({critical:t('Nghiêm trọng','Critical'),major:t('Lớn','Major'),minor:t('Nhỏ','Minor'),none:t('Không ảnh hưởng','None'),other:t('Khác','Other')} as Any)[k]} <b>{String(n)}</b></span>)}</div>
 </section>
 <section className="qualityPanel"><h2><Info/> {t('Giới hạn dữ liệu','Data limitations')}</h2>
 <p>{stats.conflicts} {t('sự cố có giờ khôi phục lệch trên 1 phút so với tin đóng đầu tiên.','incidents differ by over 1 minute between recovery and first closure post.')}</p>
 {stats.first_closed>0&&<p>{stats.first_closed} {t('sự cố chỉ được ghi nhận khi đã đóng, loại khỏi mẫu thời lượng.','incidents first reported closed, excluded from durations.')}</p>}
 <small>{t('Dùng thời điểm tạo cập nhật. Thời lượng công bố không phải thời gian mất dịch vụ.','Calculated from published updates. These durations do not measure downtime.')}</small></section>
 </div>
 </>}
 </>}
 </article>
}
