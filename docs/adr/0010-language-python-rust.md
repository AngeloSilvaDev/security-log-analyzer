# ADR-0010: Programming Language - Python with Rust Extensions

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

Primary implementation language for:
- High-throughput log parsing (millions events/sec)
- Enrichment pipelines (async I/O heavy)
- Detection engines (rule evaluation, pattern matching)
- ML feature extraction and inference
- API services (REST, GraphQL, gRPC)
- Operational tooling

Requirements: Development velocity, ecosystem richness, performance, concurrency.

## Decision

**Core services**: Python 3.12+ (asyncio, uv package manager)
**Performance-critical paths**: Rust (via PyO3/maturin) for:
- Log parsing (regex, binary formats)
- Pattern matching (YARA-like, hyperscan)
- Feature extraction (hot path)
- Custom data structures

## Alternatives Considered

### Alternative 1: Go
- **Pros**: Great concurrency, fast compilation, single binary, good performance
- **Cons**: Weaker ML/data science ecosystem, no pandas/polars equivalent, verbose error handling
- **Why not**: ML pipeline is core; Go ML ecosystem immature

### Alternative 2: Rust Only
- **Pros**: Maximum performance, memory safety, fearless concurrency
- **Cons**: Steep learning curve, slower iteration, smaller ML ecosystem, fewer engineers
- **Why not**: Velocity critical for MVP; Python for business logic, Rust for hot paths

### Alternative 3: Java/JVM (Kotlin/Scala)
- **Pros**: Mature ecosystem, strong typing, excellent tooling, good performance
- **Cons**: High memory, slow startup, verbose, GC pauses, complex deployment
- **Why not**: Resource efficiency critical; Python+Rust lighter

### Alternative 4: Pure Python
- **Pros**: Maximum velocity, richest ecosystem
- **Cons**: GIL limits CPU parallelism, 10-100x slower for parsing/math
- **Why not**: Performance requirements for parsing/detection

## Consequences

### Positive
- **Velocity**: Python for 80% of code (business logic, orchestration, ML, API)
- **Performance**: Rust for 20% of code (parsers, matchers, feature extraction) - 10-50x speedup
- **Ecosystem**: pandas, polars, scikit-learn, PyTorch, TensorFlow, FastAPI, Pydantic
- **Hiring**: Large Python talent pool; Rust growing
- **Interop**: PyO3/maturin provides seamless Python-Rust bindings

### Negative
- **Complexity**: Two languages, build system (maturin), cross-language debugging
- **GIL**: CPU-bound Python work needs multiprocessing or Rust
- **Dependency Management**: Two ecosystems (uv + Cargo)

### Risks
- **Risk**: PyO3 version compatibility issues
- **Mitigation**: Pin PyO3 version; test in CI; use maturin for consistent builds
- **Risk**: Rust talent scarcity
- **Mitigation**: Limit Rust to well-defined hot paths; train Python engineers; use binding generators
