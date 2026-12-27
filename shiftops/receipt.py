from .inputs import *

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


