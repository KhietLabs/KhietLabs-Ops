"""Exercise deployment control flow without a Cloudflare account or an Internet request."""
import contextlib,io,json,os,secrets,uuid,zipfile
from pathlib import Path
from unittest.mock import patch
import httpx
import cloud13 as cloud
import oauth13
from host13 import SigningKey,publisher,canonical,policy,load,device_hash
from verify_delivery import verify
from hashlib import sha256

def main():
    home=Path(os.environ['SR_LAB'])/('cloud-test-'+secrets.token_hex(6))
    home.mkdir()
    dbid=str(uuid.uuid4())
    acc='f'*32
    requests=[]
    variables={}
    commands=[]
    issuer=SigningKey.generate()
    pub=bytes(issuer.verify_key).hex()
    def mock(request):
        path=request.url.path
        requests.append([request.method,path.split('/')[-1]])
        assert request.url.host=='api.cloudflare.com'
        if path.endswith('/workers/subdomain'):obj={'subdomain':'test'}
        elif path.endswith('/d1/database'):obj={'uuid':dbid}
        elif path.endswith('/query'):obj=[{'success':True,'results':[]}]
        elif path.endswith('/secrets'):
            arg=json.loads(request.content)
            assert arg['type']=='secret_text' and 'ISSUER' not in arg['name']
            variables[arg['name']]=arg['text']
            obj={}
        else:raise AssertionError('unexpected request')
        return httpx.Response(200,json={'success':True,'result':obj})
    def probe(url,**opts):
        status={'trialOpen':variables.get('SALES')=='pilot','configured':True,'saleOpen':False}
        assert url.endswith(('/health','/download'))
        return httpx.Response(404 if url.endswith('/download') else 200,json=status)
    def mockpack(folder):
        filename='KhietLabs Shift Review/store.json'
        raw=(folder/'store.json').read_bytes()
        manifest=(sha256(raw).hexdigest()+'  '+filename+'\n').encode()
        with zipfile.ZipFile(folder/'KhietLabs-Ops-14-Windows.zip','w') as z:
            z.writestr(filename,raw)
            z.writestr('SHA256SUMS.txt',manifest)
            z.writestr('SHA256SUMS.sig',issuer.sign(manifest).signature)
    def fake_config(home,profile,mode,device):
        assert mode=='pilot' and policy(profile)['amount']==2000
        return {'SALES':mode,'PILOT_DEVICE':device,'API_KEY':'fixture'}
    def command(folder,argv,*_):
        commands.append(argv[0])
        if 'deploy' in argv and '--dry-run' not in argv:
            assert 'assets' not in json.loads((folder/'wrangler.jsonc').read_bytes())
    real=httpx.Client
    def client(**opts):return real(transport=httpx.MockTransport(mock),**opts)
    with patch.object(publisher,'PUBLIC',pub),patch.object(cloud,'PUBLIC',pub),patch.object(cloud,'HOME',home),\
         patch.object(cloud,'issuer',lambda:issuer),patch.object(cloud,'run',command),patch.object(cloud,'pack',mockpack),\
         patch.object(cloud,'config',fake_config),patch.object(oauth13,'auth',lambda:(acc,'fixture')),\
         patch.object(httpx,'Client',client),patch.object(httpx,'get',probe),contextlib.redirect_stdout(io.StringIO()):
        cloud.publish(trial=True,oauth=True)
        cloud.publish(trial=True,oauth=True)
        cloud.publish(trial=True,action='report',oauth=True)
        try:cloud.publish(trial=False,oauth=True)
        except cloud.Invalid:pass
        else:raise AssertionError('public deployment allowed')
    assert requests.count(['POST','database'])==1 and commands.count('d1')==2
    assert variables['SALES']=='pilot' and len(variables['PILOT_DEVICE'])==64
    local=home/'cloud-pilot'/'windows'/'KhietLabs Shift Review'/'local'/'license13.klo'
    assert device_hash(load(local)['key'])==variables['PILOT_DEVICE']
    import seller14,download13
    fields=dict.fromkeys(seller14.FIELDS,'QA policy only')
    fields['support']='qa@khietlabs.local'
    terms=seller14.render(fields)
    scenario=['bad_terms']
    state=[]
    def fake_web(url,**kw):
        if url.endswith('/policies'):
            state.append('terms')
            return httpx.Response(200,text='altered' if scenario[0]=='bad_terms' else terms)
        assert url.endswith('/health')
        return httpx.Response(200,json=dict(configured=True,saleOpen=variables.get('SALES')=='public',trialOpen=False))
    def fake_secret(http,base,name,key,value):
        if key=='SALES':state.append(value)
        variables[key]=value
    def local_download(*args,**kw):
        state.append('download')
        if scenario[0]=='bad_download':raise cloud.Invalid('download')
    fi=home/'fixture.json'
    answers=iter([acc,'2000','2','3','1',acc,acc])
    with contextlib.ExitStack() as stack:
        for obj,k,v in [(cloud,'HOME',home),(publisher,'PUBLIC',pub),(cloud,'PUBLIC',pub),(seller14,'FILE',fi),
            (cloud,'issuer',lambda:issuer),(cloud,'run',lambda *a:None),(cloud,'pack',mockpack),
            (cloud,'config',lambda *a:{'SALES':'public','API_KEY':'fixture'}),(cloud,'secret',fake_secret),
            (cloud.sys.stdin,'isatty',lambda:True),(cloud,'confirm',lambda word:None),
            (cloud.getpass,'getpass',lambda *a:'fixture'),(cloud.time,'sleep',lambda *a:None),
            (httpx,'Client',client),(httpx,'get',fake_web),(download13,'download',local_download)]:
            stack.enter_context(patch.object(obj,k,v))
        stack.enter_context(patch('builtins.input',lambda *_:next(answers)))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        try:cloud.publish()
        except cloud.Invalid:pass
        else:raise AssertionError('missing policy allowed')
        assert not (home/'cloud').exists()
        fi.write_text(json.dumps(fields))
        for case in ('bad_terms','bad_download','approved'):
            state.clear()
            scenario[0]=case
            try:cloud.publish()
            except cloud.Invalid as exc:
                assert case!='approved' and variables['SALES']=='paused',str(exc)
                if case=='bad_terms':assert 'public' not in state and 'terms' in state
                else:assert 'download' in state and state[-1]=='paused'
            else:
                assert case=='approved' and variables['SALES']=='public'
                assert state.index('terms')<state.index('public')<state.index('download')
        assert (home/'cloud'/'deploy'/'public'/'policies.html').read_bytes()==terms.encode()
    out=dict(cloudflare='mock',merchant='mock',policy_required=True,altered_terms_blocked=True,
             bad_download_paused=True,publish_control_flow=True,trial=True,repeat_reuses_database=True,restricted_to_installation=True,
             public_rejected=True,report=True)
    Path(os.environ['SR_EVIDENCE'],'deploytest13.json').write_text(json.dumps(out,indent=2))
    print(out)
if __name__=='__main__':main()
