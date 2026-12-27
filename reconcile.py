"""Read-only reconciliation of a single site's exported records. No network client."""
from dataclasses import dataclass
from datetime import datetime, timezone
import csv
import hashlib
import io
from itertools import islice
import json
from pathlib import Path
import re
import stat

MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 50000
MAX_AGE_SECONDS = 900
MAX_SKEW_SECONDS = 120
KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}")
COLUMNS = ["scope", "event_id", "ticket_id", "state", "owner", "next_check_utc"]


class Invalid(ValueError):
    """Only stable error codes may be shown to operators."""


def check(value, code):
    if not value:
        raise Invalid(code)


def instant(raw):
    check(isinstance(raw, str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
        r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", raw)
        and not raw.endswith("-00:00"),
        "timestamp_format")
    try:
        return datetime.fromisoformat(raw).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise Invalid("timestamp_range") from None


def identifier(value):
    check(isinstance(value, str) and KEY.fullmatch(value), "identifier")
    return value


def read(path):
    p = Path(path)
    check(p.is_file() and not p.is_symlink() and stat.S_ISREG(p.stat().st_mode), "file_type")
    with p.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    check(0 < len(data) <= MAX_BYTES, "file_size")
    check(b"\0" not in data, "nul_byte")
    return data.decode("utf-8-sig"), hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    obj = dict(pairs)
    check(len(pairs) == len(obj), "duplicate_json_key")
    return obj


def invalid_constant(_):
    raise Invalid("non_finite_number")


def parse_json(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def events(text, adapter, page_rows=None):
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
            check(re.fullmatch(r"[1-9][0-9]*", key), "zabbix_eventid")
            state = identifier(item.get("r_eventid"))
            check(re.fullmatch(r"0|[1-9][0-9]*", state), "zabbix_recovery")
            closed = state != "0"
        else:
            key = identifier(item.get("id"))
            state = item.get("status")
            check(state in ("investigating", "identified", "monitoring", "resolved", "postmortem"),
                  "statuspage_state")
            closed = state in ("resolved", "postmortem")
        check(key not in out, "duplicate_event")
        out[key] = closed
        if page_rows is not None:
            page_rows.append(f"{key}\t{state}\n".encode("ascii"))
    return out


@dataclass(frozen=True)
class Ticket:
    ticket: str
    closed: bool
    assigned: bool
    next_check: datetime | None


def tickets(text, scope, page_rows=None):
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
        out.setdefault(event, []).append(Ticket(ticket, state == "closed", bool(owner),
                                               instant(due) if due else None))
        if page_rows is not None:
            page_rows.append(("\t".join(row) + "\n").encode("ascii"))
    return out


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


def fields(obj, names, code):
    check(isinstance(obj, dict) and obj.keys() == set(names.split()), code)


def check_pages(pages, export_id, rows, extracted, latest_extraction, now):
    check(isinstance(pages, list) and 1 <= len(pages) <= MAX_ROWS + 1, "receipt_pages")
    seen = set()
    total = 0
    remaining = iter(rows)
    previous = None
    for number, page in enumerate(pages, 1):
        fields(page, "number id export_id captured_at rows rows_sha256 last", "receipt_page_fields")
        check(type(page["number"]) is int and page["number"] == number, "receipt_page_sequence")
        page_id = identifier(page["id"])
        check(page_id not in seen, "receipt_duplicate_page")
        seen.add(page_id)
        check(page["export_id"] == export_id, "receipt_page_export")
        captured = instant(page["captured_at"])
        check(captured <= extracted and (previous is None or previous <= captured),
              "receipt_page_clock")
        check((now - captured).total_seconds() <= MAX_AGE_SECONDS and
              (latest_extraction - captured).total_seconds() <= MAX_SKEW_SECONDS,
              "receipt_stale_page")
        previous = captured
        check(type(page["rows"]) is int and 0 <= page["rows"] <= MAX_ROWS, "receipt_page_rows")
        total += page["rows"]
        check(total <= len(rows), "receipt_row_count")
        digest = hashlib.sha256()
        for row in islice(remaining, page["rows"]):
            digest.update(row)
        check(page["rows_sha256"] == digest.hexdigest(), "receipt_page_hash")
        check(type(page["last"]) is bool and (not page["last"] or number == len(pages)),
              "receipt_early_terminal")
    check(total == len(rows), "receipt_row_count")
    return pages[-1]["last"]


def check_receipt(path, report, page_rows, event_source, ticket_source, filter_id, now):
    for value in (event_source, ticket_source, filter_id):
        identifier(value)
    raw, digest = read(path)
    receipt = parse_json(raw)
    fields(receipt, "version events tickets", "receipt_fields")
    check(type(receipt["version"]) is int and receipt["version"] == 1, "receipt_version")
    latest = max(instant(report["event_snapshot"]), instant(report["ticket_snapshot"]))
    provenance = {}
    for side, prefix, source, format_id in (
            ("events", "event", event_source, report["adapter"]),
            ("tickets", "ticket", ticket_source, "ticket-csv-v1")):
        entry = receipt[side]
        required = "source_id format export_id scope filter_id extracted_at sha256 completeness expected_rows pages"
        if side == "tickets":
            required += " event_source_id"
        fields(entry, required, "receipt_side_fields")
        check(entry["source_id"] == source and entry["format"] == format_id, "receipt_source")
        if side == "tickets":
            check(entry["event_source_id"] == event_source, "receipt_event_namespace")
        check(entry["scope"] == report["scope"], "receipt_scope")
        check(entry["filter_id"] == filter_id, "receipt_filter")
        check(entry["sha256"] == report[prefix + "_sha256"], "receipt_hash")
        extracted = instant(entry["extracted_at"])
        check(extracted == instant(report[prefix + "_snapshot"]), "receipt_extraction_time")
        export_id = identifier(entry["export_id"])
        status = entry["completeness"]
        check(status in ("complete", "partial", "unknown"), "receipt_completeness")
        count = report[side]
        expected = entry["expected_rows"]
        check(expected is None or (type(expected) is int and expected >= count), "receipt_expected_rows")
        terminal = check_pages(entry["pages"], export_id, page_rows[side], extracted, latest, now)
        if status == "complete":
            check(terminal and expected == count, "receipt_incomplete")
        provenance[side] = dict(source_id=source, export_id=export_id, completeness=status,
                                expected_rows=expected, pages=len(entry["pages"]), terminal=terminal)
    check(provenance["events"]["export_id"] != provenance["tickets"]["export_id"], "receipt_reused_export")
    complete = all(side["completeness"] == "complete" for side in provenance.values())
    report.update(receipt_sha256=digest, filter_id=filter_id, provenance=provenance,
                  coverage="declared_complete" if complete else "advisory")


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
