"""Capture a live, local walkthrough. Encode a silent 90s MP4 with Vietnamese subtitles."""
from look import *
import shutil
out=s/('film'+str(time.time_ns()))
out.mkdir()
path=e/'KhietLabs-P5-90s.mp4'
size=dict(width=1366,height=768)
captions=[]
frames=[]
def stage(sec,title):
    if a:
        while time.perf_counter()-begin<sec:
            shot=a.screenshot(type='jpeg',quality=94)
            at=time.perf_counter()-begin
            f=out/('frame-%04d.jpg'%len(frames))
            f.write_bytes(shot)
            frames.append((at,f.name))
            a.wait_for_timeout(72)
    captions.append((sec,title))
def click(sel):a.locator(sel).first.click()
def esc():a.keyboard.press('Escape')
def shoot():
    global a,begin
    ctx=b.new_context(viewport=size)
    begin=time.perf_counter()
    a=ctx.new_page()
    try:
        a.set_default_timeout(6000)
        a.goto(u)
        a.wait_for_selector('#eid')
        stage(0,'01    /    Ca NOC mô phỏng     •     Đối chiếu sự kiện, ticket và nhật ký tại 21:00 ICT.')
        stage(5,'#106     /     Hạn thông báo đã qua 5 phút. Chưa thấy biên nhận gửi.')
        click('.point.dueMark')
        stage(9,'Chọn mốc để tra trường gốc. Hạn kiểm tra kỹ thuật vẫn còn 20 phút.')
        click('#investigate')
        stage(13,'#117     /     Ticket quay về desk-a sau khi desk-b nhận việc.')
        esc()
        click('#row-117')
        stage(17,'Tua về 20:50. Lệnh tạo lúc 20:41 chưa đến, nên chưa xuất hiện.')
        click('#replay')
        a.focus('#scrub')
        stage(22,'Trở lại giờ chốt. Bản cập nhật muộn đã gán ngược lúc 20:52.')
        click('#present')
        click('#investigate')
        stage(27,'#121     /     Cả hai bản xuất đều thiếu việc tồn. Chưa đủ bằng chứng đóng.')
        esc();click('#row-121')
        stage(31,'Đặt các hồ sơ lên cùng trục giờ để đối chiếu thứ tự các mốc.')
        click('#cross')
        stage(35,'02    /    Bản tin đổi ca     •     Hạn sớm nhất, việc tồn và chứng cứ cần bổ sung.')
        click('#brief')
        stage(39,'Đổi giao diện, giữ hồ sơ và bộ lọc.')
        click('#theme');click('#brief-117')
        stage(43,'03    /    Ca SOC mô phỏng     •     Theo một chuỗi đăng nhập qua ba ca.')
        click('#room');click('#shift');click('#demo-security')
        a.wait_for_selector('#group')
        stage(47,'Ca thứ hai bị gián đoạn nguồn ticket. Kiểm tra lại ở ca thứ ba.')
        click('#history')
        stage(51,'AUTH-63 và AUTH-64 cùng bí danh, cùng dịch vụ và cách nhau ba phút.')
        esc()
        stage(55,'03    /    Ghi quyết định, người nhận và nội dung cần kiểm tra trong ca tiếp theo.')
        click('#decide')
        a.locator('.panel [name=owner]').press_sequentially('ops-c',delay=85)
        a.locator('.panel textarea').press_sequentially('Kiểm tra ticket VPN và biên nhận ca trước.',delay=31)
        stage(60,'Lưu quyết định rồi xem lại điều kiện để bàn giao.')
        click('#save')
        a.wait_for_selector('.identity:has-text("ops-c")')
        click('#handoff')
        stage(65,'04    /    Phân tích dữ liệu công khai     •     50 sự cố với 338 lần cập nhật trong 48 ngày.')
        esc();click('#theme');click('#analytics')
        a.wait_for_selector('.histBars button')
        stage(71,'Có 8 mốc chốt đủ 8 giờ vẫn còn sự cố mở. Chọn cột để xem từng ngày.')
        a.locator('.histBars button').nth(7).click()
        stage(76,'Xem số lần cập nhật trong tuần cuối. Độ dài công bố khác với thời gian mất dịch vụ.')
        a.select_option('.trendPanel select','updates')
        a.locator('.trendPanel .switch5 button').first.click()
        stage(81,'Đo thử    /    So sánh ca cùng kíp và cùng tải bằng dữ liệu quan sát tại đơn vị.')
        click('#openStudy')
        stage(86,'KhietLabs Ops    /    P5    •    Chạy cục bộ trên Windows. Dữ liệu trực ca trong phim là mô phỏng.')
        click('#room')
        stage(91,'')
    finally:
        ctx.close()
    manifest='ffconcat version 1.0\n'
    for i,(ts,f) in enumerate(frames):
        nxt=frames[i+1][0] if i+1<len(frames) else ts+.2
        manifest+=f'file {f}\nduration {nxt-(ts if i else 0):.4f}\n'
    source=out/'tour.ffconcat'
    source.write_text(manifest,encoding='ascii')
    return source
if __name__=='__main__':
    with sync_playwright() as pw:
        b=browser(pw)
        proc,u,_=start(out/'film.db')
        try:source=shoot()
        finally:
            proc.terminate();proc.wait()
            b.close()
    def fmt(t):return f'0:{t//60:02}:{t%60:02}.00'
    text="""[Script Info]
ScriptType: v4.00+
PlayResX: 1366
PlayResY: 836
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Tour,Segoe UI,25,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,15,15,20,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    for (ts,line),(end,_) in zip(captions,captions[1:]):
        text+=f'Dialogue: 0,{fmt(ts)},{fmt(end)},Tour,,0,0,0,,{line}\n'
    (out/'tour.ass').write_text(text,encoding='utf-8-sig')
    cmd=['ffmpeg','-nostdin','-v','error','-i',str(source),'-vf','fps=25,pad=1366:836:0:0:0x0b141e,ass=tour.ass,tpad=stop_mode=clone:stop_duration=2','-c:v','libx264','-threads','2','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-t','90','-an','-movflags','+faststart',str(path)]
    subprocess.check_call(cmd,cwd=out)
    raw=subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration,size:stream=width,height,codec_name,nb_frames','-of','json',str(path)])
    assert abs(float(json.loads(raw)['format']['duration'])-90)<.05
    (e/'video.json').write_bytes(raw)
    print(raw)
