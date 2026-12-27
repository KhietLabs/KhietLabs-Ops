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


def read_bytes(path):
    if isinstance(path, bytes):
        check(0 < len(path) <= MAX_BYTES and b"\0" not in path, "file_size")
        return path
    p = Path(path)
    check(p.is_file() and not p.is_symlink() and stat.S_ISREG(p.stat().st_mode), "file_type")
    with p.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    check(0 < len(data) <= MAX_BYTES, "file_size")
    check(b"\0" not in data, "nul_byte")
    return data


def read(path):
    data=read_bytes(path)
    return data.decode("utf-8-sig"), hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    obj = dict(pairs)
    check(len(pairs) == len(obj), "duplicate_json_key")
    return obj


def invalid_constant(_):
    raise Invalid("non_finite_number")


def parse_json(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=invalid_constant)


