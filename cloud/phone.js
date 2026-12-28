'use strict'
const get=id=>document.getElementById(id)
const pass=location.hash.slice(1)||sessionStorage.getItem('pass')||''
history.replaceState(null,'','/mobile')
if(/^[a-f0-9]{48}$/.test(pass))sessionStorage.setItem('pass',pass)
const stamp=t=>new Date(t).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'})+' ICT'
const bytes=x=>new TextEncoder().encode(x)
const hex=x=>Array.from(new Uint8Array(x),b=>b.toString(16).padStart(2,'0')).join('')
const raw=x=>Uint8Array.from(x.match(/../g),c=>parseInt(c,16))
let state,busy=false
function msg(t,warning=false){get('status').textContent=t;get('status').className=warning?'warn':''}
function verify(ok){if(!ok)throw Error('verify')}
async function request(op,headers={}){
  const r=await fetch('/mobile/'+op,{method:'POST',headers:{'x-phone':pass,...headers},cache:'no-store',redirect:'error'})
  if(!r.ok)throw Error(String(r.status))
  return r.json()
}
function problem(e){
  const why={'404':'Quét lại mã riêng còn hạn từ máy chủ cửa hàng.','429':'Đã có thiết bị thử trong khung này. Thử lại vào phút 00 hoặc 30 tiếp theo.',
    'verify':'Chưa xác minh đủ thông tin. Đã dừng phép thử.'}
  msg(why[e.message]||(e.name==='NotSupportedError'?'Trình duyệt chưa hỗ trợ xác minh Ed25519. Dùng phiên bản mới hơn.':'Kết nối gián đoạn. Thử lại khi có mạng.'),true)
}
async function load(){
  if(busy)return
  get('reload').disabled=true
  try{
    state=await request('summary')
    const samples=new Map(state.results.map(r=>[r.slot,r]))
    const good=r=>r&&r.live===1&&r.synthetic===1
    const count=state.results.filter(good).length
    get('count').textContent=count+' / 288 đạt'
    const last=state.results[0]
    get('last').textContent=last?'Mẫu mới nhất · '+stamp(last.started):'Chưa có lần kiểm tra tự động'
    get('bars').replaceChildren(...Array.from({length:288},(_,i)=>{
      const r=samples.get(state.end-287+i),cell=document.createElement('i')
      cell.className=good(r)?'good':r?'bad':''
      return cell
    }))
    get('until').textContent='Mã riêng hết hạn lúc '+stamp(state.until)+'. Mỗi nửa giờ có thể thử một thiết bị. Giữ riêng mã QR.'
    get('run').disabled=false
    if(get('status').className==='warn')msg('')
  }catch(e){
    get('count').textContent='Chưa cập nhật'
    get('run').disabled=true
    problem(e)
  }finally{get('reload').disabled=false}
}
const done=i=>document.querySelectorAll('li')[i].className='ok'
async function run(){
  if(busy)return
  busy=true
  get('run').disabled=get('reload').disabled=true
  document.querySelectorAll('li').forEach(li=>li.className='')
  msg('Đang kết nối với cửa hàng thử…')
  try{
    const {slot,verify:publicKey,campaign}=await request('summary')
    const name='device-'+slot
    const key=sessionStorage.getItem(name)||hex(crypto.getRandomValues(new Uint8Array(32)))
    sessionStorage.setItem(name,key)
    const headers={'x-device':key,'x-window':String(slot)}
    const call=(op,args={})=>request(op,{...headers,...args})
    const a=await call('create'),b=await call('create')
    verify(a.order===b.order&&a.amount===2000&&a.days===3&&a.seats===2)
    done(0)
    const s=await call('status')
    verify(s.order===a.order&&s.status==='paid')
    done(1)
    const {data,signature}=s.receipt
    const pk=await crypto.subtle.importKey('raw',raw(publicKey),{name:'Ed25519'},false,['verify'])
    verify(await crypto.subtle.verify('Ed25519',pk,raw(signature),bytes(JSON.stringify(data))))
    verify(data.order===a.order&&data.campaign===campaign&&data.device===hex(await crypto.subtle.digest('SHA-256',bytes(key))))
    verify(data.amount===2000&&data.seats===2&&data.expires===new Date((data.issued+172800)*1000).toISOString().slice(0,10))
    done(2)
    verify((await call('ack',{'x-order':String(a.order)})).acknowledged===true)
    verify((await call('status')).receipt.signature===signature)
    done(3)
    msg('Đã xác minh trên trình duyệt. Máy chủ đã ghi nhận. Không thu tiền.')
  }catch(e){problem(e)}finally{busy=false;get('run').disabled=get('reload').disabled=false}
}
get('run').onclick=run
get('reload').onclick=load
setInterval(()=>{if(!document.hidden)load()},60000)
load()
