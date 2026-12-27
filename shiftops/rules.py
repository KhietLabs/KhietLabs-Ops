"""Policy decisions rely on evidence, never fixture keys. All times are instants."""
from .policy import required
from .inputs import check, identifier, instant, MAX_ROWS

FIELDS = {
    'opened','notice_due','ack','notice_record','parent','parent_until','parent_accept',
    'prior','closed_at','recovered','approval','reason','follow_until','approved_at',
    'roles','assignments','accepted','accepted_at','required','kind','actor','service','session_ref','trace_ref','device_ref','publications','site','impact','service_name','grace_seconds'
}
POLICIES = {'notice','assignment','carry','parent','follow','roles','grace'}
TIMES = {'opened','notice_due','ack','parent_accept','parent_until','closed_at',
         'recovered','follow_until','approved_at','accepted_at'}

def validate(raw, scope, cut):
    check(isinstance(raw,dict) and set(raw)=={'version','scope','facts'} and
          type(raw['version']) is int and raw['version']==1 and raw['scope']==scope,'context_schema')
    facts=raw['facts']
    check(isinstance(facts,dict) and len(facts)<=MAX_ROWS,'context_rows')
    for key, f in facts.items():
        identifier(key)
        check(type(f) is dict and f.keys()<=FIELDS,'context_fields')
        for field,value in f.items():
            if field in TIMES:
                t=instant(value)
                if field not in ('notice_due','parent_until','follow_until'):
                    check(t<=cut,'future_fact')
            elif field in ('prior','notice_record'):
                check(type(value) is bool,'context_flag')
            elif field=='impact':
                check(isinstance(value,str) and value in ('critical','high','medium','low'),'impact')
            elif field=='grace_seconds':
                check(type(value) is int and 0<=value<=86400,'context_grace')
            elif field=='required':
                check(type(value) is list and all(type(v) is str and v in POLICIES for v in value),'context_policy')
            elif field=='publications':
                check(type(value) is list and 0<len(value)<=2000,'published_events')
                prev=None
                for pair in value:
                    check(isinstance(pair,list) and len(pair)==2 and pair[1] in ('investigating','identified','monitoring','resolved','postmortem'),'publication')
                    at=instant(pair[0])
                    check(at<=cut and (not prev or prev<=at),'publication_time')
                    prev=at
            elif field=='roles':
                check(type(value) is dict,'context_roles')
                for tid,pair in value.items():
                    identifier(tid)
                    check(type(pair) is list and len(pair)==2,'context_role')
                    for word in pair: identifier(word)
            elif field=='assignments':
                check(type(value) is list and len(value)<=100,'context_history')
                for row in value:
                    check(type(row) is dict and row.keys()=={'owner','at','applied'},'context_assignment')
                    identifier(row['owner'])
                    check(instant(row['at'])<=instant(row['applied'])<=cut,'assignment_clock')
            else:
                identifier(value)
                if field=='parent': check(value!=key,'parent_cycle')
    return facts

def assess(key,event,active,group,register,f,cut,trusted,parse_stamp=instant):
    findings=[]
    unknown=[]
    cleared=[]
    req=required(f)
    def flag(kind, ticket=None):
        findings.append({'reason':kind,'ticket':ticket})
    def need(field):
        if field not in unknown: unknown.append(field)
    def when(k): return instant(f[k]) if f.get(k) else None
    def has(*names):return all(f.get(k) is not None for k in names)
    opened=when('opened')
    if any(k in f for k in ('notice_record','notice_due','ack')) or 'notice' in req:
        if not when('notice_due') or (not f.get('notice_record') and not when('ack')):
            need('notice')
        elif opened and (when('notice_due')<opened or (when('ack') and when('ack')<opened)):
            need('notice')
        elif when('ack'):
            if when('ack')>when('notice_due'):flag('notice_late')
            else:cleared.append('acknowledged')
        elif cut>=when('notice_due'):
            flag('notice_overdue')
    if 'assignment' in req or 'assignments' in f or 'accepted' in f:
        seq=sorted(f.get('assignments',[]),key=lambda row:instant(row['applied']))
        accepted=when('accepted_at')
        if not seq or not accepted or not f.get('accepted') or len(active)!=1:
            need('assignment')
        else:
            latest=seq[-1]
            proof=any(row['owner']==f['accepted'] and instant(row['applied'])<=accepted
                      for row in seq)
            if not proof or len({instant(row['applied']) for row in seq})!=len(seq) or latest['owner']!=active[0]['owner']:
                need('assignment')
            elif active[0]['owner']!=f['accepted']:
                if instant(latest['at'])<accepted<instant(latest['applied']):flag('assignment_rollback',active[0]['ticket_id'])
                else:need('assignment')
            else:cleared.append('accepted_owner')
    if not event and not group:
        if f.get('prior') and not when('closed_at'):
            if not opened or not trusted:need('carry')
            else:flag('carry_missing')
        elif 'carry' in req and not f.get('prior'):need('carry')
        elif f.get('prior') and when('closed_at'):
            if not opened or when('closed_at')<opened:need('carry')
            else:cleared.append('carry_closed')
    if event and not event['closed'] and not active:
        covered=False
        if 'parent' in f or 'parent' in req:
            if not has('parent','parent_until','parent_accept'):need('parent')
            elif when('parent_accept')<=cut<when('parent_until'):
                parent=register.get(f['parent'],[])
                if any(r['state']=='open' and r['owner'] for r in parent):
                    covered=True
                    cleared.append('parent_covers')
                elif not trusted:need('parent')
        if not covered and ('grace' in req or 'grace_seconds' in f):
            if not opened or 'grace_seconds' not in f:need('grace')
            elif (cut-opened).total_seconds()<f['grace_seconds']:
                covered=True
                cleared.append('within_grace')
        if not covered and not {'parent','grace'}.intersection(unknown):
            if group:flag('open_event_only_closed_tickets')
            elif trusted:flag('open_event_without_match')
            else:need('tickets')
    if len(active)>1:
        roles=f.get('roles',{})
        if not all(t['ticket_id'] in roles for t in active):
            if 'roles' in req or roles:need('roles')
            else:flag('multiple_open_tickets')
        elif len({tuple(roles[t['ticket_id']]) for t in active})<len(active):flag('multiple_open_tickets')
        else:cleared.append('split_roles')
    for t in active:
        ticket=t['ticket_id']
        if not event or event['closed']:
            if 'follow' in req or 'follow_until' in f or 'approval' in f:
                if not has('recovered','approval','approved_at','reason','follow_until'):need('follow')
                elif when('recovered')<=when('approved_at')<=cut<when('follow_until'):
                    if 'follow_approved' not in cleared:cleared.append('follow_approved')
                else:flag('recovery_needs_review',ticket)
            elif event:flag('recovery_needs_review',ticket)
            elif trusted:flag('open_ticket_outside_export',ticket)
            else:need('events')
        if not t['owner']:flag('missing_owner',ticket)
        if not t['next_check_utc']:flag('missing_next_check',ticket)
        elif parse_stamp(t['next_check_utc'])<=cut:flag('check_due',ticket)
    return findings,unknown,cleared
