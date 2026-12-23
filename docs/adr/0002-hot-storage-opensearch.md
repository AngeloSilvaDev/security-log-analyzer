# ADR-0002: Hot Storage - OpenSearch over Elasticsearch

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

Need a real-time search and analytics engine for recent logs (7-30 day retention) supporting:
- Full-text search across normalized log fields
- Real-time dashboards and visualizations
- High-write throughput (millions of events/second)
- Multi-tenancy with data isolation
- Integration with existing Elasticsearch-compatible tooling

## Decision

Use OpenSearch (AWS OpenSearch Service or self-managed via OpenSearch Operator) as the hot storage tier.

## Alternatives Considered

### Alternative 1: Elasticsearch (Elastic Cloud or self-managed)
- **Pros**: Feature parity, mature, largest ecosystem
- **Cons**: SSPL license (not OSI-approved), Elastic's history of license changes, less community governance
- **Why not**: Licensing risk; OpenSearch is API-compatible fork with Apache 2.0 license

### Alternative 2: Quickwit
- **Pros**: Cloud-native, object storage native, cheaper, stateless
- **Cons**: Less mature for real-time search, smaller ecosystem, limited visualization integration
- **Why not**: Not yet production-ready for our real-time dashboard requirements

### Alternative 3: ClickHouse only
- **Pros**: Single storage engine, excellent analytics
- **Cons**: Weak full-text search (no inverted index), no native visualization (Grafana only)
- **Why not**: Full-text search is critical for security investigations

## Consequences

### Positive
- Apache 2.0 license - no vendor lock-in risk
- API-compatible with Elasticsearch 7.x - existing clients/tools work
- AWS OpenSearch Service provides managed option
- OpenSearch Dashboards included for visualization
- Active community governance (Linux Foundation)

### Negative
- Slightly behind Elasticsearch in some advanced features (e.g., ML, SQL enhancements)
- Fewer third-party integrations vs Elasticsearch
- Self-managed operations still complex

### Risks
- **Risk**: Feature gap with Elasticsearch widens over time
- **Mitigation**: Contribute upstream; maintain compatibility layer; evaluate Quickwit for cold tier
