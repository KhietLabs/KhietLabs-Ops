"""Issue and cryptographically verify an offline Ed25519 organization grant (Gumroad USD / Enterprise B2B)."""
from __future__ import annotations
import argparse, datetime, json, secrets, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from host13 import issuer
from shiftops import business, publisher


def mint_grant(customer: str, team: str, seats: int, days: int, edition: str = "business") -> dict:
    key = issuer()
    if bytes(key.verify_key).hex() != publisher.PUBLIC:
        raise RuntimeError("Local issuer key does not match shiftops.publisher.PUBLIC")
    # Day 1 is today UTC; expires at end of day `days` (inclusive -> today + days - 1)
    today_utc = datetime.datetime.now(datetime.timezone.utc).date()
    expires = (today_utc + datetime.timedelta(days=days - 1)).isoformat() if days > 0 else None
    payload = {
        "customer": customer.strip(),
        "team": team.strip().lower(),
        "edition": edition,
        "seats": int(seats),
        "expires": expires,
        "serial": secrets.token_hex(16),
    }
    business.validate(payload)
    sig = key.sign(business.canonical(payload)).signature.hex()
    return {"grant": payload, "signature": sig}


def main():
    ap = argparse.ArgumentParser(description="Mint signed Ed25519 KhietLabs Ops grant.json for Gumroad / B2B orders")
    ap.add_argument("--customer", required=True, help="Organization name (1..80 printable chars)")
    ap.add_argument("--team", required=True, help="Lowercase slug [a-z0-9][-a-z0-9]{1,39}, e.g. acme-soc")
    ap.add_argument("--plan", choices=["starter", "team", "business", "custom"], default="team")
    ap.add_argument("--seats", type=int, default=None, help="Override seat count (starter=3, team=5, business=25)")
    ap.add_argument("--days", type=int, default=365, help="Validity in UTC calendar days (default 365; 0 = perpetual)")
    ap.add_argument("--out", required=True, help="Output grant JSON file path")
    args = ap.parse_args()

    plan_seats = {"starter": 3, "team": 5, "business": 25}
    seats = args.seats if args.seats is not None else plan_seats.get(args.plan, 5)
    signed = mint_grant(args.customer, args.team, seats, args.days)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(signed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    verified = business.entitlement(out_path)
    print(f"OK | Verified Ed25519 grant written to: {out_path}")
    print(f"   Customer : {verified['customer']}")
    print(f"   Team ID  : {verified['team']}")
    print(f"   Seats    : {verified['seats']}")
    print(f"   Expires  : {verified['expires']}")
    print(f"   Serial   : {verified['serial']}")


if __name__ == "__main__":
    main()
