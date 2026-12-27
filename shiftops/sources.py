from .inputs import *
from functools import lru_cache
_EVENT_ID=re.compile(r'[1-9][0-9]*').fullmatch
_RECOVERY_ID=re.compile(r'0|[1-9][0-9]*').fullmatch

def events(text, adapter, page_rows=None, trace=None):
    raw = parse_json(text)
    check(isinstance(raw, dict) and "error" not in raw, "source_error")
    if adapter == "zabbix":
        check(raw.get("jsonrpc") == "2.0", "jsonrpc_version")
        rows = raw.get("result")
    elif adapter == "statuspage":
        rows = raw.get("incidents")
    else:
        raise Invalid("adapter")
    check(isinstance(rows, list) and len(rows) <= MAX_ROWS, "source_rows")
    out = {}
    for item in rows:
        check(isinstance(item, dict), "source_shape")
        if adapter == "zabbix":
            key = identifier(item.get("eventid"))
            check(_EVENT_ID(key), "zabbix_eventid")
            state = identifier(item.get("r_eventid"))
            check(_RECOVERY_ID(state), "zabbix_recovery")
            closed = state != "0"
        else:
            key = identifier(item.get("id"))
            state = item.get("status")
            check(state in ("investigating", "identified", "monitoring", "resolved", "postmortem"),
                  "statuspage_state")
            closed = state in ("resolved", "postmortem")
        check(key not in out, "duplicate_event")
        out[key] = closed
        if trace is not None:
            trace[key] = {"id":key,"state":state,"closed":closed}
        if page_rows is not None:
            page_rows.append(f"{key}\t{state}\n".encode("ascii"))
    return out


@dataclass(frozen=True)
class Ticket:
    ticket: str
    closed: bool
    assigned: bool
    next_check: datetime | None


def tickets(text, scope, page_rows=None, trace=None, *, trace_only=False, parse_stamp=None):
    parse_stamp=parse_stamp or lru_cache(4096)(instant)
    rows = csv.reader(io.StringIO(text, newline=""), strict=True)
    check(next(rows, None) == COLUMNS, "csv_header")
    seen, out = set(), {}
    for n, row in enumerate(rows, 1):
        check(n <= MAX_ROWS and len(row) == len(COLUMNS), "csv_shape")
        site, event, ticket, state, owner, due = row
        check(site == scope, "wrong_scope")
        identifier(event)
        identifier(ticket)
        check(ticket not in seen, "duplicate_ticket")
        check(state in ("open", "closed"), "ticket_state")
        if owner:
            identifier(owner)
        seen.add(ticket)
        if trace is not None:
            trace.setdefault(event,[]).append(dict(zip(COLUMNS,row)))
        next_check=parse_stamp(due) if due else None
        if not trace_only:
            out.setdefault(event, []).append(Ticket(ticket, state == "closed", bool(owner),next_check))
        if page_rows is not None:
            page_rows.append(("\t".join(row) + "\n").encode("ascii"))
    return out
