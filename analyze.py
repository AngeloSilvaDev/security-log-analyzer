"""Offline reference implementation for replaying normalized authentication events."""
import argparse
import hashlib
import ipaddress
import json
import sqlite3
from collections import deque
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path


MAX_LINE_BYTES = 65536


def unique_fields(pairs):
    event = dict(pairs)
    if len(event) != len(pairs):
        raise ValueError("Duplicate field")
    return event


def ingest(stream, db):
    """Atomically ingest one JSONL stream and return committed event counts."""
    inserted = 0
    duplicates = 0
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS events (digest TEXT PRIMARY KEY, "
                   "timestamp TEXT NOT NULL, source TEXT NOT NULL, outcome TEXT NOT NULL)")
        db.execute("CREATE INDEX IF NOT EXISTS events_by_source ON events(source, timestamp, outcome, digest)")
        db.execute("CREATE TABLE IF NOT EXISTS event_ids (id_hash TEXT PRIMARY KEY, "
                   "digest TEXT NOT NULL REFERENCES events(digest))")
        lines = iter(lambda: stream.readline(MAX_LINE_BYTES + 1), b"")
        for number, raw in enumerate(lines, 1):
            try:
                if len(raw) > MAX_LINE_BYTES:
                    raise ValueError
                event = json.loads(raw, object_pairs_hook=unique_fields)
                if not isinstance(event, dict) or not isinstance(event.get("source"), str):
                    raise ValueError
                if "event_id" in event:
                    identity = event["event_id"]
                    if not isinstance(identity, str) or not 1 <= len(identity.strip()) <= 128:
                        raise ValueError
                    identity_hash = hashlib.sha256(identity.encode()).hexdigest()
                ts = datetime.fromisoformat(event["timestamp"])
                if ts.utcoffset() is None:
                    raise ValueError
                timestamp = ts.astimezone(timezone.utc).isoformat()
                source = str(ipaddress.ip_address(str(event["source"])))
                outcome = event["outcome"]
                if "%" in source or outcome not in ("success", "failure"):
                    raise ValueError
            except (ValueError, KeyError, TypeError, OverflowError, RecursionError) as error:
                raise ValueError(f"Invalid authentication event at line {number}") from error
            digest = hashlib.sha256(raw).hexdigest()
            row = db.execute("INSERT INTO events VALUES (?, ?, ?, ?) ON CONFLICT(digest) DO NOTHING",
                             (digest, timestamp, source, outcome))
            if "event_id" in event:
                db.execute("INSERT INTO event_ids VALUES (?, ?) ON CONFLICT(id_hash) DO NOTHING",
                           (identity_hash, digest))
                known = db.execute("SELECT digest FROM event_ids WHERE id_hash = ?", (identity_hash,)).fetchone()
                if known[0] != digest:
                    raise ValueError(f"Conflicting event identity at line {number}")
            inserted += row.rowcount
            duplicates += 1 - row.rowcount
    return {"inserted": inserted, "exact_replays": duplicates}


def alerts(db, threshold=5, window_seconds=60):
    """Emit one review signal per uninterrupted burst with bounded evidence."""
    if not 2 <= threshold <= 1000 or not 1 <= window_seconds <= 86400:
        raise ValueError("Invalid threshold or window")
    window = timedelta(seconds=window_seconds)
    failures = deque(maxlen=threshold)
    previous = None
    active = False
    rows = db.execute("SELECT source, timestamp, outcome, digest FROM events "
                      "ORDER BY source, timestamp, outcome, digest")
    for source, timestamp, outcome, digest in rows:
        if source != previous or outcome == "success":
            failures.clear()
            active = False
        previous = source
        if outcome == "success":
            continue
        moment = datetime.fromisoformat(timestamp)
        while failures and moment - failures[0][0] > window:
            failures.popleft()
        if len(failures) < threshold - 1:
            active = False
        failures.append((moment, digest))
        if len(failures) == threshold and not active:
            active = True
            yield {"rule": "auth.failure_burst.v1", "source": source, "at": timestamp,
                   "threshold": threshold, "window_seconds": window_seconds,
                   "classification": "review", "evidence": [item[1] for item in failures]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("database", type=Path)
    parser.add_argument("--alerts", action="store_true", help="Emit JSONL findings across stored events")
    parser.add_argument("--threshold", type=int, default=5)
    parser.add_argument("--window", type=int, default=60, help="Window in seconds")
    args = parser.parse_args()
    if not 2 <= args.threshold <= 1000 or not 1 <= args.window <= 86400:
        parser.error("Threshold must be 2–1000 and window must be 1–86400 seconds")
    try:
        with args.input.open("rb") as stream, closing(sqlite3.connect(args.database)) as db:
            print(json.dumps(ingest(stream, db)))
            if args.alerts:
                for finding in alerts(db, args.threshold, args.window):
                    print(json.dumps(finding))
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
