const by=id=>document.getElementById(id)
async function help(send){
  const status=by(send?'sent':'reply')
  const button=by(send?'send':'read')
  const code=send?crypto.randomUUID().replaceAll('-',''):by('code').value.trim().toLowerCase()
  const message=by('text').value.trim()
  if(send&&message.length<8){status.textContent='Hãy mô tả yêu cầu bằng ít nhất 8 ký tự.';return}
  if(!/^[a-f0-9]{32}$/.test(code)){status.textContent='Kiểm tra lại mã 32 ký tự.';return}
  if(send)by('code').value=code
  button.disabled=true
  status.textContent='Đang xử lý…'
  try{
    const r=await fetch('/help',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(send?{code,message}:{code})})
    if(!r.ok){status.textContent=r.status===404?'Không tìm thấy mã.':r.status===429?'Đã đạt giới hạn, vui lòng thử lại sau.':'Yêu cầu chưa được ghi nhận. Hãy kiểm tra lại nội dung hoặc thử lại sau.';return}
    const data=await r.json()
    status.textContent=send?'Đã nhận. Hãy lưu mã tra cứu riêng của bạn.\n'+code:data.answer||'KhietLabs đã nhận yêu cầu và chưa có phản hồi mới.'
    if(send){by('text').value='';by('reply').textContent=''}
  }catch{status.textContent='Chưa xác nhận được kết quả. Tra cứu mã trước khi gửi lại.'}
  finally{button.disabled=false}
}
by('send').onclick=()=>help(true)
by('read').onclick=()=>help(false)
