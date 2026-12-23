# Security Log Analyzer - Architecture Design

## 1. Architecture Diagram (Structured Textual Description)

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                    SECURITY LOG ANALYZER ARCHITECTURE                            │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   SYSLOG     │  │    FILES     │  │  CLOUD APIs  │  │  WINDOWS     │  │   OTHER      │     │
│  │  (RFC5424)   │  │  (JSON,CSV)  │  │ (AWS/GCP/AZ) │  │  EVENT LOGS  │  │  SOURCES     │     │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘     │
│         │                 │                 │                 │                 │              │
│         └─────────────────┼─────────────────┼─────────────────┼─────────────────┘              │
│                           ▼                 ▼                 ▼                                 │
│              ┌─────────────────────────────────────────────────────────────────┐                │
│              │                    INGESTION LAYER                               │                │
│              │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │                │
│              │  │  Protocol   │  │  Transport  │  │   Buffer    │               │                │
│              │  │  Adapters   │  │  (Kafka/    │  │  (Redis/    │               │                │
│              │  │  (Syslog,   │  │   Pulsar)   │  │   Kafka)    │               │                │
│              │  │   HTTP,     │  │             │  │             │               │                │
│              │  │   File)     │  │             │  │             │               │                │
│              │  └─────────────┘  └─────────────┘  └─────────────┘               │                │
│              └─────────────────────────────────────────────────────────────────┘                │
│                                         │                                                         │
│                                         ▼                                                         │
│              ┌─────────────────────────────────────────────────────────────────┐                │
│              │                    PARSING & NORMALIZATION LAYER                │                │
│              │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │                │
│              │  │  Format     │  │  Schema     │  │  ECS/OCSF   │               │                │
│              │  │  Detectors  │  │  Registry   │  │  Mapper     │               │                │
│              │  │  (CEF,LEEF, │  │  (Avro/     │  │             │               │                │
│              │  │   JSON,     │  │   Protobuf) │  │             │               │                │
│              │  │   Syslog,   │  │             │  │             │               │                │
│              │  │   WinLog)   │  │             │  │             │               │                │
│              │  └─────────────┘  └─────────────┘  └─────────────┘               │                │
│              └─────────────────────────────────────────────────────────────────┘                │
│                                         │                                                         │
│                    ┌────────────────────┼────────────────────┐                                   │
│                    ▼                    ▼                    ▼                                   │
│         ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐                          │
│         │  ENRICHMENT     │  │  THREAT         │  │  ML/ANOMALY     │                          │
│         │  PIPELINE       │  │  DETECTION      │  │  DETECTION      │                          │
│         │                 │  │  ENGINE         │  │  ENGINE         │                          │
│         │ ┌─────────────┐ │  │ ┌─────────────┐ │  │ ┌─────────────┐ │                          │
│         │ │ GeoIP       │ │  │ │ Sigma Rules │ │  │ │ Isolation   │ │                          │
│         │ │ ASN         │ │  │ │ YARA-Like   │ │  │ │ Forest      │ │                          │
│         │ │ Threat Intel│ │  │ │ MITRE       │ │  │ │ LSTM/       │ │                          │
│         │ │ (IOCs,      │ │  │ │ ATT&CK      │ │  │ │ Transformer │ │                          │
│         │ │  MITRE)     │ │  │ │ Mapper      │ │  │ │             │ │                          │
│         │ └─────────────┘ │  │ └─────────────┘ │  │ └─────────────┘ │                          │
│         └─────────────────┘  └─────────────────┘  └─────────────────┘                          │
│                    │                    │                    │                                   │
│                    └────────────────────┼────────────────────┘                                   │
│                                         ▼                                                         │
│              ┌─────────────────────────────────────────────────────────────────┐                │
│              │                    STORAGE & INDEXING LAYER                     │                │
│              │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │                │
│              │  │ Hot Storage │  │ Warm Storage│  │ Cold Storage│               │                │
│              │  │ (Elastic/   │  │ (ClickHouse)│  │ (S3/        │               │                │
│              │  │  OpenSearch)│  │             │  │  GCS/Blob)  │               │                │
│              │  └─────────────┘  └─────────────┘  └─────────────┘               │                │
│              └─────────────────────────────────────────────────────────────────┘                │
│                                         │                                                         │
│                    ┌────────────────────┼────────────────────┐                                   │
│                    ▼                    ▼                    ▼                                   │
│         ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐                          │
│         │  ALERTING &     │  │  API GATEWAY    │  │  OBSERVABILITY  │                          │
│         │  NOTIFICATION   │  │  (REST/gRPC/    │  │  (Metrics,      │                          │
│         │  (SOAR/SIEM)    │  │   GraphQL)      │  │   Traces, Logs) │                          │
│         │                 │  │                 │  │                 │                          │
│         │ ┌─────────────┐ │  │ ┌─────────────┐ │  │ ┌─────────────┐ │                          │
│         │ │ Webhooks    │ │  │ │ Query API   │ │  │ │ Prometheus  │ │                          │
│         │ │ Email       │ │  │ │ Search API  │ │  │ │ Grafana     │ │                          │
│         │ │ Slack/Teams │ │  │ │ Export API  │ │  │ │ Jaeger/     │ │                          │
│         │ │ PagerDuty   │ │  │ │ Multi-tenant│ │  │ │ Zipkin      │ │                          │
│         │ └─────────────┘ │  │ └─────────────┘ │  │ └─────────────┘ │                          │
│         └─────────────────┘  └─────────────────┘  └─────────────────┘                          │
│                                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Main Components/Modules with Responsibilities

### 2.1 Ingestion Layer

| Component | Responsibility | Technology |
|-----------|----------------|------------|
| **Protocol Adapters** | Handle protocol-specific ingestion (Syslog RFC5424, HTTP/HTTPS, File tailing, Cloud APIs) | Python asyncio, aiohttp, python-syslog-ng |
| **Transport Layer** | Reliable message transport with backpressure handling | Apache Kafka / Apache Pulsar |
| **Buffer Layer** | Absorb traffic spikes, provide replay capability | Redis Streams / Kafka (built-in) |
| **Multi-tenant Router** | Route logs to tenant-specific pipelines | Custom router with tenant context |

### 2.2 Parsing & Normalization Layer

| Component | Responsibility | Technology |
|-----------|----------------|------------|
| **Format Detectors** | Auto-detect log format (CEF, LEEF, JSON, Syslog RFC5424, Windows EVTX, custom) | Regex + ML classifier, custom parsers |
| **Schema Registry** | Manage parsing schemas, version evolution | Apache Avro / Protobuf with Schema Registry |
| **ECS/OCSF Mapper** | Normalize to Elastic Common Schema / Open Cybersecurity Schema Framework | Custom mapping engine, ECS/OCSF libraries |
| **Field Enrichment** | Add derived fields (timestamp parsing, geo enrichment prep) | Python processors |

### 2.3 Enrichment Pipeline

| Component | Responsibility | Technology |
|-----------|----------------|------------|
| **GeoIP/ASN Enricher** | Add geographic and network context | MaxMind GeoIP2, ipinfo.io, custom ASN DB |
| **Threat Intel Enricher** | Enrich with IOCs (IP, domain, hash, URL reputation) | MISP, OpenCTI, AlienVault OTX, AbuseIPDB |
| **MITRE ATT&CK Mapper** | Map events to MITRE ATT&CK techniques/tactics | Custom mapping rules, MITRE ATT&CK STIX data |
| **Asset/CMDB Enricher** | Add asset context (owner, criticality, tags) | Integration with CMDB (ServiceNow, custom) |

### 2.4 Threat Detection Engine

| Component | Responsibility | Technology |
|-----------|----------------|------------|
| **Sigma Rule Engine** | Execute Sigma detection rules (YAML-based) | Sigma Python library, custom rule compiler |
| **YARA-Like Engine** | Pattern matching on log fields | Custom engine inspired by YARA, hyperscan |
| **MITRE ATT&CK Correlation** | Correlate events into attack chains | Graph-based correlation, temporal windows |
| **Rule Management** | Hot-reload rules, versioning, testing | GitOps for rules, CI/CD validation |

### 2.5 ML/Anomaly Detection Engine

| Component | Responsibility | Technology |
|-----------|----------------|------------|
| **Baseline Learner** | Learn normal behavior per entity (user, host, IP) | Isolation Forest, Statistical baselines |
| **Sequence Modeler** | Detect anomalous sequences (LSTM/Transformer) | PyTorch, TensorFlow, ONNX Runtime |
| **Clustering Engine** | Group similar anomalies for alert reduction | DBSCAN, HDBSCAN |
| **Model Serving** | Low-latency inference | Triton Inference Server, TorchServe, ONNX Runtime |
| **Feature Store** | Manage features for ML models | Feast, custom Redis-based store |

### 2.6 Storage & Indexing Layer

| Tier | Purpose | Technology | Retention |
|------|---------|------------|-----------|
| **Hot** | Real-time search, dashboards, recent alerts | Elasticsearch / OpenSearch | 7-30 days |
| **Warm** | Historical analytics, trend analysis | ClickHouse | 90 days - 1 year |
| **Cold** | Compliance, forensic investigation | S3/GCS/Blob + Parquet/ORC | 1-7 years |

### 2.7 Alerting & Notification

| Component | Responsibility | Technology |
|-----------|----------------|------------|
| **Alert Manager** | Deduplication, grouping, silencing, routing | Alertmanager (Prometheus) / custom |
| **SOAR Integrations** | Bi-directional integration with SOAR platforms | Cortex XSOAR, Splunk SOAR, Tines, custom webhooks |
| **Notification Channels** | Multi-channel alert delivery | Email, Slack, Teams, PagerDuty, Opsgenie, Webhook |
| **Case Management** | Track alert lifecycle, evidence collection | Custom or integrated with SOAR |

### 2.8 API Gateway

| Component | Responsibility | Technology |
|-----------|----------------|------------|
| **Query API** | Search, filter, aggregate logs | REST + GraphQL, Elasticsearch DSL / ClickHouse SQL |
| **Management API** | Tenant config, rules, models, integrations | FastAPI, gRPC |
| **Multi-tenancy** | Isolation, quotas, RBAC | JWT/OIDC, namespace isolation |
| **Export API** | Bulk export for forensics | Streaming export, S3 signed URLs |

### 2.9 Observability

| Component | Responsibility | Technology |
|-----------|----------------|------------|
| **Metrics** | System and business metrics | Prometheus + Grafana |
| **Distributed Tracing** | End-to-end request tracing | OpenTelemetry, Jaeger/Zipkin |
| **Internal Logs** | Structured logging for debugging | Structured JSON logs → Elasticsearch |
| **Health Checks** | Liveness, readiness, startup probes | Kubernetes probes, custom health endpoints |

---

## 3. Main Data Flow

### 3.1 Happy Path (Typical Log Processing)

```
1. LOG INGESTION
   Source → Protocol Adapter → Kafka Topic (raw-logs-{tenant})

2. PARSING & NORMALIZATION
   Kafka Consumer → Format Detection → Schema Validation → ECS/OCSF Mapping
   → Kafka Topic (normalized-logs-{tenant})

3. ENRICHMENT (Parallel Branches)
   a) GeoIP/ASN Enrichment → Enriched Topic
   b) Threat Intel Lookup (IOC match) → Enriched Topic + Alert Topic (if match)
   c) Asset/CMDB Enrichment → Enriched Topic
   d) MITRE ATT&CK Tagging → Enriched Topic

4. THREAT DETECTION
   Enriched Logs → Sigma Rule Engine → Detection Events → Kafka Topic (detections-{tenant})
   Enriched Logs → YARA-Like Engine → Pattern Matches → Kafka Topic (detections-{tenant})
   Enriched Logs → MITRE Correlation → Attack Chains → Kafka Topic (attack-chains-{tenant})

5. ML ANOMALY DETECTION (Async/Batch)
   Enriched Logs → Feature Extraction → Model Inference → Anomaly Scores
   → Kafka Topic (anomalies-{tenant})

6. STORAGE
   Normalized + Enriched → Elasticsearch (hot, real-time search)
   Normalized + Enriched → ClickHouse (warm, analytics)
   Raw + Normalized → S3/Parquet (cold, compliance)
   Detections/Anomalies → Elasticsearch + ClickHouse

7. ALERTING
   Detections + Anomalies + Attack Chains → Alert Manager
   → Deduplication → Grouping → Routing → Notifications
   → SOAR Integration (create case, enrich, respond)

8. API SERVING
   Query API → Elasticsearch (recent) / ClickHouse (historical)
   Search API → Elasticsearch
   Export API → ClickHouse / S3
```

### 3.2 Backpressure & Failure Handling

```
┌─────────────────────────────────────────────────────────────┐
│                    BACKPRESSURE HANDLING                     │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Source → [Adapter] → [Kafka] → [Consumer Group]            │
│                    │           │                            │
│                    │           └── Lag Monitoring → Alert   │
│                    │                                (if > threshold)    │
│                    ▼                                                    │
│            [Buffer/Dead Letter Queue]                                │
│                    │                                                   │
│                    ├── Retry (exponential backoff, max 3)            │
│                    └── DLQ (persistent, alert on accumulation)       │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 4. Key Technical Decisions with Justification

### ADR-001: Stream Processing Platform - Apache Kafka

**Status**: Accepted

**Context**: Need reliable, scalable, replayable message transport for log ingestion and inter-service communication.

**Decision**: Use Apache Kafka (or Kafka-compatible: Redpanda, WarpStream) as the backbone.

**Alternatives Considered**:
- **Apache Pulsar**: Better multi-tenancy, geo-replication, but more complex ops
- **Redis Streams**: Simpler, but less durable, no replay at scale
- **Cloud Pub/Sub (AWS Kinesis, GCP Pub/Sub)**: Vendor lock-in, cost at scale

**Consequences**:
- **Positive**: Mature ecosystem, exactly-once semantics, log compaction, huge community
- **Negative**: Operational complexity (ZooKeeper/KRaft), resource intensive
- **Mitigation**: Use managed Kafka (Confluent, Redpanda Cloud, AWS MSK) or Redpanda for simpler ops

---

### ADR-002: Hot Storage - OpenSearch over Elasticsearch

**Status**: Accepted

**Context**: Need real-time search and analytics for recent logs (7-30 days).

**Decision**: Use OpenSearch (AWS OpenSearch Service or self-managed) instead of Elasticsearch.

**Alternatives Considered**:
- **Elasticsearch**: Feature parity, but licensing changes (SSPL), less community governance
- **Quickwit**: Cloud-native, cheaper, but less mature for real-time search
- **ClickHouse only**: Excellent analytics, weaker full-text search

**Consequences**:
- **Positive**: Open source (Apache 2.0), AWS managed service, compatible with Elasticsearch API
- **Negative**: Slightly behind Elasticsearch in some features
- **Mitigation**: Contribute upstream, use compatible clients

---

### ADR-003: Warm/Analytical Storage - ClickHouse

**Status**: Accepted

**Context**: Need cost-effective storage for historical analytics, trend analysis, and large aggregations.

**Decision**: Use ClickHouse for warm tier (90 days - 1 year).

**Alternatives Considered**:
- **Elasticsearch/OpenSearch frozen tier**: More expensive, slower aggregations
- **Apache Druid**: Good for time-series, but more complex
- **TimescaleDB**: PostgreSQL-based, good but slower for wide analytical queries
- **Apache Iceberg + Trino**: Modern but adds query engine complexity

**Consequences**:
- **Positive**: 10-100x compression, blazing fast aggregations, SQL interface, MergeTree engines
- **Negative**: No full-text search, eventual consistency for inserts, no UPDATE/DELETE (use ReplacingMergeTree)
- **Mitigation**: Materialized views for pre-aggregation, proper partitioning by time

---

### ADR-004: Cold Storage - S3 + Parquet + Iceberg

**Status**: Accepted

**Context**: Long-term retention (1-7 years) for compliance and forensics at minimal cost.

**Decision**: Store raw and normalized logs in S3/GCS as Parquet files with Apache Iceberg table format.

**Alternatives Considered**:
- **Elasticsearch frozen tier + searchable snapshots**: More expensive
- **ClickHouse with S3 disk**: Possible but less standard for compliance
- **Direct Parquet without table format**: No schema evolution, no time travel

**Consequences**:
- **Positive**: Lowest cost ($23/TB/month), schema evolution, time travel, ACID, queryable by Trino/Athena/ClickHouse
- **Negative**: Higher latency (minutes to hours), requires query engine
- **Mitigation**: Use for compliance/forensics only, not real-time dashboards

---

### ADR-005: Parsing Strategy - Schema Registry + ECS/OCSF

**Status**: Accepted

**Context**: Heterogeneous log formats (CEF, LEEF, JSON, Syslog, Windows EVTX) need consistent normalization.

**Decision**:
1. Auto-detect format using regex + ML classifier
2. Parse with format-specific parsers using schemas from Schema Registry (Avro/Protobuf)
3. Map to ECS (Elastic Common Schema) or OCSF (Open Cybersecurity Schema Framework)

**Alternatives Considered**:
- **Single regex-based parser**: Brittle, hard to maintain
- **Logstash/Vector/Fluent Bit only**: Good for parsing, but limited schema management
- **Custom format per source**: No consistency, hard to query across sources

**Consequences**:
- **Positive**: Consistent field names across sources, schema evolution, vendor-neutral (OCSF)
- **Negative**: Mapping complexity, some source-specific fields lost
- **Mitigation**: Preserve original raw event, extend ECS/OCSF with custom fields

---

### ADR-006: Rule Language - Sigma for Detection Rules

**Status**: Accepted

**Context**: Need portable, expressive, vendor-neutral detection rules.

**Decision**: Use Sigma (YAML-based) as primary rule format with custom backend for our engine.

**Alternatives Considered**:
- **YARA**: Great for files/memory, less suited for structured logs
- **KQL/Splunk SPL/Elastic Query DSL**: Vendor-specific
- **Custom DSL**: High maintenance, no community rules

**Consequences**:
- **Positive**: Large community rule repository (SigmaHQ), convertible to many backends, version control friendly
- **Negative**: Limited expressiveness for complex correlations, performance varies by backend
- **Mitigation**: Extend with custom pipelines, use native engine for complex correlations

---

### ADR-007: ML Serving - ONNX Runtime + Triton

**Status**: Accepted

**Context**: Need low-latency, scalable model inference for anomaly detection.

**Decision**: Export models to ONNX, serve with NVIDIA Triton Inference Server (supports ONNX, PyTorch, TensorFlow, TensorRT).

**Alternatives Considered**:
- **TorchServe**: PyTorch only, less multi-framework support
- **TF Serving**: TensorFlow only
- **Custom FastAPI + ONNX Runtime**: More dev work, less production features (batching, model management)
- **Cloud ML (Vertex AI, SageMaker)**: Vendor lock-in, latency, cost

**Consequences**:
- **Positive**: Multi-framework, dynamic batching, model pipelining, metrics, model repository, Kubernetes native
- **Negative**: Additional infrastructure, learning curve
- **Mitigation**: Start with ONNX Runtime directly in Python for simplicity, migrate to Triton at scale

---

### ADR-008: Multi-tenancy - Namespace Isolation + Shared Infrastructure

**Status**: Accepted

**Context**: Support multiple tenants (customers, business units) with data isolation.

**Decision**: Logical multi-tenancy with shared infrastructure, physical isolation only for compliance requirements.

**Implementation**:
- Kafka: Topic per tenant (`logs-tenantA`, `logs-tenantB`)
- Elasticsearch: Index per tenant with index templates, or single index with tenant field + document-level security
- ClickHouse: Database per tenant or single database with tenant column + row policies
- API: JWT with tenant claim, enforced at gateway

**Alternatives Considered**:
- **Separate clusters per tenant**: Maximum isolation, high cost, operational burden
- **Single shared everything**: No isolation, compliance violations

**Consequences**:
- **Positive**: Cost-effective, operational simplicity, scalable
- **Negative**: Noisy neighbor risk, requires strong tenant enforcement at every layer
- **Mitigation**: Resource quotas per tenant, priority classes, strict RBAC, audit logging

---

### ADR-009: Deployment - Kubernetes with GitOps

**Status**: Accepted

**Context**: Need scalable, resilient, observable deployment model.

**Decision**: Deploy on Kubernetes (EKS/GKE/AKS or self-managed) with GitOps (ArgoCD/Flux).

**Alternatives Considered**:
- **VMs + Ansible**: No auto-scaling, harder operations
- **Serverless (Lambda, Cloud Run)**: Cost at scale, cold starts, limited runtime
- **Nomad**: Simpler but smaller ecosystem

**Consequences**:
- **Positive**: Auto-scaling (HPA/VPA), self-healing, rich ecosystem, GitOps, portable
- **Negative**: Complexity, requires K8s expertise
- **Mitigation**: Use managed K8s, platform team, standardized helm charts

---

### ADR-010: Programming Language - Python with Rust Extensions

**Status**: Accepted

**Context**: Balance development velocity, ecosystem, and performance for data-intensive pipeline.

**Decision**: Core pipeline in Python (asyncio), performance-critical parsers/ML in Rust (via PyO3/maturin).

**Alternatives Considered**:
- **Go**: Great concurrency, weaker ML/data ecosystem
- **Rust only**: Steep learning curve, slower iteration
- **Java/JVM**: Heavy, high memory, strong ecosystem but verbose
- **Pure Python**: Too slow for parsing/ML at scale

**Consequences**:
- **Positive**: Rich ML/data libraries (pandas, polars, scikit-learn, PyTorch), fast dev, Rust for hot paths
- **Negative**: GIL (mitigated by multiprocessing/asyncio), dependency management
- **Mitigation**: Use uv for fast package management, PyO3 for Rust bindings

---

## 5. Deployment Considerations

### 5.1 Container Strategy

```dockerfile
# Multi-stage build for Python services
FROM python:3.12-slim AS builder
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock ./
RUN uv pip install --system --no-cache -r pyproject.toml

FROM python:3.12-slim AS runtime
WORKDIR /app
RUN useradd -r -u 1001 appuser
USER appuser
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY . .
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')"
CMD ["gunicorn", "app.main:app", "--bind", "0.0.0.0:8080", "--workers", "4", "--worker-class", "uvicorn.workers.UvicornWorker"]
```

### 5.2 Kubernetes Manifests (Key Patterns)

```yaml
# Deployment with proper probes and resources
apiVersion: apps/v1
kind: Deployment
metadata:
  name: log-ingestion
  namespace: security-analyzer
spec:
  replicas: 3
  selector:
    matchLabels:
      app: log-ingestion
  template:
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 1001
        fsGroup: 1001
      containers:
      - name: ingestion
        image: ghcr.io/org/log-ingestion:1.0.0
        resources:
          requests:
            cpu: "500m"
            memory: "1Gi"
          limits:
            cpu: "2000m"
            memory: "4Gi"
        startupProbe:
          httpGet:
            path: /health
            port: 8080
          failureThreshold: 30
          periodSeconds: 5
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          periodSeconds: 30
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
          periodSeconds: 10
          failureThreshold: 2
        envFrom:
        - configMapRef:
            name: ingestion-config
        - secretRef:
            name: ingestion-secrets
```

### 5.3 Horizontal Pod Autoscaler

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: log-ingestion-hpa
  namespace: security-analyzer
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: log-ingestion
  minReplicas: 3
  maxReplicas: 50
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Pods
    pods:
      metric:
        name: kafka_consumer_lag
      target:
        type: AverageValue
        averageValue: "10000"
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Percent
        value: 100
        periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
```

### 5.4 Infrastructure Components

| Component | Deployment Option | Recommendation |
|-----------|-------------------|----------------|
| **Kafka** | Strimzi Operator (K8s) / Confluent Cloud / Redpanda Cloud | Managed for production |
| **OpenSearch** | OpenSearch Operator / AWS OpenSearch Service | Managed for production |
| **ClickHouse** | ClickHouse Operator (Altinity) / ClickHouse Cloud | Managed for production |
| **Redis** | Redis Operator / AWS ElastiCache / Redis Cloud | Managed |
| **PostgreSQL** (metadata) | CloudSQL / RDS / CloudNativePG | Managed |
| **MinIO/S3** | MinIO Operator / AWS S3 / GCS / Azure Blob | Cloud native |
| **Monitoring** | Prometheus Operator + Grafana / Grafana Cloud | Grafana Cloud for less ops |
| **Tracing** | Jaeger Operator / Grafana Tempo | Grafana Tempo (cheaper) |

### 5.5 Serverless Considerations

For sporadic/burst workloads (e.g., scheduled enrichment jobs, model retraining):

```yaml
# Knative Service for burst workloads
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: model-retraining
  namespace: security-analyzer
spec:
  template:
    spec:
      containers:
      - image: ghcr.io/org/model-retraining:1.0.0
        resources:
          limits:
            cpu: "4000m"
            memory: "16Gi"
            nvidia.com/gpu: "1"
      timeoutSeconds: 3600
```

---

## 6. Extensibility Points

### 6.1 Plugin Architecture

```
┌────────────────────────────────────────────────────────────┐
│                    EXTENSIBILITY LAYER                      │
├────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │  Ingestion      │  │  Parsing        │                  │
│  │  Plugins        │  │  Plugins        │                  │
│  │                 │  │                 │                  │
│  │ • Syslog        │  │ • CEF           │                  │
│  │ • HTTP/HTTPS    │  │ • LEEF          │                  │
│  │ • Cloud APIs    │  │ • JSON          │                  │
│  │ • File Tailing  │  │ • Windows EVTX  │                  │
│  │ • Kafka Consumer│  │ • Custom Regex  │                  │
│  │ • Custom        │  │ • Custom        │                  │
│  └────────┬────────┘  └────────┬────────┘                  │
│           │                    │                           │
│  ┌────────┴────────┐  ┌────────┴────────┐                  │
│  │  Enrichment     │  │  Detection      │                  │
│  │  Plugins        │  │  Plugins        │                  │
│  │                 │  │                 │                  │
│  │ • GeoIP         │  │ • Sigma Rules   │                  │
│  │ • Threat Intel  │  │ • YARA-Like     │                  │
│  │ • MITRE ATT&CK  │  │ • ML Models     │                  │
│  │ • CMDB/Asset    │  │ • Custom Logic  │                  │
│  │ • Custom        │  │ • Custom        │                  │
│  └─────────────────┘  └─────────────────┘                  │
│                                                             │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │  Output/        │  │  Notification   │                  │
│  │  Storage Plugins│  │  Plugins        │                  │
│  │                 │  │                 │                  │
│  │ • Elasticsearch │  │ • Webhook       │                  │
│  │ • ClickHouse    │  │ • Email         │                  │
│  │ • S3/Parquet    │  │ • Slack/Teams   │                  │
│  │ • Splunk        │  │ • PagerDuty     │                  │
│  │ • Custom        │  │ • Custom        │                  │
│  └─────────────────┘  └─────────────────┘                  │
│                                                             │
└────────────────────────────────────────────────────────────┘
```

### 6.2 Extension Mechanisms

| Extension Point | Mechanism | Example |
|-----------------|-----------|---------|
| **New Log Source** | Ingestion Plugin (Python class implementing `LogSource` interface) | AWS CloudTrail, GCP Audit Logs, Azure Activity Logs |
| **New Log Format** | Parser Plugin (Python class implementing `LogParser` interface) | Custom firewall format, application-specific logs |
| **New Enrichment** | Enrichment Plugin (async function with cache) | Custom threat feed, internal asset database |
| **New Detection** | Rule Plugin (Sigma rule file) or Detection Plugin (Python class) | Custom correlation logic, proprietary ML model |
| **New ML Model** | Model Artifact (ONNX) + Feature Extractor Plugin | Custom anomaly detector, behavior model |
| **New Output** | Storage Plugin (implement `LogSink` interface) | Snowflake, BigQuery, custom data lake |
| **New Notification** | Notification Plugin (implement `Notifier` interface) | Mattermost, Discord, custom SOAR API |

### 6.3 Configuration-Driven Extensibility

```yaml
# pipeline-config.yaml - declarative pipeline definition
pipeline:
  ingestion:
    sources:
      - type: syslog
        config:
          port: 514
          protocol: udp
      - type: http
        config:
          path: /api/v1/logs
          auth: jwt

  parsing:
    detectors:
      - cef
      - leef
      - json
      - windows-evtx
    schema_registry:
      url: https://schema-registry:8081

  enrichment:
    plugins:
      - geoip:
          database: /data/GeoLite2-City.mmdb
      - threat_intel:
          providers:
            - misp:
                url: https://misp.example.com
                auth: ${MISP_API_KEY}
            - alienvault:
                url: https://otx.alienvault.com
                auth: ${OTX_API_KEY}
      - mitre_attack:
          version: "14"
      - cmdb:
          type: servicenow
          url: https://sn.example.com

  detection:
    sigma_rules:
      - path: /rules/sigma/rules/
        auto_reload: true
    yara_rules:
      - path: /rules/yara/
    ml_models:
      - name: isolation_forest
        model: /models/isolation_forest.onnx
        features: [src_ip, dst_ip, bytes, duration]
      - name: lstm_sequence
        model: /models/lstm_sequence.onnx
        features: [event_sequence]

  storage:
    hot:
      type: opensearch
      config:
        hosts: ["https://opensearch:9200"]
        index_template: logs-{tenant}-{date}
    warm:
      type: clickhouse
      config:
        host: clickhouse
        database: logs
    cold:
      type: s3
      config:
        bucket: security-logs-cold
        format: parquet
        table_format: iceberg

  alerting:
    routes:
      - match:
          severity: critical
        receiver: pagerduty
      - match:
          severity: high
        receiver: slack-security
      - match_re:
          mitre_tactic: "initial-access|execution"
        receiver: soar
    receivers:
      - name: pagerduty
        type: pagerduty
        config:
          integration_key: ${PAGERDUTY_KEY}
      - name: slack-security
        type: slack
        config:
          webhook_url: ${SLACK_WEBHOOK}
      - name: soar
        type: webhook
        config:
          url: https://soar.example.com/api/alerts
```

### 6.4 API Extensibility

```python
# Plugin interface example
from abc import ABC, abstractmethod
from typing import AsyncIterator, Dict, Any
from dataclasses import dataclass

@dataclass
class LogEvent:
    raw: bytes
    timestamp: datetime
    source: str
    tenant_id: str
    metadata: Dict[str, Any]

class LogSource(ABC):
    """Interface for log ingestion plugins."""

    @abstractmethod
    async def start(self) -> None:
        """Initialize the source."""
        pass

    @abstractmethod
    async def events(self) -> AsyncIterator[LogEvent]:
        """Yield log events."""
        pass

    @abstractmethod
    async def stop(self) -> None:
        """Clean shutdown."""
        pass

class LogParser(ABC):
    """Interface for log parsing plugins."""

    @abstractmethod
    def can_parse(self, raw: bytes) -> float:
        """Return confidence score [0, 1] that this parser can handle the event."""
        pass

    @abstractmethod
    async def parse(self, event: LogEvent) -> ParsedEvent:
        """Parse raw event into normalized structure."""
        pass

class EnrichmentPlugin(ABC):
    """Interface for enrichment plugins."""

    @abstractmethod
    async def enrich(self, event: NormalizedEvent) -> EnrichedEvent:
        """Add enrichment fields to event."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Verify enrichment source is healthy."""
        pass

class DetectionPlugin(ABC):
    """Interface for detection plugins."""

    @abstractmethod
    async def detect(self, event: EnrichedEvent) -> List[Detection]:
        """Return list of detections."""
        pass

    @abstractmethod
    def get_rule_metadata(self) -> List[RuleMetadata]:
        """Return metadata for all rules this plugin provides."""
        pass
```

### 6.5 Hot-Reload Capability

- **Sigma Rules**: File watcher + in-memory compilation, zero-downtime reload
- **ML Models**: Triton model repository polling, atomic model swap
- **Enrichment Data**: Redis cache with TTL, background refresh jobs
- **Configuration**: Kubernetes ConfigMap/Secret reload via `kubectl rollout restart` or operator

---

## 7. Security Considerations

| Layer | Controls |
|-------|----------|
| **Network** | mTLS between services, network policies, private endpoints |
| **Data** | Encryption at rest (S3 SSE, OpenSearch encryption, ClickHouse disk encryption), encryption in transit (TLS 1.3) |
| **Access** | JWT/OIDC authentication, RBAC (tenant, role), API keys for service-to-service |
| **Secrets** | External Secrets Operator + Vault/Sealed Secrets, no secrets in images/configmaps |
| **Audit** | Immutable audit log for all config changes, data access, alert actions |
| **Compliance** | Data residency controls, retention policies, right-to-delete API |

---

## 8. Operational Excellence

### 8.1 SLIs/SLOs

| SLI | Target | Measurement |
|-----|--------|-------------|
| **Ingestion Latency** (p99) | < 5 seconds | Time from log generation to searchable |
| **Query Latency** (p95) | < 2 seconds | API response time for typical searches |
| **Detection Latency** | < 30 seconds | Time from log to alert for real-time rules |
| **Availability** | 99.9% | Uptime of ingestion + query APIs |
| **Data Durability** | 99.999999999% (11 9's) | No data loss for acknowledged logs |

### 8.2 Runbook Categories

1. **Ingestion Issues**: Lag spikes, parser failures, backpressure
2. **Detection Issues**: Rule false positives/negatives, ML model drift
3. **Storage Issues**: Disk pressure, index health, query performance
4. **Alerting Issues**: Alert storms, notification failures, SOAR sync
5. **Capacity Planning**: Scaling events, cost optimization

---

## Appendix: Project Structure

```
security-log-analyzer/
├── docker/
│   ├── Dockerfile.ingestion
│   ├── Dockerfile.parser
│   ├── Dockerfile.enrichment
│   ├── Dockerfile.detection
│   ├── Dockerfile.api
│   └── Dockerfile.ml-serving
├── helm/
│   └── security-log-analyzer/
│       ├── Chart.yaml
│       ├── values.yaml
│       ├── templates/
│       └── values-prod.yaml
├── kubernetes/
│   ├── base/
│   │   ├── namespace.yaml
│   │   ├── rbac.yaml
│   │   ├── network-policies.yaml
│   │   └── servicemonitor.yaml
│   └── overlays/
│       ├── dev/
│       ├── staging/
│       └── prod/
├── src/
│   ├── ingestion/
│   │   ├── adapters/
│   │   ├── transport/
│   │   └── buffer/
│   ├── parsing/
│   │   ├── detectors/
│   │   ├── schemas/
│   │   └── mappers/
│   ├── enrichment/
│   │   ├── geoip/
│   │   ├── threat_intel/
│   │   ├── mitre/
│   │   └── asset/
│   ├── detection/
│   │   ├── sigma/
│   │   ├── yara_like/
│   │   ├── correlation/
│   │   └── ml/
│   ├── storage/
│   │   ├── elasticsearch/
│   │   ├── clickhouse/
│   │   └── cold/
│   ├── alerting/
│   │   ├── manager/
│   │   ├── notifiers/
│   │   └── soar/
│   ├── api/
│   │   ├── query/
│   │   ├── management/
│   │   └── export/
│   ├── observability/
│   │   ├── metrics/
│   │   ├── tracing/
│   │   └── logging/
│   └── common/
│       ├── config/
│       ├── models/
│       ├── plugins/
│       └── utils/
├── rules/
│   ├── sigma/
│   ├── yara/
│   └── mitre/
├── models/
│   ├── isolation_forest/
│   ├── lstm_sequence/
│   └── feature_store/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   └── fixtures/
├── docs/
│   ├── adr/
│   ├── api/
│   ├── deployment/
│   └── development/
├── pyproject.toml
├── uv.lock
├── Makefile
└── README.md
```

---

*Document Version: 1.0*
*Last Updated: 2026-11-28*
*Architecture Owner: Security Platform Team*
