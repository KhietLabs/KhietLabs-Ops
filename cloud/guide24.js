'use strict'
{
 const $=s=>document.querySelector(s)
 function save(text,type,name){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([text],{type}))
  a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),20000)
 }
 $('#share').onclick=async()=>{
  const link=location.origin+location.pathname
  try{await navigator.clipboard.writeText(link);$('#shareNote').textContent='Đã sao chép địa chỉ công cụ.'}
  catch{$('#shareNote').textContent=link}
 }
 if($('#owner')){
  const boxes=[...document.querySelectorAll('.checks input')]
  const opened=Date.now()
  function update(){
   const owner=$('#owner').value.replace(/[\u0000-\u001f\u202a-\u202e\u2066-\u2069]/g,' ').trim()
   const deadline=new Date(opened+7*3600000+Number($('#minutes').value)*60000).toISOString().slice(0,16).replace('T',' ')
   const missing=boxes.filter(b=>!b.checked)
   $('#progress').textContent=missing.length?'Còn '+missing.length+' bước cần kiểm tra':'Đã rà soát 4 bước'
   $('#output').textContent=['BẢN NHÁP · TÌNH HUỐNG MẪU',$('#case').textContent,$('#situation').textContent,'','Phụ trách · '+(owner||'Chưa có người'),'Hạn kiểm tra · '+deadline+' ICT','',$('#action').textContent,'',...missing.map(b=>'□ '+b.parentNode.innerText)].join('\n')
   $('#txt').disabled=!owner
  }
  $('.edit').oninput=update
  $('#txt').onclick=()=>save('\ufeff'+$('#output').textContent,'text/plain;charset=utf-8','KhietLabs-ca-mau.txt')
  update()
 }else{
  let samples=[],started=0,active=false
  const fmt=n=>n==null?'—':n.toFixed(1)+' ms'
  const number=()=>Math.round(performance.now()*10)/10
  function render(){
   const times=samples.filter(x=>x.ok).map(x=>x.ms).sort((a,b)=>a-b)
   const n=times.length
   const edge=[...new Set(samples.filter(x=>x.ok).map(x=>x.edge))]
   const summary={expected:6,attempts:samples.length,ok:n,failed:samples.length-n,median:n?Math.round((times[(n-1)>>1]+times[n>>1])*5)/10:null,p95:n?times[Math.ceil(.95*n)-1]:null}
   $('#ok').textContent=n+' / 6'
   $('#failed').textContent=summary.failed
   $('#edge').textContent=edge.join(' · ')||'Cloudflare'
   for(const name of ['median','p95'])$('#'+name).textContent=fmt(summary[name])
   $('#progress').textContent=active?'Đang đo '+samples.length+' / 6':samples.length?(n?'Hoàn tất · '+n+' lượt có phản hồi':'Không nhận được phản hồi hợp lệ'):'Chưa có mẫu'
   $('#chart').replaceChildren()
   for(let i=0;i<6;i++){
     const row=document.createElement('div'),bar=document.createElement('i'),part=document.createElement('span'),value=document.createElement('b')
     const it=samples[i]
     value.textContent=it&&!it.ok?'Lỗi':fmt(it?.ms)
     part.style.width=((it?.ms||0)/Math.max(...times,1)*100)+'%'
     bar.append(part);row.append('0'+(i+1),bar,value);$('#chart').append(row)
   }
   return summary
  }
  async function read(){
   const nonce=Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('')
   const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),5500)
   const t=number()
   try{
    const r=await fetch('/wan24/ping?nonce='+nonce,{cache:'no-store',credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',signal:abort.signal})
    if(!r.ok||!r.headers.get('cache-control')?.includes('no-store'))throw Error()
    const data=await r.json()
    if(data.nonce!==nonce||data.service!=='KhietLabs-WAN-24'||!/^[A-Z]{3}$/.test(data.edge))throw Error()
    return {ok:true,ms:Math.round((number()-t)*10)/10,edge:data.edge}
   }catch{return {ok:false}}
   finally{clearTimeout(timer)}
  }
  $('#measure').onclick=async()=>{
   if(active)return
   active=true;started=Math.floor(Date.now()/1000);samples=[]
   $('#measure').disabled=$('#download').disabled=true
   render()
   for(let i=0;i<6;i++){
     if(i)await new Promise(r=>setTimeout(r,650))
     samples.push(await read());render()
   }
   active=false;render()
   $('#download').disabled=false
   $('#measure').textContent='Đo lại'
   setTimeout(()=>$('#measure').disabled=false,10000)
  }
  $('#download').onclick=()=>save(JSON.stringify({v:24,started,via:'browser',rows:samples,...render()},null,2),'application/json','KhietLabs-WAN.json')
  render()
 }
}
