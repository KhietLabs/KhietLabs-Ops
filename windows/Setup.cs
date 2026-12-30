using System;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Diagnostics;
using System.Drawing;
using System.Windows.Forms;
using System.Threading.Tasks;
using System.Reflection;
class Setup:Form {
    const string VersionFolder="KhietLabs Ops 20.1";
    string location=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"KhietLabs",VersionFolder);
    string old=null;
    Panel head=new Panel(){BackColor=Color.FromArgb(18,36,76),Dock=DockStyle.Top,Height=140};
    TextBox dest=new TextBox(){Left=31,Top=200,Width=424,ReadOnly=true};
    Button browse=new Button(){Text="Chọn nơi cài",Left=468,Top=195,Width=132,Height=39};
    Button upgrade=new Button(){Text="Dùng dữ liệu bản cũ",Left=31,Top=257,Width=211,Height=43};
    Button action=new Button(){Text="Cài KhietLabs Ops",Left=366,Top=375,Width=234,Height=50,BackColor=Color.FromArgb(37,75,234),ForeColor=Color.White,FlatStyle=FlatStyle.Flat};
    ProgressBar bar=new ProgressBar(){Top=346,Left=31,Width=569,Height=7};
    Label note=new Label(){Left=31,Top=162,Height=32,Width=554,Text="Thư mục cài đặt mới"};
    Label detail=new Label(){Left=259,Top=255,Height=72,Width=342,Text="Đã dùng bản 19 hoặc 20? Đóng ứng dụng cũ và chọn thư mục chứa MO-KHIETLABS.cmd."};
    bool busy=false,ready=false;
    public Setup(){
        Text="Cài đặt KhietLabs Ops";FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;StartPosition=FormStartPosition.CenterScreen;
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Font=new Font("Segoe UI",10.5f);BackColor=Color.White;ForeColor=Color.FromArgb(17,34,61);ClientSize=new Size(632,452);
        head.Controls.Add(new Label(){Text="KhietLabs Ops",Left=25,Top=20,Font=new Font("Segoe UI",26,FontStyle.Bold),Width=530,Height=68,ForeColor=Color.White});
        head.Controls.Add(new Label(){Text="20.1   /   Windows x64     ·     Thử ca mẫu trước khi mua",Left=31,Top=92,Width=575,Height=34,ForeColor=Color.FromArgb(208,221,255)});
        Controls.AddRange(new Control[]{head,note,dest,browse,upgrade,detail,bar,action});
        dest.Text=location;
        var help=new Label(){Left=31,Top=376,Width=312,Height=68,Text="Cài cho người dùng hiện tại. Không thay đổi thư mục cũ."};
        Controls.Add(help);
        browse.Click+=(s,e)=>{using(var p=new FolderBrowserDialog()){p.Description="Chọn thư mục cha";if(p.ShowDialog()==DialogResult.OK)dest.Text=location=Path.Combine(p.SelectedPath,VersionFolder);}};
        upgrade.Click+=(s,e)=>{
           if(old!=null){old=null;upgrade.Text="Dùng dữ liệu bản cũ";detail.Text="Sẽ cài mới. Không chuyển dữ liệu.";return;}
           using(var p=new FolderBrowserDialog()){p.Description="Chọn bản cũ đã sao lưu và đóng";if(p.ShowDialog()==DialogResult.OK){
             if(!File.Exists(Path.Combine(p.SelectedPath,"MO-KHIETLABS.cmd"))){detail.Text="Thiếu MO-KHIETLABS.cmd. Chọn lại thư mục chứa bản cũ.";return;}
             old=p.SelectedPath;upgrade.Text="Bỏ chọn bản cũ";detail.Text="Nâng cấp từ "+old;
           }}
        };
        FormClosing+=(s,e)=>e.Cancel=busy;
        action.Click+=async(s,e)=>{
            if(ready){try{Process.Start(Path.Combine(location,"KhietLabs.exe"));Close();}catch{note.Text="Mở KhietLabs.exe trong thư mục trên.";}return;}
            busy=true;action.Enabled=browse.Enabled=upgrade.Enabled=false;
            note.Text="Đang cài đặt và xác minh bộ tệp…";bar.Style=ProgressBarStyle.Marquee;
            try{
                await Task.Run(()=>Install(location,old));
                ready=true;action.Text="Mở KhietLabs Ops";note.Text="Đã cài đặt và kiểm tra danh mục KhietLabs.";
                upgrade.Visible=false;detail.Left=31;detail.Width=550;detail.Text="Lần sau hãy mở KhietLabs.exe trong thư mục vừa cài. Bạn có thể ghim ứng dụng lên thanh tác vụ.";
                help.Text="Giữ thư mục này để dùng lại dữ liệu.";bar.Value=100;
            }catch(Exception err){
                note.Text="Chưa cài được. Kiểm tra thư mục và dung lượng.";
                detail.Text=err is InvalidOperationException?err.Message:"Chọn thư mục mới, riêng tư và có quyền ghi. Nếu nâng cấp, hãy đóng bản cũ.";
                browse.Enabled=upgrade.Enabled=true;
            }finally{busy=false;action.Enabled=true;bar.Style=ProgressBarStyle.Continuous;}
        };
    }
    static void Install(string directory,string previous){
        string full=Path.GetFullPath(directory);
        if(Directory.Exists(full)||File.Exists(full)||full.Length>104)throw new InvalidOperationException("Cần thư mục mới và đường dẫn ngắn hơn 105 ký tự.");
        if(previous!=null&&full.StartsWith(Path.GetFullPath(previous)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("Chọn nơi cài bên ngoài thư mục cũ.");
        string tmp=full+".pending-"+Guid.NewGuid().ToString("N").Substring(0,8);
        using(var input=Assembly.GetExecutingAssembly().GetManifestResourceStream("delivery")){
            using(var h=SHA256.Create()){
                var digest=BitConverter.ToString(h.ComputeHash(input)).Replace("-","").ToLowerInvariant();
                if(digest!="DELIVERY_HASH")throw new InvalidDataException();
            }
            input.Position=0;Directory.CreateDirectory(tmp);
            using(var z=new ZipArchive(input,ZipArchiveMode.Read)){
                foreach(var f in z.Entries){
                    string name=Path.GetFullPath(Path.Combine(tmp,f.FullName));
                    if(!name.StartsWith(tmp+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException();
                    Directory.CreateDirectory(Path.GetDirectoryName(name));
                    f.ExtractToFile(name,false);
                }
            }
        }
        if(!Host.Check(tmp))throw new InvalidDataException();
        if(previous!=null){
            using(var proc=Host.Run(tmp,"migrate21 --installer",previous)){proc.WaitForExit();if(proc.ExitCode!=0)throw new InvalidOperationException("Không thể chuyển kho. Hãy đóng bản cũ và kiểm tra đúng tài khoản Windows. Không mua lại.");}
        }
        Directory.Move(tmp,full);
    }
    [STAThread] public static int Main(string[] args){
        Application.EnableVisualStyles();
        if(args.Length>0){
            try{
                if(args.Length==2&&args[0]=="--install-to"){Install(args[1],null);return 0;}
                if(args.Length==3&&args[0]=="--upgrade-to"){Install(args[1],args[2]);return 0;}
                return 2;
            }catch{return 3;}
        }
        Application.Run(new Setup());return 0;
    }
}
