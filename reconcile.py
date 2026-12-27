"""Compatibility API for v1 clients. Strict review uses shiftops.core."""
from shiftops.sources import *
from shiftops.receipt import *

def reconcile(alerts, register, cut, limit=200):
    """Return exceptions only. Source absence is not evidence of resolution."""
    counts, examples = {}, []
    def record(reason, event, ticket=None):
        counts[reason] = counts.get(reason, 0) + 1
        if len(examples) < limit:
            examples.append({"reason": reason, "event": event, "ticket": ticket})
    for event in sorted(alerts.keys() | register.keys()):
        group = register.get(event, ())
        if event not in alerts:
            for t in group:
                if not t.closed:
                    record("open_ticket_outside_export", event, t.ticket)
            continue
        closed = alerts[event]
        if not group:
            if not closed:
                record("open_event_without_match", event)
            continue
        active = [t for t in group if not t.closed]
        if len(active) > 1:
            record("multiple_open_tickets", event)
        if not closed and not active:
            record("open_event_only_closed_tickets", event)
        for t in active:
            if closed:
                record("recovery_needs_review", event, t.ticket)
            if not t.assigned:
                record("missing_owner", event, t.ticket)
            if t.next_check is None:
                record("missing_next_check", event, t.ticket)
            elif t.next_check <= cut:
                record("check_due", event, t.ticket)
    return {"reasons": counts, "examples": examples,
            "omitted": sum(counts.values()) - len(examples)}


def snapshot(source, adapter, scope, observed, *, register=None, ticket_time=None,
             receipt=None, event_source=None, ticket_source=None, filter_id=None, now=None, limit=200):
    identifier(scope)
    if receipt is None:
        check(all(v is None for v in (event_source, ticket_source, filter_id)), "missing_receipt")
    else:
        check(register is not None, "receipt_requires_pair")
    now = now or datetime.now(timezone.utc)
    at = instant(observed)
    check(0 <= (now - at).total_seconds() <= MAX_AGE_SECONDS, "event_snapshot_age")
    check(type(limit) is int and 0 <= limit <= 1000, "limit")
    raw, digest = read(source)
    page_rows = {"events": [], "tickets": []} if receipt is not None else {}
    alerts = events(raw, adapter, page_rows.get("events"))
    report = {"schema": 1, "scope": scope, "adapter": adapter,
              "event_snapshot": at.isoformat(), "event_sha256": digest,
              "events": len(alerts), "active": len(alerts)-sum(alerts.values()),
              "coverage": "advisory", "handoff": "operator_review_required", "comparison": None}
    if register is None:
        check(ticket_time is None, "unexpected_ticket_time")
        return report
    check(ticket_time is not None, "missing_ticket_time")
    other = instant(ticket_time)
    check(0 <= (now - other).total_seconds() <= MAX_AGE_SECONDS, "ticket_snapshot_age")
    check(abs((at-other).total_seconds()) <= MAX_SKEW_SECONDS, "snapshot_skew")
    text, digest = read(register)
    mapping = tickets(text, scope, page_rows.get("tickets"))
    # Two empty exports provide no independent evidence of coverage.
    check(alerts or mapping, "empty_comparison")
    report.update(ticket_sha256=digest, ticket_snapshot=other.isoformat(),
                  tickets=sum(map(len, mapping.values())), evaluated_at=now.isoformat())
    if receipt is not None:
        check_receipt(receipt, report, page_rows, event_source, ticket_source, filter_id, now)
    report["comparison"] = reconcile(alerts, mapping, now, limit)
    return report
