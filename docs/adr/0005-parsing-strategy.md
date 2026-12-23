# ADR-0005: Parsing Strategy - Schema Registry + ECS/OCSF Normalization

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

Ingest logs from heterogeneous sources with diverse formats:
- CEF (Common Event Format) - ArcSight, firewalls
- LEEF (Log Event Extended Format) - IBM QRadar
- JSON - Cloud APIs, modern applications
- Syslog RFC5424 / RFC3164 - Network devices, Unix systems
- Windows Event Logs (EVTX) - Windows hosts
- Custom formats - Proprietary applications

Need consistent, queryable field names across all sources for detection, search, and analytics.

## Decision

1. **Auto-detection**: Regex-based + ML classifier to identify format
2. **Schema Registry**: Store parsing schemas as Avro/Protobuf with versioning (Confluent Schema Registry or Apicurio)
3. **Format-specific Parsers**: Dedicated parser per format using schema
4. **Normalization**: Map to ECS (Elastic Common Schema) as primary, OCSF (Open Cybersecurity Schema Framework) as secondary target

## Alternatives Considered

### Alternative 1: Logstash/Vector/Fluent Bit Only
- **Pros**: Mature parsers, built-in normalization
- **Cons**: Limited schema management, no versioning, Ruby/Java/Go plugins harder to extend, no ML detection
- **Why not**: Use as ingest agents only; core parsing in our pipeline for control

### Alternative 2: Single Regex Parser with Massive Config
- **Pros**: Single code path
- **Cons**: Brittle, unmaintainable, performance degrades with rule count
- **Why not**: Doesn't scale to dozens of formats

### Alternative 3: Custom Format Per Source (No Normalization)
- **Pros**: Preserves all source fields
- **Cons**: Impossible to query across sources, detection rules per format, analyst cognitive load
- **Why not**: Defeats purpose of centralized analyzer

## Consequences

### Positive
- Consistent field names: `source.ip`, `destination.port`, `user.name`, `event.action` across ALL sources
- Schema evolution: backward/forward compatibility via Schema Registry
- Vendor-neutral: ECS/OCSF are industry standards
- Extensible: Add new format = new parser + mapping, no pipeline changes
- Preserves raw: Original event stored for forensics

### Negative
- Mapping complexity: Some source fields don't map cleanly
- Information loss: Source-specific fields may be dropped
- Maintenance: Mappings must be updated when ECS/OCSF versions change

### Risks
- **Risk**: ECS/OCSF divergence or abandonment
- **Mitigation**: Both are actively maintained (Elastic + community); abstract mapping layer allows switching
- **Risk**: Parser performance bottleneck
- **Mitigation**: Rust parsers for hot paths; async pipeline; benchmark continuously
