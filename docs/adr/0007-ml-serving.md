# ADR-0007: ML Model Serving - ONNX Runtime + Triton Inference Server

**Date**: 2026-11-28
**Status**: Accepted
**Deciders**: Architecture Team

## Context

Need to serve ML models for anomaly detection at scale:
- Low latency (< 10ms p99 per inference)
- High throughput (100k+ inferences/second)
- Multiple model frameworks (PyTorch, TensorFlow, scikit-learn, XGBoost)
- Dynamic batching for throughput optimization
- Model versioning, A/B testing, canary deployment
- GPU support for deep learning models

## Decision

Export all models to ONNX format, serve with NVIDIA Triton Inference Server (supports ONNX, PyTorch, TensorFlow, TensorRT, XGBoost, Python backends).

## Alternatives Considered

### Alternative 1: TorchServe
- **Pros**: PyTorch native, good features
- **Cons**: PyTorch only, no TensorFlow/scikit-learn/XGBoost support
- **Why not**: Heterogeneous model zoo

### Alternative 2: TensorFlow Serving
- **Pros**: TF native, production proven
- **Cons**: TensorFlow only
- **Why not**: Same limitation

### Alternative 3: Custom FastAPI + ONNX Runtime
- **Pros**: Simple, full control, Python ecosystem
- **Cons**: No dynamic batching, no model repository management, no metrics, no GPU multi-model, manual scaling
- **Why not**: Reinventing Triton's features; operational burden at scale

### Alternative 4: Cloud ML (Vertex AI, SageMaker, Azure ML)
- **Pros**: Fully managed, auto-scaling
- **Cons**: Vendor lock-in, cold starts, higher latency (network hop), cost at scale, data egress
- **Why not**: Latency and cost requirements favor self-hosted

## Consequences

### Positive
- **Multi-framework**: Single server for ONNX, PyTorch, TF, TensorRT, XGBoost, Python
- **Dynamic Batching**: Automatically batches requests for throughput
- **Model Pipeline**: Chain preprocess → model → postprocess
- **Model Repository**: Hot reload, version policy (latest, specific, all)
- **Metrics**: Prometheus metrics built-in (queue time, compute time, batch size)
- **Kubernetes Native**: Triton Operator, Horizontal Pod Autoscaler support
- **GPU Multi-Model**: MPS/MIG support for sharing GPU

### Negative
- **Complexity**: Additional infrastructure component
- **Learning Curve**: Model repository config, optimization profiles
- **Resource Usage**: Memory for model pool + batch queues

### Risks
- **Risk**: ONNX export fails for custom ops
- **Mitigation**: Use Triton Python backend for unsupported ops; test export in CI
- **Risk**: Triton version upgrades break model compatibility
- **Mitigation**: Pin Triton version; test in staging; use model versioning
