"""Frozen samples with explicit, synthetic provenance. No real account data."""
from pathlib import Path
import json,hashlib,csv,io
HERE=Path(__file__).parent/'fixtures'
AT='2026-12-14T14:00:00Z'
CONFIG=dict(scope='lab',observed=AT,ticket_time=AT,replay=AT,event_source='monitor.lab',
            ticket_source='register.lab',filter_id='handover.v1')
def datasets(name):
    if name in ('noc','base'):
        return [(HERE/f).read_bytes() for f in ('events.json','tickets.csv','receipt.json')]+[
                (HERE/'journal.json').read_bytes() if name=='noc' else None],CONFIG
    if name=='soc':
        return [(HERE/f).read_bytes() for f in ('soc.json','soc.csv','soc-receipt.json','soc-context.json')],dict(CONFIG,adapter='statuspage')
    raise ValueError('demo')
def make_receipt(source,ticket,adapter='zabbix',config=CONFIG):
    src=json.loads(source)
    rec={'version':1}
    keys=('eventid','r_eventid') if adapter=='zabbix' else ('id','status')
    events=[[r[k] for k in keys] for r in src.get('result',src.get('incidents'))]
    tickets=list(csv.reader(io.StringIO(ticket.decode('utf-8-sig'))))[1:]
    for side,data,rows,fmt,identity in [('events',source,events,adapter,'event_source'),('tickets',ticket,tickets,'ticket-csv-v1','ticket_source')]:
        text=''.join('\t'.join(row)+'\n' for row in rows)
        export='sample.'+side
        at=config['observed']
        rec[side]=dict(source_id=config[identity],format=fmt,scope=config['scope'],export_id=export,
            filter_id=config['filter_id'],extracted_at=at,sha256=hashlib.sha256(data).hexdigest(),
            completeness='complete',expected_rows=len(rows),pages=[dict(number=1,id='page.'+side,
            export_id=export,captured_at=at,rows=len(rows),rows_sha256=hashlib.sha256(text.encode()).hexdigest(),last=True)])
    rec['tickets']['event_source_id']=config['event_source']
    return json.dumps(rec,indent=2).encode()

