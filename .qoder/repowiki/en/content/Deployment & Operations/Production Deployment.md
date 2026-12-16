# Production Deployment

<cite>
**Referenced Files in This Document**
- [backend/main.py](file://backend/main.py)
- [backend/model.py](file://backend/model.py)
- [backend/batch.py](file://backend/batch.py)
- [backend/requirements.txt](file://backend/requirements.txt)
- [backend/README.md](file://backend/README.md)
- [dashboard/package.json](file://dashboard/package.json)
- [dashboard/vite.config.ts](file://dashboard/vite.config.ts)
- [dashboard/README.md](file://dashboard/README.md)
- [models/rf_baseline_seed7/20261015_151127/run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [models/rf_baseline_seed7/20261015_151127/features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Containerization Strategy](#containerization-strategy)
7. [Cloud Platform Deployment](#cloud-platform-deployment)
8. [Environment Setup](#environment-setup)
9. [Reverse Proxy, SSL/TLS, and Load Balancing](#reverse-proxy-ssltls-and-load-balancing)
10. [Resource Requirements and Scaling](#resource-requirements-and-scaling)
11. [Database Connectivity and External Dependencies](#database-connectivity-and-external-dependencies)
12. [Deployment Procedures](#deployment-procedures)
13. [Rollback Strategies](#rollback-strategies)
14. [Troubleshooting Guide](#troubleshooting-guide)
15. [Conclusion](#conclusion)

## Introduction
MQTTGuard is a prediction service that loads a pre-trained Random Forest pipeline and exposes FastAPI endpoints for single-row and batch classification of MQTT-related features. The frontend dashboard is a React application built with Vite and communicates with the backend through REST endpoints. There is no database; model artifacts are loaded from disk at startup.

This document provides production deployment guidance for both the FastAPI backend and the React frontend, including containerization, cloud deployment options, environment configuration, reverse proxy setup, SSL/TLS, load balancing, scaling, dependencies, and operational procedures.

## Project Structure
The repository contains:
- A FastAPI backend under `backend/` exposing `/health`, `/predict`, and `/predict/batch`.
- A React dashboard under `dashboard/` built with Vite.
- Pre-trained model artifacts under `models/rf_baseline_seed7/20261015_151127/`.
- Python dependency definitions and documentation.

```mermaid
graph TB
subgraph "Frontend"
DASHBOARD["React Dashboard<br/>Vite build"]
end
subgraph "Backend"
FASTAPI["FastAPI App<br/>/health, /predict, /predict/batch"]
MODEL["Model Artifacts Loader"]
BATCH["Batch CSV Processor"]
end
subgraph "Artifacts"
ARTIFACTS["Pre-trained Pipeline<br/>features.json<br/>label_mapping.json"]
end
DASHBOARD --> FASTAPI
FASTAPI --> MODEL
FASTAPI --> BATCH
MODEL --> ARTIFACTS
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:13-70](file://backend/model.py#L13-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)

**Section sources**
- [backend/main.py:1-133](file://backend/main.py#L1-L133)
- [backend/README.md:1-126](file://backend/README.md#L1-L126)
- [dashboard/README.md:1-51](file://dashboard/README.md#L1-L51)

## Core Components
- FastAPI application lifecycle loads model artifacts once at startup and stores them on the app state.
- Health endpoint reports whether the model is available.
- Prediction endpoint validates input features and returns class name and ID.
- Batch endpoint accepts raw CSV body, enforces size limits, parses in chunks, and returns aggregate results plus per-record detail.
- Model loader reads JSON metadata and a serialized pipeline, validates structure, and prepares it for inference.
- Batch processor implements chunked classification, rejection handling, and result truncation controls.

Key responsibilities:
- API routing and request validation: [backend/main.py:38-123](file://backend/main.py#L38-L123)
- Model artifact loading and feature validation: [backend/model.py:13-118](file://backend/model.py#L13-L118)
- Batch processing logic and response modeling: [backend/batch.py:21-206](file://backend/batch.py#L21-L206)

**Section sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:13-118](file://backend/model.py#L13-L118)
- [backend/batch.py:21-206](file://backend/batch.py#L21-L206)

## Architecture Overview
The runtime architecture consists of:
- A web server (Uvicorn) running the FastAPI application.
- A static asset server serving the built React dashboard.
- Disk-based model artifacts consumed by the backend.
- Optional reverse proxy for TLS termination and load balancing.

```mermaid
graph TB
CLIENT["Client Browser"]
PROXY["Reverse Proxy<br/>TLS Termination"]
FRONTEND["Static Assets<br/>Dashboard Build"]
BACKEND["FastAPI + Uvicorn"]
ARTIFACTS["Model Artifacts<br/>Pipeline + Metadata"]
CLIENT --> PROXY
PROXY --> FRONTEND
PROXY --> BACKEND
BACKEND --> ARTIFACTS
```

**Diagram sources**
- [backend/main.py:51-62](file://backend/main.py#L51-L62)
- [dashboard/vite.config.ts:4-18](file://dashboard/vite.config.ts#L4-L18)

## Detailed Component Analysis

### FastAPI Application Lifecycle and Endpoints
- Startup lifespan loads model artifacts; if loading fails, health returns 503 and prediction endpoints return 503.
- `/health` checks whether artifacts are present.
- `/predict` validates payload, calls prediction function, and maps class ID to class name.
- `/predict/batch` enforces upload size, decodes UTF-8 CSV, delegates to batch analyzer, and returns structured summary.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "FastAPI App"
participant Model as "Model Loader"
participant Batch as "Batch Processor"
Client->>API : GET /health
API->>API : Check app.state.artifacts
API-->>Client : 200 or 503
Client->>API : POST /predict {features}
API->>Model : predict_class(artifacts, features)
Model-->>API : (class_name, class_id)
API-->>Client : 200 {prediction, class_id}
Client->>API : POST /predict/batch (raw CSV)
API->>API : Validate size and encoding
API->>Batch : analyse_csv(text, artifacts)
Batch-->>API : BatchSummary
API-->>Client : 200 BatchSummary
```

**Diagram sources**
- [backend/main.py:41-123](file://backend/main.py#L41-L123)
- [backend/model.py:81-118](file://backend/model.py#L81-L118)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)

**Section sources**
- [backend/main.py:41-123](file://backend/main.py#L41-L123)

### Model Loading and Feature Validation
- Model directory path is fixed relative to the module location.
- Loads `features.json`, `label_mapping.json`, and `frozen_pipeline.joblib`.
- Validates feature list uniqueness and label mapping types.
- Ensures pipeline has a callable `predict` method.
- Prediction function validates required features, value types, finiteness, and maps predicted IDs to names.

```mermaid
flowchart TD
Start(["Load Artifacts"]) --> CheckDir["Check model directory exists"]
CheckDir --> |Missing| RaiseError["Raise FileNotFoundError"]
CheckDir --> |Exists| AddPath["Add model dir to sys.path"]
AddPath --> LoadFiles["Load features.json<br/>label_mapping.json<br/>frozen_pipeline.joblib"]
LoadFiles --> ValidateFeatures["Validate features list"]
ValidateFeatures --> ValidateLabels["Validate label mapping"]
ValidateLabels --> ValidatePipeline["Validate pipeline.predict"]
ValidatePipeline --> ReturnArtifacts["Return ModelArtifacts"]
```

**Diagram sources**
- [backend/model.py:13-70](file://backend/model.py#L13-L70)

**Section sources**
- [backend/model.py:13-118](file://backend/model.py#L13-L118)

### Batch Processing Logic
- Enforces maximum upload size and UTF-8 text requirement.
- Reads CSV header to verify required model features.
- Detects optional dataset label column among accepted names.
- Processes data in chunks, predicts, and handles row-level rejections gracefully.
- Returns aggregated counts, performance metrics, and truncated result sets when needed.

```mermaid
flowchart TD
Entry(["analyse_csv"]) --> StripBOM["Strip BOM if present"]
StripBOM --> EmptyCheck{"Empty content?"}
EmptyCheck --> |Yes| ErrorEmpty["Raise InvalidCsvError"]
EmptyCheck --> |No| ReadHeader["Read CSV header"]
ReadHeader --> MissingFeatures{"All required features present?"}
MissingFeatures --> |No| ErrorMissing["Raise InvalidCsvError"]
MissingFeatures --> DetectLabel["Detect label column"]
DetectLabel --> ChunkLoop["Iterate chunks"]
ChunkLoop --> PredictChunk["Predict chunk"]
PredictChunk --> FallbackRow["Fallback to row-by-row on failure"]
FallbackRow --> Accumulate["Accumulate records and rejections"]
Accumulate --> Metrics["Compute metrics and truncation flags"]
Metrics --> Summary["Return BatchSummary"]
```

**Diagram sources**
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-196](file://backend/batch.py#L168-L196)

**Section sources**
- [backend/batch.py:21-206](file://backend/batch.py#L21-L206)

## Containerization Strategy
Recommended approach:
- Backend image:
  - Use a slim Python base image.
  - Install pinned dependencies from `backend/requirements.txt`.
  - Copy only necessary backend code and model artifacts into the image.
  - Run Uvicorn with multiple workers behind a reverse proxy.
- Frontend image:
  - Multi-stage build: Node stage installs dependencies and runs `npm run build`.
  - Serve static assets with a lightweight HTTP server such as Nginx or Caddy.
  - Do not include development tools or source maps in production images.

Optimization techniques:
- Layer caching: copy `requirements.txt` and install dependencies before copying application code.
- Minimal base images: use Alpine or distroless variants where compatible.
- Remove unnecessary files: exclude tests, dev configs, and large caches.
- Compress static assets: enable gzip or Brotli via the reverse proxy.
- Health checks: expose `/health` for container orchestration probes.

Example Dockerfile concepts (described, not included):
- Backend multi-stage:
  - Stage 1: Python image, install deps, copy backend package and model artifacts.
  - Stage 2: Slim runtime image, copy only required files, set entrypoint to Uvicorn.
- Frontend multi-stage:
  - Stage 1: Node image, install dependencies, build static assets.
  - Stage 2: Nginx/Caddy image, copy built assets, configure static serving.

[No sources needed since this section provides general guidance]

## Cloud Platform Deployment

### AWS
- Backend:
  - Deploy FastAPI behind an Application Load Balancer using ECS Fargate or EKS.
  - Configure health check against `/health`.
  - Store model artifacts in Amazon S3 and mount via EFS or download at startup if appropriate.
- Frontend:
  - Host static assets in Amazon S3 with CloudFront distribution.
  - Route API requests through ALB.
- Networking:
  - Terminate TLS at ALB or CloudFront.
  - Restrict inbound traffic to HTTPS.

### Google Cloud Platform
- Backend:
  - Deploy to Cloud Run or GKE.
  - Mount model artifacts using Cloud Storage buckets or persistent volumes.
- Frontend:
  - Host on Firebase Hosting or Cloud Storage + Cloud CDN.
- Networking:
  - Use Cloud Load Balancer with managed certificates.

### Azure
- Backend:
  - Deploy to Azure Container Apps or AKS.
  - Mount model artifacts via Azure Files or Blob storage.
- Frontend:
  - Host static assets in Azure Static Web Apps or Blob Storage with CDN.
- Networking:
  - Use Azure Front Door or Application Gateway for TLS termination.

[No sources needed since this section provides general guidance]

## Environment Setup
Target environments:
- Development:
  - Run backend locally with Uvicorn reload mode.
  - Run Vite dev server with proxy configured to backend.
- Staging:
  - Containerized backend and frontend.
  - Reverse proxy with staging TLS certificate.
  - Separate model artifact version for testing.
- Production:
  - Immutable images with pinned dependencies.
  - Reverse proxy with production TLS.
  - Horizontal scaling with health checks.

Environment variables (recommended):
- `BACKEND_HOST`: Bind host for Uvicorn.
- `BACKEND_PORT`: Bind port for Uvicorn.
- `MODEL_ARTIFACT_PATH`: Absolute path to model artifacts directory.
- `MAX_UPLOAD_BYTES`: Override batch upload limit if needed.
- `LOG_LEVEL`: Logging verbosity.
- `FRONTEND_BASE_URL`: Base URL for frontend assets.

Configuration notes:
- The model directory path is currently resolved relative to the backend module location. Ensure the mounted volume or image includes the expected path layout.
- Batch upload limit defaults to 50 MB; adjust via environment variable if supported by your deployment wrapper.

**Section sources**
- [backend/model.py:13-18](file://backend/model.py#L13-L18)
- [backend/batch.py:21-24](file://backend/batch.py#L21-L24)
- [dashboard/vite.config.ts:4-18](file://dashboard/vite.config.ts#L4-L18)

## Reverse Proxy, SSL/TLS, and Load Balancing
Recommended reverse proxy roles:
- TLS termination and HTTP/2 support.
- Request routing to frontend static assets and backend API.
- Rate limiting, request size limits, and security headers.
- Health probe forwarding to `/health`.

Nginx example concepts:
- Serve `/` and static paths from frontend build directory.
- Proxy `/health`, `/predict`, and `/predict/batch` to backend upstream.
- Enable gzip/Brotli compression for static assets.
- Set client max body size to match batch upload limit.

Caddy example concepts:
- Automatic HTTPS with managed certificates.
- Reverse proxy rules for API routes.
- File server for static frontend assets.

Load balancing considerations:
- Stateless backend instances can scale horizontally.
- Sticky sessions are not required unless session state is added later.
- Use readiness/liveness probes based on `/health`.

**Section sources**
- [backend/main.py:57-62](file://backend/main.py#L57-L62)

## Resource Requirements and Scaling
Runtime characteristics:
- CPU-bound inference using scikit-learn Random Forest.
- Memory usage depends on model size and batch processing chunk size.
- No database connections; I/O is primarily disk reads for model artifacts.

Scaling strategy:
- Horizontal pod/container scaling based on CPU utilization or request rate.
- Increase worker count per instance for Uvicorn depending on CPU cores.
- Tune batch chunk size to balance memory and throughput.

Auto-scaling recommendations:
- Scale out when average CPU exceeds threshold.
- Scale in during low traffic periods.
- Maintain minimum replicas for availability.

Performance tuning:
- Pin dependency versions to avoid unexpected behavior changes.
- Avoid reloading model artifacts per request; load once at startup.
- Monitor batch processing time and rejected record rates.

**Section sources**
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [backend/batch.py:21-24](file://backend/batch.py#L21-L24)
- [models/rf_baseline_seed7/20261015_151127/run_config.json:61-67](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L61-L67)

## Database Connectivity and External Dependencies
- No database is used by the current application.
- External dependencies are Python packages pinned in `backend/requirements.txt`.
- Model artifacts are local files; ensure they are present and readable at runtime.
- Frontend dependencies are defined in `dashboard/package.json`; build produces static assets.

Dependency management:
- Keep `backend/requirements.txt` aligned with model training environment versions.
- Rebuild frontend images after dependency updates.

**Section sources**
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [dashboard/package.json:1-28](file://dashboard/package.json#L1-L28)
- [backend/model.py:44-50](file://backend/model.py#L44-L50)

## Deployment Procedures

### Prerequisites
- Docker installed.
- Access to chosen cloud platform.
- Domain name and DNS records configured.
- TLS certificates available or automated issuance enabled.

### Backend Deployment Steps
1. Build backend image with pinned dependencies and model artifacts.
2. Push image to container registry.
3. Create deployment manifest with:
   - Image reference.
   - Volume mounts for model artifacts.
   - Environment variables for host, port, and logging.
   - Health check pointing to `/health`.
4. Expose service behind reverse proxy or ingress controller.
5. Verify `/health` returns success.

### Frontend Deployment Steps
1. Build frontend assets using Node environment.
2. Package static assets into a minimal image served by Nginx or Caddy.
3. Configure reverse proxy to serve frontend and proxy API routes.
4. Enable HTTPS and domain routing.
5. Verify dashboard loads and API calls succeed.

### Verification Checklist
- `/health` returns 200 with model loaded.
- `/predict` returns prediction and class ID.
- `/predict/batch` processes CSV within size limits.
- Frontend pages render and call backend endpoints.
- Logs show no model loading errors.

**Section sources**
- [backend/main.py:57-62](file://backend/main.py#L57-L62)
- [backend/README.md:42-51](file://backend/README.md#L42-L51)
- [dashboard/README.md:19-24](file://dashboard/README.md#L19-L24)

## Rollback Strategies
- Image immutability: tag images with semantic version or commit hash.
- Canary releases: route small percentage of traffic to new version.
- Blue/green deployments: switch traffic between two identical environments.
- Quick rollback: revert ingress or service selector to previous image tag.
- Artifact versioning: keep prior model artifact directories accessible for rollback.

Operational safeguards:
- Preserve previous deployment manifests and Helm charts or Terraform state.
- Monitor error rates and latency after rollout; trigger automatic rollback on thresholds.
- Keep backups of model artifacts and configuration.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Model not found:
  - Ensure model artifacts directory exists at expected path.
  - Check permissions and volume mounts.
- Health endpoint returns 503:
  - Indicates model loading failed at startup.
  - Inspect logs for artifact loading exceptions.
- Prediction returns 422:
  - Missing or invalid features.
  - Values not supported by saved model vocabulary.
- Batch upload rejected:
  - File too large or not UTF-8 text.
  - Missing required columns.
- Frontend cannot reach backend:
  - Verify reverse proxy routing rules.
  - Check CORS and origin settings if applicable.

Diagnostic steps:
- Call `/health` directly.
- Test `/predict` with minimal valid payload.
- Validate CSV header against required features.
- Review logs for model loading and prediction failures.

**Section sources**
- [backend/main.py:57-85](file://backend/main.py#L57-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)

## Conclusion
MQTTGuard’s production deployment centers around a FastAPI backend that loads pre-trained model artifacts at startup and serves prediction endpoints, paired with a statically built React dashboard. Containerize both components, place them behind a reverse proxy with TLS termination, and scale horizontally based on CPU and request metrics. Keep dependencies pinned, validate model artifacts, and implement robust health checks, monitoring, and rollback procedures to ensure reliable operation across development, staging, and production environments.