'use strict'
{
 const $=s=>document.querySelector(s)
 const descriptions={
   board21:$('#explain').textContent,
   forecast23:'Thử chia lại việc trước khi gửi. Độ dài thanh biểu thị thời gian dự kiến, mốc hình thoi là hạn kiểm tra. Số liệu dự báo phụ thuộc giả định của đội.',
   offer21:'Gửi nhiều việc kèm bước tiếp theo. Người đang phụ trách vẫn giữ trách nhiệm cho đến khi đồng nghiệp xác nhận.',
   review22:'Cuối ca, lọc theo trạm để tìm sự cố chưa có người nhận, việc P1 và hạn sắp tới. Trưởng ca có thể lưu biên bản.',
   report21:'Đối chiếu SLA tiếp nhận với các mốc thời gian đã ghi nhận. Hạn tiếp nhận và hạn kiểm tra tiếp theo được theo dõi riêng.'
 }
 const tabs=document.querySelectorAll('[data-img]')
 for(const b of tabs)b.onclick=()=>{
   const id=b.dataset.img
   for(const t of tabs)t.setAttribute('aria-pressed',String(t===b))
   $('#screen').src=$('#zoom').href=$('#full').href='/'+id+'.png'
   $('#screen').alt=b.textContent+' trong KhietLabs Ops với dữ liệu mẫu'
   $('#explain').textContent=descriptions[id]
 }
 function jump(){
   if(location.hash==='#upgrade'||location.hash==='#kiem'){
     const target=$(location.hash)
     target.open=true
     target.scrollIntoView({block:'start'})
   }
 }
 window.addEventListener('hashchange',jump)
 jump()
 $('#begin').onclick=()=>{
   requestAnimationFrame(()=>{
      $('#auto23')?.click()
      requestAnimationFrame(()=>{
       const section=window.innerWidth<=930?$('.decision23'):$('#thu')
       section?.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth'})
       $('#assign23')?.focus({preventScroll:true})
      })
   })
 }
}
{
 const input=document.getElementById('local24'),result=document.getElementById('match24')
 let request=0
 input.onchange=async()=>{
   const id=++request
   const file=input.files[0]
   function say(text,match=''){
     if(id!==request)return
     result.textContent=text
     result.dataset.match=match
   }
   if(!file)return say('')
   if(!file.size||file.size>48*1024*1024||!/[.](zip|exe)$/i.test(file.name))return say('Chọn đúng bộ cài EXE hoặc ZIP của KhietLabs, tối đa 48 MiB.','no')
   say('Đang tính SHA-256 trên thiết bị…')
   try{
     const code=/[.]exe$/i.test(file.name)?'exeHash':'hash'
     const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer()))
     const hash=Array.from(bytes,x=>x.toString(16).padStart(2,'0')).join('')
     if(hash!==document.getElementById(code).textContent.trim())return say('Tệp khác bản đang phát hành. Chưa mở tệp, hãy kiểm tra phiên bản và nguồn tải.','no')
     say('Khớp SHA-256 của bản 20.1. Kết quả này chỉ xác nhận nội dung tệp trùng với bản đang phát hành.','yes')
   }catch{say('Không đọc được tệp. Dùng Get-FileHash trong PowerShell để kiểm tra.','no')}
 }
}
