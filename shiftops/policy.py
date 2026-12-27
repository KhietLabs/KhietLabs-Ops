"""The application owns policy. Journal requirements can only add checks."""
from .inputs import instant
VERSION='KL-2026.3'
MANDATORY={'carrier':{'notice'},'login':set(),'transfer':{'assignment'},'followup':{'follow'}}
def required(f):
    need=set(f.get('required',[]))|MANDATORY.get(f.get('kind'),set())
    if 'prior' in f:need.add('carry')
    return need

def related(a,b,org_a=None,org_b=None):
    return (org_a==org_b and not (a.get('session_ref') and b.get('session_ref') and a['session_ref']!=b['session_ref']) and a.get('kind')==b.get('kind')=='login' and
        bool(a.get('actor') and a['actor']==b.get('actor') and a.get('service') and b.get('service')) and
        bool(a.get('opened') and b.get('opened')) and
        ((a['service']==b['service'] and distance(a,b)<=300) or
         (bool(a.get('session_ref')) and a['session_ref']==b.get('session_ref') and
          (a['service']==b['service'] or {a['service'],b['service']}=={'sso','vpn'}) and distance(a,b)<=900)))

def distance(a,b):
    return abs((instant(a['opened'])-instant(b['opened'])).total_seconds())
