"""Print a bounded report to stdout, never modify an input or contact its source."""
import argparse
import csv
import json
import sys
from reconcile import Invalid, snapshot


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("--adapter", required=True, choices=["zabbix", "statuspage"])
    p.add_argument("--scope", required=True, help="One site and integration namespace")
    p.add_argument("--observed", required=True, help="Actual export time, ISO 8601 with offset")
    p.add_argument("--register")
    p.add_argument("--ticket-time")
    p.add_argument("--receipt", help="Local v1 JSON export receipt for both files")
    p.add_argument("--event-source", help="Expected event source and ID namespace for the receipt")
    p.add_argument("--ticket-source", help="Expected ticket register identity for the receipt")
    p.add_argument("--filter-id", help="Expected versioned coverage definition shared by both exports")
    p.add_argument("--limit", type=int, default=200, help="Maximum detail rows (0 for counts only)")
    a = p.parse_args()
    try:
        report = snapshot(a.source, a.adapter, a.scope, a.observed,
                          register=a.register, ticket_time=a.ticket_time, limit=a.limit,
                          receipt=a.receipt, event_source=a.event_source,
                          ticket_source=a.ticket_source, filter_id=a.filter_id)
    except Invalid as exc:
        print("Invalid input:", str(exc), file=sys.stderr)
        return 2
    except (ValueError, OSError, RecursionError, csv.Error, OverflowError):
        print("Unreadable file or invalid format", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, indent=2))
    if report["comparison"] is None or (a.receipt is not None and report["coverage"] == "advisory"):
        return 3
    return int(bool(report["comparison"]["reasons"]))


if __name__ == "__main__":
    sys.exit(main())
