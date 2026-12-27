# KhietLabs Ops | Shift Review

Local shift handover for a single operator on Windows. Review export coverage, compare alerts with tickets, record who will act next, and print a bilingual shift report. Bundled NOC and SOC exercises are synthetic. No network collection, SIEM connector, cloud account or update service is required.

## Run on Windows x64

Extract the entire portable zip to a writable folder. Double-click **Shift Review.cmd**. It starts a local server on a free IPv4 loopback port and opens the default browser. Keep the console open. Stop this instance with Ctrl+C in that console. Reuse the same extracted folder for the next shift. See [Vietnamese guide](docs/HUONG_DAN.md).

- Choose a demo in the shift selector. Use Ctrl+K to find an ID, ticket or owner. Use arrows, Enter and Escape to navigate.
- Compare source states, notice and technical deadlines in ICT (UTC+7). The two lanes share ordered timestamps. Spacing is categorical.
- Save a disposition, owner code, next check and note. Opening the incoming copy locks the outgoing one. The receiver can acknowledge only after required evidence and decisions are present. This is a local record, with no identity verification or ticket write-back.
- The default report replaces IDs and owners with aliases and omits notes. Private export is opt-in. Review even redacted files before sharing. Source codes and notes in the local UI and SQLite file are sensitive.
- The local database lives under `local/shifts.db` and is unencrypted. Protect access to the folder. Use synthetic or approved minimized inputs on a trusted workstation. Opening the app in a new port may reset browser preferences. Saved shifts are independent of those preferences.

## Independent CLI

Use Python 3.12 with the wheel installed, or replace `shift-review` with `python check_shift.py` from the project root. This example uses sample files from the source tree or the portable app. The CLI has no third-party runtime dependencies.

```powershell
$f = 'shiftops/fixtures'
$at = '2026-12-14T14:00:00Z'
shift-review "$f/events.json" --adapter zabbix --scope lab --observed $at --register "$f/tickets.csv" --ticket-time $at --receipt "$f/receipt.json" --event-source monitor.lab --ticket-source register.lab --filter-id handover.v1 --strict --replay-at $at --context "$f/journal.json"
```

Expected exit 1 with 11 flagged IDs. Remove `--context` to replay the two-source baseline. In a live review omit `--replay-at` and enter actual export times. Never restamp stale input.

**Migration**. Existing calls without `--strict` retain v1 advisory semantics including `--limit`. In particular v1 can return 0 without a receipt. New integrations should request strict JSON v2, also used by the UI. Read `coverage`, `coverage_reasons`, `unresolved`, `findings`, `unique_ids`, `reason_count` and `eligible_for_review`. The full strict report ignores v1 sampling. Handle invalid input (2, stderr) first, incomplete evidence (3, retain valid findings) next, findings (1) and then a covered scope with no findings (0). No code signs off a shift. Optional context rules only apply when evidence or requirements are supplied. A matched pair cannot prove that the source included all incidents.

## Engineering

Python 3.12, SQLite, FastAPI, React, TypeScript and Vite. Install `requirements.txt` in a private environment. Inside `ui` run `npm ci --ignore-scripts` then `npm run build`. From the project root run `python -m shiftops.server`. For tests install `httpx`, build the UI and run `python -m unittest -v test_reconcile tests.test_p1`. The portable build contains its own runtime and fonts. The wheel targets the CLI only.

Each file is limited to 16 MiB and 50,000 data rows per source. Malformed IDs and ambiguous joins are rejected or flagged. Receipt checks compare bytes, scope, timestamps and declared pages. Exporter authority, upstream permissions and missing history require independent verification. The SOC example uses a synthetic incident envelope. One transfer per snapshot is supported. This build is for demonstration and evaluation.

Historical correction for the previous 10,000-event run. The median was **229.99 ms** (Vietnamese notation **229,99 ms**), recorded in `evidence/run-20261214.json` in the private historical archive. It used an earlier pipeline. Keep that result separate from current strict measurements. Historical evidence is excluded from distributions.

