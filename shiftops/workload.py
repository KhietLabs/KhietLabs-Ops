"""Replay a ServiceNow audit export. Source wall times only, no inferred timezone."""
import collections,csv,io,json,zipfile
from datetime import datetime,timedelta
from functools import lru_cache
from .inputs import check,Invalid,MAX_BYTES

FIELDS='number incident_state sys_updated_at sys_mod_count assignment_group assigned_to priority reassignment_count reopen_count'.split()
MAX_LOG=64*1024*1024

def analyze(raw):
    check(0<len(raw)<=MAX_BYTES,'file_size')
    if raw.startswith(b'PK'):
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                items=z.infolist()
                check(len(items)==1 and items[0].filename.endswith('.csv') and not items[0].flag_bits&1,'zip_csv')
                check(0<items[0].file_size<=MAX_LOG,'file_size')
                with z.open(items[0]) as source:raw=source.read(MAX_LOG+1)
        except (zipfile.BadZipFile,NotImplementedError,RuntimeError,EOFError):raise Invalid('zip_csv') from None
    check(len(raw)<=MAX_LOG and b'\0' not in raw,'file_size')
    return replay(io.TextIOWrapper(io.BytesIO(raw),encoding='utf-8-sig',newline=''))

def replay(stream):
    reader=csv.reader(stream,strict=True)
    header=next(reader,[])
    check(len(header)==len(set(header)) and set(FIELDS)<=set(header),'ticket_columns')
    indexes=[header.index(f) for f in FIELDS]
    @lru_cache(maxsize=65536)
    def clock(v):
        try:return datetime.strptime(v,'%d/%m/%Y %H:%M')
        except ValueError:raise Invalid('ticket_time') from None
    def count(v):
        check(v.isascii() and v.isdecimal() and len(v)<=8,'ticket_counter')
        return int(v)
    def known(v):return v not in ('','?')
    events=[]
    seen=set()
    routed=set()
    reopened=set()
    returned=set()
    groups={}
    duplicate=ambiguous=0
    for i,row in enumerate(reader):
        check(i<250000 and len(row)==len(header),'ticket_row')
        k,state,time,idx,group,owner,priority,reassign,reopen=[row[j].strip() for j in indexes]
        check(known(k) and len(k)<=128 and len(group)<=128 and len(owner)<=128,'ticket_key')
        events.append((clock(time),count(idx),i,k,state,group,known(owner),priority.split(' ')[0],count(reassign),count(reopen)))
    check(events and (events[-1][0].year<9999),'ticket_empty')
    events.sort()
    start=events[0][0].replace(hour=0,minute=0)
    last=events[-1][0]
    check(start.year>=1900 and last.year<=9998 and (last-start).days<=3660,'ticket_span')
    active={}
    history={}
    prior={}
    totals=collections.Counter()
    anchors=[]
    order=0
    status=collections.Counter()
    urgent=0
    while start<=last:
        edge=start+timedelta(hours=8)
        end=min(last,edge)
        new=updates=0
        # Touch only rows changed this period. Freeze prior membership before applying updates.
        before={}
        moved=set()
        opened_again=set()
        while order<len(events) and events[order][0]<=end:
            ev=events[order]
            order+=1
            stamp,rev,_,key,state,group,owner,priority,hops,opens=ev
            if key not in before:
                old=before[key]=active.get(key)
                if old:
                    status[old]-=1
                    urgent-=int(prior[key][7] in ('1','2'))
            if key in prior and prior[key][:2]==ev[:2]:
                if prior[key][4:]!=ev[4:]:
                    ambiguous+=1
                    active[key]='uncertain'
                else:duplicate+=1
                continue
            prior[key]=ev
            updates+=1
            if key not in seen:new+=1
            seen.add(key)
            if hops>0:routed.add(key)
            if opens>0:reopened.add(key)
            if known(group):
                if key in groups and groups[key]!=group:
                    moved.add(key)
                    if group in history[key]:returned.add(key)
                groups[key]=group
                history.setdefault(key,set()).add(group)
            if state in ('Closed','Resolved','Canceled','Cancelled'):
                active.pop(key,None)
            else:
                active[key]=('unassigned' if not owner else 'assigned') if state in ('Active','New') or state.startswith('Awaiting ') else 'uncertain'
            totals[state]+=1
        exited=assigned=0
        for key,old in before.items():
            current=active.get(key)
            if current:
                status[current]+=1
                urgent+=int(prior[key][7] in ('1','2'))
            elif old:exited+=1
            if old=='unassigned' and current=='assigned':assigned+=1
        if anchors and edge<=last:
            prev=anchors[-1]
            prev['after8']=dict(still=prev['work']-exited,out=exited,gained=assigned)
        anchors.append(dict(time=end.strftime('%Y-%m-%dT%H:%M'),complete=edge<=last,first=new,updates=updates,
                    work=len(active),unowned=status['unassigned'],uncertain=status['uncertain'],changed=len(moved),
                    urgent=urgent))
        if end==last:break
        start=edge
    return dict(rows=len(events),tickets=len(seen),rerouted=len(routed),reopened=len(reopened),
                returned=len(returned),unknown_state=sum(n for k,n in totals.items() if k not in ('Closed','Resolved','Active','New','Canceled','Cancelled') and not k.startswith('Awaiting ')),
                duplicates=duplicate,ties=ambiguous,peak=max(x['work'] for x in anchors),
                start=events[0][0].strftime('%Y-%m-%dT%H:%M'),cuts=anchors)
