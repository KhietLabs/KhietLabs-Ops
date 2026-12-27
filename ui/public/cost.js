const fields=[
 ['n','Tổng ca mỗi tháng',1],['old','Phút / ca tuần 1',0],['trial','Phút / ca tuần 2',0],['w','Nhân sự mỗi giờ',1],['c','Triển khai nội bộ',0],['h','Tháng phân bổ',1],['g','Số nhóm',1],['d','Số điểm triển khai',1],
 ['a','Phí mỗi nhóm / tháng',0],['b','Phí mỗi điểm / tháng',0],['i','Hạ tầng tổng / tháng',0],['s','Hỗ trợ tổng / tháng',0],['p','Triển khai ban đầu',0]]
const get=k=>document.getElementById(k)
for(const [index,[k,title,min]] of fields.entries()){
 const row=get(index<8?'use':'vendor').insertRow()
 row.innerHTML='<td><label for="'+k+'">'+title+'</label></td><td><input id="'+k+'" type="number" step="'+('ngdh'.includes(k)?1:'any')+'" '+(min===null?'':'min="'+min+'"')+' placeholder="—"></td>'
 get(k).addEventListener('input',update)
}
function update(){
 const f={}
 for(const [k] of fields) f[k]=get(k).validity.valid?get(k).valueAsNumber:NaN
 const F=f.a*f.g, D=f.b*f.d, C=f.c/f.h, V=f.n*f.w*(f.old-f.trial)/60, K=f.i+f.s+f.p/f.h
 const rows=[['Phút chênh / ca',f.old-f.trial,f.old-f.trial],['Giá trị thời gian',V,V],['Phí dịch vụ',F,D],['Ròng phía mua',V-F-C,V-D-C],['Phút hòa vốn / ca',60*(C+F)/(f.n*f.w),60*(C+D)/(f.n*f.w)],['Chi phí cung cấp',K,K],['Còn lại phía cung cấp',F-K,D-K]]
 get('result').innerHTML='<tr><th>Chỉ tiêu</th><th>Theo nhóm</th><th>Theo điểm</th></tr>'+rows.map(([name,...vs])=>'<tr><td>'+name+'</td>'+vs.map(v=>'<td><output>'+(Number.isFinite(v)?v.toLocaleString('vi-VN',{maximumFractionDigits:2}):'—')+'</output></td>').join('')+'</tr>').join('')
 get('explain').textContent=Object.values(f).every(Number.isFinite)?'Các phép tính dùng số chưa làm tròn. Hãy kiểm tra lại với dữ liệu pilot.':'Dấu — cho biết còn thiếu đầu vào hợp lệ.'
}
update()
