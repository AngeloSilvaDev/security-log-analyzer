# ADR-0004: Cold Storage - S3 + Parquet + Apache Iceberg

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

Need long-term retention (1-7 years) for compliance and forensic investigation at minimal cost, with:
- Lowest possible storage cost ($/TB/month)
- Schema evolution support
- Time travel / point-in-time queries
- ACID guarantees
- Queryable by multiple engines (Trino, Athena, ClickHouse, Spark)

## Decision

Store raw and normalized logs in cloud object storage (S3/GCS/Azure Blob) as Parquet files managed by Apache Iceberg table format.

## Alternatives Considered

### Alternative 1: Elasticsearch Frozen Tier + Searchable Snapshots
- **Pros**: Same platform, unified query
- **Cons**: ~$0.025/GB/month (vs $0.023 for S3 Standard, $0.004 for Glacier), limited retention
- **Why not**: 10x cost difference at scale

### Alternative 2: ClickHouse with S3 Disk (Tiered Storage)
- **Pros**: Single engine, native ClickHouse
- **Cons**: No schema evolution, no time travel, proprietary format, vendor lock-in
- **Why not**: Iceberg provides better long-term guarantees

### Alternative 3: Raw Parquet without Table Format
- **Pros**: Simplest, lowest overhead
- **Cons**: No schema evolution, no ACID, no time travel, partition management manual
- **Why not**: Operational risk too high for compliance data

## Consequences

### Positive
- Lowest cost: S3 Standard $0.023/GB, Glacier Instant $0.004/GB, Deep Archive $0.00099/GB
- Apache Iceberg: schema evolution, hidden partitioning, time travel, ACID, snapshot isolation
- Multi-engine: Trino, Athena, Spark, ClickHouse, Flink, Dremio can all query
- Compliance-ready: immutable snapshots, audit trail
- Vendor-neutral: open table format, portable across clouds

### Negative
- Higher query latency (seconds to minutes vs milliseconds)
- Requires query engine (Trino/Athena) for interactive queries
- Not suitable for real-time dashboards
- Compaction/maintenance jobs needed

### Risks
- **Risk**: Iceberg spec changes break compatibility
- **Mitigation**: Pin table format version; test upgrades; multiple engine support reduces risk
- **Risk**: Small file problem from streaming writes
- **Mitigation**: Use Flink/Iceberg streaming sink with automatic compaction; or batch writes from ClickHouse
