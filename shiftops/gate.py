"""Sign-off is a separate decision from case classification and delegation."""
from .policy import VERSION


def gaps(event, active, facts, flags, needs, proof):
    if not facts:
        # With no journal the only generated gate for active work is classification.
        if not flags or all(i['reason'] not in ('notice_overdue','carry_missing') for i in flags):
            return ['classification'] if active or event and not event['closed'] else []
    out=[]
    active_work=bool(active or event and not event['closed'])
    category=facts.get('kind')
    if active_work:
        typed=(category in ('routine','voice') and facts.get('opened') or
               category=='login' and all(facts.get(k) for k in ('actor','service','opened')) or
               category in ('carrier','transfer','followup') or
               not category and (facts.get('notice_due') or
                    any(facts.get(k) for k in ('parent','grace_seconds','roles','assignments','approval'))))
        if not typed:
            out.append('classification')
    if any(i['reason']=='notice_overdue' for i in flags):
        out.append('delivery')
    if any(i['reason']=='carry_missing' for i in flags):
        out.append('closure')
    if category=='followup' and 'follow_approved' not in proof and 'follow' not in needs:
        out.append('follow')
    if category=='transfer' and 'accepted_owner' not in proof and 'assignment' not in needs:
        out.append('assignment')
    return out


def status(report, pending, incoming=False, ack=None, responsibility=None):
    current=report.get('policy')==VERSION
    sources=sum(bool(v.get('at')) for v in report['coverage'].values())
    complete=bool(current and report['eligible_for_review'] and not report.get('gate_blocks'))
    open_incoming=incoming and not ack and current
    return dict(sources_present=sources, evidence_complete=complete, current_policy=current,
                can_confirm=bool(open_incoming and complete and not pending),
                can_assume=bool(open_incoming and sources and not responsibility and
                                (pending or not complete) and report['total_ids']),
                responsibility=responsibility,
                receiver_state=('confirmed' if current else 'historical') if ack else
                'conditional' if responsibility else 'waiting' if incoming else 'outgoing')
