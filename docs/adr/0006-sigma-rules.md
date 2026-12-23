# ADR-0006: Detection Rule Language - Sigma

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

Need a detection rule language that is:
- Portable across SIEM/platforms
- Expressive enough for security use cases
- Version control friendly (text-based)
- Community-supported with existing rule repositories
- Extensible for custom logic

## Decision

Use Sigma (YAML-based rule format) as the primary detection rule language with a custom backend compiler for our detection engine.

## Alternatives Considered

### Alternative 1: YARA / YARA-L
- **Pros**: Powerful pattern matching, used in malware analysis
- **Cons**: Designed for unstructured binary/file content, not structured logs; no standard field mapping
- **Why not**: Wrong abstraction for structured log events

### Alternative 2: Vendor Query Languages (KQL, SPL, Lucene/ES DSL, SQL)
- **Pros**: Native performance, full expressiveness
- **Cons**: Vendor lock-in, rules not portable, different syntax per platform
- **Why not**: Multi-platform requirement; Sigma compiles to all of these

### Alternative 3: Custom DSL
- **Pros**: Tailored to our needs
- **Cons**: High maintenance, no community rules, learning curve, no tooling
- **Why not**: Reinventing the wheel; Sigma has 3000+ community rules

## Consequences

### Positive
- **Portability**: Write once, deploy to OpenSearch, Splunk, Elastic, Sentinel, Chronicle, ClickHouse, etc.
- **Community**: SigmaHQ repository with 3000+ rules (MITRE ATT&CK mapped)
- **Tooling**: sigmac compiler, VS Code extension, CI/CD validation, rule testing framework
- **Version Control**: YAML diffs cleanly, reviewable in PRs
- **MITRE Integration**: Standard tags for tactic/technique mapping

### Negative
- **Expressiveness Limits**: No complex correlations, stateful detection, or temporal logic in core Sigma
- **Backend Performance**: Compiled query quality varies by target
- **Extension Maintenance**: Custom pipelines/aggregations need backend-specific implementation

### Risks
- **Risk**: Sigma spec doesn't support needed detection pattern
- **Mitigation**: Use Sigma for atomic rules; implement complex correlations in native detection engine (Python/Rust) with Sigma as IOC/indicator layer
- **Risk**: sigmac compiler bugs or missing backend support
- **Mitigation**: Contribute fixes upstream; maintain fork if needed; test rules in CI
