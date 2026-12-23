# ADR-0003: Warm/Analytical Storage - ClickHouse

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

Need a cost-effective analytical storage tier for historical logs (90 days - 1 year) supporting:
- Fast aggregations (count, sum, avg, quantiles) over billions of rows
- Time-series queries (trends, baselines, comparisons)
- Ad-hoc analytical queries by analysts
- SQL interface for familiarity
- Cost efficiency at scale (petabytes)

## Decision

Use ClickHouse as the warm storage tier with MergeTree family engines.

## Alternatives Considered

### Alternative 1: Elasticsearch/OpenSearch Frozen Tier + Searchable Snapshots
- **Pros**: Single platform, unified query interface
- **Cons**: 10-100x more expensive for analytical workloads, slower aggregations, limited retention
- **Why not**: Cost-prohibitive for year+ retention at our scale

### Alternative 2: Apache Druid
- **Pros**: Real-time ingestion, good for time-series, sub-second queries
- **Cons**: More complex architecture (historical, realtime, broker nodes), weaker ad-hoc query support, smaller community
- **Why not**: Over-engineered for our use case; ClickHouse simpler

### Alternative 3: TimescaleDB (PostgreSQL extension)
- **Pros**: PostgreSQL ecosystem, SQL, continuous aggregates
- **Cons**: Row-oriented (less compression), slower for wide analytical queries, limited horizontal scaling
- **Why not**: Performance and cost not competitive at petabyte scale

### Alternative 4: Apache Iceberg + Trino/StarRocks
- **Pros**: Open table format, schema evolution, time travel, multi-engine
- **Cons**: Adds query engine complexity, higher latency, operational overhead
- **Why not**: Better suited for cold tier; ClickHouse superior for warm interactive analytics

## Consequences

### Positive
- 10-100x compression vs row stores (columnar + codec)
- Blazing fast aggregations via vectorized execution
- SQL interface - low learning curve
- MergeTree engines: ReplacingMergeTree (dedup), AggregatingMergeTree (pre-agg), CollapsingMergeTree (updates)
- Materialized views for real-time pre-aggregation
- Cost-effective: runs on commodity hardware/object storage

### Negative
- No full-text search (use OpenSearch for that)
- No UPDATE/DELETE (use ReplacingMergeTree or Mutations - async, expensive)
- Eventual consistency for inserts (merges happen in background)
- Requires careful partition/ordering key design
- No native JOIN optimization (denormalize or use dictionary joins)

### Risks
- **Risk**: Schema changes require table rebuilds
- **Mitigation**: Use Iceberg table format on S3 for schema evolution; ClickHouse supports ALTER MODIFY COLUMN for some changes
- **Risk**: Data loss if merge not configured properly
- **Mitigation**: Use ReplicatedMergeTree with quorum writes; test disaster recovery
