"""Offline publisher. Keep this module and the publisher home on the vendor machine."""
import argparse,datetime as dt,hashlib,json,re,secrets
from pathlib import Path
from email.parser import BytesParser
from host13 import issuer,HOME,PROJECT,load
from shiftops import customer19,business
from shiftops.inputs import check,parse_json

def inventory(files):
    parts=[]
    for name,raw in files.items():
        if name.endswith('.dist-info/METADATA'):
            meta=BytesParser().parsebytes(raw,headersonly=True)
            parts.append(dict(ecosystem='pypi',name=meta['Name'],version=meta['Version'],
                license=meta.get('License-Expression','see distribution notices')))
    lock=json.loads((PROJECT/'ui/package-lock.json').read_bytes())
    for name,row in lock['packages'].items():
        if not name.startswith('node_modules/') or row.get('dev'):continue
        parts.append(dict(ecosystem='npm',name=name.split('node_modules/')[-1],
                          version=row['version'],license=row.get('license','see notices')))
    check(len(parts)>20,'inventory')
    return dict(release='19.0.0',type='runtime dependency inventory',components=sorted(parts,key=lambda x:(x['ecosystem'],x['name'])))

def make_grant(req,customer,seats,expires,*,previous=None,additional=False):
    check(set(req)=={'format','installation'} and req['format']==customer19.FORMAT and
          re.fullmatch('[a-f0-9]{64}',req['installation']),'request')
    check(dt.date.fromisoformat(expires)>=dt.datetime.now(dt.timezone.utc).date(),'expiry')
    team='b19-'+secrets.token_hex(12)
    version=1
    if previous:
        prior=customer19.signed(previous)
        base=prior['grant']
        team=base['team']
        check(customer==base['customer'],'customer')
        if additional:
            check(prior['installation']!=req['installation'] and base['seats']==seats and base['expires']==expires,'additional')
        else:
            check(prior['installation']==req['installation'] and expires>=base['expires'],'renewal')
            version=prior['version']+1
    else:check(not additional,'additional')
    grant=business.validate(dict(edition='business',customer=customer,team=team,seats=seats,
                                   expires=expires,serial=secrets.token_hex(16)))
    data=dict(format=customer19.FORMAT,installation=req['installation'],grant=grant,version=version)
    doc=dict(data=data,signature=issuer().sign(business.canonical(data)).signature.hex())
    customer19.signed(doc)
    return doc

def directory():
    root=HOME/'distribution'
    root.mkdir(exist_ok=True,parents=True)
    return root

def build():
    import pack13
    target=directory()/'KhietLabs-Ops-19-Windows-RC1.zip'
    src=HOME.parent/'P12-Publisher'
    result=pack13.build(None,target,issuer(),src/'template.zip',load(src/'template.klo')['sha256'],business19=True)
    result.update(candidate='19.0.0-rc1',embedded_license=False,private_distribution=True)
    (directory()/'metadata.json').write_bytes(business.canonical(result))
    print(result)

def issue(opts):
    root=(HOME/'requests').resolve()
    root.mkdir(exist_ok=True,parents=True)
    def doc(path):
        check(path.resolve().is_relative_to(HOME.resolve()) and not path.is_symlink() and path.is_file()
              and path.stat().st_size<=16384,'source')
        return parse_json(path.read_text(encoding='utf-8-sig'))
    check(opts.request.resolve().parent==root and opts.request.suffix=='.klreq','request_folder')
    result=make_grant(doc(opts.request),opts.customer,opts.seats,opts.expires,
         previous=doc(opts.previous) if opts.previous else None,additional=opts.additional)
    output=HOME/'entitlements'/result['data']['grant']['serial']
    output.mkdir(parents=True,exist_ok=False)
    with (output/'KHIETLABS.klorg').open('xb') as stream:stream.write(business.canonical(result))
    print('Đã ghi một giấy phép trong thư mục entitlements. Chưa gửi ra ngoài.')
    return output/'KHIETLABS.klorg'

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    commands=cli.add_subparsers(dest='cmd',required=True)
    commands.add_parser('build')
    sell=commands.add_parser('issue')
    sell.add_argument('request',type=Path)
    sell.add_argument('--customer',required=True)
    sell.add_argument('--seats',type=int,required=True)
    sell.add_argument('--expires',required=True)
    sell.add_argument('--previous',type=Path)
    sell.add_argument('--additional',action='store_true')
    args=cli.parse_args()
    if args.cmd=='build':build()
    else:issue(args)
