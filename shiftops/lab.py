"""Explicit loopback exercise. Keys are ephemeral, encrypted and never embedded in the release."""
import os,secrets,sys,subprocess,threading,json,ipaddress,time
from pathlib import Path
from datetime import datetime,timedelta,timezone
from .fleet import tls,fingerprint,Hub,Listener,Agent,COUNT

def provision(root,names):
    from cryptography import x509
    from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID
    from cryptography.hazmat.primitives import hashes,serialization as ser
    from cryptography.hazmat.primitives.asymmetric import ec
    root.mkdir(exist_ok=False,parents=True)
    issued=datetime.now(timezone.utc)
    ca=ec.generate_private_key(ec.SECP384R1())
    def title(label):return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,label)])
    issuer=title('KhietLabs local exercise '+secrets.token_hex(6))
    def issue(label,key,authority=False):
        b=(x509.CertificateBuilder().subject_name(issuer if authority else title(label))
           .issuer_name(issuer).public_key(key.public_key()).serial_number(x509.random_serial_number())
           .not_valid_before(issued-timedelta(minutes=1)).not_valid_after(issued+timedelta(hours=24))
           .add_extension(x509.BasicConstraints(ca=authority,path_length=0 if authority else None),critical=True)
           .add_extension(x509.KeyUsage(True,False,False,False,False,authority,authority,None,None),critical=True))
        if not authority:
            purpose=ExtendedKeyUsageOID.SERVER_AUTH if label in ('hub','standby') else ExtendedKeyUsageOID.CLIENT_AUTH
            b=b.add_extension(x509.ExtendedKeyUsage([purpose]),critical=False)
            if label in ('hub','standby'):
                b=b.add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),critical=False)
        cert=b.sign(ca,hashes.SHA384())
        (root/(label+'.crt')).write_bytes(cert.public_bytes(ser.Encoding.PEM))
    issue('ca',ca,True)
    result={}
    for name in ['hub',*names]:
        key=ec.generate_private_key(ec.SECP384R1())
        issue(name,key)
        pwd=secrets.token_urlsafe(36)
        (root/(name+'.pem')).write_bytes(key.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.BestAvailableEncryption(pwd.encode())))
        result[name]=pwd
    return result

def channel(root,name,password):
    return tls(name in ('hub','standby'),root/'ca.crt',root/(name+'.crt'),root/(name+'.pem'),password)

def exercise(network,local):
    names=['HAN','TYO','LON']
    root=local/('exercise-'+secrets.token_hex(8))
    secrets_by_name=provision(root,names)
    network.lab=True
    network.simulators={}
    network.node=Hub(None,{name:fingerprint(root/(name+'.crt')) for name in names},interval=3,lab=True)
    network.listener=Listener(network.node,('127.0.0.1',0),channel(root,'hub',secrets_by_name['hub']))
    port=network.listener.server_address[1]
    for n,name in enumerate(names):
        child=subprocess.Popen([sys.executable,'-B','-m','shiftops.lab'],stdin=subprocess.PIPE,
                               stdout=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        network.children.append(child)
        network.simulators[name]=child
        cfg=dict(root=str(root.resolve()),name=name,password=secrets_by_name[name],port=port,index=n)
        child.stdin.write((json.dumps(cfg)+'\n').encode())
        child.stdin.flush()

def simulate():
    cfg=json.loads(sys.stdin.buffer.readline())
    name,i=cfg['name'],cfg['index']
    agent=Agent(name,'127.0.0.1',cfg['port'],channel(Path(cfg['root']),name,cfg['password']),3)
    done=threading.Event()
    paused_until=0
    def watch():
        nonlocal paused_until
        for message in sys.stdin.buffer:
            if message.strip()==b'interrupt':
                paused_until=time.monotonic()+15
        done.set()
    threading.Thread(target=watch,daemon=True).start()
    tick=0
    while not done.is_set():
        count=dict(zip(COUNT,[[12,3,2,9,4,8,6],[4,0,4,5,4,6,6],[8,1,3,7,3,7,4]][i]))
        count['pending']+=(0,1,0,-1,-2,0)[(tick+i)%6]
        if time.monotonic()<paused_until:
            done.wait(.25)
            continue
        if agent.desk:
            count.update(opened=count['pending'],late=i,unowned=i+1,sources=2,impaired=int(i==1))
        try:agent.sync(count,True)
        except (OSError,ValueError):pass
        tick+=1
        done.wait(agent.interval)
if __name__=='__main__':simulate()
