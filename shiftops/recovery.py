"""Restore a protected snapshot into a new directory. Never replaces a running store."""
import argparse,getpass
from pathlib import Path
from .business import entitlement,restore
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--license',type=Path,required=True)
    parser.add_argument('--from-file',type=Path,required=True)
    parser.add_argument('--new-directory',type=Path,required=True)
    args=parser.parse_args()
    try:
        password=getpass.getpass('Backup passphrase: ') if args.from_file.suffix.lower()=='.klb' else None
        restore(args.from_file,args.new_directory,entitlement(args.license),password)
    except Exception:
        raise SystemExit('Restore refused. Check file, owner, passphrase, grant and new destination.') from None
    print('Verified. Start the business server with the new directory and original deployment configuration.')
if __name__=='__main__':main()
