import hashlib
import io
import json
from contextlib import closing
from datetime import datetime, timedelta, timezone
import sqlite3
import unittest

from analyze import alerts, ingest, MAX_LINE_BYTES


def event(i, second, outcome="failure", source="2001:db8::1"):
    when = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=second)
    return (json.dumps(dict(event_id=str(i), timestamp=when.isoformat(), source=source,
                            outcome=outcome)) + "\n").encode()


class DetectionTests(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(closing(sqlite3.connect(":memory:")))

    def load(self, lines):
        return ingest(io.BytesIO(b"".join(lines)), self.db)

    def test_unsorted_inclusive_window_and_replay(self):
        lines = [event(i, i * 15) for i in range(5)]
        self.load(reversed(lines))
        self.assertEqual(self.load(lines)["exact_replays"], 5)
        result, = alerts(self.db)
        self.assertEqual(result["evidence"], [hashlib.sha256(raw).hexdigest() for raw in lines])

    def test_two_distinct_bursts_only(self):
        self.load(event(i, i if i < 10 else i + 120) for i in range(15))
        self.assertEqual(len(list(alerts(self.db))), 2)

    def test_time_source_and_success_boundaries(self):
        self.load([event(1, 0), event(2, 61), event(3, 62, "success"),
                   event(4, 63), event(5, 64, source="192.0.2.1")])
        self.assertEqual(list(alerts(self.db, 2)), [])

    def test_distinct_ids_at_same_time(self):
        self.load([event(1, 0), event(2, 0)])
        self.assertEqual(len(list(alerts(self.db, 2))), 1)

    def test_conflict_rolls_back_entire_batch(self):
        self.load([event(1, 0)])
        with self.assertRaisesRegex(ValueError, "identity at line 2"):
            self.load([event(2, 0), event(1, 1)])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM events").fetchone(), (1,))

    def test_invalid_records(self):
        for bad in (b"x" * (MAX_LINE_BYTES + 1), b'{"source":"x","source":"y"}',
                    b"[]", b"[" * 2000, event(1, 0, source="fe80::1%eth0"), event("", 0)):
            with self.subTest(size=len(bad)), self.assertRaisesRegex(ValueError, "line 1"):
                self.load([bad])

    def test_existing_schema_upgrade(self):
        self.db.execute("CREATE TABLE events(digest TEXT PRIMARY KEY, timestamp TEXT, source TEXT, outcome TEXT)")
        self.db.execute("INSERT INTO events VALUES ('old','2026-01-01T00:00:00+00:00','2001:db8::1','failure')")
        self.load([event(1, 30)])
        result, = alerts(self.db, 2)
        self.assertEqual(result["evidence"][0], "old")

    def test_invalid_limits(self):
        for args in ((1, 5), (1001, 5), (2, 0), (2, 86401)):
            with self.assertRaises(ValueError):
                list(alerts(self.db, *args))


class CLITests(unittest.TestCase):
    def test_restart_and_failures(self):
        from contextlib import redirect_stderr, redirect_stdout
        from io import StringIO
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from analyze import main

        with TemporaryDirectory() as folder:
            source = Path(folder) / "input"
            database = Path(folder) / "logs.db"
            source.write_bytes(b"".join(event(i, i) for i in range(5)))
            args = ["analyze.py", str(source), str(database), "--alerts"]
            for count in (5, 0):
                with patch("sys.argv", args), redirect_stdout(StringIO()) as result:
                    main()
                summary, alert = map(json.loads, result.getvalue().splitlines())
                self.assertEqual(summary["inserted"], count)
                self.assertEqual(alert["classification"], "review")
            source.write_bytes(event(7, 9, outcome="bad"))
            for extra, status in (([], 1), (["--window", "0"], 2)):
                with patch("sys.argv", args + extra), redirect_stderr(StringIO()):
                    with self.assertRaises(SystemExit) as raised:
                        main()
                self.assertEqual(raised.exception.code, status)
