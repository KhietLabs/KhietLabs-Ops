"""Capture a live, local walkthrough. Encode a silent 90s MP4 with Vietnamese subtitles."""
from look import *
import shutil
out=s/('film'+str(time.time_ns()))
out.mkdir()
path=e/'KhietLabs-P2-90s.mp4'
size=dict(width=1366,height=768)
captions=[]
def stage(sec,title):
    if a:
        delay=sec-(time.perf_counter()-begin)
        if delay>0:a.wait_for_timeout(delay*1000)
    captions.append((sec,title))
def click(sel):a.locator(sel).first.click()
def esc():a.keyboard.press('Escape')
def shoot():
    global a,begin
    ctx=b.new_context(viewport=size,record_video_dir=out,record_video_size=size)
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
        click('#raw')
        stage(13,'#117     /     Ticket quay về desk-a sau khi desk-b nhận việc.')
        esc()
        click('#row-117')
        stage(17,'Tua về 20:50. Lệnh tạo lúc 20:41 chưa đến, nên chưa xuất hiện.')
        click('#replay')
        a.focus('#scrub')
        for i in range(5):
            a.keyboard.press('ArrowLeft')
            a.wait_for_timeout(155)
        stage(22,'Trở lại giờ chốt. Bản cập nhật muộn đã gán ngược lúc 20:52.')
        click('#present')
        click('.changeRow:has-text("20:52")')
        stage(27,'#121     /     Cả hai bản xuất đều thiếu việc tồn. Chưa đủ bằng chứng đóng.')
        click('#row-121')
        stage(31,'Lần cuối thấy lúc 20:30. Mở lại ca trước để kiểm tra phạm vi.')
        click('#history')
        stage(35,'02    /    Bản tin đổi ca     •     Xem bằng chứng ngay dưới từng việc.')
        esc();click('#brief');click('#row-106')
        stage(39,'Đổi giao diện, giữ hồ sơ và bộ lọc.')
        click('#theme');click('#row-117')
        stage(43,'03    /    Ca SOC mô phỏng     •     Theo một chuỗi đăng nhập qua ba ca.')
        click('#room');click('#shift');click('#demo-security')
        a.wait_for_selector('#group')
        stage(47,'Ca thứ hai bị gián đoạn nguồn ticket. Kiểm tra lại ở ca thứ ba.')
        click('#history')
        stage(51,'AUTH-63 và AUTH-64 cùng bí danh, cùng dịch vụ và cách nhau ba phút.')
        esc()
        stage(55,'Tách quan hệ để kiểm tra độc lập. Các bản ghi nguồn được giữ nguyên.')
        click('#group')
        a.wait_for_selector('#group:has-text("Hoàn tác")')
        stage(59,'Hoàn tác tách nhóm rồi ghi người nhận, hạn kiểm tra và yêu cầu xác minh.')
        click('#group');click('#decide')
        a.locator('.panel [name=owner]').press_sequentially('ops-c',delay=115)
        a.locator('.panel textarea').press_sequentially('Kiểm tra ticket VPN và biên nhận ca trước.',delay=58)
        stage(65,'Ứng dụng tự lưu nháp trên máy. Chỉ quyết định đã lưu mới được chuyển.')
        stage(69,'Lưu quyết định và kiểm tra còn bao nhiêu việc trước khi bàn giao.')
        click('#save')
        a.wait_for_selector('footer:has-text("ops-c")')
        click('#handoff')
        stage(73,'Mở ca nhận. Bản giao đã khóa và vẫn giữ nguyên mốc đối soát.')
        click('#next')
        a.wait_for_selector('#raw')
        click('#handoff')
        a.locator('dialog [name=owner]').press_sequentially('lead-b',delay=170)
        stage(78,'Trưởng ca ghi biên nhận cục bộ. Chưa xác thực danh tính hoặc sửa ticket.')
        click('#accept');a.wait_for_selector('#handoff:has-text("Đã nhận")')
        click('#handoff')
        stage(83,'Xuất biên bản tiếng Việt hoặc tiếng Anh. Mặc định thay mã và ẩn ghi chú.')
        click('dialog button:has-text("Xuất biên bản")')
        stage(87,'KhietLabs Ops    /    Bản thử P2    •    Dữ liệu giả lập, chạy tại máy.')
        esc();click('#theme')
        stage(91,'')
    finally:
        video=a.video
        ctx.close()
    return video.path()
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
    cmd=['ffmpeg','-nostdin','-v','error','-i',str(source),'-vf','pad=1366:836:0:0:0x102242,ass=tour.ass,tpad=stop_mode=clone:stop_duration=2','-c:v','libx264','-threads','2','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-t','90','-an','-movflags','+faststart',str(path)]
    subprocess.check_call(cmd,cwd=out)
    raw=subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration,size:stream=width,height,codec_name,nb_frames','-of','json',str(path)])
    assert abs(float(json.loads(raw)['format']['duration'])-90)<.05
    (e/'video.json').write_bytes(raw)
    print(raw)
