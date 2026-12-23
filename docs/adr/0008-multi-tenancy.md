# ADR-0008: Multi-Tenancy - Logical Isolation with Shared Infrastructure

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

Platform must support multiple tenants (customers, business units, environments) with:
- Data isolation (no cross-tenant access)
- Resource isolation (noisy neighbor protection)
- Compliance requirements (some tenants need physical isolation)
- Cost efficiency (shared infrastructure for most tenants)
- Operational simplicity (single control plane)

## Decision

Implement **logical multi-tenancy** with shared infrastructure as default, **physical isolation** opt-in for compliance tenants.

### Implementation by Layer

| Layer | Logical Isolation | Physical Isolation (Opt-in) |
|-------|-------------------|----------------------------|
| **Kafka** | Topic per tenant (`logs-{tenant}`) | Dedicated cluster |
| **OpenSearch** | Index per tenant + document-level security | Dedicated cluster/domain |
| **ClickHouse** | Database per tenant + row policies | Dedicated cluster |
| **Cold Storage** | Prefix per tenant (`s3://bucket/tenant={id}/`) | Dedicated bucket/account |
| **API** | JWT with `tenant_id` claim, enforced at gateway | Dedicated API deployment |
| **Compute** | K8s namespaces + ResourceQuota + PriorityClass | Dedicated node pools |

## Alternatives Considered

### Alternative 1: Separate Clusters Per Tenant
- **Pros**: Maximum isolation, no noisy neighbor, custom config per tenant
- **Cons**: Operational explosion (N clusters), cost inefficiency, slow onboarding
- **Why not**: Only for highest compliance tier

### Alternative 2: Single Shared Everything (No Tenant Field)
- **Pros**: Simplest
- **Cons**: No isolation, compliance violation, security risk
- **Why not**: Unacceptable for security product

## Consequences

### Positive
- **Cost Effective**: Shared infrastructure for 90%+ of tenants
- **Operational Simplicity**: Single control plane, unified upgrades
- **Scalable Onboarding**: New tenant = config change, not infrastructure
- **Compliance Ready**: Physical isolation path exists for regulated tenants

### Negative
- **Complexity**: Every layer must enforce tenant context
- **Noisy Neighbor Risk**: Shared resources need quotas/monitoring
- **Debugging**: Cross-tenant issues harder to isolate

### Risks
- **Risk**: Tenant context leakage (bug exposes data)
- **Mitigation**: Defense in depth - enforce at gateway, service, storage; automated tests; audit logs
- **Risk**: Resource exhaustion by one tenant affects others
- **Mitigation**: K8s ResourceQuota, Kafka quotas, OpenSearch index limits, PriorityClass for critical tenants
