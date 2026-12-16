# Health Monitoring System

<cite>
**Referenced Files in This Document**
- [App.tsx](file://dashboard/src/App.tsx)
- [main.py](file://backend/main.py)
- [model.py](file://backend/model.py)
- [vite.config.ts](file://dashboard/vite.config.ts)
- [README.md](file://backend/README.md)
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

## Introduction
This document explains the health monitoring system used by the MQTTGuard dashboard to track backend service status and model availability. The dashboard automatically polls the backend `/health` endpoint every 15 seconds, updates a local health state, and renders real-time visual indicators in the sidebar and overview area. The backend FastAPI application reports whether its saved Random Forest model artifacts loaded successfully during startup. Together, these pieces form a simple but robust operational visibility layer for the prediction API.

## Project Structure
The health monitoring implementation spans two parts:

- **Dashboard (frontend)**: React application that periodically calls `/health`, manages connection and model state, and displays color-coded status indicators.
- **Backend (FastAPI)**: Python service that loads model artifacts at startup and exposes `/health` to report readiness.

```mermaid
graph TB
subgraph "Browser"
Dashboard["React Dashboard<br/>App.tsx"]
end
subgraph "Development Server"
Vite["Vite Dev Server<br/>vite.config.ts"]
end
subgraph "Backend Service"
FastAPI["FastAPI App<br/>main.py"]
ModelLoader["Model Loader<br/>model.py"]
end
Dashboard --> |"GET /health every 15s"| Vite
Vite --> |"Proxy"| FastAPI
FastAPI --> |"Load artifacts on startup"| ModelLoader
```

**Diagram sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [vite.config.ts:6-17](file://dashboard/vite.config.ts#L6-L17)
- [main.py:38-62](file://backend/main.py#L38-L62)
- [model.py:34-70](file://backend/model.py#L34-L70)

**Section sources**
- [App.tsx:96-141](file://dashboard/src/App.tsx#L96-L141)
- [main.py:38-62](file://backend/main.py#L38-L62)
- [vite.config.ts:6-17](file://dashboard/vite.config.ts#L6-L17)

## Core Components
The health monitoring system consists of three main components:

| Component | Responsibility | Key Behavior |
|---|---|---|
| Dashboard health polling | Calls `/health` and updates UI state | Polls every 15 seconds; sets connected/disconnected and model loaded/unavailable states |
| Backend health endpoint | Reports API readiness | Returns success when model artifacts are loaded; returns HTTP 503 otherwise |
| Model artifact loader | Loads saved model files at startup | Validates metadata and pipeline before marking the app as ready |

**Section sources**
- [App.tsx:46-51](file://dashboard/src/App.tsx#L46-L51)
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [main.py:57-62](file://backend/main.py#L57-L62)
- [model.py:34-70](file://backend/model.py#L34-L70)

## Architecture Overview
The health check flow is a short request-response cycle repeated on a fixed interval:

```mermaid
sequenceDiagram
participant Browser as "Browser"
participant Dashboard as "React App<br/>App.tsx"
participant Vite as "Vite Proxy<br/>vite.config.ts"
participant Backend as "FastAPI<br/>main.py"
participant Model as "Model Loader<br/>model.py"
Note over Backend,Model : On startup, FastAPI loads model artifacts once.
Backend->>Model : load_artifacts()
alt Artifacts load successfully
Model-->>Backend : ModelArtifacts
else Artifacts fail to load
Model-->>Backend : Exception
Backend->>Backend : Set artifacts = None
end
loop Every 15 seconds
Dashboard->>Vite : GET /health
Vite->>Backend : GET /health
alt Model artifacts available
Backend-->>Vite : {status : ok, model_loaded : true}
Vite-->>Dashboard : 200 JSON
Dashboard->>Dashboard : connected=true, modelLoaded=true
else Model artifacts unavailable
Backend-->>Vite : 503 {detail : "Model is unavailable"}
Vite-->>Dashboard : Error response
Dashboard->>Dashboard : connected=false, modelLoaded=false, error set
end
end
```

**Diagram sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [vite.config.ts:6-17](file://dashboard/vite.config.ts#L6-L17)
- [main.py:41-62](file://backend/main.py#L41-L62)
- [model.py:34-70](file://backend/model.py#L34-L70)

## Detailed Component Analysis

### Dashboard Health State Management
The dashboard maintains a `Health` object with fields for connectivity, model availability, last check time, and optional error text. During component initialization, it performs an immediate health check and then schedules a recurring check every 15 seconds using `setInterval`.

Key behaviors:
- Initial fetch of `/health` occurs immediately.
- A 15-second interval continues polling while the component is mounted.
- Cleanup clears the interval and marks the component inactive to avoid stale state updates.
- Successful responses set `connected` to `true` and derive `modelLoaded` from the backend’s `model_loaded` field.
- Failed responses set `connected` to `false`, clear `modelLoaded`, record the current time, and store an error message.

```mermaid
flowchart TD
Start(["Component mounts"]) --> Fetch["Fetch GET /health"]
Fetch --> ResponseOK{"Response OK?"}
ResponseOK --> |Yes| Parse["Parse JSON body"]
Parse --> UpdateConnected["Set connected=true"]
UpdateConnected --> CheckModel["Set modelLoaded from model_loaded"]
CheckModel --> UpdateTime["Update checkedAt"]
UpdateTime --> Interval["Start 15-second interval"]
ResponseOK --> |No| SetError["Set connected=false<br/>modelLoaded=false<br/>error=message"]
SetError --> Interval
Interval --> NextPoll["Every 15 seconds repeat fetch"]
NextPoll --> End(["Unmount cleans interval"])
```

**Diagram sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

**Section sources**
- [App.tsx:46-51](file://dashboard/src/App.tsx#L46-L51)
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

### Visual Indicators in the Sidebar and Overview
The dashboard renders multiple visual cues based on the health state:

- **Sidebar status indicator**: Shows a colored dot and text describing whether the API is operational, the model is unavailable, or the API is disconnected. It also includes a pulse element to suggest live monitoring.
- **Topbar connection pill**: Displays a green or gray dot with “Backend connected” or “Backend offline.”
- **Overview hero label**: Shows one of three messages:
  - “PREDICTION API CONNECTED” when both connected and model loaded.
  - “MODEL UNAVAILABLE” when connected but model not loaded.
  - “PREDICTION API DISCONNECTED” when not connected.
- **Status cards**:
  - Backend connection card shows “Connected” or “Offline,” with an optional error subtitle.
  - Model availability card shows “Loaded,” “Unavailable,” or “Unknown,” depending on connectivity and model state.
- **Timestamp**: Displays the last successful health check time or indicates that the dashboard is still checking the backend.

These indicators provide immediate feedback about backend connectivity and model loading without requiring users to inspect network requests.

**Section sources**
- [App.tsx:211-219](file://dashboard/src/App.tsx#L211-L219)
- [App.tsx:227-230](file://dashboard/src/App.tsx#L227-L230)
- [App.tsx:308-309](file://dashboard/src/App.tsx#L308-L309)
- [App.tsx:321-334](file://dashboard/src/App.tsx#L321-L334)
- [App.tsx:315-318](file://dashboard/src/App.tsx#L315-L318)

### Backend Health Endpoint
The FastAPI application defines a `/health` endpoint that checks whether model artifacts were successfully loaded during startup. If artifacts are missing, it raises an HTTP 503 error with a detail message. Otherwise, it returns a JSON response indicating that the model is loaded.

Important details:
- The lifespan handler attempts to load model artifacts once when the app starts.
- If loading fails, the app logs the exception and stores `None` for artifacts so the health route remains observable.
- `/health` returns success only when artifacts are present.
- Other endpoints such as `/predict` also guard against missing artifacts and return HTTP 503 when the model is unavailable.

```mermaid
flowchart TD
Startup["FastAPI lifespan startup"] --> LoadArtifacts["load_artifacts()"]
LoadArtifacts --> Loaded{"Artifacts loaded?"}
Loaded --> |Yes| StoreArtifacts["Store ModelArtifacts"]
Loaded --> |No| LogError["Log exception"]
LogError --> SetNone["Set artifacts = None"]
StoreArtifacts --> Ready["App ready"]
SetNone --> Ready
Ready --> HealthRequest["GET /health"]
HealthRequest --> HasArtifacts{"artifacts is None?"}
HasArtifacts --> |Yes| Return503["Return HTTP 503<br/>detail='Model is unavailable'"]
HasArtifacts --> |No| ReturnOk["Return {status:'ok', model_loaded:true}"]
```

**Diagram sources**
- [main.py:41-62](file://backend/main.py#L41-L62)

**Section sources**
- [main.py:38-62](file://backend/main.py#L38-L62)
- [README.md:48-51](file://backend/README.md#L48-L51)

### Model Artifact Loading and Validation
The model loader reads feature names, label mappings, and a serialized pipeline from a fixed model directory. It validates that:
- The model directory exists.
- Feature names are unique, non-empty strings.
- Label mapping maps class names to integer IDs.
- The pipeline has a callable `predict` method.

If any validation fails, `load_artifacts` raises an exception. The FastAPI lifespan catches this exception, logs it, and marks the app as having no usable artifacts.

```mermaid
flowchart TD
Start(["load_artifacts"]) --> CheckDir["Check model directory exists"]
CheckDir --> ReadFiles["Read features.json and label_mapping.json"]
ReadFiles --> LoadPipeline["Load frozen_pipeline.joblib"]
LoadPipeline --> ValidateFeatures["Validate feature list"]
ValidateFeatures --> ValidateLabels["Validate label mapping"]
ValidateLabels --> ValidatePipeline["Validate predict method"]
ValidatePipeline --> Success["Return ModelArtifacts"]
ValidatePipeline --> Failure["Raise validation error"]
```

**Diagram sources**
- [model.py:34-70](file://backend/model.py#L34-L70)

**Section sources**
- [model.py:13-18](file://backend/model.py#L13-L18)
- [model.py:34-70](file://backend/model.py#L34-L70)

### Development Proxy Configuration
During development, the Vite dev server proxies `/health` and `/predict` requests to the backend running at `http://127.0.0.1:8000`. This allows the dashboard to call relative paths like `/health` while the backend runs locally.

**Section sources**
- [vite.config.ts:6-17](file://dashboard/vite.config.ts#L6-L17)

## Dependency Analysis
The health monitoring system has clear separation between frontend state management and backend readiness reporting:

- The dashboard depends on the backend `/health` contract: a successful response contains `status` and `model_loaded`; failures include a `detail` string.
- The backend depends on the model loader to validate and expose model readiness.
- The Vite proxy decouples the dashboard URL space from the backend port during development.

```mermaid
graph LR
AppTSX["App.tsx<br/>Health polling and UI"] --> ViteConfig["vite.config.ts<br/>Dev proxy"]
ViteConfig --> MainPy["main.py<br>/health endpoint"]
MainPy --> ModelPy["model.py<br/>load_artifacts"]
```

**Diagram sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [vite.config.ts:6-17](file://dashboard/vite.config.ts#L6-L17)
- [main.py:57-62](file://backend/main.py#L57-L62)
- [model.py:34-70](file://backend/model.py#L34-L70)

**Section sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [vite.config.ts:6-17](file://dashboard/vite.config.ts#L6-L17)
- [main.py:57-62](file://backend/main.py#L57-L62)
- [model.py:34-70](file://backend/model.py#L34-L70)

## Performance Considerations
- **Polling frequency**: The dashboard polls `/health` every 15 seconds. This balances responsiveness with low backend load.
- **Network overhead**: Each poll is a small HTTP GET request with JSON parsing only on success.
- **Cleanup**: The interval is cleared when the component unmounts, preventing background work after navigation.
- **Backend cost**: The `/health` endpoint does not perform heavy computation; it only checks whether model artifacts are already loaded.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Interpreting Health Status Messages
Use the following guide to interpret what the dashboard is showing:

| Dashboard Indicator | Meaning | Likely Cause |
|---|---|---|
| Sidebar: “API operational” with green dot | Backend reachable and model loaded | Healthy system |
| Sidebar: “Model unavailable” with non-green dot | Backend reachable but model artifacts failed to load | Missing or invalid model files |
| Sidebar: “API disconnected” | Dashboard cannot reach backend | Backend not running, wrong port, or proxy issue |
| Topbar: “Backend offline” | Same as disconnected | Network or backend startup problem |
| Hero label: “PREDICTION API DISCONNECTED” | No successful `/health` response yet | Backend unreachable or still starting |
| Hero label: “MODEL UNAVAILABLE” | Backend responded but model not loaded | Model artifact loading failure |
| Timestamp: “Checking backend…” | First health check has not completed yet | Normal initial state |

### Common Connectivity Issues
- **Backend not running**: Ensure the FastAPI service is started and listening on `http://127.0.0.1:8000`.
- **Wrong port or host**: Confirm the Vite proxy target matches the backend address.
- **CORS or proxy misconfiguration**: In development, `/health` must be proxied to the backend; verify `vite.config.ts`.
- **Stale browser cache**: The dashboard uses `cache: "no-store"` for health requests, so caching should not block fresh status.

### Model Loading Failures
If the backend is reachable but the model is unavailable:
- Verify that the expected model directory exists under the project root.
- Check that `features.json`, `label_mapping.json`, and the serialized pipeline file are present and valid.
- Review backend logs for exceptions raised during artifact loading.
- Remember that a failed model load leaves `/health` returning HTTP 503, which the dashboard interprets as “Model unavailable.”

### Error Handling Summary
- **Network failures**: Dashboard sets `connected=false` and stores an error message.
- **HTTP errors from backend**: Dashboard throws an error using the response’s `detail` field or a generic message when unavailable.
- **Malformed responses**: The dashboard expects JSON with `model_loaded`; if parsing fails, the catch branch treats it as a connection error.
- **Backend 503**: Indicates model artifacts are unavailable; the dashboard shows disconnected behavior until a successful response arrives.

**Section sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [main.py:57-62](file://backend/main.py#L57-L62)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [README.md:48-51](file://backend/README.md#L48-L51)

## Conclusion
The MQTTGuard health monitoring system provides clear, real-time visibility into backend connectivity and model availability. The dashboard’s 15-second polling mechanism keeps the UI synchronized with backend state, while the backend’s startup-time model loading ensures that `/health` accurately reflects readiness. Color-coded indicators in the sidebar and overview make it easy to diagnose whether the system is healthy, waiting for the backend, or experiencing model loading issues. For most operational problems, verifying backend availability, proxy configuration, and model artifact presence resolves the majority of health monitoring failures.