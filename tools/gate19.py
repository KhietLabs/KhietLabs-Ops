"""Produce local technical evidence only. No publishing credentials, uploads, or auto-approval."""
import hashlib,json,os,re,sys,time,zipfile
from pathlib import Path
from channel19 import directory
from shiftops.publisher import PUBLIC
from verify_delivery import verify
from shiftops.inputs import check

def main():
    check(__debug__,'python_optimization')
    e=Path(os.environ['SR_EVIDENCE'])
    def load(name):return json.loads((e/(name+'.json')).read_bytes())
    path=directory()/'KhietLabs-Ops-19-Windows-RC1.zip'
    meta=json.loads((directory()/'metadata.json').read_bytes())
    check(verify(path,PUBLIC)==meta['files'] and not meta['embedded_license'],'delivery')
    check(hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256'],'checksum')
    with zipfile.ZipFile(path) as z:
        root=Path(__file__).resolve().parents[1]
        base='KhietLabs Shift Review/'
        sources=[f for f in (root/'shiftops').glob('*.py') if f.name!='shop13.py']
        assets=[f for f in (root/'shiftops/static').rglob('*') if f.is_file()]
        check(all(z.read(base+f.relative_to(root).as_posix())==f.read_bytes() for f in sources+assets),'source_mismatch')
        check(z.read('HUONG-DAN.md')==(root/'docs/P19.md').read_bytes() and
              z.read(base+'KICH-HOAT.html')==(root/'docs/activate19.html').read_bytes(),'documentation')
        check(not any(n.lower().endswith(('organization.json','store.json','.klorg','.klo','.pem','.klb','.db','.p12','.klreq')) for n in z.namelist()),'private_files')
    suite=(e/'suite19.txt').read_text(encoding='utf-8-sig')
    passed=len(re.findall(r'^test_.*\.\.\. ok\s*$',suite,re.M))
    check(passed>=78 and f'Ran {passed} tests' in suite and suite.strip().endswith('OK'),'regression')
    customer=load('customer19')
    check(customer['ok'] and customer['customer_files']==meta['files'] and customer['no_embedded_grant'] and customer['cross_session_rejected'],'tenant')
    multi=load('multisite19')
    check(multi['ok'] and multi['lab_evidence_refused'] and multi['signed_reports']>=3,'network')
    ui=load('ui19')
    check(ui['signed'] and ui['ok'] and ui['export'] and not ui['errors'] and not any(ui['overflow'].values()),'interface')
    safe=load('guard18-signed')
    copy=load('recovery18-portable')
    check(safe['signed'] and safe['ok'] and safe['revocation_survived_restart'] and copy['portable'] and copy['recovered_ticket'] and copy['restored_healthy'],'recovery')
    upgrade=load('upgrade19')
    check(upgrade['ok'] and upgrade['original_untouched'] and upgrade['policy_retained'] and
          upgrade['rollback']==upgrade['initial'] and upgrade['candidate']==2,'upgrade')
    dense=load('soak18-150s')
    check(dense['signed'] and dense['ok'] and dense['elapsed_s']>=150 and not dense['errors'] and dense['target_rps']==12,'workload')
    sample=json.loads((Path(os.environ['SR_LAB'])/'observation'/'observation19.json').read_bytes())
    check(sample['synthetic'] and sample['physical_hosts']==1,'scope')
    (e/'observation19-snapshot.json').write_text(json.dumps(sample,indent=2))
    result=dict(candidate=meta['candidate'],bytes=meta['bytes'],files=meta['files'],regressions=passed,
      signed_release_inventory_verified=True,layout_checks=len(ui['overflow']),private_rc_validated=True,
      recorded=int(time.time()),local_24h_window_elapsed=sample['completed'],independent_physical_networks=0,
      public_release_authorized=False,contractual_availability_proven=False,
      outstanding=['physical_sites_and_external_observer','independent_security_and_license_review',
                   'publisher_authenticode_and_timestamp','upgrade_rollback_customer_drill','support_and_incident_response'])
    (e/'release19.json').write_text(json.dumps(result,indent=2))
    (directory()/(path.name+'.sha256')).write_text(meta['sha256']+'  '+path.name+'\n',encoding='ascii')
    print(result)
if __name__=='__main__':main()
