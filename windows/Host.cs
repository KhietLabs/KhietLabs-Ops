using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Reflection;
[assembly: AssemblyTitle("KhietLabs Ops")]
[assembly: AssemblyCompany("KhietLabs")]
[assembly: AssemblyVersion("20.1.0.0")]
public class Host:Form {
    public readonly static string Root=AppDomain.CurrentDomain.BaseDirectory;
    public static string Product(string root){return Path.Combine(root,"KhietLabs Shift Review");}
    [System.Runtime.InteropServices.DllImport("kernel32.dll",CharSet=System.Runtime.InteropServices.CharSet.Unicode,ExactSpelling=true)]
    static extern int GetCurrentPackageFamilyName(ref int length,System.Text.StringBuilder family);
    static string PackageLocal(){
        if(!File.Exists(Path.Combine(Root,"AppxManifest.xml")))return null;
        int size=256;
        var value=new System.Text.StringBuilder(size);
        int result=GetCurrentPackageFamilyName(ref size,value);
        if(result==15700)return null;
        if(result!=0||value.Length==0)throw new InvalidOperationException();
        return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Packages",value.ToString(),"LocalState","KhietLabs");
    }
    public static Process Run(string root,string args,string input=null){
        string dir=Product(root);
        var spec=new ProcessStartInfo(Path.Combine(dir,"runtime","python.exe"),"-B -m shiftops."+args){
            WorkingDirectory=dir,UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=input!=null
        };
        spec.EnvironmentVariables.Remove("PYTHONHOME");
        spec.EnvironmentVariables.Remove("PYTHONPATH");
        spec.EnvironmentVariables["PYTHONUTF8"]="1";
        spec.EnvironmentVariables.Remove("KH_STORE_LOCAL");
        var packaged=PackageLocal();
        if(packaged!=null&&args=="shop13 --host23")spec.EnvironmentVariables["KH_STORE_LOCAL"]=packaged;
        var child=Process.Start(spec);
        if(input!=null){byte[] data=System.Text.Encoding.UTF8.GetBytes(input+"\n");child.StandardInput.BaseStream.Write(data,0,data.Length);child.StandardInput.Close();}
        return child;
    }
    public static bool Check(string root){
        using(var p=Run(root,"verify_install")){p.WaitForExit();return p.ExitCode==0;}
    }
#if !SETUP
    Process app;
    bool stop=false;
    string stateDir=PackageLocal()??Path.Combine(Product(Root),"local");
    Label status=new Label(){AutoSize=false,Left=26,Top=83,Width=416,Height=62};
    Button launch=new Button(){Text="Mở lại giao diện",Left=26,Top=158,Width=178,Height=44,Enabled=false};
    Button exit=new Button(){Text="Dừng và thoát",Left=238,Top=158,Width=179,Height=44,Enabled=false};
    public Host(){
        Text="KhietLabs Ops";BackColor=Color.White;ForeColor=Color.FromArgb(19,33,59);
        Font=new Font("Segoe UI",11);ClientSize=new Size(450,226);FormBorderStyle=FormBorderStyle.FixedSingle;
        MaximizeBox=false;StartPosition=FormStartPosition.CenterScreen;Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Controls.Add(new Label(){Text="KhietLabs Ops",Left=24,Top=21,Height=51,Width=410,Font=new Font("Segoe UI",22,FontStyle.Bold)});
        Controls.Add(status);Controls.Add(launch);Controls.Add(exit);
        status.Text="Đang kiểm tra tệp cài đặt…";
        Shown+=async(s,e)=>{
          try{
            if(!await Task.Run(()=>Check(Root)))throw new Exception();
            if(IsDisposed)return;
            app=Run(Root,"shop13 --host23");
            status.Text="Đang khởi động phòng trực trên máy này…";
            exit.Enabled=true;
            await Task.Run(()=>app.WaitForExit());
            if(!stop&&app.ExitCode!=0)throw new Exception();
            stop=true;Close();
          }catch{stop=true;status.Text="Không mở được. Kiểm tra bộ cài gốc và phiên đang chạy. Không mua lại.";exit.Text="Đóng";exit.Enabled=true;}
        };
        launch.Click+=(s,e)=>{string path=Link();if(path!=null)Process.Start(new Uri(path).AbsoluteUri);};
        exit.Click+=(s,e)=>Close();
        FormClosing+=(s,e)=>{
          if(stop||app==null||app.HasExited)return;
          e.Cancel=true;
          if(!exit.Enabled||MessageBox.Show("Dừng phòng trực trên máy này? Hãy lưu công việc trước khi dừng.","KhietLabs Ops",MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
          try{File.WriteAllText(Path.Combine(stateDir,"stop-"+app.Id+".flag"),"stop");status.Text="Đang dừng dịch vụ…";exit.Enabled=false;launch.Enabled=false;}
          catch{status.Text="Không ghi được yêu cầu dừng. Kiểm tra quyền thư mục.";}
        };
        var timer=new Timer(){Interval=850};
        timer.Tick+=(s,e)=>{if(!stop&&exit.Enabled&&app!=null&&!app.HasExited){
          var valid=Link()!=null;launch.Enabled=valid;
          if(valid)status.Text="Đang chạy trên máy này. Bạn có thể thu nhỏ cửa sổ trong khi làm việc.";
        }};
        timer.Start();
    }
    string Link(){
        foreach(var f in new[]{"MO-KHIETLABS.html","MUA-KHIETLABS.html"}){
            string path=Path.Combine(stateDir,f);
            if(File.Exists(path)&&app!=null&&File.GetLastWriteTimeUtc(path)>=app.StartTime.ToUniversalTime().AddSeconds(-1))return path;
        }
        return null;
    }
    [STAThread] public static int Main(string[] args){
        if(args.Length==1&&args[0]=="--verify")return Check(Root)?0:1;
        Application.EnableVisualStyles();Application.Run(new Host());return 0;
    }
#endif
}
