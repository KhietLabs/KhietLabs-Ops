"""Bilingual A4 and Markdown use the same minimum-disclosure records."""
import json,io,re,threading
from pathlib import Path
from datetime import datetime,timezone,timedelta
from .messages import term, TERMS

def stamp(s):
    return datetime.fromisoformat(s).astimezone(timezone(timedelta(hours=7))).strftime('%d/%m/%Y %H:%M') if s else '—'

def report(db,info,en,private=False):
    def t(a,b):return b if en else a
    def label(key):return term(key,en)
    lines=[]
    ack=info['ack']
    lines.append(('h',t('Biên bản bàn giao ca','Shift handover')))
    lines.append(('alert' if not ack else 'h2',t('ĐÃ NHẬN CỤC BỘ','ACKNOWLEDGED LOCALLY') if ack else t('BẢN NHÁP','DRAFT')))
    lines.append(('p',t('Mốc chốt','Cutoff')+'  '+stamp(info['cutoff'])+' ICT   /   '+(t('Mô phỏng','Simulation') if info['simulated'] else t('Bản nhập','Import'))+'   /   '+(t('Ca nhận','Incoming') if info['parent'] else t('Ca giao','Outgoing'))))
    lines.append(('muted',t('Chính sách','Policy')+'  '+info['policy']+'    /    '+t('Nhập lúc','Ingested')+'  '+stamp(info['arrived'])+' ICT'))
    owners={}
    lines.append(('p',str(info['sources_present'])+'/2 '+t('nguồn','sources')+'   /   '+
        (t('Đủ chứng cứ','Evidence complete') if info['evidence_complete'] else t('Thiếu chứng cứ','Evidence incomplete'))))
    if not info['current_policy']:lines.append(('alert',t('Hồ sơ lịch sử. Cần nhập lại.','Historical cut. Reimport required.')))
    for k,n in info.get('gate_blocks',{}).items():lines.append(('alert',str(n)+'   /   '+label(k)))
    a=info['responsibility']
    if a:
        alias=a['owner'] if private else owners.setdefault(a['owner'],'OP-01')
        lines.append(('decision',t('Nhận trách nhiệm có điều kiện','Conditional responsibility')+'   /   '+alias+'   /   '+stamp(a['due'])+' ICT'))
        if private:lines.append(('p',a['reason']))
    if info.get('submitted') or info.get('verified'):
        lines.append(('p',t('Chứng từ duyệt thêm','Reviewed additions')+f"   {info['verified']}   /   "+t('Chờ duyệt','Pending review')+f"   {info['submitted']}"))
    if info.get('previous_at'):
        lines.append(('p',t('Đối chiếu với ca chốt lúc','Compared to cutoff')+'  '+stamp(info['previous_at'])+' ICT'))
    if info['coverage_reasons']:
        lines.append(('alert',t('Chưa đủ bằng chứng. ','Incomplete evidence. ')+', '.join(' · '.join(t('Sự kiện','Events') if k=='events' else 'Ticket' if k=='tickets' else label(k) for k in s.split('.')) for s in info['coverage_reasons'])))
    if info.get('gap_ids',info['unknown_count']) or info['pending']:
        lines.append(('alert',t('Cần xác minh','Unverified')+f"  {info.get('gap_ids',info['unknown_count'])}    /    "+t('Chưa ghi quyết định','Awaiting decision')+f"  {info['pending']}"))
    if ack:
        lines.append(('p',t('Ghi nhận tại máy','Local record')+'  '+stamp(ack['at'])+' ICT  '+(ack['owner'] if private else '')))
    lines.append(('muted',t('Xác nhận trên máy không chứng thực danh tính. Không tự đóng ticket.','Local acknowledgement does not authenticate identity or close tickets.')))
    lines.append(('muted',t('Bản nội bộ có thông tin chi tiết.','Private copy with details.') if private else t('Đã thay mã, người nhận và lược ghi chú. Tra mã R trong ứng dụng.','Aliases replace identifiers and owners. Notes omitted. Look up R references locally.')))
    lines.append(('h2',t('Phạm vi kiểm tra','Review scope')+f"   /   {info['total_ids']} ID"))
    for k,v in info['coverage'].items():
        lines.append(('p',t('Sự kiện','Events') if k=='events' else 'Ticket'))
        lines.append(('muted',f"{v['count']}   /   {stamp(v.get('at'))} ICT   /   "+(t('Đủ theo khai báo','Declared complete') if v['complete'] else t('Chưa đủ','Insufficient'))+'   /   SHA-256 '+v.get('sha256','—')[:14]))
    for key,a,b in [('receipt_sha256','Biên nhận','Receipt'),('context_sha256','Nhật ký bổ sung','Additional journal')]:
        if info.get(key):lines.append(('muted',t(a,b)+'   /   SHA-256 '+info[key][:14]))
    lines.append(('h2',t('Danh mục bàn giao','Handover register')))
    for x in db.execute("SELECT body,payload FROM item LEFT JOIN decision USING(sid,eid) WHERE sid=? AND (state!='clear' OR payload IS NOT NULL OR json_array_length(body,'$.proof')>0 OR json_array_length(body,'$.gaps')>0) ORDER BY pos",(info['id'],)):
        r=json.loads(x[0])
        key=r['id'] if private else r['alias']
        title=' · '.join(label(z) for z in r['reasons']+r['needs']+r.get('gaps',[])+r['proof']) or label('clear')
        from .attest import trail
        additions=trail(db,info['id'],r['id'])
        f=r['facts']
        if f.get('kind')=='login':title=label('login')+' · '+title
        lines.append(('case',key+'   /   '+title))
        for v in additions:
            note=t('Đã duyệt','Approved') if v['allowed'] else t('Từ chối','Rejected') if v['allowed']==0 else t('Chờ duyệt','Pending review')
            lines.append(('decision',t('Bổ sung','Supplement')+' · '+label(v['kind'])+' / '+note+' / '+stamp(v['occurred'])+' ICT'))
            if v.get('digest'):lines.append(('muted','SHA-256 '+v['digest'][:20]))
            if private:lines.append(('muted',v['reference']+' · '+v['author']+' → '+(v['reviewer'] or '—')))
        ref=', '.join(tic['ticket_id'] for tic in r['tickets'][:5]) if private else str(len(r['tickets']))
        lines.append(('muted',t('Sự kiện','Event')+'  '+((t('Phục hồi','Recovered') if r['event']['closed'] else t('Đang mở','Active')) if r['event'] else t('Không có trong tệp','Absent from file'))+'   /   Ticket  '+ref+'   /   '+t('Ghi nhận','Observed')+'  '+stamp(f.get('opened'))))
        if r.get('delta'):
            d=r['delta']
            status={'absent':('Vắng mặt','Absent'),'continued':('Tiếp tục','Continued'),'changed':('Đổi người nhận','Owner changed'),'closed':('Đã đóng','Closed')}
            prev=d['owner'] or '—'
            if not private and prev!='—':prev=owners.setdefault(prev,f"OP-{len(owners)+1:02}")
            lines.append(('muted',t(*status[d['state']])+'   /   '+t('Người nhận trước','Previous owner')+'  '+prev+'   /   '+stamp(d.get('seen'))))
        for a in f.get('assignments',[]):
            who=a['owner'] if private else owners.setdefault(a['owner'],f"OP-{len(owners)+1:02}")
            lines.append(('muted',t('Phân công','Assignment')+'  '+stamp(a['at'])+'   →   '+stamp(a['applied'])+'   /   '+who))
        if f.get('notice_due'):lines.append(('p',t('Hạn thông báo','Notice due')+'  '+stamp(f['notice_due'])+'   /   '+t('Xác nhận','Acknowledgement')+'  '+stamp(f.get('ack'))))
        if len(r['tickets'])>5:lines.append(('muted',t('Chỉ in 5 ticket đầu. Tổng cộng ','Only the first 5 tickets are detailed. Total ')+str(len(r['tickets']))))
        for tic in r['tickets'][:5]:
            if tic['state']=='open':lines.append(('muted',t('Hạn kỹ thuật','Technical check')+'  '+stamp(tic['next_check_utc'])+'   /   '+((tic['owner'] if private else owners.setdefault(tic['owner'],f"OP-{len(owners)+1:02}")) if tic['owner'] else '—')))
        codes=(['login'] if f.get('kind')=='login' else [])+r['reasons']+(['verify'] if r['needs'] else [])
        for code in (codes or r['proof'] or ['clear']):
            lines.append(('p',TERMS[code][2+int(en)]))
        if x[1]:
            d=json.loads(x[1])
            who=d['owner'] if private else owners.setdefault(d['owner'],f"OP-{len(owners)+1:02}")
            lines.append(('decision',label(d['choice'])+'   /   '+who+'   /   '+stamp(d['due'])+' ICT'))
            if private:lines.append(('p',d['note']))
        elif r['status']!='clear':lines.append(('decision',t('Đang chờ quyết định','Decision pending')))
    return lines

def markdown(lines):
    def clean(t):
        return re.sub(r'([\\\[\]*_>#|`~!()\-])',r'\\\1',t.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('\n',' ').replace('\r',' '))
    return ('\n\n'.join(({'h':'# ','h2':'## ','case':'### ','alert':'**'}.get(k,''))+clean(v)+('**' if k=='alert' else '') for k,v in lines)+'\n').encode('utf8')

lock=threading.Lock()
def pdf(lines,en):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfbase import pdfmetrics
    from reportlab.lib.colors import HexColor
    with lock:
        for face in ('Regular','SemiBold'):
            pdfmetrics.registerFont(TTFont(face,str(Path(__file__).parent/'fonts'/f'BeVietnamPro-{face}.ttf')))
        buf=io.BytesIO()
        c=Canvas(buf,pagesize=A4)
        c.setTitle('KhietLabs Ops | Shift Review')
        c.setAuthor('KhietLabs')
        w,h=A4
        def page():
            c.setFillColor(HexColor('#204fd6'))
            c.setFont('SemiBold',11)
            c.saveState()
            c.translate(43,h-42)
            c.scale(.52,.52)
            c.roundRect(0,0,36,36,9,stroke=0,fill=1)
            c.setStrokeColor(HexColor('#ffffff'))
            c.setLineWidth(4)
            c.setLineCap(1)
            c.lines([(8,29,8,7),(8,15,12,15),(12,15,25,28),(25,28,28,28)])
            c.setStrokeColor(HexColor('#a3dfff'))
            c.lines([(17,16,21,16),(21,16,28,8),(28,8,29,8)])
            c.restoreState()
            c.drawString(70,h-38,'KhietLabs Ops    /    Shift Review')
            c.setFont('Regular',9)
            c.drawRightString(w-43,h-38,'ICT  +07:00')
            c.setStrokeColor(HexColor('#c3d2ef'))
            c.line(43,h-51,w-43,h-51)
            c.setStrokeColor(HexColor('#204fd6'))
            c.setLineWidth(1.7)
            c.lines([(w/2-15,h-51,w/2-6,h-51),(w/2-6,h-51,w/2,h-45),(w/2,h-45,w/2+6,h-51),(w/2+6,h-51,w/2+15,h-51)])
            c.setLineWidth(1)
            c.line(43,47,w-43,47)
            c.drawString(43,30,'Local evidence   /   P4' if en else 'Hồ sơ cục bộ   /   P4')
            c.drawRightString(w-43,30,str(c.getPageNumber()))
            return h-76
        y=page()
        def height(group):
            h=0
            for kind,value in group:
                font='Regular' if kind in ('p','muted') else 'SemiBold'
                size={'case':12,'muted':8.5}.get(kind,10)
                row=0
                n=1
                for word in value.split():
                    step=pdfmetrics.stringWidth(' '+word,font,size)
                    if row+step>w-88:
                        n+=1
                        row=0
                    row+=step
                h+=n*size*1.44+4
            return h
        for i,(kind,value) in enumerate(lines):
            font='Regular' if kind in ('p','muted') else 'SemiBold'
            size={'h':21,'h2':14,'case':12,'muted':8.5}.get(kind,10)
            color={'muted':'#465d65','decision':'#096357','alert':'#a33a24','case':'#204fd6'}.get(kind,'#132543')
            line=''
            if kind in ('case','h2','h'):y-=12
            need=112 if kind=='h2' else 70
            if kind=='case':
                stop=i+1
                while stop<len(lines) and lines[stop][0]!='case':stop+=1
                need=min(h-76,65+height(lines[i:stop]))
            if y < need:
                c.showPage()
                y=page()
            def put(text,y):
                if y<65:
                    c.showPage()
                    y=page()
                c.setFillColor(HexColor(color))
                c.setFont(font,size)
                c.drawString(43,y,text)
                return y-size*1.44
            for word in value.split():
                if pdfmetrics.stringWidth(line+' '+word,font,size)>w-88:
                    if line:y=put(line,y)
                    line=''
                while pdfmetrics.stringWidth(word,font,size)>w-88:
                    take=max(1,int((w-90)/size))
                    while pdfmetrics.stringWidth(word[:take],font,size)>w-88:take-=1
                    y=put(word[:take],y)
                    word=word[take:]
                line=(line+' '+word).strip()
            y=put(line,y)-4
        c.save()
        return buf.getvalue()
