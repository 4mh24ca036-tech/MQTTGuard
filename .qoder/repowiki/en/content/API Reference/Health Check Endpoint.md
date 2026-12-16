# Health Check Endpoint

<cite>
**Referenced Files in This Document**
- [backend/main.py](file://backend/main.py)
- [backend/model.py](file://backend/model.py)
- [backend/tests/test_api.py](file://backend/tests/test_api.py)
- [dashboard/src/App.tsx](file://dashboard/src/App.tsx)
- [dashboard/vite.config.ts](file://dashboard/vite.config.ts)
- [dashboard/playwright.config.ts](file://dashboard/playwright.config.ts)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Endpoint Summary](#endpoint-summary)
3. [Request and Response Contract](#request-and-response-contract)
4. [Health Check Behavior](#health-check-behavior)
5. [Response Examples](#response-examples)
6. [Deployment Monitoring and Service Discovery](#deployment-monitoring-and-service-discovery)
7. [Containerized Integration Patterns](#containerized-integration-patterns)
8. [Load Balancer Configuration Guidance](#load-balancer-configuration-guidance)
9. [Dashboard and Development Proxy Usage](#dashboard-and-development-proxy-usage)
10. [Troubleshooting Guide](#troubleshooting-guide)
11. [Conclusion](#conclusion)

## Introduction
The `/health` endpoint is the service health check for the MQTTGuard prediction API. Its purpose is to tell callers whether the application process started successfully and whether the saved machine learning model artifacts are available for prediction. It is intentionally lightweight: it does not perform a real prediction, only checks whether the model loader produced usable artifacts during application startup.

This endpoint is especially useful for deployment monitoring, readiness probes, liveness checks, and simple service discovery logic that needs to distinguish between “the API is reachable” and “the API can actually predict.”

## Endpoint Summary
- **Method:** `GET`
- **URL pattern:** `/health`
- **Authentication:** None required by default
- **Content-Type:** JSON responses
- **Primary responsibility:** Report whether the model artifacts loaded successfully at application startup

```mermaid
flowchart TD
Client["Client or Probe"] --> HTTP["HTTP GET /health"]
HTTP --> App["FastAPI application"]
App --> ArtifactsCheck["Check whether model artifacts are available"]
ArtifactsCheck --> |Available| OkResponse["Return 200 with status ok and model_loaded true"]
ArtifactsCheck --> |Unavailable| UnavailableResponse["Return 503 with detail Model is unavailable"]
```

**Diagram sources**
- [backend/main.py:41-62](file://backend/main.py#L41-L62)

**Section sources**
- [backend/main.py:38-62](file://backend/main.py#L38-L62)

## Request and Response Contract

### Request
- No request body is required.
- The endpoint accepts any standard HTTP client capable of sending a `GET` request to `/health`.

### Success Response
- **Status code:** `200`
- **Body fields:**
  - `status`: String indicating health; successful value is `ok`.
  - `model_loaded`: Boolean indicating whether model artifacts were loaded; successful value is `true`.

### Error Response
- **Status code:** `503`
- **Body fields:**
  - `detail`: Human-readable message explaining why the model is unavailable.

The response structure is validated by tests, which assert both the success body and the `503` behavior when model loading fails.

**Section sources**
- [backend/main.py:57-62](file://backend/main.py#L57-L62)
- [backend/tests/test_api.py:33-37](file://backend/tests/test_api.py#L33-L37)
- [backend/tests/test_api.py:66-69](file://backend/tests/test_api.py#L66-L69)

## Health Check Behavior

### Startup and Model Loading
The FastAPI application uses an async lifespan context manager to load model artifacts before serving requests. If loading succeeds, the artifacts are stored on the application state. If loading fails, the application logs the exception and stores `None` as the artifacts value so that the health route remains observable even when the model cannot be loaded.

```mermaid
sequenceDiagram
participant Process as "Application Process"
participant FastAPI as "FastAPI Lifespan"
participant Loader as "Model Artifact Loader"
participant State as "Application State"
participant Client as "Health Checker"
Process->>FastAPI : Start application
FastAPI->>Loader : Load model artifacts
alt Model loads successfully
Loader-->>FastAPI : ModelArtifacts object
FastAPI->>State : Store artifacts
else Model loading raises an exception
Loader-->>FastAPI : Exception
FastAPI->>State : Store None
FastAPI->>FastAPI : Log loading failure
end
Client->>FastAPI : GET /health
FastAPI-->>Client : 200 or 503 based on artifacts
```

**Diagram sources**
- [backend/main.py:41-49](file://backend/main.py#L41-L49)
- [backend/main.py:57-62](file://backend/main.py#L57-L62)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)

### Health Route Logic
The `/health` handler inspects the application state:
- If `artifacts` is `None`, it raises an HTTP exception with status `503` and a detail message indicating that the model is unavailable.
- Otherwise, it returns a JSON response with `status: "ok"` and `model_loaded: True`.

```mermaid
flowchart TD
Start(["GET /health"]) --> CheckArtifacts["Read app.state.artifacts"]
CheckArtifacts --> IsNone{"Is artifacts None?"}
IsNone --> |Yes| Raise503["Raise HTTPException 503<br/>detail: Model is unavailable"]
IsNone --> |No| ReturnOk["Return JSON<br/>status: ok<br/>model_loaded: true"]
Raise503 --> End(["Response sent"])
ReturnOk --> End
```

**Diagram sources**
- [backend/main.py:57-62](file://backend/main.py#L57-L62)

**Section sources**
- [backend/main.py:41-62](file://backend/main.py#L41-L62)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)

## Response Examples

### Successful Health Check
When the model artifacts load successfully:
- **HTTP status:** `200`
- **JSON body:** Contains `status` set to `ok` and `model_loaded` set to `true`.

This response indicates that the API process is running and the saved model is available for prediction endpoints.

### Unhealthy Health Check
When model loading fails:
- **HTTP status:** `503`
- **JSON body:** Contains a `detail` field describing that the model is unavailable.

This response tells orchestrators and monitors that the process exists but cannot serve prediction workloads until the model issue is resolved.

**Section sources**
- [backend/tests/test_api.py:33-37](file://backend/tests/test_api.py#L33-L37)
- [backend/tests/test_api.py:66-69](file://backend/tests/test_api.py#L66-L69)

## Deployment Monitoring and Service Discovery
The `/health` endpoint supports several operational concerns:

- **Readiness probing:** Kubernetes, Docker Compose, or other orchestrators can use `/health` to determine whether a container should receive traffic. A `200` response means the model is ready; a `503` response means the container should remain out of rotation.
- **Liveness probing:** Because the endpoint is intentionally minimal, it can also help detect whether the application process is alive and able to respond, even if the model is temporarily unavailable.
- **Service discovery dashboards:** The dashboard reads `/health` to display connection and model availability status, allowing operators to see whether the prediction API is connected and whether its model is loaded.
- **Alerting:** Monitoring systems can alert on repeated `503` responses from `/health`, distinguishing model-loading failures from general network unavailability.

```mermaid
graph TB
Orchestrator["Orchestrator or Monitor"] --> HealthProbe["Periodic GET /health"]
HealthProbe --> StatusDecision{"Status Code"}
StatusDecision --> |200| Ready["Mark instance ready"]
StatusDecision --> |503| NotReady["Mark instance not ready"]
Ready --> Dashboard["Dashboard shows connected and model loaded"]
NotReady --> Alert["Alert or retry model loading"]
```

**Diagram sources**
- [backend/main.py:57-62](file://backend/main.py#L57-L62)
- [dashboard/src/App.tsx:111-119](file://dashboard/src/App.tsx#L111-L119)

**Section sources**
- [backend/main.py:41-62](file://backend/main.py#L41-L62)
- [dashboard/src/App.tsx:111-119](file://dashboard/src/App.tsx#L111-L119)

## Containerized Integration Patterns
Common integration patterns for health checking in containerized environments include:

- **Kubernetes readiness probe:** Configure a probe that calls `GET /health`. Treat `200` as ready and `503` as not ready. This prevents routing traffic to containers whose models have not loaded yet.
- **Docker healthcheck:** Use a command or HTTP-based healthcheck against `/health`. Containers returning unhealthy status can be restarted or excluded from service registries.
- **Sidecar or proxy health checks:** Envoy, Nginx, or similar proxies can use `/health` to gate traffic forwarding to backend instances.
- **External monitoring:** Tools such as Prometheus, Datadog, or custom scripts can poll `/health` and record uptime, error rates, and model availability over time.

Because the endpoint returns structured JSON, consumers can inspect both the HTTP status and the `model_loaded` flag for richer diagnostics.

[No sources needed since this section provides general guidance]

## Load Balancer Configuration Guidance
Load balancers and ingress controllers should treat `/health` as a lightweight health signal:

- **Routing rule:** Send `GET /health` to each backend instance.
- **Healthy threshold:** Accept `200` as healthy.
- **Unhealthy threshold:** Reject `503` as unhealthy.
- **Timeouts and intervals:** Keep probes fast and frequent enough to detect model-loading failures quickly without overwhelming the service.
- **Fail-open vs fail-close:** For safety-critical deployments, prefer fail-close: do not send prediction traffic to instances returning `503`.

```mermaid
flowchart TD
LB["Load Balancer"] --> InstanceA["Instance A"]
LB --> InstanceB["Instance B"]
InstanceA --> HealthA["GET /health"]
InstanceB --> HealthB["GET /health"]
HealthA --> ResultA{"200 or 503"}
HealthB --> ResultB{"200 or 503"}
ResultA --> |200| HealthyA["Keep in pool"]
ResultA --> |503| UnhealthyA["Remove from pool"]
ResultB --> |200| HealthyB["Keep in pool"]
ResultB --> |503| UnhealthyB["Remove from pool"]
```

[No sources needed since this diagram shows conceptual load balancer behavior]

## Dashboard and Development Proxy Usage
The dashboard integrates with the prediction API and uses `/health` to reflect runtime state:

- The dashboard fetches `/health` and parses the response to determine whether the API is connected and whether the model is loaded.
- In development, the Vite dev server proxies `/health` to the backend running on `http://127.0.0.1:8000`.
- E2E tests configure a wait URL pointing to `/health`, ensuring the backend is reachable before running UI tests.

```mermaid
sequenceDiagram
participant Browser as "Browser"
participant Vite as "Vite Dev Server"
participant Backend as "FastAPI Backend"
participant Dashboard as "Dashboard UI"
Browser->>Vite : Open dashboard
Vite->>Backend : GET /health (proxied)
Backend-->>Vite : 200 or 503 JSON
Vite-->>Dashboard : Proxied response
Dashboard->>Dashboard : Update connection and model status
```

**Diagram sources**
- [dashboard/src/App.tsx:111-119](file://dashboard/src/App.tsx#L111-L119)
- [dashboard/vite.config.ts:9-12](file://dashboard/vite.config.ts#L9-L12)
- [dashboard/playwright.config.ts:28-29](file://dashboard/playwright.config.ts#L28-L29)

**Section sources**
- [dashboard/src/App.tsx:111-119](file://dashboard/src/App.tsx#L111-L119)
- [dashboard/vite.config.ts:9-12](file://dashboard/vite.config.ts#L9-L12)
- [dashboard/playwright.config.ts:28-29](file://dashboard/playwright.config.ts#L28-L29)

## Troubleshooting Guide

### Symptom: `/health` Returns 503
**Likely causes:**
- The model artifact directory is missing or inaccessible.
- Required files such as `features.json`, `label_mapping.json`, or the serialized pipeline file are missing or malformed.
- The model loader raised an exception during application startup.

**What to check:**
- Confirm that the expected model directory exists under the configured model path.
- Verify that `features.json` contains unique, non-empty feature names.
- Verify that `label_mapping.json` maps class names to integer IDs.
- Confirm that the serialized pipeline exposes a callable `predict` method.
- Review application logs for model loading exceptions.

**Relevant implementation details:**
- The lifespan catches model loading exceptions and stores `None` for artifacts, causing `/health` to return `503`.
- The model loader validates artifact structure and raises descriptive errors when inputs are invalid.

**Section sources**
- [backend/main.py:41-49](file://backend/main.py#L41-L49)
- [backend/main.py:57-62](file://backend/main.py#L57-L62)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)

### Symptom: Dashboard Shows Model Unavailable
**Likely causes:**
- The backend returned `503` from `/health`.
- The development proxy is not forwarding `/health` correctly.
- The backend is unreachable from the dashboard process.

**What to check:**
- Ensure the backend is running and accessible at the expected address.
- Confirm the Vite proxy configuration forwards `/health` to the backend.
- Inspect the dashboard’s parsed health response to verify whether `model_loaded` is `false` or absent.

**Section sources**
- [dashboard/src/App.tsx:111-119](file://dashboard/src/App.tsx#L111-L119)
- [dashboard/vite.config.ts:9-12](file://dashboard/vite.config.ts#L9-L12)

### Symptom: Tests Expect 503 When Model Loading Fails
**Likely causes:**
- The test injects a failing model loader.
- The application correctly marks itself unhealthy when artifacts cannot be loaded.

**What to check:**
- Confirm that the test simulates a model loading failure.
- Confirm that `/health` returns `503` in that scenario.

**Section sources**
- [backend/tests/test_api.py:66-69](file://backend/tests/test_api.py#L66-L69)

## Conclusion
The `/health` endpoint provides a clear, low-cost signal about the operational state of the MQTTGuard prediction API. It distinguishes between process reachability and model availability, making it suitable for readiness probes, liveness checks, monitoring dashboards, and load balancer health policies. By returning `200` with `status: "ok"` and `model_loaded: true` when the model is available, and `503` with a `detail` message when it is not, the endpoint enables reliable automation around deployment, scaling, and recovery workflows.