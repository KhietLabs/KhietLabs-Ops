"""The application owns policy. Journal requirements can only add checks."""
from .inputs import instant
VERSION='KL-2026.2'
MANDATORY={'carrier':{'notice'},'login':set(),'transfer':{'assignment'},'followup':{'follow'}}
def required(f):
    need=set(f.get('required',[]))|MANDATORY.get(f.get('kind'),set())
    if 'prior' in f:need.add('carry')
    return need

def related(a,b):
    return (a.get('kind')==b.get('kind')=='login' and
        all(a.get(k) and a.get(k)==b.get(k) for k in ['actor','service']) and
        bool(a.get('opened') and b.get('opened')) and
        abs((instant(a['opened'])-instant(b['opened'])).total_seconds())<=300)
