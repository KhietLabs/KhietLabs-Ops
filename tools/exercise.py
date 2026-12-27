"""Build a new synthetic shift with no labels or embedded answer sheet."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shiftops.demo import make_receipt,CONFIG
from shiftops.inputs import COLUMNS
dest=Path(sys.argv[1])
dest.mkdir(parents=True,exist_ok=False)
def stamp(hm):return '2026-12-16T'+hm+':00+07:00'
data=dict(jsonrpc='2.0',result=[dict(eventid=str(k),r_eventid=str(end)) for k,end in [(305,0),(308,0),(312,0),(309,801),(310,0),(314,0)]])
tickets=[
    ('310','T87','open','desk-c','22:00'),
    ('309','T86','open','desk-b','21:10'),
    ('314','T89','closed','desk-b',''),
    ('305','T80','open','desk-b','21:15'),
    ('310','T88','open','vendor','21:20'),
    ('312','T85','open','','21:00')]
f={'305':dict(notice_due=stamp('20:50'),ack=stamp('20:51'),notice_record=True,required=['notice']),
   '312':dict(opened=stamp('20:49')),
   '308':dict(parent='305',parent_accept=stamp('20:42'),parent_until=stamp('21:07'),required=['parent']),
   '309':dict(recovered=stamp('20:20'),approved_at=stamp('20:30'),reason='quality',follow_until=stamp('21:20'),required=['follow']),
   '310':dict(roles={'T87':['team','backhaul'],'T88':['vendor','survey']},required=['roles']),
   '320':dict(prior=True,opened=stamp('18:55'),required=['carry'])}
a=json.dumps(data,indent=2).encode()
csv=(','.join(COLUMNS)+'\n'+''.join(','.join(['lab',k,t,v,o,stamp(d) if d else ''])+'\n' for k,t,v,o,d in tickets)).encode()
cfg=dict(CONFIG,observed=stamp('21:00'),ticket_time=stamp('21:00'),replay=stamp('21:00'))
for name,raw in [('events.json',a),('tickets.csv',csv),('receipt.json',make_receipt(a,csv,config=cfg)),('journal.json',json.dumps(dict(version=1,scope='lab',facts=f),indent=2).encode())]:
    (dest/name).write_bytes(raw)
