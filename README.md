# Security Log Analyzer

[![Tests](https://github.com/PROLX368/security-log-analyzer/actions/workflows/tests.yml/badge.svg)](https://github.com/PROLX368/security-log-analyzer/actions/workflows/tests.yml)

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)

An offline reference CLI for the ingestion stage of the [architecture study](ARCHITECTURE.md). Python 3.11 or later and its SQLite standard library are sufficient.

Store one authentication event per line in events.jsonl.

    {"timestamp":"2026-01-01T12:00:00Z","source":"192.0.2.8","outcome":"failure"}

Run from the project directory.

    python3 analyze.py events.jsonl events.sqlite
    python3 -m unittest discover -v

Each record passes schema checks for a timezone-aware timestamp, a source IP and a success or failure outcome. A transaction stores normalized UTC timestamps and the SHA-256 digest of each original line. Replaying identical bytes, including the line ending, increments the replay counter. Identical legitimate observations also collapse, so the table alone cannot establish incident frequency. A malformed line rolls back the current batch. Keep source files for forensic review. Protect the working directory using OS permissions.

The distributed services, detection engine and tenant isolation described in the ADRs are design proposals.

## Authentication burst review

    python3 analyze.py events.jsonl events.sqlite --alerts --threshold 5 --window 60

```mermaid
flowchart LR
  JSONL --> Validation --> SQLite
  SQLite --> Window --> Evidence
```

Each line may contain a stable, globally unique string event_id up to 128 characters. Use unique IDs to distinguish legitimate identical observations. Reusing an ID with different bytes rejects the whole import. Existing databases retain their original events. New batches accept at most 65,536 bytes per line, including the newline. A duplicate field, scoped IPv6 address or missing timezone rejects the batch.

The first output line contains import counts. With --alerts, subsequent lines are review signals over **all stored events**, ordered by source and time. A signal contains the source, UTC time, rule version, threshold, window and SHA-256 values of the contributing lines. Re-running the command repeats historical findings. A signal warrants review and does not establish compromise.

The default rule uses an inclusive 60-second window for five failed authentication events per source. A success clears that source’s window. Failures sort before successes at the same instant. The detector emits another signal when the count falls below threshold and crosses it again. Permitted thresholds range from 2 to 1,000 and windows from 1 to 86,400 seconds. Shared IPs, automated retries and slow activity require separate interpretation.

To run the included synthetic example suite, execute `python3 benchmark.py` from the checkout.

## Installation and tests

From the checkout, run `python3 -m unittest discover -v`. Python 3.11+ includes all runtime dependencies. The GitHub Actions workflow runs the offline suite on Python 3.11 and 3.14.

## Security and limitations

Use a private directory for input, SQLite databases and derived alerts. The digest supports comparison with retained original records. Shared IP addresses and slow or distributed activity can affect threshold-based results. This CLI has no web interface.


## Version

0.1.0

## Local verification

11 tests passed, including rollback, replay and detection window checks. Results were recorded on Python 3.14 with disposable data and network isolation.

## Author

Angelo Lucas · [PROLX368](https://github.com/PROLX368)
