'use strict'
{
  const $ = s => document.querySelector(s)
  const menu = $('#menu'), nav = $('#nav'), task = [...document.querySelectorAll('.task input')]
  const toggle = value => {
    menu.setAttribute('aria-expanded', String(value))
    nav.classList.toggle('show', value)
  }
  menu.onclick = () => toggle(!nav.classList.contains('show'))
  nav.onclick = () => toggle(false)
  document.addEventListener('click', ev => {if (!ev.target.closest('header')) toggle(false)})
  const details = () => {
    if (['#kiem','#upgrade'].includes(location.hash)) $(location.hash).open = true
  }
  window.addEventListener('hashchange',details)
  details()
  $('a[href="#kiem"]').onclick=()=>{$('#kiem').open=true}
  let phase = 0
  const update = () => {
    const n = task.filter(t => t.checked).length
    for (const t of task) {
      t.closest('label').hidden = !!phase && !t.checked
      t.disabled = !!phase
    }
    $('#tasks').setAttribute('aria-disabled', String(!!phase))
    $('#count').textContent = (phase+1)+'/3'
    $('#phase').textContent = ['Chọn sự cố bàn giao','Linh kiểm tra trước khi nhận','Linh đã nhận '+n+' việc'][phase]
    $('#status').textContent = [
      n ? 'Minh đang phụ trách. Giờ bên phải là hạn kiểm tra.' : 'Chọn ít nhất một sự cố để thử bàn giao.',
      'Minh vẫn phụ trách. Việc tiếp theo là kiểm tra tuyến dự phòng.',
      'Đã đổi người phụ trách. Hạn kiểm tra giữ nguyên.' + (n===1?' Việc còn lại vẫn thuộc Minh.':'')
    ][phase]
    $('#status').classList.toggle('done',phase===2)
    $('#next span').textContent = ['Gửi '+n+' việc cho Linh','Nhận bàn giao '+n+' việc','Thử lại'][phase]
    $('#next').disabled = !n
  }
  task.forEach(t => t.onchange = update)
  $('#next').onclick = () => {
    phase = (phase+1)%3
    if (!phase) task.forEach(t => t.checked=true)
    update()
  }
  update()
  const stage = $('.stage')
  if (matchMedia('(hover:hover) and (prefers-reduced-motion:no-preference)').matches) {
    stage.addEventListener('pointermove',ev => {
      const box=stage.getBoundingClientRect()
      stage.style.setProperty('--x',ev.clientX-box.left+'px')
      stage.style.setProperty('--y',ev.clientY-box.top+'px')
    })
  }
  const buttons = [...document.querySelectorAll('.switch button')], screen = $('#screen')
  const items = [
    ['board21.png',screen.alt,$('#caption').textContent],
    ['offer21.png','Hộp bàn giao với hai sự cố đã chọn','Chọn việc theo ca, ghi bước tiếp theo và kiểm tra người nhận trước khi gửi.'],
    ['report21.png','Báo cáo SLA tiếp nhận theo ba trạm','So sánh thời gian tiếp nhận và số lượt trễ theo trạm. Đây là số liệu minh họa.'],
    ['review22.png','Rà soát cuối ca theo trạm và mức ưu tiên','Xem P1, việc thiếu người và hạn trong 15 phút tới. Trưởng ca có thể lưu trang đang xem.']
  ]
  let selected=0
  buttons.forEach((b,i) => b.onclick = () => {
    selected=i
    buttons.forEach((btn,k)=>btn.setAttribute('aria-pressed',String(k===i)))
    const [src,alt,caption] = items[i]
    screen.src=src
    screen.alt=alt
    $('#caption').textContent=caption
  })
  const modal=$('dialog')
  $('.zoom').onclick = () => {
    $('#bigtitle').textContent=buttons[selected].textContent+' · Dữ liệu mẫu'
    $('#large').src=screen.src
    $('#large').alt=screen.alt
    modal.showModal()
    $('.large').scrollTo({left:selected?Math.max(0,($('.large').scrollWidth-$('.large').clientWidth)/2):0,top:0,behavior:'instant'})
  }
  $('#close').onclick = () => modal.close()
  modal.onclick = ev => {if (ev.target===modal) modal.close()}
  document.addEventListener('keydown', ev => {
    if(ev.key==='Escape' && nav.classList.contains('show')){toggle(false);menu.focus()}
  })
  $('#copy').onclick = async () => {
    const url=$('link[rel=canonical]').href
    try {
      await navigator.clipboard.writeText(url)
      $('#copy').textContent='Đã sao chép liên kết cửa hàng'
    } catch {
      const input=$('#manual')
      input.value=url
      input.hidden=false
      input.select()
    }
  }
}
