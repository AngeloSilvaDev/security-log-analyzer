import io
import sqlite3
import unittest
from contextlib import closing

from analyze import ingest


class IngestTests(unittest.TestCase):
    event = b'{"timestamp":"2026-01-01T01:00:00+01:00","source":"192.0.2.1","outcome":"failure"}\n'

    def test_replay_and_normalization(self):
        with closing(sqlite3.connect(":memory:")) as db:
            result = ingest(io.BytesIO(self.event * 2), db)
            self.assertEqual(result, {"inserted": 1, "exact_replays": 1})
            self.assertEqual(db.execute("SELECT timestamp FROM events").fetchone()[0],
                             "2026-01-01T00:00:00+00:00")

    def test_batch_rollback(self):
        with closing(sqlite3.connect(":memory:")) as db:
            with self.assertRaisesRegex(ValueError, "line 2"):
                ingest(io.BytesIO(self.event + b'{}'), db)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events").fetchone(), (0,))
