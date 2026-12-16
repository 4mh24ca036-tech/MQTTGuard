# Deployment & Operations

<cite>
**Referenced Files in This Document**
- [backend/main.py](file://backend/main.py)
- [backend/model.py](file://backend/model.py)
- [backend/batch.py](file://backend/batch.py)
- [backend/requirements.txt](file://backend/requirements.txt)
- [backend/requirements-dev.txt](file://backend/requirements-dev.txt)
- [backend/README.md](file://backend/README.md)
- [dashboard/package.json](file://dashboard/package.json)
- [dashboard/vite.config.ts](file://dashboard/vite.config.ts)
- [dashboard/README.md](file://dashboard/README.md)
- [models/rf_baseline_seed7/20261015_151127/run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Deployment Strategies](#deployment-strategies)
7. [Configuration Management](#configuration-management)
8. [Monitoring, Logging, and Health Checks](#monitoring-logging-and-health-checks)
9. [Scaling and Resource Requirements](#scaling-and-resource-requirements)
10. [Security Considerations](#security-considerations)
11. [Performance Optimization](#performance-optimization)
12. [Troubleshooting Guide](#troubleshooting-guide)
13. [Maintenance Procedures](#maintenance-procedures)
14. [Backup and Data Management](#backup-and-data-management)
15. [Conclusion](#conclusion)

## Introduction
MQTTGuard is a model-serving application that exposes a FastAPI backend for MQTT traffic classification and a React dashboard for interactive prediction and batch analysis. The backend loads a pre-trained Random Forest pipeline and its metadata from a fixed model directory; it does not train models or capture live network traffic. The dashboard builds static assets with Vite and proxies API calls to the backend during development.

This document focuses on production deployment and operations: containerization, cloud considerations, configuration management, monitoring, logging, health checks, scaling, security, performance optimization, troubleshooting, maintenance, and backup strategies.

## Project Structure
The operational surface area relevant to deployment consists of:
- Backend: FastAPI application, model artifact loader, and batch CSV classifier.
- Dashboard: React application built with Vite, with development proxy configuration.
- Model artifacts: Pre-trained pipeline and JSON metadata under `models`.
- Dependencies: Pinned Python requirements and Node package scripts.

```mermaid
graph TB
Client["Client Browser"] --> Dashboard["React Dashboard<br/>Vite build"]
Dashboard --> |HTTP proxy (dev)| Backend["FastAPI Backend"]
Backend --> ModelLoader["Model Artifact Loader"]
ModelLoader --> Artifacts["Pre-trained Pipeline<br/>features.json<br/>label_mapping.json"]
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [dashboard/vite.config.ts:4-18](file://dashboard/vite.config.ts#L4-L18)

**Section sources**
- [backend/README.md:1-22](file://backend/README.md#L1-L22)
- [dashboard/README.md:1-24](file://dashboard/README.md#L1-L24)

## Core Components
- FastAPI application lifecycle loads model artifacts once at startup and exposes `/health`, `/predict`, and `/predict/batch`.
- Model loader validates artifact structure and provides a frozen inference pipeline.
- Batch processor reads CSVs in chunks, classifies rows, and returns structured summaries with rejection details.

Key responsibilities:
- Input validation and error mapping to HTTP status codes.
- Safe handling of missing or invalid model artifacts.
- Chunked processing to control memory usage for large CSV uploads.

**Section sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:21-70](file://backend/model.py#L21-L70)
- [backend/batch.py:21-69](file://backend/batch.py#L21-L69)

## Architecture Overview
The runtime architecture separates frontend assets, API endpoints, and model loading. In production, the dashboard serves static files through a web server or CDN, while the backend runs as an isolated service behind a reverse proxy.

```mermaid
graph TB
subgraph "Edge"
Proxy["Reverse Proxy / Load Balancer"]
CDN["Static Asset CDN (optional)"]
end
subgraph "Frontend"
Static["Dashboard Static Assets"]
end
subgraph "Backend Service"
Uvicorn["Uvicorn Workers"]
FastAPI["FastAPI App"]
Batch["Batch Processor"]
Model["Model Loader"]
end
subgraph "Storage"
Models["Model Artifacts Directory"]
end
Proxy --> FastAPI
CDN --> Static
Static --> Proxy
FastAPI --> Batch
FastAPI --> Model
Model --> Models
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [dashboard/vite.config.ts:4-18](file://dashboard/vite.config.ts#L4-L18)

## Detailed Component Analysis

### FastAPI Application Lifecycle and Endpoints
- Startup lifespan attempts to load model artifacts; if loading fails, the app remains healthy enough to expose `/health` returning 503 until artifacts are available.
- `/health` reports whether the model is loaded.
- `/predict` validates input, invokes the frozen pipeline, and maps errors to appropriate HTTP responses.
- `/predict/batch` enforces upload size limits, decodes UTF-8 CSV text, and delegates to the batch analyzer.

```mermaid
sequenceDiagram
participant Client as "Client"
participant FastAPI as "FastAPI App"
participant Model as "Model Loader"
participant Batch as "Batch Analyzer"
Client->>FastAPI : GET /health
FastAPI-->>Client : 200 OK or 503
Client->>FastAPI : POST /predict {features}
FastAPI->>Model : predict_class(features)
Model-->>FastAPI : class_name, class_id
FastAPI-->>Client : 200 prediction
Client->>FastAPI : POST /predict/batch (CSV body)
FastAPI->>FastAPI : validate size and encoding
FastAPI->>Batch : analyse_csv(text, artifacts)
Batch-->>FastAPI : BatchSummary
FastAPI-->>Client : 200 summary
```

**Diagram sources**
- [backend/main.py:41-123](file://backend/main.py#L41-L123)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)

**Section sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)

### Model Artifact Loading and Validation
- Loads `features.json`, `label_mapping.json`, and `frozen_pipeline.joblib`.
- Validates feature names, label mappings, and pipeline predictability.
- Adds the model directory to `sys.path` so pickled preprocessing objects can be unpickled.

```mermaid
flowchart TD
Start(["Load Artifacts"]) --> CheckDir["Check model directory exists"]
CheckDir --> |Missing| RaiseError["Raise FileNotFoundError"]
CheckDir --> |Present| AddPath["Add model dir to sys.path"]
AddPath --> LoadJSON["Load features.json and label_mapping.json"]
LoadJSON --> ValidateMeta["Validate schema and types"]
ValidateMeta --> LoadPipeline["Load frozen_pipeline.joblib"]
LoadPipeline --> ValidatePipeline["Ensure predict method exists"]
ValidatePipeline --> ReturnArtifacts["Return ModelArtifacts"]
```

**Diagram sources**
- [backend/model.py:34-70](file://backend/model.py#L34-L70)

**Section sources**
- [backend/model.py:13-70](file://backend/model.py#L13-L70)

### Batch CSV Processing
- Reads CSV content, strips optional BOM, and parses headers.
- Requires all model feature columns; optionally recognizes one label column.
- Processes data in chunks, classifies via the frozen pipeline, and falls back to row-by-row predictions when chunk-level failures occur.
- Returns a structured summary including counts, per-class distributions, timing metrics, truncated result flags, and detailed rejections.

```mermaid
flowchart TD
Entry(["analyse_csv"]) --> StripBOM["Strip BOM if present"]
StripBOM --> ParseHeader["Parse CSV header"]
ParseHeader --> ValidateFeatures["Validate required features"]
ValidateFeatures --> DetectLabel["Detect label column"]
DetectLabel --> ReadChunks["Read CSV in chunks"]
ReadChunks --> PredictChunk["Predict chunk"]
PredictChunk --> ChunkOK{"Chunk succeeded?"}
ChunkOK --> |Yes| Accumulate["Accumulate results"]
ChunkOK --> |No| RowFallback["Retry row by row"]
RowFallback --> Accumulate
Accumulate --> UpdateCounts["Update totals and per-class counts"]
UpdateCounts --> NextChunk{"More chunks?"}
NextChunk --> |Yes| ReadChunks
NextChunk --> |No| BuildSummary["Build BatchSummary"]
BuildSummary --> Exit(["Return Summary"])
```

**Diagram sources**
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-196](file://backend/batch.py#L168-L196)

**Section sources**
- [backend/batch.py:21-69](file://backend/batch.py#L21-L69)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-206](file://backend/batch.py#L168-L206)

## Deployment Strategies

### Production Deployment of the FastAPI Backend
- Use Uvicorn as the ASGI server with multiple workers based on CPU cores.
- Run behind a reverse proxy such as Nginx, Caddy, Traefik, or a managed platform ingress.
- Mount the model artifacts directory as read-only storage.
- Expose only `/health`, `/predict`, and `/predict/batch`; disable or remove development documentation routes in hardened deployments.
- Configure request size limits at the proxy layer to match the backend’s 50 MB batch limit.

Recommended process:
- Install dependencies from `backend/requirements.txt`.
- Start Uvicorn with worker count tuned to available CPU resources.
- Place the model directory under a secure path and ensure the service user has read access.

**Section sources**
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [backend/README.md:24-51](file://backend/README.md#L24-L51)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)

### Containerization Options
- Multi-stage Docker build:
  - Stage 1: Build dashboard assets using Node.js and Vite.
  - Stage 2: Runtime image with Python, pinned dependencies, and model artifacts.
- Image contents:
  - Copy `backend` package and `backend/requirements.txt`.
  - Copy model artifacts from `models/rf_baseline_seed7/20261015_151127`.
  - Copy dashboard `dist` assets if serving them from the same container.
- Security hardening:
  - Run as non-root user.
  - Mount model artifacts as read-only volume.
  - Limit container memory and CPU.
  - Use minimal base images and prune unused packages.

### Cloud Platform Considerations
- Managed containers (e.g., Kubernetes, Cloud Run, ECS):
  - Define readiness probes against `/health`.
  - Set resource requests/limits aligned with model size and expected batch workloads.
  - Store model artifacts in persistent volumes or immutable image layers.
- Serverless or function platforms:
  - Cold start behavior may delay model loading; consider provisioned concurrency or warm-up hooks.
  - Enforce payload size limits at the gateway.
- Reverse proxy and TLS:
  - Terminate TLS at the edge.
  - Restrict CORS and origin policies for the dashboard.

### Frontend Deployment
- Build dashboard assets with `npm run build`.
- Serve static files through a web server or CDN.
- Configure the backend URL for production API calls; avoid relying on the development proxy.

**Section sources**
- [dashboard/package.json:6-13](file://dashboard/package.json#L6-L13)
- [dashboard/vite.config.ts:4-18](file://dashboard/vite.config.ts#L4-L18)
- [dashboard/README.md:1-24](file://dashboard/README.md#L1-L24)

## Configuration Management
Environment-specific configuration should be externalized:
- Backend configuration variables:
  - `MODEL_DIR`: Path to the model artifacts directory.
  - `UVICORN_WORKERS`: Number of worker processes.
  - `MAX_UPLOAD_BYTES`: Maximum batch upload size.
  - `LOG_LEVEL`: Logging verbosity.
- Dashboard configuration variables:
  - `REACT_APP_API_BASE_URL`: Backend API base URL for production.
- Storage configuration:
  - Mount model artifacts as read-only.
  - Separate ephemeral logs and metrics storage.

Best practices:
- Use environment variables or a secrets manager for sensitive values.
- Keep model directories immutable in production.
- Validate configuration at startup and fail fast if required settings are missing.

**Section sources**
- [backend/model.py:13-18](file://backend/model.py#L13-L18)
- [backend/main.py:87-106](file://backend/main.py#L87-L106)
- [dashboard/vite.config.ts:4-18](file://dashboard/vite.config.ts#L4-L18)

## Monitoring, Logging, and Health Checks
- Health endpoint:
  - `/health` returns 200 when the model is loaded and 503 when unavailable.
- Structured logging:
  - Log model loading failures and prediction/batch errors.
  - Include correlation IDs for request tracing.
- Metrics:
  - Track request latency, error rates, batch throughput, and rejected record ratios.
- Probes:
  - Liveness probe: `/health`.
  - Readiness probe: `/health` plus artifact availability check.
- Alerting:
  - Alert on 503 responses from `/health`.
  - Alert on elevated 422 or 500 error rates.
  - Alert on high rejection rates in batch jobs.

**Section sources**
- [backend/main.py:41-62](file://backend/main.py#L41-L62)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)

## Scaling and Resource Requirements
- Horizontal scaling:
  - Scale backend replicas behind a load balancer.
  - Each replica loads model artifacts into memory; ensure sufficient RAM per instance.
- Vertical scaling:
  - Increase CPU for faster batch processing.
  - Increase memory for larger datasets and pandas operations.
- Batch processing limits:
  - Upload limit: 50 MB.
  - Result truncation: first 20,000 records and first 500 rejections.
  - Chunk size: 2,000 rows.
- Concurrency:
  - Tune Uvicorn workers and async I/O capacity.
  - Monitor CPU utilization during batch inference.

Resource planning guidance:
- Estimate memory based on model size, pandas DataFrame allocations, and concurrent requests.
- Set CPU requests/limits to prevent noisy neighbor issues.
- Use autoscaling policies based on CPU, memory, and custom metrics like queue depth or latency.

**Section sources**
- [backend/batch.py:21-24](file://backend/batch.py#L21-L24)
- [backend/batch.py:108-143](file://backend/batch.py#L108-L143)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)

## Security Considerations
- Input validation:
  - Pydantic model forbids extra fields in single-prediction requests.
  - Feature type checks enforce strings, numbers, booleans, or null; finite floats only.
  - CSV parsing validates required feature columns and rejects malformed files.
- Error handling:
  - Internal exceptions are mapped to safe HTTP status codes without leaking stack traces.
  - Rejection reasons are summarized but bounded in length.
- Request limits:
  - Enforce maximum upload size at both proxy and application layers.
- Authentication and authorization:
  - Implement API keys, JWT, or mTLS at the reverse proxy or gateway.
  - Restrict `/predict/batch` to authenticated callers.
- Supply chain security:
  - Pin dependency versions and verify checksums.
  - Scan container images and model artifacts.
- Least privilege:
  - Run services as non-root.
  - Mount model directories as read-only.

**Section sources**
- [backend/main.py:30-35](file://backend/main.py#L30-L35)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)
- [backend/batch.py:29-69](file://backend/batch.py#L29-L69)
- [backend/batch.py:168-196](file://backend/batch.py#L168-L196)

## Performance Optimization
- Backend tuning:
  - Adjust Uvicorn workers to match CPU cores.
  - Enable gzip compression at the reverse proxy.
  - Cache repeated small predictions if applicable.
- Batch processing:
  - Tune chunk size based on memory constraints and latency targets.
  - Monitor rejected record rates and optimize upstream feature extraction.
- Model serving:
  - Ensure the frozen pipeline is fully loaded before accepting traffic.
  - Avoid unnecessary object creation inside hot paths.
- Frontend:
  - Serve static assets via CDN.
  - Minimize payload sizes and use efficient rendering for large result tables.

**Section sources**
- [backend/batch.py:21-24](file://backend/batch.py#L21-L24)
- [backend/batch.py:108-165](file://backend/batch.py#L108-L165)
- [dashboard/package.json:6-13](file://dashboard/package.json#L6-L13)

## Troubleshooting Guide
Common issues and resolutions:
- Model unavailable:
  - Symptom: `/health` returns 503; `/predict` returns 503.
  - Cause: Model directory missing or artifacts unreadable.
  - Action: Verify `MODEL_DIR`, file permissions, and artifact integrity.
- Invalid features:
  - Symptom: 422 response from `/predict`.
  - Cause: Missing or unsupported feature values.
  - Action: Align input schema with `features.json`; ensure finite numeric values.
- CSV upload failures:
  - Symptom: 413 or 422 from `/predict/batch`.
  - Cause: File too large, non-UTF-8, or missing required columns.
  - Action: Reduce payload size, encode as UTF-8, and include all required features.
- High rejection rate in batches:
  - Symptom: Many rejected records with encoder reasons.
  - Cause: Unseen categories or incompatible feature values.
  - Action: Review feature extraction pipeline and model version compatibility.
- Slow batch processing:
  - Symptom: High latency and CPU saturation.
  - Cause: Large payloads, insufficient CPU, or excessive concurrency.
  - Action: Scale horizontally, tune chunk size, and reduce concurrent batch jobs.

Operational diagnostics:
- Inspect logs for model loading and prediction errors.
- Monitor error rates and latency percentiles.
- Validate artifact checksums and metadata consistency.

**Section sources**
- [backend/main.py:41-62](file://backend/main.py#L41-L62)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)

## Maintenance Procedures
- Dependency updates:
  - Review and test updates to FastAPI, Uvicorn, pandas, scikit-learn, and joblib.
  - Re-validate model artifacts after dependency changes.
- Model versioning:
  - Version model artifacts and metadata together.
  - Roll out new models with blue/green or canary deployments.
- Backups:
  - Regularly back up model artifacts and configuration.
  - Verify restore procedures periodically.
- Observability:
  - Collect logs, metrics, and traces.
  - Set dashboards and alerts for key SLOs.
- Security reviews:
  - Periodically scan images and dependencies.
  - Rotate credentials and review access controls.

**Section sources**
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [backend/README.md:24-51](file://backend/README.md#L24-L51)

## Backup and Data Management
- Model artifacts:
  - Back up `models/rf_baseline_seed7/20261015_151127`, including `frozen_pipeline.joblib`, `features.json`, and `label_mapping.json`.
  - Preserve `run_config.json` for reproducibility and auditability.
- Configuration:
  - Back up environment variables, proxy configurations, and deployment manifests.
- Data retention:
  - Decide whether to retain batch request payloads; if so, implement secure storage and retention policies.
  - Avoid storing sensitive telemetry or raw MQTT payloads unless necessary.
- Disaster recovery:
  - Test restoring model artifacts and configuration.
  - Validate `/health` and sample predictions after restoration.

**Section sources**
- [backend/model.py:13-18](file://backend/model.py#L13-L18)
- [models/rf_baseline_seed7/20261015_151127/run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)

## Conclusion
MQTTGuard’s production deployment centers on a stable FastAPI backend serving a frozen Random Forest model and a static React dashboard. Operational success depends on robust configuration management, strong input validation, comprehensive monitoring, careful scaling, and disciplined security practices. By treating model artifacts as immutable, enforcing strict payload limits, and maintaining clear observability, teams can deploy MQTTGuard reliably across containerized and cloud environments.