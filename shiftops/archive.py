"""Offline reconstruction. The publication clock is distinct from service recovery."""
from collections import Counter,defaultdict
from datetime import timedelta,timezone
import json,math,statistics
from .inputs import check,instant,parse_json,read,identifier,Invalid,MAX_ROWS

ICT=timezone(timedelta(hours=7))
STATES={'investigating','identified','monitoring','resolved','postmortem'}
CLOSED={'resolved','postmortem'}
IMPACTS=('critical','major','minor','none')

def history(raw):
    source=parse_json(read(raw)[0])
    check(type(source) is dict and isinstance(source.get('incidents'),list),'archive_format')
    rows=source['incidents']
    check(0<len(rows)<=MAX_ROWS,'source_rows')
    seen=set()
    updates=set()
    events=[]
    counts=Counter()
    elapsed=[]
    lags=[]
    for i,row in enumerate(rows):
        check(isinstance(row,dict),'archive_format')
        key=identifier(row.get('id'))
        check(key not in seen,'duplicate_event')
        seen.add(key)
        entries=row.get('incident_updates')
        check(type(entries) is list and len(entries)>0,'archive_updates')
        prior=None
        ordered=[]
        for u in entries:
            check(isinstance(u,dict) and u.get('incident_id',key)==key,'archive_relation')
            uid=identifier(u.get('id'))
            check(uid not in updates,'archive_duplicate')
            updates.add(uid)
            check(len(updates)<=100000,'archive_size')
            state=u.get('status')
            check(isinstance(state,str) and state in STATES,'statuspage_state')
            ordered.append((instant(u.get('created_at')),state))
        ordered.sort()
        counts['impact_'+str(row.get('impact')) if row.get('impact') in IMPACTS else 'impact_other']+=1
        check(ordered[-1][1]==row.get('status'),'archive_incomplete')
        events_for_case=[]
        for when,state in ordered:
            if prior and prior[0]==when:check(prior[1]==state,'archive_tie')
            if prior and prior[1] in CLOSED and state not in CLOSED:counts['reopened']+=1
            events_for_case.append((when,i,state))
            prior=(when,state)
        events.extend(events_for_case)
        start=ordered[0][0]
        check(start>=instant(row.get('created_at')),'archive_time')
        if row.get('started_at'):
            actual=instant(row['started_at'])
            if actual<=start:lags.append((start-actual).total_seconds()/60)
            else:counts['start_after_publication']+=1
        if ordered[-1][1] in CLOSED:
            close=next(ts for ts,st in ordered if st in CLOSED)
            if ordered[0][1] in CLOSED:counts['first_closed']+=1
            else:elapsed.append((close-start).total_seconds()/60)
            if row.get('resolved_at') and abs((instant(row['resolved_at'])-close).total_seconds())>60:
                counts['resolution_mismatch']+=1
        else:counts['open_at_end']+=1
    events.sort()
    end=events[-1][0]
    page=source.get('page')
    if type(page) is dict and page.get('updated_at'):
        snapshot=instant(page['updated_at'])
        check(snapshot>=end,'archive_stale')
        end=snapshot
    check((end-events[0][0]).days<=1095,'archive_span')
    return events,end,counts,elapsed,lags

def summarize(parsed):
    events,end,stats,elapsed,lags=parsed
    check(events[0][0].year>1 and end.year<9999,'archive_span')
    start=events[0][0].astimezone(ICT).replace(hour=0,minute=0,second=0,microsecond=0)
    active=set()
    seen=set()
    updates=Counter()
    peak=open_cuts=0
    offset=0
    days=[]
    while start<end or not days:
        rec=dict(day=start.date().isoformat(),opened=0,closed=0,updates=0,peak=len(active),cuts=[])
        for slot in range(3):
            if start>=end and (offset or days):break
            stop=start+timedelta(hours=8)
            while offset<len(events) and events[offset][0]<=stop:
                t=events[offset][0]
                while offset<len(events) and events[offset][0]==t:
                    _,key,st=events[offset]
                    offset+=1
                    updates[st]+=1
                    rec['updates']+=1
                    new=key not in seen
                    if new:
                        rec['opened']+=1
                        seen.add(key)
                    if st in CLOSED:
                        if new or key in active:rec['closed']+=1
                        active.discard(key)
                    else:active.add(key)
                rec['peak']=max(rec['peak'],len(active))
            complete=stop<=end
            rec['cuts'].append(dict(at=min(stop,end.astimezone(ICT)).isoformat(),open=len(active),complete=complete))
            if complete and active:open_cuts+=1
            start=stop
        days.append(rec)
        peak=max(peak,rec['peak'])
    def spread(items):
        return dict(n=len(items),median=round(statistics.median(items),1),
                    p90=round(sorted(items)[math.ceil(.9*len(items))-1],1)) if items else None
    return dict(days=days,peak=peak,open_cuts=open_cuts,count=len(seen),updates=len(events),
                states=dict(updates),impact={k:stats['impact_'+k] for k in (*IMPACTS,'other')},
                open=len(active),conflicts=stats['resolution_mismatch'],delayed=stats['start_after_publication'],reopened=stats['reopened'],
                first_closed=stats['first_closed'],durations=spread(elapsed),lag=spread(lags),at=end.astimezone(ICT).isoformat())

def snapshot(parsed,at):
    cut=instant(at)
    events,end,*_=parsed
    check(events[0][0]<=cut<=end,'archive_cut')
    states={}
    facts={}
    for stamp,k,state in events:
        if stamp>cut:break
        alias=f'SP{k+1:05}'
        states[alias]=state
        record=facts.setdefault(alias,dict(opened=stamp.isoformat(),service_name='Statuspage',publications=[]))
        record['publications'].append([stamp.isoformat(),state])
        if state in CLOSED:record.setdefault('recovered',stamp.isoformat())
        else:record.pop('recovered',None)
    body=json.dumps(dict(incidents=[dict(id=k,status=v) for k,v in states.items()])).encode()
    ctx=json.dumps(dict(version=1,scope='archive',facts=facts)).encode()
    # Never issue an attestation for a replay, infer a ticket or project final severity backwards.
    return [body,None,None,ctx],dict(scope='archive',adapter='statuspage',observed=at,replay=at,event_source='archive.local')
