# Monitoring & Logging

<cite>
**Referenced Files in This Document**   
- [backend/main.py](file://backend/main.py)
- [backend/model.py](file://backend/model.py)
- [backend/batch.py](file://backend/batch.py)
- [backend/requirements.txt](file://backend/requirements.txt)
- [backend/README.md](file://backend/README.md)
- [dashboard/src/App.tsx](file://dashboard/src/App.tsx)
- [dashboard/README.md](file://dashboard/README.md)
- [src/extract_pcap.py](file://src/extract_pcap.py)
- [models/mqtt_rf_source/train_rf.py](file://models/mqtt_rf_source/train_rf.py)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Dependency Analysis](#dependency-analysis)
7. [Performance Considerations](#performance-considerations)
8. [Troubleshooting Guide](#troubleshooting-guide)
9. [Conclusion](#conclusion)
10. [Appendices](#appendices)

## Introduction
This document describes the monitoring and logging posture for MQTTGuard as implemented in the repository. The project exposes a FastAPI prediction service that loads a saved Random Forest model, classifies one feature row or an uploaded CSV, and provides a health endpoint. A React dashboard periodically checks backend availability and displays classification results.

The current implementation is intentionally minimal:
- Health checking is available through `/health`.
- Structured application logging uses Python’s standard `logging` module at the API layer.
- No built-in Prometheus metrics exporter, OpenTelemetry instrumentation, or commercial APM SDK is present.
- Batch processing records timing and throughput in its response, which can be used by external collectors.
- Dashboard UI polls `/health` every 15 seconds to show connection and model status.

## Project Structure
The monitoring-relevant parts of the codebase are concentrated in the backend API, the dashboard frontend, and supporting scripts:

```mermaid
graph TB
subgraph "Backend"
Main["FastAPI app<br/>/health, /predict, /predict/batch"]
Model["Model artifact loader<br/>feature validation"]
Batch["Batch CSV classifier<br/>chunked inference"]
end
subgraph "Dashboard"
App["React UI<br/>Health polling, batch analysis"]
end
subgraph "External"
Uvicorn["Uvicorn server"]
Metrics["Prometheus / APM collector<br/>(not implemented)"]
Logs["Log aggregator<br/>(not implemented)"]
end
App --> Main
Main --> Model
Main --> Batch
Main --> Uvicorn
Uvicorn --> Metrics
Uvicorn --> Logs
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

**Section sources**
- [backend/main.py:1-133](file://backend/main.py#L1-L133)
- [backend/model.py:1-118](file://backend/model.py#L1-L118)
- [backend/batch.py:1-206](file://backend/batch.py#L1-L206)
- [dashboard/src/App.tsx:96-171](file://dashboard/src/App.tsx#L96-L171)

## Core Components
The monitoring surface is defined by three backend modules and the dashboard health polling logic:

| Component | Responsibility | Monitoring Relevance |
|---|---|---|
| `backend.main.create_app` | Creates FastAPI, loads artifacts, defines endpoints | Exposes `/health`; logs startup and request failures |
| `backend.model.load_artifacts` | Loads pipeline, features, label mapping | Failure makes `/health` return 503 |
| `backend.batch.analyse_csv` | Classifies CSV rows in chunks | Returns processing time and throughput |
| `dashboard.src.App` | Polls `/health`, shows backend state | Provides operational visibility in the browser |

Key observations:
- `/health` returns HTTP 200 with `model_loaded: true` when artifacts load successfully.
- If model loading fails, `/health` returns HTTP 503 and the API still starts so operators can observe the failure.
- Prediction endpoints return HTTP 503 when the model is unavailable.
- Request errors are logged with stack traces but do not expose internal details to callers.
- Batch responses include `processing_seconds` and `records_per_second`, enabling manual latency and throughput tracking.

**Section sources**
- [backend/main.py:41-62](file://backend/main.py#L41-L62)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/batch.py:147-165](file://backend/batch.py#L147-L165)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

## Architecture Overview
The runtime architecture relevant to monitoring consists of the FastAPI application, the model loader, the batch processor, and the dashboard client. There is no embedded metrics exporter or log shipping agent in the current code.

```mermaid
sequenceDiagram
participant Client as "Client or Dashboard"
participant FastAPI as "FastAPI /health"
participant App as "Application lifespan"
participant Loader as "Model artifact loader"
participant Caller as "Caller"
Client->>FastAPI : GET /health
FastAPI->>App : Check loaded artifacts
alt Model loaded
FastAPI-->>Client : 200 {status : ok, model_loaded : true}
else Model unavailable
FastAPI-->>Client : 503 {detail : Model is unavailable}
end
```

**Diagram sources**
- [backend/main.py:41-62](file://backend/main.py#L41-L62)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)

```mermaid
sequenceDiagram
participant Browser as "Dashboard UI"
participant Backend as "FastAPI"
participant Model as "Model loader"
participant Batch as "Batch classifier"
Browser->>Backend : GET /health
Backend->>Model : Load artifacts during startup
Model-->>Backend : Artifacts or exception
Backend-->>Browser : Health response
Browser->>Backend : POST /predict/batch
Backend->>Batch : analyse_csv(text, artifacts)
Batch-->>Backend : BatchSummary
Backend-->>Browser : BatchSummary with timing
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

## Detailed Component Analysis

### Health Check Endpoint
The `/health` endpoint reports whether the application started with usable model artifacts. It does not perform deep system diagnostics such as disk space, memory pressure, or dependency health checks.

Operational behavior:
- On successful model load, it returns HTTP 200 with a simple status object.
- On missing or invalid model artifacts, it returns HTTP 503.
- The endpoint is designed to remain reachable even when model loading fails, allowing deployment probes to detect unhealthy services.

Integration guidance:
- Liveness probe: poll `/health` on the configured host and port.
- Readiness probe: treat HTTP 503 as not ready because the model is required for inference.
- Dashboard integration: the React UI polls `/health` every 15 seconds and updates connection and model status.

```mermaid
flowchart TD
Start(["GET /health"]) --> CheckArtifacts["Check application state.artifacts"]
CheckArtifacts --> Loaded{"Artifacts available?"}
Loaded --> |Yes| Ok["Return 200 with status ok"]
Loaded --> |No| Unavailable["Return 503 with detail"]
Ok --> End(["Response sent"])
Unavailable --> End
```

**Diagram sources**
- [backend/main.py:57-62](file://backend/main.py#L57-L62)

**Section sources**
- [backend/main.py:41-62](file://backend/main.py#L41-L62)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

### Structured Logging Implementation
The API uses Python’s standard `logging` module. A module-level logger is created for `backend.main`, and exceptions are recorded using `logger.exception`.

Current logging characteristics:
- Loggers are obtained via `logging.getLogger(__name__)`.
- Startup failures during model loading are logged with full exception context.
- Generic prediction and batch prediction failures are logged before returning HTTP 500.
- No structured JSON formatter, correlation IDs, request IDs, or centralized handler configuration is present in the API.
- No log level configuration is applied at process start; handlers and levels depend on how the process is launched.

Recommended improvements:
- Configure a JSON formatter for structured logs.
- Add request-scoped fields such as method, path, status code, duration, and user or session identifiers where appropriate.
- Separate access logs from application logs.
- Avoid logging sensitive payload content; only log metadata and error summaries.

**Section sources**
- [backend/main.py:27-27](file://backend/main.py#L27-L27)
- [backend/main.py:48-48](file://backend/main.py#L48-L48)
- [backend/main.py:82-82](file://backend/main.py#L82-L82)
- [backend/main.py:120-120](file://backend/main.py#L120-L120)

### Application Metrics Collection
There is no built-in Prometheus client, OpenTelemetry SDK, or APM agent in the backend dependencies. The closest built-in observability signals are:

| Signal | Location | Meaning |
|---|---|---|
| HTTP status codes | `/health`, `/predict`, `/predict/batch` | Availability, validation errors (422), upload size (413), server errors (500/503) |
| Batch processing time | `BatchSummary.processing_seconds` | Time spent classifying the uploaded CSV |
| Batch throughput | `BatchSummary.records_per_second` | Approximate records processed per second |
| Batch result counts | `BatchSummary.total_records`, `classified_records`, `rejected_records` | Volume and rejection rate |
| Prediction distribution | `BatchSummary.prediction_counts` | Distribution across traffic classes |
| Dashboard health polling interval | React UI | Operational heartbeat visible in the browser |

To integrate with Prometheus or a commercial APM tool, consider adding:
- Request counters by endpoint and status code.
- Latency histograms for `/predict` and `/predict/batch`.
- Error-rate counters for 4xx and 5xx responses.
- Resource utilization metrics if exposed by the hosting environment.
- Model-specific metrics such as rejected-row rates and prediction-class distributions.

**Section sources**
- [backend/main.py:57-121](file://backend/main.py#L57-L121)
- [backend/batch.py:51-68](file://backend/batch.py#L51-L68)
- [backend/batch.py:147-165](file://backend/batch.py#L147-L165)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

### Model Inference Performance Observability
Model inference performance is observable indirectly through batch response fields:
- `processing_seconds` measures total batch processing time.
- `records_per_second` derives throughput from total records and elapsed time.
- Chunked processing reduces memory pressure and allows partial progress reporting.
- Row-by-row fallback ensures rejected rows are attributed rather than silently dropped.

Limitations:
- Single-request `/predict` does not return latency.
- No per-model-inference timing is recorded.
- No CPU, memory, or garbage collection metrics are collected by the API.

Recommendations:
- Add request-duration metrics around `/predict` and `/predict/batch`.
- Record model inference time separately from CSV parsing and serialization.
- Track rejected-row frequency and reasons for anomaly detection.

**Section sources**
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-196](file://backend/batch.py#L168-L196)

### Alerting Rules and Notification Strategies
The repository does not define alerting rules or notification integrations. However, the following operational signals are suitable for alerting once integrated with an external system:

| Condition | Suggested Severity | Rationale |
|---|---|---|
| `/health` returns 503 repeatedly | Critical | Model artifacts are unavailable |
| `/health` unreachable | Critical | Service is down or network-probe failed |
| High 422 rate on `/predict` | Warning | Clients send malformed or incompatible features |
| High 413 rate on `/predict/batch` | Warning | Uploads exceed the configured limit |
| Elevated 500 rate | Critical | Internal prediction or batch processing failures |
| Batch rejection rate above threshold | Warning | Data schema or category vocabulary mismatch |
| Batch processing time above threshold | Warning | Slow model or resource contention |
| Zero classified records in large batches | Warning | Possible data pipeline regression |

Notification strategies should separate:
- Service availability alerts (liveness/readiness).
- Business-quality alerts (rejection rate, prediction distribution shifts).
- Performance alerts (latency, throughput).
- Compliance alerts (sensitive data exposure, retention policy violations).

[No sources needed since this section proposes operational practices without analyzing specific files]

### Debugging Techniques and Log Analysis Workflows
Useful debugging approaches based on the current implementation:

1. **Verify service startup:**
   - Confirm the FastAPI process is running.
   - Call `/health` and inspect HTTP status and body.
   - Review application logs for model-loading exceptions.

2. **Validate single predictions:**
   - Use `/predict` with all 33 required features.
   - Inspect 422 responses for missing or unsupported feature values.
   - Check application logs for generic prediction failures.

3. **Analyze batch uploads:**
   - Inspect `total_records`, `classified_records`, and `rejected_records`.
   - Review `prediction_counts` for unexpected class distributions.
   - Download or inspect rejected rows and their reasons.
   - Compare `processing_seconds` and `records_per_second` against expected performance.

4. **Dashboard-based inspection:**
   - Use the local dashboard to test feature inputs and view results.
   - Observe the live health indicator and connection status.
   - Use batch analysis to validate CSV schema compatibility.

5. **External script evaluation:**
   - The evaluation script demonstrates calling `/predict` and handling HTTP and JSON errors.
   - It can be extended to collect latency and error-rate samples.

**Section sources**
- [backend/main.py:57-121](file://backend/main.py#L57-L121)
- [backend/README.md:42-51](file://backend/README.md#L42-L51)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [evaluate_api.py:79-99](file://evaluate_api.py#L79-L99)

### Common Operational Issues
| Symptom | Likely Cause | Resolution |
|---|---|---|
| `/health` returns 503 | Model directory, serialized pipeline, or metadata files are missing or invalid | Verify model artifacts under the configured model directory |
| `/predict` returns 503 | Model artifacts were not loaded | Resolve startup artifact loading issue |
| `/predict` returns 422 | Missing features, unsupported types, non-finite numbers, or unseen categories | Validate input schema and category values |
| `/predict/batch` returns 413 | Uploaded CSV exceeds the configured byte limit | Reduce file size or increase limit if safe |
| Batch contains many rejected rows | CSV columns or category values differ from the frozen preprocessing | Align extractor output with model feature contract |
| Dashboard shows “Backend offline” | Frontend cannot reach the backend proxy or server | Check Vite proxy and Uvicorn binding |
| Batch processing is slow | Large CSV, expensive model inference, or resource contention | Profile resources and tune chunk size or infrastructure |

**Section sources**
- [backend/main.py:57-121](file://backend/main.py#L57-L121)
- [backend/batch.py:21-24](file://backend/batch.py#L21-L24)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [dashboard/README.md:5-19](file://dashboard/README.md#L5-L19)

## Dependency Analysis
The backend depends on FastAPI, Uvicorn, NumPy, pandas, scikit-learn, and joblib. There is no metrics or tracing library pinned in the API requirements.

```mermaid
graph LR
FastAPI["fastapi"] --> Main["backend/main.py"]
Uvicorn["uvicorn"] --> Main
Pandas["pandas"] --> Batch["backend/batch.py"]
ScikitLearn["scikit-learn"] --> Model["backend/model.py"]
Joblib["joblib"] --> Model
NumPy["numpy"] --> Model
```

**Diagram sources**
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [backend/main.py:10-24](file://backend/main.py#L10-L24)
- [backend/model.py:44-50](file://backend/model.py#L44-L50)
- [backend/batch.py:15-18](file://backend/batch.py#L15-L18)

**Section sources**
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [backend/main.py:10-24](file://backend/main.py#L10-L24)

## Performance Considerations
- Batch processing uses chunked CSV reading to avoid loading entire files into memory.
- Predictions fall back to row-by-row inference when a chunk fails, improving attribution of rejected rows at the cost of performance.
- The dashboard polls `/health` every 15 seconds, which is lightweight but should be considered in high-frequency monitoring environments.
- No request-level latency metrics are currently emitted, so production monitoring should add timing instrumentation.
- External resource limits (CPU, memory, disk) must be monitored outside the application unless an APM or host-level exporter is added.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
A practical troubleshooting workflow:

1. **Service health:**
   - Call `/health`.
   - Expect 200 when the model is loaded.
   - Treat 503 as model-unhealthy.

2. **Single prediction:**
   - Send all 33 features as JSON scalars.
   - Handle 422 for schema or value issues.
   - Inspect application logs for generic prediction failures.

3. **Batch analysis:**
   - Ensure UTF-8 CSV with required model features.
   - Respect the upload size limit.
   - Inspect `rejected` records and `prediction_counts`.

4. **Dashboard connectivity:**
   - Confirm the development server proxies `/health`, `/predict`, and `/predict/batch` to the backend.
   - Check the live health indicator and connection pill.

5. **External evaluation:**
   - Use the evaluation script pattern to capture HTTP and JSON errors.
   - Extend it to record latency and error rates for external monitoring.

**Section sources**
- [backend/main.py:57-121](file://backend/main.py#L57-L121)
- [backend/README.md:42-51](file://backend/README.md#L42-L51)
- [dashboard/README.md:5-19](file://dashboard/README.md#L5-L19)
- [evaluate_api.py:79-99](file://evaluate_api.py#L79-L99)

## Conclusion
MQTTGuard currently provides a minimal but useful operational surface:
- A health endpoint for liveness and readiness checks.
- Standard Python logging for startup and request failures.
- Batch response metrics for processing time and throughput.
- A dashboard that visually reflects backend availability.

For production-grade monitoring, the repository should add:
- Structured JSON logging with correlation context.
- Prometheus or OpenTelemetry metrics for request latency, error rates, and resource usage.
- Centralized log aggregation and retention policies.
- Alerting rules tied to health, error rates, rejection rates, and performance thresholds.
- Compliance controls for sensitive data handling in logs and batch outputs.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Health Endpoint Specification
| Field | Type | Description |
|---|---|---|
| `status` | string | Operational status indicator |
| `model_loaded` | boolean | Whether model artifacts were loaded successfully |

Expected responses:
- HTTP 200: `{status: "ok", model_loaded: true}`
- HTTP 503: `{detail: "Model is unavailable"}`

**Section sources**
- [backend/main.py:57-62](file://backend/main.py#L57-L62)

### Batch Summary Fields Relevant to Monitoring
| Field | Type | Monitoring Use |
|---|---|---|
| `total_records` | integer | Input volume |
| `classified_records` | integer | Successful inference volume |
| `rejected_records` | integer | Validation or model rejection volume |
| `prediction_counts` | map | Class distribution |
| `legitimate_records` | integer | Legitimate traffic volume |
| `suspicious_records` | integer | Non-legitimate classified volume |
| `processing_seconds` | number | Batch latency |
| `records_per_second` | number | Throughput |
| `records_truncated` | boolean | Result truncation signal |
| `rejected_truncated` | boolean | Rejection truncation signal |

**Section sources**
- [backend/batch.py:51-68](file://backend/batch.py#L51-L68)
- [backend/batch.py:147-165](file://backend/batch.py#L147-L165)

### Log Rotation, Retention, and Compliance Notes
- The API does not configure log rotation or file handlers.
- Training scripts in the model source write logs to files, but those are training-time artifacts, not runtime API logs.
- For compliance:
  - Do not log raw MQTT payloads, credentials, topics, or personal data.
  - Redact or omit sensitive fields in structured logs.
  - Define retention periods aligned with data protection policies.
  - Store logs in secure, access-controlled storage.
  - Audit access to logs containing potentially sensitive information.

**Section sources**
- [models/mqtt_rf_source/train_rf.py:130-131](file://models/mqtt_rf_source/train_rf.py#L130-L131)
- [src/extract_pcap.py:19-27](file://src/extract_pcap.py#L19-L27)