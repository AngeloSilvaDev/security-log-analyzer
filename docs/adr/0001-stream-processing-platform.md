# ADR-0001: Stream Processing Platform - Apache Kafka

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

The security log analyzer requires a reliable, scalable, and replayable message transport backbone for:
- Ingesting logs from multiple sources (syslog, files, cloud APIs) at high throughput
- Connecting pipeline stages (parsing → enrichment → detection → storage)
- Providing replay capability for backfilling, reprocessing, and debugging
- Supporting multi-tenancy with isolation
- Handling backpressure during traffic spikes

## Decision

Use Apache Kafka (or Kafka-compatible alternatives like Redpanda) as the primary message backbone for all inter-component communication.

## Alternatives Considered

### Alternative 1: Apache Pulsar
- **Pros**: Built-in multi-tenancy, geo-replication, tiered storage, no separate ZooKeeper
- **Cons**: More complex operations, smaller ecosystem, fewer managed offerings
- **Why not**: Team has stronger Kafka expertise; ecosystem maturity favors Kafka

### Alternative 2: Redis Streams
- **Pros**: Simpler operations, low latency, built into Redis
- **Cons**: No log compaction, limited replay, not durable at scale, memory-bound
- **Why not**: Insufficient durability and replay guarantees for security logs

### Alternative 3: Cloud Pub/Sub (AWS Kinesis, GCP Pub/Sub)
- **Pros**: Fully managed, auto-scaling
- **Cons**: Vendor lock-in, cost at high throughput, limited replay (7 days max), no log compaction
- **Why not**: Avoid vendor lock-in; need longer replay for forensics

## Consequences

### Positive
- Mature ecosystem with extensive tooling (Kafka Connect, ksqlDB, Schema Registry)
- Exactly-once semantics for critical pipeline stages
- Log compaction for latest-state topics (e.g., asset enrichment)
- Massive community and hiring pool
- Multiple managed offerings (Confluent Cloud, AWS MSK, Redpanda Cloud, WarpStream)

### Negative
- Operational complexity (KRaft/ZooKeeper, partition management, rebalancing)
- Resource intensive (disk, memory, network)
- Requires expertise for tuning (fetch/produce batch sizes, compression, retention)

### Risks
- **Risk**: Kafka operational burden distracts from core product
- **Mitigation**: Use managed Kafka service; invest in platform team; standardize on Redpanda for simpler ops if self-managed
