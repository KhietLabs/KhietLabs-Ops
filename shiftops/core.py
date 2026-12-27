"""The strict report contract is shared by the CLI and the loopback application."""
from .policy import VERSION
from .gate import gaps, status as gate_status
from collections import Counter
from functools import lru_cache
import re
from datetime import datetime,timezone
from .inputs import read,check,identifier,instant,parse_json,Invalid,MAX_AGE_SECONDS,MAX_SKEW_SECONDS
from .sources import events,tickets
from .receipt import check_receipt
from .rules import validate,assess

_CANONICAL=re.compile("[1-9][0-9]*").fullmatch

def review(source=None,register=None,receipt=None,context=None,*,adapter='zabbix',scope='lab',
           observed=None,ticket_time=None,event_source=None,ticket_source=None,filter_id=None,replay=None):
    cut=instant(replay) if replay else datetime.now(timezone.utc)
    parse_stamp=lru_cache(4096)(instant)
    identifier(scope)
    for value in (event_source,ticket_source,filter_id):
        if value is not None:identifier(value)
    check(source is not None or register is not None,'no_inputs')
    check(adapter in ('zabbix','statuspage'),'adapter')
    trace,groups,pages,coverage,errors,stamps={},{},{},{},[],{}
    bounds={'scope':scope,'adapter':adapter}
    for side,prefix,payload,stamp in [('events','event',source,observed),('tickets','ticket',register,ticket_time)]:
        state=coverage[side]={'count':0,'reasons':[],'complete':False}
        if payload is None:
            state['reasons'].append('absent')
            continue
        stamps[side]=clock=instant(stamp)
        check(clock<=cut,'future_export')
        text,digest=read(payload)
        if (cut-clock).total_seconds()>MAX_AGE_SECONDS:state['reasons'].append('stale')
        rows=pages[side]=[]
        if side=='events':
            n=len(events(text,adapter,rows,trace))
        else:
            tickets(text,scope,rows,groups,trace_only=True,parse_stamp=parse_stamp)
            n=sum(map(len,groups.values()))
        bounds[side]=n
        bounds[prefix+'_snapshot']=clock.isoformat()
        bounds[prefix+'_sha256']=digest
        state.update(count=n,at=clock.isoformat(),sha256=digest)
    if len(stamps)==2 and abs((stamps['events']-stamps['tickets']).total_seconds())>MAX_SKEW_SECONDS:
        errors.append('clock_skew')
    if receipt is not None:
        check(len(stamps)==2,'receipt_requires_pair')
        # Invalid file bytes outrank coverage gaps on either side.
        raw=parse_json(read(receipt)[0])
        check(isinstance(raw,dict),'receipt_fields')
        for side,prefix in [('events','event'),('tickets','ticket')]:
            entry=raw.get(side)
            check(isinstance(entry,dict),'receipt_side_fields')
            check(entry.get('sha256')==bounds[prefix+'_sha256'],'receipt_hash')
        try:
            # Verify page age separately, while preserving all v1 byte and clock checks.
            check_receipt(receipt,bounds,pages,event_source,ticket_source,filter_id,max(stamps.values()))
        except Invalid as exc:
            if str(exc) not in ['receipt_incomplete','receipt_stale_page','receipt_pages','receipt_page_sequence','receipt_row_count']:raise
            errors.append(str(exc))
        else:
            for side,state in coverage.items():
                state.update(bounds['provenance'][side])
                if state['completeness']!='complete':state['reasons'].append(state['completeness'])
                if any((cut-instant(q['captured_at'])).total_seconds()>MAX_AGE_SECONDS for q in raw[side]['pages']):
                    state['reasons'].append('stale_page')
    else:
        for side in stamps:coverage[side]['reasons'].append('no_receipt')
    for side,state in coverage.items():
        state['complete']=not (state['reasons'] or errors)
    errors.extend(f'{side}.{r}' for side,v in coverage.items() for r in v['reasons'])
    facts={}
    if context is not None:
        txt,context_sha=read(context)
        facts=validate(parse_json(txt),scope,cut)
    if filter_id=='journal.v2' and context is None:errors.append('journal')
    keys=trace.keys()|groups.keys()|facts.keys()
    ambiguous=set()
    if adapter=='zabbix':
        for k in keys:
            if not _CANONICAL(k):
                ambiguous.add(k)
                if k.isascii() and k.isdecimal() and k.lstrip('0') in keys:ambiguous.add(k.lstrip('0'))
    rows,findings,missing=[],[],[]
    blocks=Counter()
    for key in sorted(keys):
        event=trace.get(key)
        group=groups.get(key,[])
        active=[t for t in group if t['state']=='open']
        f=facts.get(key,{})
        flags,need,proof=assess(key,event,active,group,groups,f,cut,not errors,parse_stamp)
        if key in ambiguous:need.append('identity')
        if need:missing.append({'event':key,'needs':need})
        findings.extend({'event':key,**issue} for issue in flags)
        reasons=([flags[0]['reason']] if flags else []) if len(flags)<2 else list(dict.fromkeys(i['reason'] for i in flags))
        lacks=gaps(event,active,f,flags,need,proof)
        if lacks:blocks.update(lacks)
        rows.append(dict(id=key,gaps=lacks,event=event,tickets=group,facts=f,issues=flags,reasons=reasons,
                         needs=need,proof=proof,status='action' if flags else 'verify' if need else 'clear'))
    order={'notice_overdue':0,'assignment_rollback':1,'carry_missing':2,'check_due':3,'missing_owner':4}
    rows.sort(key=lambda r: (['action','verify','clear'].index(r['status']),min((order.get(c,5) for c in r['reasons']),default=6),r['id']))
    status=3 if errors or missing or blocks else 1 if findings else 0
    report=dict(gap_ids=sum(bool(r['needs'] or r['gaps']) for r in rows),policy=VERSION,gate_blocks=dict(blocks),schema_version=3,cutoff=cut.isoformat(),simulated=bool(replay),scope=scope,adapter=adapter,
                coverage=coverage,coverage_reasons=errors,receipt_sha256=bounds.get('receipt_sha256'),
                context_sha256=context_sha if context is not None else None,filter_id=filter_id,
                findings=findings,unique_ids=len({i['event'] for i in findings}),reason_count=len(findings),
                reasons=dict(Counter(i['reason'] for i in findings)),unresolved=missing,
                eligible_for_review=not errors and not missing and not blocks,human_confirmation=None,exit_code=status,
                total_ids=len(rows),rows=rows)
    report.update(gate_status(report,sum(r['status']!='clear' for r in rows)))
    return report
