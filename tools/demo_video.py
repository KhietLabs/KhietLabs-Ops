"""Capture a live, local walkthrough. Encode a silent 90s MP4 with Vietnamese subtitles."""
from look import *
import shutil
out=s/('film'+str(time.time_ns()))
out.mkdir()
path=e/'KhietLabs-P7-90s.mp4'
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
        stage(39,'02    /    Sự cố công khai     •     50 sự cố và 338 tin cập nhật từ Statuspage.')
        click('#analytics')
        a.wait_for_selector('.histBars button')
        stage(44,'03    /    Lịch trực liên vùng     •     Bốn trạm mẫu, cùng trục giờ UTC.')
        click('#gnoc')
        a.wait_for_selector('.schedRow')
        stage(48,'Chọn Đổi ca để đánh dấu một kíp nghỉ theo khoảng giờ UTC.')
        click('#adjust7')
        a.select_option('#override7 [name=site]','NYC')
        a.fill('#override7 [name=start]','2026-12-14T08:00')
        a.fill('#override7 [name=stop]','2026-12-17T17:00')
        stage(53,'Kiểm tra xem sự thay đổi này có để trống giờ nào trong tuần.')
        click('#override7 .primary')
        a.wait_for_selector('.city:has-text("*")')
        click('#week7')
        a.wait_for_selector('.weekRow7')
        stage(59,'04    /    ServiceNow từ UCI 498     •     141.712 cập nhật trên 24.918 ticket.')
        click('#ops-tickets')
        a.wait_for_selector('.bars6')
        stage(63,'Theo dõi cùng nhóm ticket còn mở 8 giờ sau đỉnh tồn.')
        a.locator('.outcome7').scroll_into_view_if_needed()
        stage(68,'05    /    Đăng nhập SOC mô phỏng     •     Kiểm tra cặp cùng thiết bị, khác dịch vụ.')
        click('#ops-triage');click('#lab6')
        a.wait_for_selector('.pair6')
        stage(73,'06    /    Khắc phục SOC     •     Hồ sơ mẫu, danh mục CISA KEV công khai.')
        click('#ops-cases')
        a.wait_for_selector('.desk7')
        stage(78,'SOC-418    /    Ticket được giao cho desk-han. Người xác nhận lại là desk-tyo.')
        a.locator('.tabs7 button').nth(2).click()
        stage(83,'Kiểm tra hồ sơ thiếu ticket. Người trực cần xác minh trước khi chốt.')
        a.locator('button.caseLine7').nth(1).click()
        stage(86,'KhietLabs Ops P7    /    Đối chiếu bằng chứng trước mỗi lần chuyển ca.')
        click('#theme')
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
