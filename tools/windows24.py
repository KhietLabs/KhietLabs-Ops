"""Build an MSIX with the Windows SDK. Local test signatures never enter customer releases."""
import os,sys,json,tempfile,subprocess,zipfile,hashlib,re,datetime,secrets
from pathlib import Path
from xml.sax.saxutils import quoteattr
from PIL import Image,ImageDraw
from host13 import HOME,PROJECT,check
from shiftops.publisher import PUBLIC
from verify_delivery import verify
E=Path(os.environ.get('SR_EVIDENCE',HOME/'evidence'))
LAB=Path(os.environ.get('SR_LAB',HOME/'scratch'))
PS=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0'
def sdk(tool):
    base=Path(os.environ['ProgramFiles(x86)'])/'Windows Kits/10/bin'
    paths=list(base.glob('10.*/x64/'+tool+'.exe'))
    check(bool(paths),'windows_sdk')
    return max(paths,key=lambda v:tuple(map(int,v.parents[1].name.split('.'))))
def command(tool,*args,ok=True):
    p=subprocess.run([sdk(tool),*args],cwd=LAB,capture_output=True,timeout=200)
    if ok and p.returncode:
        if tool=='makeappx':
            print('\n'.join(x for x in p.stdout.decode(errors='replace').splitlines() if 'error' in x.lower())[-680:])
        raise ValueError(tool+'_'+str(p.returncode))
    return p
def sign_release(file,thumb):
    """Only an explicitly selected code signing key from the current user's My store."""
    check(bool(re.fullmatch('[0-9A-Fa-f]{40}',thumb)),'certificate')
    command('signtool','sign','/s','My','/sha1',thumb,'/fd','SHA256','/tr','http://timestamp.digicert.com','/td','SHA256',file)
    command('signtool','verify','/pa','/all','/tw',file)
    code="""$s=Get-AuthenticodeSignature -LiteralPath $env:KH_BINARY
if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Thumbprint -ne $env:KH_SIGNER -or !$s.TimeStamperCertificate -or $s.SignerCertificate.Subject -eq $s.SignerCertificate.Issuer) {exit 1}"""
    subprocess.run([PS/'powershell.exe','-NoProfile','-NonInteractive','-Command',code],env=dict(os.environ,PSModulePath=str(PS/'Modules'),KH_BINARY=str(file),KH_SIGNER=thumb),check=True,timeout=90)
def lab_cert(folder):
    # Disposable local identity only. No certificate is imported to the host.
    from cryptography import x509
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.serialization.pkcs12 import serialize_key_and_certificates
    from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'KhietLabs Local Test Only')])
    now=datetime.datetime.now(datetime.timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=5))
          .not_valid_after(now+datetime.timedelta(hours=1))
          .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
          .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CODE_SIGNING]),critical=True)
          .sign(key,hashes.SHA256()))
    # Short-lived lab key and test file share a temporary folder, no global trust.
    target=folder/'local.pfx'
    target.write_bytes(serialize_key_and_certificates(b'Lab',key,cert,None,serialization.NoEncryption()))
    return target
def test_signing():
    from win23 import compile_host
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        folder=Path(tmp)
        key=lab_cert(folder)
        for name,source in [('launcher',None),('installer',PROJECT/'README.md')]:
            exe=folder/(name+'.exe')
            exe.write_bytes(compile_host(source))
            before=exe.stat().st_size
            command('signtool','sign','/fd','SHA256','/f',key,exe)
            check(before<exe.stat().st_size,'missing_signature')
            # This test must fail the public trust policy.
            check(command('signtool','verify','/pa',exe,ok=False).returncode!=0,'unexpected_trust')
            cmd="""$s=Get-AuthenticodeSignature -LiteralPath $env:KH_BINARY
if (!$s.SignerCertificate -or $s.SignerCertificate.Subject -ne 'CN=KhietLabs Local Test Only' -or $s.Status -eq 'Valid') {exit 1}"""
            subprocess.run([PS/'powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],env=dict(os.environ,PSModulePath=str(PS/'Modules'),KH_BINARY=str(exe)),check=True,timeout=60)
    proof=dict(test_signatures=2,test_trusted=False,certificate_installed=False,public_certificate=False,sdk=sdk('signtool').parents[1].name)
    (E/'signature24.json').write_text(json.dumps(proof,indent=2))
    print(proof)
def manifest(folder,identity):
    name,pub,label=(identity.get(k,'') for k in ('name','publisher','displayName'))
    check(bool(re.fullmatch('[A-Za-z0-9.-]{3,50}',name)) and pub.startswith('CN=') and len(pub)<650 and 1<=len(label)<=128,'identity')
    xml=f"""<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10" xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10" xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities" IgnorableNamespaces="uap rescap">
<Identity Name={quoteattr(name)} Publisher={quoteattr(pub)} Version="20.1.0.0" ProcessorArchitecture="x64"/>
<Properties><DisplayName>KhietLabs Ops</DisplayName><PublisherDisplayName>{label.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')}</PublisherDisplayName><Logo>Assets\\Store.png</Logo></Properties>
<Dependencies><TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.19041.0"/></Dependencies>
<Resources><Resource Language="vi-VN"/><Resource Language="en-US"/></Resources>
<Applications><Application Id="Ops" Executable="KhietLabs.exe" EntryPoint="Windows.FullTrustApplication"><uap:VisualElements DisplayName="KhietLabs Ops" Description="Điều phối sự cố và bàn giao ca trực" BackgroundColor="#254bea" Square150x150Logo="Assets\\Tile.png" Square44x44Logo="Assets\\App.png"/></Application></Applications>
<Capabilities><rescap:Capability Name="runFullTrust"/></Capabilities>
</Package>"""
    (folder/'AppxManifest.xml').write_text(xml,encoding='utf8')
    assets=folder/'Assets'
    assets.mkdir()
    for n,size in [('Store',50),('Tile',150),('App',44)]:
        im=Image.new('RGB',(256,256),'#254bea')
        pen=ImageDraw.Draw(im)
        pen.line([(62,49),(62,207)],fill='white',width=22)
        pen.line([(62,143),(95,143),(179,57),(206,57)],fill='white',width=23)
        pen.line([(127,146),(152,146),(205,201)],fill='#ffbc89',width=22)
        im.resize((size,size),Image.Resampling.LANCZOS).save(assets/(n+'.png'))
def msix(real=False):
    from retail20 import SHOP,ZIP
    from win23 import NAME
    check(verify(SHOP/ZIP,PUBLIC)>1000,'catalog')
    name='KhietLabs-Ops-20.1-Store' if real else 'KhietLabs-Ops-20.1-DRAFT'
    ident=dict(name='KhietLabs.Ops.LocalPreview',publisher='CN=KhietLabs Local Test Only',displayName='KhietLabs')
    if real:
        ident=json.loads((HOME/'identity24.json').read_bytes())
        check('LocalPreview' not in ident['name'] and 'Local Test Only' not in ident['publisher'],'not_associated')
    folder=HOME/'Store24'
    folder.mkdir(exist_ok=True)
    output=folder/(name+'.msix')
    check(not output.exists(),'existing_msix')
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        tmp=Path(tmp)
        content=tmp/'in'
        with zipfile.ZipFile(SHOP/ZIP) as z:z.extractall(content)
        manifest(content,ident)
        draft=tmp/(name+'.msix')
        command('makeappx','pack','/d',content,'/p',draft)
        command('makeappx','unpack','/p',draft,'/d',tmp/'out')
        with zipfile.ZipFile(SHOP/ZIP) as z:
            for key in z.namelist():check(z.read(key)==(tmp/'out'/key).read_bytes(),'unpack')
        with zipfile.ZipFile(draft) as z:
            check('AppxManifest.xml' in z.namelist() and 'AppxBlockMap.xml' in z.namelist() and 'AppxSignature.p7x' not in z.namelist(),'msix')
        with output.open('xb') as f:f.write(draft.read_bytes())
    proof=dict(associated=real,store_approved=False,installed=False,package=output.name,sha256=hashlib.sha256(output.read_bytes()).hexdigest(),roundtrip=True,sdk=sdk('makeappx').parents[1].name)
    (E/('association24.json' if real else 'msix24.json')).write_text(json.dumps(proof,indent=2))
    print(proof)
if __name__=='__main__':
    if sys.argv[1:]==['--lab']:test_signing()
    elif sys.argv[1:]==['--draft']:msix()
    elif sys.argv[1:]==['--associated']:msix(True)
    else:raise SystemExit('Choose --lab, --draft or --associated')
