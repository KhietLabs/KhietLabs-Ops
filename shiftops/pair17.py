"""Local administrator utility. Generates a dedicated, short-lived trust domain per deployment."""
import getpass,ipaddress,json,secrets,os
from datetime import datetime,timedelta,timezone
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization as ser
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization.pkcs12 import serialize_key_and_certificates
from cryptography.x509.oid import ExtendedKeyUsageOID,NameOID
from .inputs import check
from .teams import protect
from .shared17 import address

def provision(root,ip,port,devices):
    config=dict(bind=ip,port=port)
    address(config)
    check(1<=len(devices)<=24 and all(len(p)>=16 for p in devices),'password_length')
    check(len(set(devices))==len(devices),'distinct_passwords')
    root.mkdir(exist_ok=False,parents=True)
    def title(label):return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,label)])
    issuer=title('KhietLabs desk '+secrets.token_hex(8))
    now=datetime.now(timezone.utc)
    ca=ec.generate_private_key(ec.SECP384R1())
    def cert(name,key,usage=None):
        authority=usage is None
        template=(x509.CertificateBuilder().issuer_name(issuer).subject_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=5))
            .not_valid_after(now+timedelta(days=90))
            .add_extension(x509.BasicConstraints(ca=authority,path_length=0 if authority else None),critical=True)
            .add_extension(x509.KeyUsage(True,False,False,False,False,authority,authority,None,None),critical=True))
        if usage:
            template=template.add_extension(x509.ExtendedKeyUsage([usage]),critical=False)
            if usage==ExtendedKeyUsageOID.SERVER_AUTH:
                template=template.add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(ip))]),critical=False)
        return template.sign(ca,hashes.SHA384())
    trust=cert(issuer,ca)
    (root/'clients.crt').write_bytes(trust.public_bytes(ser.Encoding.PEM))
    server=ec.generate_private_key(ec.SECP384R1())
    (root/'server.crt').write_bytes(cert(title(ip),server,ExtendedKeyUsageOID.SERVER_AUTH).public_bytes(ser.Encoding.PEM))
    password=secrets.token_bytes(36).hex().encode()
    (root/'server.pem').write_bytes(server.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.BestAvailableEncryption(password)))
    (root/'access.klo').write_bytes(protect(password))
    members={}
    for n,pwd in enumerate(devices,1):
        name=f'desk-{n:02}'
        key=ec.generate_private_key(ec.SECP384R1())
        device=cert(title(name),key,ExtendedKeyUsageOID.CLIENT_AUTH)
        members[device.fingerprint(hashes.SHA256()).hex()]=dict(name=name)
        (root/(name+'.p12')).write_bytes(serialize_key_and_certificates(name.encode(),key,device,[trust],
            ser.BestAvailableEncryption(pwd.encode())))
    from .devices18 import register
    register(root,members)
    (root/'address.json').write_text(json.dumps(config))
    return trust.fingerprint(hashes.SHA256()).hex()

def main():
    root=Path('local/shared17')
    if root.exists():raise SystemExit('Đã có cấu hình. Không ghi đè.')
    print('Chỉ tạo hồ sơ máy trạm. Không thay đổi tường lửa hay cài chứng thư.')
    host=input('IPv4 riêng của máy chủ > ').strip()
    port=int(input('Cổng HTTPS [8743] > ').strip() or '8743')
    address(dict(bind=host,port=port))
    count=int(input('Số máy khách (1–24) > '))
    if count not in range(1,25):raise SystemExit('Số máy ngoài giới hạn.')
    passwords=[]
    for i in range(count):
        pwd=getpass.getpass(f'Mật khẩu riêng cho máy {i+1}, từ 16 ký tự > ')
        if len(pwd)<16 or pwd in passwords or pwd!=getpass.getpass('Nhập lại > '):raise SystemExit('Kiểm tra lại mật khẩu.')
        passwords.append(pwd)
    finger=provision(root,host,port,passwords)
    print('SHA-256 CA',finger)
    print('Đã tạo trong local/shared17. Không gửi server.pem hoặc access.klo cho máy khách.')
    print('Địa chỉ sau khi khởi chạy',f'https://{host}:{port}')

if __name__=='__main__':main()
