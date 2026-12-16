# Getting Started

<cite>
**Referenced Files in This Document**
- [backend/README.md](file://backend/README.md)
- [dashboard/README.md](file://dashboard/README.md)
- [backend/main.py](file://backend/main.py)
- [backend/requirements.txt](file://backend/requirements.txt)
- [dashboard/package.json](file://dashboard/package.json)
- [src/feature_extractor.py](file://src/feature_extractor.py)
- [models/rf_baseline_seed7/20261015_151127/run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [models/rf_baseline_seed7/20261015_151127/features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Prerequisites](#prerequisites)
4. [Install the Backend FastAPI Service](#install-the-backend-fastapi-service)
5. [Build and Run the React Dashboard](#build-and-run-the-react-dashboard)
6. [Run the Complete System](#run-the-complete-system)
7. [Quick Start: Your First Prediction Request](#quick-start-your-first-prediction-request)
8. [Dashboard Navigation Guide](#dashboard-navigation-guide)
9. [Verification Steps](#verification-steps)
10. [Common Setup Issues](#common-setup-issues)
11. [Architecture Overview](#architecture-overview)
12. [Conclusion](#conclusion)

## Introduction
MQTTGuard provides a prediction service for MQTT traffic using a prebuilt Random Forest model. The repository ships two main user-facing components:

- **Backend**: A FastAPI Python service that loads a frozen ML pipeline and exposes single-row and batch prediction endpoints.
- **Dashboard**: A React + Vite frontend that calls the backend to make predictions, upload feature CSVs, and visualize results.

The backend does not capture live network traffic itself. It consumes feature vectors produced by an external feature extraction process (for example, TShark-based extraction from PCAP files). If you only want to call the API or use the dashboard with existing feature data, you do not need Wireshark/TShark installed. If you also plan to extract features from PCAP files, install TShark as described below.

## Project Structure
At a high level, the relevant parts for getting started are:

| Area | Purpose | Key Files |
|---|---|---|
| Backend | FastAPI service, model loading, prediction endpoints | `backend/main.py`, `backend/requirements.txt` |
| Dashboard | React development server, proxying to backend | `dashboard/package.json`, `dashboard/README.md` |
| Model artifacts | Frozen Random Forest pipeline and metadata | `models/rf_baseline_seed7/20261015_151127/...` |
| Feature extraction (optional) | Extracts 33 TCP/MQTT features from PCAP files using TShark | `src/feature_extractor.py` |

```mermaid
graph TB
User["User"]
Browser["Browser<br/>React Dashboard"]
Backend["FastAPI Backend<br/>/health, /predict, /predict/batch"]
Model["Frozen Model Artifacts<br/>Random Forest Pipeline"]
TShark["TShark / Wireshark<br/>(Optional)"]
PCAP["PCAP File<br/>(Optional)"]
User --> Browser
Browser --> Backend
Backend --> Model
TShark --> PCAP
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [dashboard/README.md:5-19](file://dashboard/README.md#L5-L19)
- [src/feature_extractor.py:33-95](file://src/feature_extractor.py#L33-L95)

**Section sources**
- [backend/README.md:1-23](file://backend/README.md#L1-L23)
- [dashboard/README.md:1-25](file://dashboard/README.md#L1-L25)

## Prerequisites
Before installing MQTTGuard, prepare your environment.

### Required software
| Component | Why it is needed | Minimum guidance |
|---|---|---|
| Python | Runs the FastAPI backend and model-serving dependencies | Use Python 3.x; the project uses a virtual environment |
| Node.js and npm | Builds and runs the React dashboard | Install through your preferred package manager |
| TShark or Wireshark | Optional; required only if you extract features from PCAP files | Make `tshark` available on PATH or known to the extractor |

### Python environment
The backend documentation recommends creating a dedicated virtual environment rather than relying on the repository’s top-level `.venv`. This avoids conflicts between the backend dependencies and other tools.

Recommended steps:
1. Create a backend-specific virtual environment.
2. Activate it.
3. Install the backend requirements from `backend/requirements.txt`.

The pinned backend dependencies include FastAPI, Uvicorn, NumPy, pandas, scikit-learn, and joblib. These versions match the saved model run configuration.

**Section sources**
- [backend/README.md:24-46](file://backend/README.md#L24-L46)
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [models/rf_baseline_seed7/20261015_151127/run_config.json:61-69](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L61-L69)

### Node.js environment
The dashboard uses Vite, React, TypeScript, Playwright, and related tooling. Install dependencies inside the `dashboard` directory before running development or build scripts.

**Section sources**
- [dashboard/README.md:11-19](file://dashboard/README.md#L11-L19)
- [dashboard/package.json:6-26](file://dashboard/package.json#L6-L26)

### TShark and Wireshark (optional)
If you plan to generate feature CSVs from PCAP captures, install Wireshark so that TShark is discoverable. The feature extractor:

- Defaults to finding `tshark` on PATH.
- Can accept an explicit executable path.
- Verifies TShark availability by querying its version.
- Raises clear errors when TShark is missing or fails to respond.

For experimentation scripts in this repository, TShark discovery also checks common Windows installation paths.

**Section sources**
- [src/feature_extractor.py:79-95](file://src/feature_extractor.py#L79-L95)
- [src/feature_extractor.py:115-164](file://src/feature_extractor.py#L115-L164)
- [experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_and_verify.py:34-52](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_and_verify.py#L34-L52)

## Install the Backend FastAPI Service
Follow these steps to set up the backend.

1. Open a terminal at the project root.
2. Create and activate a backend virtual environment.
3. Install backend dependencies:
   - `python -m pip install -r backend\requirements.txt`
4. Start the FastAPI service:
   - `python -m uvicorn backend.main:app --reload`

When the service starts successfully, the interactive API documentation is available at `http://127.0.0.1:8000/docs`.

What happens under the hood:
- On startup, the application attempts to load the frozen model artifacts.
- If loading succeeds, `/health` returns an OK status.
- If loading fails, `/health` returns HTTP 503, and prediction endpoints also return 503 until the model can be loaded.

```mermaid
sequenceDiagram
participant CLI as "Terminal"
participant Uvicorn as "Uvicorn Server"
participant App as "FastAPI App"
participant Model as "Model Artifacts"
CLI->>Uvicorn : Start backend.main : app
Uvicorn->>App : Create app and run lifespan
App->>Model : Load saved pipeline
Model-->>App : Artifacts ready or error
App-->>CLI : Server listening
```

**Diagram sources**
- [backend/main.py:38-55](file://backend/main.py#L38-L55)
- [backend/README.md:42-51](file://backend/README.md#L42-L51)

**Section sources**
- [backend/README.md:24-51](file://backend/README.md#L24-L51)
- [backend/main.py:38-55](file://backend/main.py#L38-L55)

## Build and Run the React Dashboard
The dashboard is a development server that proxies selected backend routes to the local FastAPI service.

Steps:
1. In one terminal, start the backend as described above.
2. In another terminal, navigate to `C:\MQTTGuard\dashboard`.
3. Install dashboard dependencies:
   - `npm install`
4. Start the development server:
   - `npm run dev`
5. Open the URL printed by Vite in your browser.

The dashboard proxies `/health`, `/predict`, and `/predict/batch` to `http://127.0.0.1:8000`. You do not need to configure CORS manually for local development because the Vite dev server forwards those requests.

```mermaid
sequenceDiagram
participant Browser as "Browser"
participant Vite as "Vite Dev Server"
participant Backend as "FastAPI Backend"
Browser->>Vite : Open dashboard page
Vite->>Backend : GET /health
Backend-->>Vite : Health response
Vite-->>Browser : Dashboard UI
Browser->>Vite : Submit prediction
Vite->>Backend : POST /predict
Backend-->>Vite : Prediction result
Vite-->>Browser : Display result
```

**Diagram sources**
- [dashboard/README.md:5-19](file://dashboard/README.md#L5-L19)
- [backend/main.py:57-85](file://backend/main.py#L57-L85)

**Section sources**
- [dashboard/README.md:5-19](file://dashboard/README.md#L5-L19)
- [dashboard/package.json:6-13](file://dashboard/package.json#L6-L13)

## Run the Complete System
To run MQTTGuard end to end:

1. Prepare Python and Node.js.
2. Install backend dependencies into a backend virtual environment.
3. Start the FastAPI backend.
4. Install dashboard dependencies.
5. Start the Vite dashboard.
6. Verify the backend health endpoint.
7. Use the dashboard or call the API directly.

You can think of the system as three layers:

| Layer | Responsibility | Command or action |
|---|---|---|
| External layer | Optional PCAP capture and feature extraction | Install Wireshark/TShark and run your extraction pipeline |
| Backend layer | Loads model and serves prediction APIs | `uvicorn backend.main:app --reload` |
| Frontend layer | Provides a visual interface for predictions and batch analysis | `npm run dev` in `dashboard` |

**Section sources**
- [backend/README.md:24-51](file://backend/README.md#L24-L51)
- [dashboard/README.md:5-19](file://dashboard/README.md#L5-L19)

## Quick Start: Your First Prediction Request
The simplest way to test MQTTGuard is to call the single-row prediction endpoint.

### What the request needs
A prediction request must contain a `features` object with the 33 feature names expected by the saved model. The feature names come from the model metadata file. Values may be JSON strings, numbers, booleans, or null. Extra feature keys are ignored, but unknown category values may be rejected by the frozen encoder.

### How to call it
After starting the backend:

1. Open `http://127.0.0.1:8000/docs`.
2. Expand `POST /predict`.
3. Click **Try it out**.
4. Replace the sample payload with a valid 33-feature row.
5. Click **Execute**.

A successful response contains:
- `prediction`: the predicted class name.
- `class_id`: the corresponding class identifier.

### Batch prediction overview
For larger datasets, use `POST /predict/batch`. Upload a UTF-8 CSV containing all 33 feature columns. The backend processes the file in chunks and returns aggregate counts plus per-record detail for a limited number of rows.

```mermaid
flowchart TD
Start["Start Backend"] --> Health["Check /health"]
Health --> Ready{"Model loaded?"}
Ready --> |No| FixModel["Fix model artifacts or environment"]
Ready --> |Yes| Predict["Call POST /predict"]
Predict --> Valid{"Features valid?"}
Valid --> |No| FixFeatures["Correct feature names and values"]
Valid --> |Yes| Result["Receive prediction and class_id"]
```

**Diagram sources**
- [backend/main.py:57-85](file://backend/main.py#L57-L85)
- [backend/README.md:53-103](file://backend/README.md#L53-L103)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

**Section sources**
- [backend/README.md:53-126](file://backend/README.md#L53-L126)
- [backend/main.py:57-85](file://backend/main.py#L57-L85)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

## Dashboard Navigation Guide
The dashboard provides two primary workflows:

| Page | Action | Backend route | Output |
|---|---|---|---|
| Traffic prediction | Manually supply one feature row | `POST /predict` | Shows the predicted class and class ID |
| Batch analysis | Upload a feature CSV | `POST /predict/batch` | Shows total, classified, rejected counts, distributions, per-record table, and downloadable results |

Key dashboard behaviors:
- Records rejected by the frozen preprocessing are listed with their row number and the encoder’s reason.
- Dataset labels are shown only when the uploaded CSV contains a recognized label column such as `label`, `class`, or `target`.
- The development server proxies prediction requests to the local backend automatically.

```mermaid
flowchart TD
Open["Open Dashboard"] --> Choose["Choose Page"]
Choose --> Single["Traffic Prediction"]
Choose --> Batch["Batch Analysis"]
Single --> Input["Enter Features"]
Input --> Call["Call /predict"]
Call --> ShowSingle["Show Prediction Result"]
Batch --> Upload["Upload Feature CSV"]
Upload --> CallBatch["Call /predict/batch"]
CallBatch --> ShowBatch["Show Counts, Distributions, Results Table"]
```

**Diagram sources**
- [dashboard/README.md:21-25](file://dashboard/README.md#L21-L25)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)

**Section sources**
- [dashboard/README.md:21-25](file://dashboard/README.md#L21-L25)

## Verification Steps
Use these checks to confirm that MQTTGuard is installed and running correctly.

| Check | Expected result |
|---|---|
| Backend starts without model-loading errors | `/health` returns HTTP 200 with `status: ok` |
| Interactive docs load | `http://127.0.0.1:8000/docs` shows Swagger UI |
| Single prediction works | `POST /predict` returns `prediction` and `class_id` |
| Batch prediction works | `POST /predict/batch` returns summary counts and per-record details |
| Dashboard loads | Vite prints a local URL and the UI renders |
| Dashboard calls backend | Network tab shows proxied requests to `/health`, `/predict`, and `/predict/batch` |
| TShark is available (if used) | Feature extractor can query TShark version without error |

If `/health` returns HTTP 503:
- The model artifacts could not be loaded.
- Check that the saved model path exists and is readable.
- Check Python dependency versions against the model run configuration.
- Review backend logs for model-loading exceptions.

**Section sources**
- [backend/README.md:42-51](file://backend/README.md#L42-L51)
- [backend/main.py:41-62](file://backend/main.py#L41-L62)
- [models/rf_baseline_seed7/20261015_151127/run_config.json:61-69](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L61-L69)

## Common Setup Issues
This section addresses frequent problems encountered during setup.

### Backend cannot load the model
Symptoms:
- `/health` returns HTTP 503.
- `/predict` and `/predict/batch` also return 503.

Likely causes:
- Missing or unreadable model artifacts.
- Incompatible Python or library versions.
- Environment variables or working-directory assumptions affecting artifact resolution.

Resolution:
- Confirm the backend virtual environment has the exact dependencies from `backend/requirements.txt`.
- Compare installed versions with the model run configuration.
- Inspect backend logs for the model-loading exception.

**Section sources**
- [backend/main.py:41-49](file://backend/main.py#L41-L49)
- [backend/README.md:42-51](file://backend/README.md#L42-L51)
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [models/rf_baseline_seed7/20261015_151127/run_config.json:61-69](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L61-L69)

### Prediction returns validation or unsupported-value errors
Symptoms:
- HTTP 422 responses.
- Messages about invalid features or unsupported category values.

Likely causes:
- Missing or extra feature keys.
- Wrong data types.
- Category values not present in the frozen model vocabulary.

Resolution:
- Ensure the request includes exactly the 33 feature names defined by the model metadata.
- Use values generated by the same feature extraction process expected by the model.
- Avoid arbitrary categorical strings unless they were seen during model training.

**Section sources**
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/README.md:53-103](file://backend/README.md#L53-L103)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

### Batch upload fails
Symptoms:
- HTTP 413 for oversized files.
- HTTP 422 for non-UTF-8 CSV or invalid schema.

Likely causes:
- CSV exceeds the backend limit.
- CSV is not UTF-8 text.
- CSV lacks required feature columns.

Resolution:
- Keep uploads under the documented size limit.
- Save CSVs as UTF-8.
- Include all 33 feature columns from `features.json`.

**Section sources**
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/README.md:105-126](file://backend/README.md#L105-L126)

### Dashboard cannot reach the backend
Symptoms:
- Dashboard loads but prediction requests fail.
- Network tab shows connection errors to the backend.

Likely causes:
- Backend is not running.
- Backend is listening on a different host or port.
- Proxy configuration mismatch.

Resolution:
- Start the backend before the dashboard.
- Confirm the dashboard proxies to `http://127.0.0.1:8000`.
- Check the backend `/health` endpoint first.

**Section sources**
- [dashboard/README.md:5-19](file://dashboard/README.md#L5-L19)

### TShark is not found
Symptoms:
- Feature extraction raises an error indicating TShark is missing.
- Version check fails.

Likely causes:
- Wireshark/TShark is not installed.
- `tshark` is not on PATH.
- Custom TShark path is incorrect.

Resolution:
- Install Wireshark and ensure `tshark` is accessible.
- For the default extractor, verify PATH resolution.
- For custom usage, pass the correct TShark executable path.

**Section sources**
- [src/feature_extractor.py:79-95](file://src/feature_extractor.py#L79-L95)
- [src/feature_extractor.py:115-164](file://src/feature_extractor.py#L115-L164)

## Architecture Overview
MQTTGuard follows a simple separation of concerns:

- The **frontend** focuses on user interaction and visualization.
- The **backend** owns model loading, input validation, and prediction logic.
- The **model artifacts** are frozen and read-only at runtime.
- **Feature extraction** is optional and external to the core prediction service.

```mermaid
graph TB
subgraph "Frontend"
Dashboard["React Dashboard"]
end
subgraph "Backend"
FastAPI["FastAPI Application"]
Endpoints["Health, Predict, Batch"]
Loader["Model Artifact Loader"]
end
subgraph "Model"
Pipeline["Random Forest Pipeline"]
Metadata["Features and Labels"]
end
subgraph "Optional Data Pipeline"
TShark["TShark"]
PCAP["PCAP Capture"]
CSV["Feature CSV"]
end
Dashboard --> FastAPI
FastAPI --> Endpoints
Endpoints --> Loader
Loader --> Pipeline
Loader --> Metadata
TShark --> PCAP
TShark --> CSV
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [dashboard/README.md:5-25](file://dashboard/README.md#L5-L25)
- [src/feature_extractor.py:33-95](file://src/feature_extractor.py#L33-L95)

## Conclusion
You can get productive with MQTTGuard quickly by focusing on three goals:

1. Install Python dependencies and start the FastAPI backend.
2. Install Node.js dependencies and start the React dashboard.
3. Verify `/health`, then try a single prediction or a batch CSV upload.

If you also need to create features from PCAP files, install TShark and use the provided feature extraction interface. Once the backend is healthy and the dashboard is running, most setup issues reduce to checking environment variables, dependency versions, file encodings, and whether the requested feature values match the frozen model’s expectations.