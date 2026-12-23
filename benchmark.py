"""Reproducible offline checks for the review rule and index overhead."""
import io
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from statistics import median
from time import perf_counter

from analyze import alerts, ingest


def stream(seconds, success=None, sources=1):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    data = io.BytesIO()
    for index, offset in enumerate(seconds):
        item = {
            "event_id": str(index),
            "timestamp": (start + timedelta(seconds=offset)).isoformat(),
            "source": f"192.0.2.{1 + index % sources}",
            "outcome": "success" if index == success else "failure",
        }
        data.write(json.dumps(item).encode() + b"\n")
    data.seek(0)
    return data


def measure():
    # Labels represent operator intent, independent of rule output.
    cases = [
        ("rapid unauthorized attempts", True, stream([1, 4, 9, 13, 17])),
        ("expired service account password", False, stream(range(8))),
        ("legitimate typing errors", False, stream([0, 10, 12], success=2)),
        ("sparse unauthorized attempts", True, stream(range(0, 600, 80))),
        ("out-of-order burst", True, stream([40, 5, 20, 12, 3])),
        ("independent isolated errors", False, stream(range(6), sources=6)),
        ("distributed unauthorized attempts", True, stream(range(10), sources=5)),
        ("success between retries", False, stream(range(7), success=3)),
    ]
    outcomes = {}
    for label, expected, rows in cases:
        with closing(sqlite3.connect(":memory:")) as db:
            ingest(rows, db)
            observed = bool(list(alerts(db)))
            outcomes[label] = ("T" if observed == expected else "F") + ("P" if observed else "N")
    counts = {key: list(outcomes.values()).count(key) for key in ("TP", "FP", "TN", "FN")}
    tp, fp, fn = counts["TP"], counts["FP"], counts["FN"]
    result = {"cases": outcomes, "counts": counts, "precision": tp / (tp + fp),
              "recall": tp / (tp + fn), "f1": 2 * tp / (2 * tp + fp + fn)}
    with closing(sqlite3.connect(":memory:")) as db:
        ingest(stream(range(20000), sources=70), db)
        for name in ("indexed", "unindexed"):
            if name == "unindexed":
                db.execute("DROP INDEX events_by_source")
            samples = []
            for _ in range(5):
                start = perf_counter()
                findings = list(alerts(db))
                if findings:
                    raise RuntimeError("Unexpected finding on sparse timing workload")
                samples.append(perf_counter() - start)
            result[name + "_seconds"] = median(samples)
    return result


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
