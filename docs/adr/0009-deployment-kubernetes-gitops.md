# ADR-0009: Deployment - Kubernetes with GitOps

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

Need deployment model supporting:
- Horizontal scaling for variable log volumes
- Self-healing and resilience
- Multi-environment (dev, staging, prod)
- Progressive delivery (canary, blue-green)
- Audit trail of changes
- Disaster recovery

## Decision

Deploy on Kubernetes (managed: EKS/GKE/AKS) with GitOps via ArgoCD.

## Alternatives Considered

### Alternative 1: VMs + Ansible/Terraform
- **Pros**: Simpler mental model, no K8s expertise needed
- **Cons**: No auto-scaling, manual failover, slower deploys, no self-healing, drift
- **Why not**: Doesn't meet scalability/resilience requirements

### Alternative 2: Serverless (Lambda, Cloud Run, Fargate)
- **Pros**: No infrastructure management, pay-per-use
- **Cons**: Cold starts, cost at sustained high throughput, 15-min timeout, limited customization, vendor lock-in
- **Why not**: Cost-prohibitive at our scale; latency requirements

### Alternative 3: Nomad + Consul
- **Pros**: Simpler than K8s, HashiCorp ecosystem
- **Cons**: Smaller ecosystem, less tooling, fewer managed offerings
- **Why not**: K8s is industry standard; hiring/training easier

## Consequences

### Positive
- **Auto-scaling**: HPA/VPA/KEDA for event-driven scaling
- **Self-healing**: Restart on crash, reschedule on node failure
- **Progressive Delivery**: Argo Rollouts / Flagger for canary/blue-green
- **GitOps**: ArgoCD - declarative, auditable, drift detection, rollback
- **Ecosystem**: Operators for Kafka, OpenSearch, ClickHouse, Redis, PostgreSQL
- **Portability**: Run anywhere (cloud, on-prem, edge)

### Negative
- **Complexity**: Steep learning curve, many moving parts
- **Operational Burden**: Requires platform team or managed services
- **Cost**: Control plane + worker nodes baseline cost

### Risks
- **Risk**: K8s expertise gap
- **Mitigation**: Use managed K8s (EKS/GKE/AKS); platform team; standardized Helm charts; training
- **Risk**: Cluster-wide failure
- **Mitigation**: Multi-AZ deployment; separate clusters per region; DR runbooks
