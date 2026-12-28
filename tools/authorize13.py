"""Open Wrangler's official authorization page in the already signed-in browser.
One-shot loopback redirect only. Wrangler receives and validates its own callback.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import os, logging, subprocess, re, time
from urllib.parse import urlsplit,parse_qs
from oauth13 import isolate,TOOL,auth,check,Invalid

class Redirect(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        if self.headers.get('Host')!=self.server.host or self.path!='/cloudflare' or self.headers.get('Origin') or self.headers.get('Sec-Fetch-Site','none')!='none':
            self.send_error(404)
            return
        proc=subprocess.Popen(['node.exe',str(TOOL),'login','--browser=false','--scopes',
            'account:read','workers_scripts:write','d1:write'],cwd=isolate(),
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            text=True,encoding='utf8',errors='replace')
        self.server.proc=proc
        for line in proc.stdout:
            match=re.search('Visit this link to authenticate: (https://[^\\s]+)',line)
            if not match:continue
            address=match[1]
            url=urlsplit(address)
            params=parse_qs(url.query)
            check(url.netloc=='dash.cloudflare.com' and url.path=='/oauth2/auth' and
                params.get('redirect_uri')==['http://localhost:8976/oauth/callback'] and
                'code_challenge' in params and 'state' in params,'destination')
            self.send_response(302)
            self.send_header('Location',address)
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Length','0')
            self.end_headers()
            return
        self.send_error(503)

def main():
    with HTTPServer(('127.0.0.1',0),Redirect) as http:
        http.host='127.0.0.1:'+str(http.server_port)
        http.proc=None
        http.timeout=5
        deadline=time.monotonic()+240
        print('http://'+http.host+'/cloudflare',flush=True)
        while http.proc is None and time.monotonic()<deadline:http.handle_request()
        check(http.proc is not None,'no_request')
    http.proc.communicate(timeout=145)
    check(http.proc.returncode==0,'login_required')
    print('Wrangler đã kết nối.',flush=True)
    auth()
    print('Đã xác nhận 1 tài khoản và workers.dev.')
if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    try:main()
    except Invalid as e:raise SystemExit(str(e))
    except Exception as e:raise SystemExit(type(e).__name__)
