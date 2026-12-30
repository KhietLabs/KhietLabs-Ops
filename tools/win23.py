"""Per-user .NET Framework installer. Build locally. No machine or registry writes."""
from host13 import HOME,PROJECT,check
from pathlib import Path
import hashlib,os,sys,subprocess,tempfile
from PIL import Image,ImageDraw
NAME='KhietLabs-Ops-20-Setup.exe'
CSC=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
def compile_host(archive=None):
    with tempfile.TemporaryDirectory(dir=os.environ['SR_LAB']) as tmp:
        temp=Path(tmp)
        exe=temp/'KhietLabs.exe'
        ico=temp/'ops.ico'
        pic=Image.new('RGBA',(256,256),(0,0,0,0))
        draw=ImageDraw.Draw(pic);draw.rounded_rectangle((0,0,255,255),radius=53,fill='#254bea')
        draw.line([(62,49),(62,207)],fill='white',width=22)
        draw.line([(62,143),(95,143),(179,57),(206,57)],fill='white',width=23,joint='curve')
        draw.line([(127,146),(152,146),(205,201)],fill='#ffbc89',width=22,joint='curve')
        pic.save(ico,sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
        args=[CSC,'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001','/win32icon:'+str(ico),'/out:'+str(exe),'/r:System.Drawing.dll','/r:System.Windows.Forms.dll',PROJECT/'windows/Host.cs']
        if archive:
            digest=hashlib.sha256(archive.read_bytes()).hexdigest()
            (temp/'Setup.cs').write_text((PROJECT/'windows/Setup.cs').read_text('utf8').replace('DELIVERY_HASH',digest),encoding='utf8')
            args.extend(['/define:SETUP','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/resource:'+str(archive)+',delivery',temp/'Setup.cs'])
        subprocess.run(args,check=True,cwd=temp)
        if os.environ.get('KH_SIGN24'):
            from windows24 import sign_release
            sign_release(exe,os.environ['KH_SIGN24'])
        return exe.read_bytes()
if __name__=='__main__':
    print('launcher',len(compile_host()))
    print('setup',len(compile_host(PROJECT/'README.md')))
