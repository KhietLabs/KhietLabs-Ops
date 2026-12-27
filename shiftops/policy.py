"""Only direct relationships within the same administrative scope."""
from .inputs import instant
VERSION='KL-2026.4'
MANDATORY={'carrier':{'notice'},'login':set(),'transfer':{'assignment'},'followup':{'follow'}}
def required(f):
    need=set(f.get('required',[]))|MANDATORY.get(f.get('kind'),set())
    if 'prior' in f:need.add('carry')
    return need

def distance(a,b):
    return abs((instant(a['opened'])-instant(b['opened'])).total_seconds())

def relationship(a,b,org_a=None,org_b=None):
    if org_a!=org_b or a.get('kind')!='login' or b.get('kind')!='login':return None
    if not a.get('actor') or a['actor']!=b.get('actor'):return None
    if not all(f.get('service') and f.get('opened') for f in (a,b)):return None
    delta=distance(a,b)
    same=a['service']==b['service']
    if delta>900 or not (same or {a['service'],b['service']}=={'vpn','sso'}):return None
    for k in ('session_ref','device_ref','trace_ref'):
        if a.get(k) and b.get(k) and a[k]!=b[k]:return None
    if a.get('session_ref') and a['session_ref']==b.get('session_ref'):return 'session_ref'
    if a.get('trace_ref') and a['trace_ref']==b.get('trace_ref'):return 'trace_ref'
    if same and delta<=300:return 'entity'
    return None

def related(a,b,org_a=None,org_b=None):
    return bool(relationship(a,b,org_a,org_b))
