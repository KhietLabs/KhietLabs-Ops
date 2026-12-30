'use strict'
{
  const $ = s=>document.querySelector(s)
  const list=$('#entries')
  const tmpl=$('#template')
  const clean=s=>s.replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g,' ').trim()
  const local=(ms=Date.now())=>new Date(ms+7*3600000).toISOString().slice(0,16)
  const stamp=s=>s.slice(8,10)+'/'+s.slice(5,7)+'/'+s.slice(0,4)+' '+s.slice(11)
  const labels={noc:'Mẫu NOC',soc:'Mẫu SOC',blank:'Bản nháp'}
  let mode='noc',dirty=false,confirmAction=null,version=0
  const text=(tag,content,cls='')=>{
    const e=document.createElement(tag)
    e.className=cls
    e.textContent=content
    return e
  }
  function promptChange(action){
    if(!dirty)return action()
    confirmAction=action
    $('#confirm').showModal()
  }
  $('#cancel').onclick=()=>$('#confirm').close()
  $('#replace').onclick=()=>{$('#confirm').close();confirmAction()}
  function append(data={}){
    if(list.children.length>=12)return
    const entry=tmpl.content.firstElementChild.cloneNode(true)
    entry.querySelectorAll('[data-key]').forEach(el=>{
      el.autocomplete='off'
      el.spellcheck=false
      el.value=data[el.dataset.key]||el.value
    })
    entry.querySelector('.remove').onclick=()=>promptChange(()=>{
      entry.remove()
      if(!list.children.length)append()
      edit()
      $('#add').focus()
    })
    list.append(entry)
    return entry
  }
  function preset(k){
    list.replaceChildren()
    mode=k;dirty=false;version++
    const blank=k==='blank',soc=k==='soc'
    $('#sender').value=blank?'':'Nam.NOC'
    $('#receiver').value=blank?'':'Linh.SOC'
    if(blank)append()
    else{
      append({level:'P1',site:soc?'Hồ Chí Minh · Wazuh':'Hà Nội · Zabbix',
        title:soc?'Đăng nhập bất thường ngoài giờ':'Tuyến chính mất tín hiệu',
        owner:'Nam.NOC',due:local(Date.now()+10*60000),
        note:soc?'Đối chiếu với lịch bảo trì. Báo trưởng ca nếu chưa có xác nhận.':'Kiểm tra lưu lượng trên tuyến dự phòng. Báo trưởng ca nếu mất gói tiếp diễn.'})
      append({level:'P2',site:soc?'Hà Nội · Wazuh':'Đà Nẵng · Zabbix',
        title:soc?'Một nguồn nhật ký ngừng gửi dữ liệu':'Độ trễ máy chủ tăng',
        owner:'Linh.SOC',due:local(Date.now()+30*60000),
        note:soc?'Kiểm tra lần nhận nhật ký gần nhất và xác nhận với quản trị viên.':'So sánh độ trễ sau khi chuyển tuyến và cập nhật phiếu sự cố.'})
    }
    for(const b of document.querySelectorAll('[data-mode]'))b.setAttribute('aria-pressed',String(b.dataset.mode===k))
    clearResult();render()
  }
  function clearResult(){
    $('#result').replaceChildren()
    $('#plain').hidden=true;$('#plain').value=''
  }
  function edit(){dirty=true;version++;clearResult();render()}
  const collect=()=>[...list.children].map(node=>Object.fromEntries([...node.querySelectorAll('[data-key]')].map(el=>[el.dataset.key,el.value])))
  $('#order23').onchange=()=>{clearResult();render()}
  $('#read23').onclick=()=>$('#import23').click()
  $('#store23').onclick=()=>{
    const draft={version:1,sender:$('#sender').value,receiver:$('#receiver').value,rows:collect()}
    const link=document.createElement('a')
    link.download='KhietLabs-nhap-'+local().replace(':','-')+'.json'
    link.href=URL.createObjectURL(new Blob([JSON.stringify(draft)],{type:'application/json'}))
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),30000)
    $('#info23').textContent='Đã yêu cầu lưu nháp trên máy. Hãy giữ tệp trong thư mục riêng.'
  }
  $('#import23').onchange=async e=>{
    const file=e.target.files[0]
    e.target.value=''
    if(!file)return
    const valid=(v,n)=>typeof v==='string'&&v.length<=n&&!/[\u0000-\u0009\u000b\u000c\u000e-\u001f\u007f\u202a-\u202e\u2066-\u2069]/.test(v)
    try{
      if(file.size>65536)throw Error()
      const d=JSON.parse(await file.text())
      const sizes={level:2,title:140,site:48,owner:60,note:320,due:16}
      if(!d||d.version!==1||Object.keys(d).length!==4||!valid(d.sender,60)||!valid(d.receiver,60)||!Array.isArray(d.rows)||!d.rows.length||d.rows.length>12)throw Error()
      for(const row of d.rows){
        if(!row||Object.keys(row).length!==6||!Object.entries(sizes).every(([k,n])=>valid(row[k],n))||!/^P[1-4]$/.test(row.level))throw Error()
        const input=tmpl.content.querySelector('[data-key=due]').cloneNode()
        input.value=row.due
        if(input.value!==row.due||!input.validity.valid)throw Error()
      }
      promptChange(()=>{
        preset('blank')
        $('#sender').value=d.sender
        $('#receiver').value=d.receiver
        list.replaceChildren()
        d.rows.forEach(append)
        edit()
        $('#info23').textContent='Đã mở '+d.rows.length+' việc. Hãy kiểm tra lại hạn.'
      })
    }catch{$('#info23').textContent='Tệp không hợp lệ. Cần bản nháp KhietLabs tối đa 64 KB và 12 sự cố.'}
  }
  function render(){
    const rows=[...list.children]
    const sender=clean($('#sender').value), receiver=clean($('#receiver').value)
    const now=local()
    const identity=(sender||'Thiếu người giao')+' → '+(receiver||'Thiếu người nhận')
    const title=(mode==='blank'?'Biên bản':dirty?'Biên bản từ '+labels[mode]:'Dữ liệu mẫu · '+labels[mode])+' · '+stamp(now)+' ICT'
    const lines=['KhietLabs Ops · Bàn giao ca',title,identity]
    let gaps=Number(!sender)+Number(!receiver),late=0,soon=0
    const same=!!sender&&sender.toLowerCase()===receiver.toLowerCase()
    const preview=$('#preview')
    preview.replaceChildren()
    $('#identity').textContent=identity+' · '+stamp(now)+' ICT'
    $('#mode').textContent=mode==='blank'?'Bản thủ công':labels[mode]+(dirty?' · đã sửa':'')
    const records=collect()
    const due=r=>r.due?Date.parse(r.due+':00+07:00'):Infinity
    const who=r=>clean(r.owner).normalize('NFC').toLowerCase()
    const collision=records.filter((r,i)=>who(r)&&records.some((other,j)=>i!==j&&who(other)===who(r)&&Math.abs(due(r)-due(other))<300000))
    const warn=collision.length?collision.length+' việc của cùng người có hạn cách nhau dưới 5 phút. Kiểm tra lại phân công.':''
    $('#conflict23').textContent=warn
    if(warn)lines.push(warn)
    const order=$('#order23').value
    rows.forEach((entry,i)=>{entry.querySelector('h3').textContent='Sự cố '+(i+1)})
    const sorted=records.map((r,i)=>({r,i}))
    if(order!=='entry')sorted.sort((a,b)=>(order==='priority'?a.r.level.localeCompare(b.r.level):0)||due(a.r)-due(b.r)||a.i-b.i)
    sorted.forEach(({i:idx},i)=>{
      const entry=rows[idx]
      const r={}
      entry.querySelectorAll('[data-key]').forEach(input=>{
        const value=clean(input.value)
        r[input.dataset.key]=input.validity.valid?value:''
        if(!r[input.dataset.key])gaps++
      })
      const heading=r.title||'Thiếu tên sự cố'
      const details=(r.site||'Thiếu trạm')+' · '+(r.owner||'Thiếu người phụ trách')
      let deadline='Thiếu hạn hợp lệ'
      if(r.due){
        const remaining=(Date.parse(r.due+':00+07:00')-Date.now())/60000
        deadline=stamp(r.due)+' ICT'
        if(remaining<=0){late++;deadline+=' · Đã đến hạn'}
        else if(remaining<=15){soon++;deadline+=' · Trong 15 phút'}
      }
      const next=r.note||'Thiếu bước tiếp theo'
      const event=text('div','','event')
      const strong=text('strong','')
      strong.append(text('b',r.level,r.level),heading)
      event.append(strong,text('small',details),text('small',deadline),text('p',next))
      preview.append(event)
      lines.push('',(i+1)+'. '+r.level+' · '+heading,details,deadline,next)
    })
    const summary=[gaps?'Cần bổ sung '+gaps+' trường':'Đã điền đủ '+rows.length+' việc',
      same?'Kiểm tra lại tên hai ca':'',late?late+' đã đến hạn':'',soon?soon+' sắp đến hạn':''].filter(Boolean).join(' · ')
    $('#ready23').value=100*(1-gaps/(2+rows.length*6))
    $('#summary').textContent=summary
    $('#summary').classList.toggle('attention',!!(late||gaps||same))
    $('#capacity').textContent=rows.length+' / 12 sự cố'
    $('#add').disabled=rows.length>=12
    for(const el of document.querySelectorAll('.actions button'))el.disabled=!!(gaps||same)
    return lines.concat('',summary,'Người nhận dự kiến cần xác nhận riêng.').join('\r\n')
  }
  function success(message){
    const link=text('a','Xem cách xác nhận trên Windows →')
    link.href='/?kenh=gioi-thieu#xem'
    $('#result').replaceChildren(message+' ',link)
  }
  for(const b of document.querySelectorAll('[data-mode]'))b.onclick=()=>promptChange(()=>preset(b.dataset.mode))
  $('.editor').oninput=edit
  $('#add').onclick=()=>{
    const entry=append()
    if(entry){edit();entry.querySelector('[data-key=site]').focus()}
  }
  $('#save').onclick=()=>{
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob(['\ufeff'+render()],{type:'text/plain;charset=utf-8'}))
    a.download='KhietLabs-Giao-ca-'+local().replace(':','-')+'.txt'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),30000)
    success('Đã yêu cầu tải biên bản.')
  }
  $('#copy').onclick=async()=>{
    const content=render(),before=version
    try{
      await navigator.clipboard.writeText(content)
      if(before===version)success('Đã sao chép.')
    }catch{
      if(before!==version)return
      const out=$('#plain')
      out.value=content;out.hidden=false;out.select()
      $('#result').textContent='Chọn Sao chép trong trình duyệt.'
    }
  }
  $('#print').onclick=()=>{render();window.print()}
  window.addEventListener('beforeprint',render)
  window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=true}})
  preset(new URLSearchParams(location.search).get('kenh')==='soc'?'soc':'noc')
  setInterval(()=>{if(!document.hidden)render()},30000)
}
