from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile
import unittest

import reconcile as r


class LocalFiles(unittest.TestCase):
    def temporary_file(self, suffix):
        with NamedTemporaryFile(suffix=suffix, delete=False) as file:
            path = Path(file.name)
        self.addCleanup(path.unlink, missing_ok=True)
        return path


class ExportTests(LocalFiles):
    def setUp(self):
        self.at = '2026-12-14T14:00:00Z'
        self.now = datetime.fromisoformat(self.at)
        self.source = self.temporary_file("-dữ liệu.json")
        self.source.write_text(json.dumps(dict(jsonrpc="2.0", result=[
            dict(eventid="1", r_eventid="0", name="SENSITIVE"),
            dict(eventid="2", r_eventid="7"), dict(eventid="3", r_eventid="0"),
            dict(eventid="4", r_eventid="0")])), encoding="utf8")
        self.register = self.temporary_file(".csv")
        self.register.write_text(','.join(r.COLUMNS)+'\n'+
            'demo,1,A,open,shift1,2026-12-14T21:00:00+07:00\n'
            'demo,1,B,open,,\n'
            'demo,2,C,open,shift2,2026-12-14T15:00:00Z\n'
            'demo,3,D,closed,,\n'
            'demo,9,E,open,shift3,2026-12-14T16:00:00Z\n', encoding='utf-8-sig')

    def run_case(self, **kwargs):
        opts = dict(source=self.source, adapter="zabbix", scope="demo", observed=self.at,
                    register=self.register, ticket_time=self.at, now=self.now)
        return r.snapshot(**{**opts, **kwargs})

    def test_reasons_and_no_mutation(self):
        hashes = [hashlib.sha256(f.read_bytes()).hexdigest() for f in (self.source,self.register)]
        report = self.run_case()
        self.assertEqual(report['comparison']['reasons'], {k:1 for k in (
            'check_due', 'multiple_open_tickets','missing_owner','missing_next_check',
            'recovery_needs_review','open_event_only_closed_tickets','open_event_without_match',
            'open_ticket_outside_export')})
        self.assertEqual(report['active'], 3)
        self.assertEqual(report['tickets'], 5)
        self.assertEqual(hashes, [report['event_sha256'],report['ticket_sha256']])
        self.assertEqual(hashes, [hashlib.sha256(f.read_bytes()).hexdigest() for f in (self.source,self.register)])
        for sensitive in ('SENSITIVE','shift1','shift2','shift3'):
            self.assertNotIn(sensitive,json.dumps(report))
        self.assertEqual(self.run_case(),report)

    def test_limits_and_coverage(self):
        self.assertEqual(self.run_case(limit=2)['comparison']['omitted'],6)
        self.assertEqual(self.run_case(limit=0)['comparison']['examples'],[])
        self.assertIsNone(self.run_case(register=None,ticket_time=None)['comparison'])
        self.assertEqual(r.reconcile({"1":False},{"1":[r.Ticket("A",False,True,
                          datetime.fromisoformat('2026-12-14T14:01:00Z'))]},self.now)['reasons'],{})

    def test_timestamp_invariants(self):
        for opts in [dict(observed="2026-12-14T13:40:00Z"),dict(observed="2026-12-14T14:01:00Z"),
                     dict(ticket_time="2026-12-14T13:57:59Z"),dict(ticket_time=None),
                     dict(ticket_time="2026-12-14T14:00:00"),dict(limit=-1)]:
            with self.subTest(opts=opts), self.assertRaises(r.Invalid):
                self.run_case(**opts)

    def test_bad_exports(self):
        for stamp in ("2026-12-14T11:00:00+02:75","2026-12-14T11:00:00-00:00"):
            with self.assertRaises(r.Invalid):
                r.instant(stamp)
        self.source.write_text('{"jsonrpc":"2.0","result":[]}')
        self.register.write_text(','.join(r.COLUMNS)+'\n')
        with self.assertRaisesRegex(r.Invalid, "empty_comparison"):
            self.run_case()
        for data in ('{"jsonrpc":"2.0","result":[],"error":{}}',
                     '{"jsonrpc":"2.0","result":[],"result":[]}',
                     '{"jsonrpc":"2.0","result":[{"eventid":"4"}]}',
                     '{"jsonrpc":"2.0","result":[{"eventid":"1","r_eventid":"0"},{"eventid":"1","r_eventid":"2"}]}',
                     '{"jsonrpc":"2.0","result":[{"eventid":"1","r_eventid":"0","x":NaN}]}'):
            with self.subTest(data=data), self.assertRaises(r.Invalid):
                r.events(data,'zabbix')
        for row in ('other,1,T,open,,','demo,=bad,T,open,,','demo,1,T,bad,,',
                    'demo,1,T,open,,\ndemo,2,T,open,,','demo,1,T,open,','demo,1,T,open,,bad'):
            with self.subTest(row=row), self.assertRaises(r.Invalid):
                r.tickets(','.join(r.COLUMNS)+'\n'+row,'demo')

    def test_statuspage(self):
        self.assertEqual(r.events('{"incidents":[{"id":"a","status":"monitoring"},{"id":"b","status":"resolved"}]}',
                                  'statuspage'),{"a":False,"b":True})
        with self.assertRaises(r.Invalid):
            r.events('{"incidents":[{"id":"a","status":"unknown"}]}','statuspage')

    def test_cli_exits(self):
        now = datetime.now(timezone.utc).isoformat()
        base = [sys.executable, "check_shift.py", str(self.source), "--adapter", "zabbix",
                "--scope", "demo", "--observed", now]
        extra = ["--register", str(self.register), "--ticket-time", now]
        for argv, rc in [(base,3),(base+extra,1),(base+["--ticket-time",now],2)]:
            p = subprocess.run(argv,capture_output=True,timeout=8)
            self.assertEqual(p.returncode,rc)
            self.assertNotIn(b'SENSITIVE',p.stdout+p.stderr)
        self.source.write_bytes(b'{"jsonrpc":"2.0","result":[{"eventid":"1","r_eventid":"5"}]}')
        self.register.write_text(','.join(r.COLUMNS)+'\ndemo,1,X,closed,,\n')
        p = subprocess.run(base+extra,capture_output=True,timeout=8)
        self.assertEqual(p.returncode,0)


class ReceiptTests(LocalFiles):
    examples = Path(__file__).with_name("examples")
    at = "2026-12-14T14:00:00Z"

    def setUp(self):
        self.path = self.temporary_file(".json")
        self.options = dict(source=self.examples / "events.json", adapter="zabbix", scope="demo",
                            register=self.examples / "tickets.csv", observed=self.at, ticket_time=self.at,
                            now=datetime.fromisoformat(self.at), event_source="monitor.gen1",
                            ticket_source="register.gen1", filter_id="handoff.v1", receipt=self.path)

    def example(self):
        return json.loads((self.examples / "receipt.json").read_bytes())

    def evaluate(self, document, **overrides):
        self.path.write_text(json.dumps(document), encoding="utf-8")
        return r.snapshot(**{**self.options, **overrides})

    def test_documented_example_and_legacy_advisory(self):
        receipt_file = self.examples / "receipt.json"
        report = r.snapshot(**{**self.options, "receipt": receipt_file})
        self.assertEqual(report["receipt_sha256"], hashlib.sha256(receipt_file.read_bytes()).hexdigest())
        self.assertEqual(report["provenance"]["events"]["pages"], 2)
        self.assertEqual(report["provenance"]["tickets"]["expected_rows"], 2)
        self.assertEqual(report["comparison"]["reasons"], {})
        self.assertEqual(report["coverage"], "declared_complete")
        self.assertEqual(report["handoff"], "operator_review_required")
        legacy = self.evaluate(self.example(), receipt=None, event_source=None,
                               ticket_source=None, filter_id=None)
        self.assertEqual(legacy["comparison"], report["comparison"])
        self.assertEqual(legacy["coverage"], "advisory")
        self.assertNotIn("provenance", legacy)
        with self.assertRaisesRegex(r.Invalid, "missing_receipt"):
            self.evaluate(self.example(), receipt=None)
        with self.assertRaisesRegex(r.Invalid, "receipt_requires_pair"):
            self.evaluate(self.example(), register=None)

    def test_partial_and_unknown_each_side(self):
        for side in ("events", "tickets"):
            for status, expected in (("partial", 3), ("unknown", None)):
                with self.subTest(side=side, status=status):
                    data = self.example()
                    data[side].update(completeness=status, expected_rows=expected)
                    data[side]["pages"][-1]["last"] = False
                    report = self.evaluate(data)
                    self.assertEqual(report["coverage"], "advisory")
                    self.assertEqual(report["provenance"][side]["completeness"], status)
                    self.assertEqual(report["comparison"]["reasons"], {})

    def test_scope_namespace_filter_and_exact_file_bytes(self):
        for side in ("events", "tickets"):
            for field, value, error in [
                    ("source_id", "other.gen1", "source"), ("format", "other", "source"),
                    ("scope", "different", "scope"), ("filter_id", "handoff.v2", "filter"),
                    ("sha256", "0" * 64, "hash"), ("extracted_at", "2026-12-14T13:59:59Z", "extraction_time")]:
                with self.subTest(side=side, field=field):
                    data = self.example()
                    data[side][field] = value
                    with self.assertRaisesRegex(r.Invalid, "receipt_" + error):
                        self.evaluate(data)
        data = self.example()
        data["tickets"]["event_source_id"] = "monitor.gen0"
        with self.assertRaisesRegex(r.Invalid, "receipt_event_namespace"):
            self.evaluate(data)
        for option in ("event_source", "ticket_source", "filter_id"):
            with self.subTest(option=option), self.assertRaises(r.Invalid):
                self.evaluate(self.example(), **{option: None})
        modified = self.temporary_file(".json")
        modified.write_bytes(self.options["source"].read_bytes() + b" ")
        with self.assertRaisesRegex(r.Invalid, "receipt_hash"):
            self.evaluate(self.example(), source=modified)

    def test_refuse_reused_ids_and_mixed_pages(self):
        data = self.example()
        data["events"]["export_id"] = "tk42"
        for page in data["events"]["pages"]:
            page["export_id"] = "tk42"
        with self.assertRaisesRegex(r.Invalid, "receipt_reused_export"):
            self.evaluate(data)
        for number, changes, error in [
                (2, {"number": 3}, "page_sequence"), (1, {"number": True}, "page_sequence"),
                (2, {"id": "ep1"}, "duplicate_page"), (2, {"export_id": "ev41"}, "page_export"),
                (1, {"last": True}, "early_terminal"), (2, {"last": False}, "incomplete"),
                (2, {"rows_sha256": "0" * 64}, "page_hash")]:
            with self.subTest(changes=changes):
                data = self.example()
                data["events"]["pages"][number - 1].update(changes)
                with self.assertRaisesRegex(r.Invalid, "receipt_" + error):
                    self.evaluate(data)

    def test_inconsistent_counts_and_schema(self):
        for side in ("events", "tickets"):
            for count, error in [(3, "incomplete"), (None, "incomplete"), (1, "expected_rows"),
                                 (True, "expected_rows"), (2.0, "expected_rows")]:
                with self.subTest(side=side, count=count):
                    data = self.example()
                    data[side]["expected_rows"] = count
                    with self.assertRaisesRegex(r.Invalid, "receipt_" + error):
                        self.evaluate(data)
            data = self.example()
            data[side]["pages"][-1]["rows"] = 3
            with self.assertRaisesRegex(r.Invalid, "receipt_row_count"):
                self.evaluate(data)
        data = self.example()
        data["events"]["pages"].pop()
        with self.assertRaisesRegex(r.Invalid, "receipt_row_count"):
            self.evaluate(data)
        for mutate in (lambda d: d.update(version=True), lambda d: d.pop("tickets"),
                       lambda d: d["events"].pop("completeness"),
                       lambda d: d["tickets"].update(completeness="yes"),
                       lambda d: d["events"].update(pages=[])):
            data = self.example()
            mutate(data)
            with self.assertRaises(r.Invalid):
                self.evaluate(data)

    def test_page_clock_and_window_edges(self):
        for side in ("events", "tickets"):
            for stamp, error in [("2026-12-14T13:57:59Z", "receipt_stale_page"),
                                 ("2026-12-14T14:00:01Z", "receipt_page_clock"),
                                 ("2026-12-14T14:00:00", "timestamp_format")]:
                with self.subTest(side=side, stamp=stamp):
                    data = self.example()
                    data[side]["pages"][0]["captured_at"] = stamp
                    with self.assertRaisesRegex(r.Invalid, error):
                        self.evaluate(data)
        data = self.example()
        data["events"]["pages"][1]["captured_at"] = "2026-12-14T13:59:49Z"
        with self.assertRaisesRegex(r.Invalid, "receipt_page_clock"):
            self.evaluate(data)
        data = self.example()
        data["events"]["pages"][0]["captured_at"] = "2026-12-14T20:58:00+07:00"
        now = datetime.fromisoformat("2026-12-14T14:13:00Z")
        self.assertEqual(self.evaluate(data, now=now)["coverage"], "declared_complete")
        with self.assertRaisesRegex(r.Invalid, "receipt_stale_page"):
            self.evaluate(data, now=now + timedelta(microseconds=1))
        data["tickets"]["extracted_at"] = "2026-12-14T14:00:01Z"
        with self.assertRaisesRegex(r.Invalid, "receipt_stale_page"):
            self.evaluate(data, now=now, ticket_time=data["tickets"]["extracted_at"])

    def test_absence_with_empty_event_export(self):
        data = self.example()
        empty = self.temporary_file(".json")
        empty.write_bytes(b'{"incidents":[]}')
        entry = data["events"]
        entry.update(format="statuspage", sha256=hashlib.sha256(empty.read_bytes()).hexdigest(),
                     expected_rows=0, pages=entry["pages"][:1])
        entry["pages"][0].update(rows=0, rows_sha256=hashlib.sha256(b"").hexdigest(), last=True)
        for status in ("complete", "partial", "unknown"):
            entry["completeness"] = status
            report = self.evaluate(data, source=empty, adapter="statuspage")
            self.assertEqual(report["comparison"]["reasons"], {"open_ticket_outside_export": 1})
            self.assertEqual(report["comparison"]["examples"][0]["ticket"], "T1")
            self.assertEqual(report["handoff"], "operator_review_required")

    def test_open_event_with_empty_ticket_export(self):
        data = self.example()
        register = self.temporary_file(".csv")
        register.write_bytes((",".join(r.COLUMNS) + "\n").encode())
        entry = data["tickets"]
        entry.update(sha256=hashlib.sha256(register.read_bytes()).hexdigest(), expected_rows=0)
        entry["pages"][0].update(rows=0, rows_sha256=hashlib.sha256(b"").hexdigest())
        report = self.evaluate(data, register=register)
        self.assertEqual(report["active"], 1)
        self.assertEqual(report["comparison"]["reasons"], {"open_event_without_match": 1})
        self.assertEqual(report["handoff"], "operator_review_required")

    def test_same_ids_changed_states_and_statuspage(self):
        data = self.example()
        source = self.temporary_file(".json")
        records = [{"id": "1", "status": "investigating"}, {"id": "2", "status": "resolved"}]
        source.write_text(json.dumps({"incidents": records}))
        entry = data["events"]
        entry.update(format="statuspage", sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        for page, row in zip(entry["pages"], records, strict=True):
            line = (row["id"] + "\t" + row["status"] + "\n").encode()
            page["rows_sha256"] = hashlib.sha256(line).hexdigest()
        self.assertEqual(self.evaluate(data, source=source, adapter="statuspage")["comparison"]["reasons"], {})
        records[0]["status"] = "resolved"
        source.write_text(json.dumps({"incidents": records}))
        entry["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
        with self.assertRaisesRegex(r.Invalid, "receipt_page_hash"):
            self.evaluate(data, source=source, adapter="statuspage")

    def test_receipt_cli_exit_precedence(self):
        # Generate fresh synthetic capture times for the real CLI clock.
        data = self.example()
        now = datetime.now(timezone.utc)
        stamp = now.isoformat()
        future = (now + timedelta(hours=1)).isoformat()
        tickets = self.temporary_file(".csv")
        rows = ["demo,1,T1,open,shift," + future, "demo,2,T2,closed,,"]
        tickets.write_bytes(("\n".join([",".join(r.COLUMNS), *rows, ""])).encode())
        data["tickets"]["sha256"] = hashlib.sha256(tickets.read_bytes()).hexdigest()
        canonical = "".join(row.replace(",", "\t") + "\n" for row in rows)
        data["tickets"]["pages"][0]["rows_sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
        for side in ("events", "tickets"):
            data[side]["extracted_at"] = stamp
            for page in data[side]["pages"]:
                page["captured_at"] = stamp
        argv = [sys.executable, "check_shift.py", str(self.options["source"]), "--adapter", "zabbix",
                "--scope", "demo", "--observed", stamp, "--register", str(tickets), "--ticket-time", stamp,
                "--receipt", str(self.path), "--event-source", "monitor.gen1", "--ticket-source",
                "register.gen1", "--filter-id", "handoff.v1", "--limit", "0"]
        for missing_owner in (False, True):
            if missing_owner:
                tickets.write_bytes(tickets.read_bytes().replace(b",shift,", b",,"))
                data["tickets"]["sha256"] = hashlib.sha256(tickets.read_bytes()).hexdigest()
                page_bytes = canonical.replace("\tshift\t", "\t\t").encode()
                data["tickets"]["pages"][0]["rows_sha256"] = hashlib.sha256(page_bytes).hexdigest()
            for status, rc in (("complete", int(missing_owner)), ("partial", 3), ("unknown", 3), ("invalid", 2)):
                with self.subTest(missing_owner=missing_owner, status=status):
                    data["tickets"]["completeness"] = status
                    self.path.write_text(json.dumps(data))
                    result = subprocess.run(argv, capture_output=True, timeout=8)
                    self.assertEqual(result.returncode, rc, result.stderr)
                    if rc == 2:
                        self.assertEqual(result.stdout, b"")
                    else:
                        report = json.loads(result.stdout)
                        self.assertEqual(report["comparison"]["reasons"], {"missing_owner": 1} if missing_owner else {})
                        self.assertEqual(report["handoff"], "operator_review_required")


if __name__ == '__main__':
    unittest.main()
