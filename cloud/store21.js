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
