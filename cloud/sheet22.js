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
    $('#sender').value=blank?'':'Minh'
    $('#receiver').value=blank?'':'Linh'
    if(blank)append()
    else{
      append({level:'P1',site:soc?'Hồ Chí Minh · Wazuh':'Hà Nội · Zabbix',
        title:soc?'Đăng nhập bất thường ngoài giờ':'Tuyến chính mất tín hiệu',
        owner:'Minh',due:local(Date.now()+10*60000),
        note:soc?'Đối chiếu với lịch bảo trì. Báo trưởng ca nếu chưa có xác nhận.':'Kiểm tra lưu lượng trên tuyến dự phòng. Báo trưởng ca nếu mất gói tiếp diễn.'})
      append({level:'P2',site:soc?'Hà Nội · Wazuh':'Đà Nẵng · Zabbix',
        title:soc?'Một nguồn nhật ký ngừng gửi dữ liệu':'Độ trễ máy chủ tăng',
        owner:'Minh',due:local(Date.now()+30*60000),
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
    rows.forEach((entry,i)=>{
      entry.querySelector('h3').textContent='Sự cố '+(i+1)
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
