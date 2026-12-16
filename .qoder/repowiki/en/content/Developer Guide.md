# Developer Guide

<cite>
**Referenced Files in This Document**
- [backend/README.md](file://backend/README.md)
- [dashboard/README.md](file://dashboard/README.md)
- [src/README.md](file://src/README.md)
- [FEATURE_EXTRACTION_README.md](file://FEATURE_EXTRACTION_README.md)
- [mosquitto-test.conf](file://mosquitto-test.conf)
- [backend/main.py](file://backend/main.py)
- [backend/model.py](file://backend/model.py)
- [backend/batch.py](file://backend/batch.py)
- [backend/requirements.txt](file://backend/requirements.txt)
- [src/feature_extractor.py](file://src/feature_extractor.py)
- [src/feature_validator.py](file://src/feature_validator.py)
- [dashboard/src/App.tsx](file://dashboard/src/App.tsx)
- [dashboard/package.json](file://dashboard/package.json)
- [tests/test_feature_extractor.py](file://tests/test_feature_extractor.py)
- [experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Development Environment Setup](#development-environment-setup)
4. [Architecture Overview](#architecture-overview)
5. [Core Components](#core-components)
6. [Detailed Component Analysis](#detailed-component-analysis)
7. [Coding Standards and Contribution Workflow](#coding-standards-and-contribution-workflow)
8. [Debugging, Profiling, and Performance Analysis](#debugging-profiling-and-performance-analysis)
9. [Extending Functionality and Backwards Compatibility](#extending-functionality-and-backwards-compatibility)
10. [Code Review, Commit Conventions, and Documentation Standards](#code-review-commit-conventions-and-documentation-standards)
11. [Troubleshooting Guide](#troubleshooting-guide)
12. [Conclusion](#conclusion)

## Introduction
MQTTGuard is a research-oriented MQTT anomaly detection system that combines offline PCAP feature extraction, a frozen Random Forest prediction service, and an interactive dashboard. The current codebase focuses on:
- Extracting exactly 33 TCP/MQTT features from PCAP files using TShark.
- Serving predictions through a FastAPI endpoint without training or modifying the saved model.
- Providing a React/Vite dashboard for single-row traffic prediction, batch CSV analysis, baseline metrics, and attack category exploration.
- Maintaining strict compatibility with the saved preprocessing pipeline and model artifacts.

This guide explains how to set up the environment, understand the architecture, extend functionality safely, debug issues, and contribute following project conventions.

## Project Structure
The repository is organized by functional area:
- `backend/`: FastAPI prediction service, model artifact loader, and batch CSV classifier.
- `src/`: Offline PCAP feature extraction engine and validation utilities.
- `dashboard/`: React frontend for live inference, batch analysis, and evaluation visualization.
- `models/`: Saved Random Forest pipeline and metadata used by the backend.
- `experiments/`: Research notes, golden fixture design, and experimental scripts.
- `tests/`: Python unit tests for the feature extraction engine.
- Root-level configuration and helper files such as `mosquitto-test.conf`, evaluation scripts, and documentation.

```mermaid
graph TB
subgraph "Frontend"
Dashboard["React Dashboard<br/>Vite development server"]
end
subgraph "Backend"
API["FastAPI App<br/>/health, /predict, /predict/batch"]
ModelLoader["Model Artifacts Loader<br/>features.json, label_mapping.json,<br/>frozen_pipeline.joblib"]
BatchProcessor["Batch CSV Classifier<br/>chunked classification"]
end
subgraph "Feature Extraction"
Extractor["TShark Feature Extractor<br/>33 TCP/MQTT fields"]
Validator["Feature Validator<br/>column/value/category checks"]
end
subgraph "External Tools"
TShark["TShark / Wireshark CLI"]
Mosquitto["Mosquitto Test Broker<br/>port 1884"]
end
subgraph "Artifacts"
RFModel["Random Forest Pipeline<br/>Saved model directory"]
end
Dashboard --> API
API --> ModelLoader
API --> BatchProcessor
Extractor --> TShark
Validator --> RFModel
BatchProcessor --> ModelLoader
Mosquitso["Mosquitto Test Broker"] -.-> Extractor
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:13-70](file://backend/model.py#L13-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [src/feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [src/feature_validator.py:37-100](file://src/feature_validator.py#L37-L100)
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

**Section sources**
- [backend/README.md:1-23](file://backend/README.md#L1-L23)
- [dashboard/README.md:1-25](file://dashboard/README.md#L1-L25)
- [src/README.md:1-14](file://src/README.md#L1-L14)

## Development Environment Setup
MQTTGuard has three main runtime surfaces:
- Backend prediction API.
- Frontend dashboard.
- Offline feature extraction engine.

### Backend Setup
Install the backend dependencies into a virtual environment and run the FastAPI service:
- Create and activate a virtual environment.
- Install `backend/requirements.txt`.
- Start the API with Uvicorn.
- Open the generated OpenAPI documentation at `/docs`.

The backend loads the saved model once during startup. If loading fails, `/health` returns HTTP 503 and prediction endpoints also return 503 until the model becomes available.

**Section sources**
- [backend/README.md:24-51](file://backend/README.md#L24-L51)
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [backend/main.py:38-62](file://backend/main.py#L38-L62)

### Dashboard Setup
Run the dashboard from the project root:
- Start the FastAPI backend first.
- Install Node dependencies in `dashboard/`.
- Run the Vite development server.
- The dashboard proxies `/health`, `/predict`, and `/predict/batch` to the local backend.

End-to-end browser tests use Playwright and Chromium. They start the backend using the repository’s Python executable and reuse existing services on the expected ports.

**Section sources**
- [dashboard/README.md:1-25](file://dashboard/README.md#L1-L25)
- [dashboard/package.json:6-13](file://dashboard/package.json#L6-L13)

### Feature Extraction Engine Setup
The extraction engine requires:
- Python 3.9+.
- `pandas`.
- TShark from Wireshark.

Installation steps include installing Python dependencies, installing TShark for your platform, verifying `tshark -v`, and running the command-line extractor. Validation against the trained model’s preprocessing is optional but recommended when checking compatibility.

**Section sources**
- [src/README.md:105-150](file://src/README.md#L105-L150)
- [FEATURE_EXTRACTION_README.md:9-42](file://FEATURE_EXTRACTION_README.md#L9-L42)

### Local MQTT Broker for Testing
A minimal Mosquitto test configuration listens on port 1884 with anonymous access disabled persistence. Use this only for controlled testing; do not expose it publicly.

**Section sources**
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

## Architecture Overview
MQTTGuard separates data preparation, model serving, and user interaction:

| Layer | Responsibility | Key Files |
|---|---|---|
| Frontend | User input, CSV upload, result visualization, health monitoring | `dashboard/src/App.tsx`, `dashboard/package.json` |
| Backend API | Request validation, model loading, single-row prediction, chunked batch classification | `backend/main.py`, `backend/model.py`, `backend/batch.py` |
| Feature Extraction | TShark-based field extraction and column/value validation | `src/feature_extractor.py`, `src/feature_validator.py` |
| Model Artifacts | Frozen Random Forest pipeline and metadata | `models/rf_baseline_seed7/20261015_151127` |
| External Tools | Packet parsing and protocol dissection | TShark/Wireshark |
| Optional Broker | Controlled MQTT traffic generation | `mosquitto-test.conf` |

```mermaid
sequenceDiagram
participant Dev as "Developer"
participant Dashboard as "Dashboard"
participant API as "FastAPI"
participant Model as "Model Artifacts"
participant Batch as "Batch Processor"
participant Extractor as "Feature Extractor"
participant TShark as "TShark"
Dev->>Extractor : "Extract features from PCAP"
Extractor->>TShark : "Run field extraction"
TShark-->>Extractor : "CSV with 33 features"
Extractor-->>Dev : "Output CSV + validation report"
Dev->>Dashboard : "Submit feature row or CSV"
Dashboard->>API : "POST /predict or /predict/batch"
API->>Model : "Load frozen pipeline and metadata"
Model-->>API : "Predicted class or batch summary"
API-->>Dashboard : "Prediction result or batch report"
```

**Diagram sources**
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [backend/main.py:64-121](file://backend/main.py#L64-L121)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)

## Core Components
### Prediction API
The FastAPI application creates an app with lifespan-based model loading and exposes:
- `GET /health`: Reports whether the saved model loaded successfully.
- `POST /predict`: Accepts one JSON object with all required feature names and returns a predicted class name and class ID.
- `POST /predict/batch`: Accepts raw UTF-8 CSV as the request body and returns a structured batch summary.

The API rejects unknown extra keys in single-row requests and maps model errors to appropriate HTTP status codes.

**Section sources**
- [backend/main.py:30-85](file://backend/main.py#L30-L85)
- [backend/main.py:87-123](file://backend/main.py#L87-L123)

### Model Artifacts Loader
The model loader reads:
- `features.json`: Ordered list of 33 feature names.
- `label_mapping.json`: Mapping from class names to integer IDs.
- `frozen_pipeline.joblib`: Serialized scikit-learn pipeline.

It validates metadata structure and ensures the pipeline exposes a callable `predict` method before exposing it to the API.

**Section sources**
- [backend/model.py:13-70](file://backend/model.py#L13-L70)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)

### Batch CSV Classifier
The batch processor:
- Rejects empty or non-UTF-8 uploads.
- Requires all 33 model feature columns.
- Optionally recognizes a dataset label column.
- Classifies rows in chunks of 2000.
- Falls back to per-row classification when a chunk fails, preserving rejection reasons.
- Returns aggregate counts, per-class distribution, processing time, and traceable per-record detail.

**Section sources**
- [backend/batch.py:21-69](file://backend/batch.py#L21-L69)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-206](file://backend/batch.py#L168-L206)

### Feature Extraction Engine
The extraction engine:
- Loads either default 33-feature definitions or a custom `features.json`.
- Verifies TShark installation and caches its version string.
- Builds a TShark command with display filters, field exports, and optional decode-as mappings.
- Parses tabular output into a pandas DataFrame.
- Validates column count, missing columns, unexpected columns, and ordering.
- Writes CSV output and reports extraction results.

**Section sources**
- [src/feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [src/feature_extractor.py:115-164](file://src/feature_extractor.py#L115-L164)
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_extractor.py:273-380](file://src/feature_extractor.py#L273-L380)

### Feature Validator
The validator checks extracted features against the expected schema and optionally against saved preprocessing categories:
- Column presence, count, unexpected columns, and ordering.
- Empty rows and missing value statistics.
- Numeric range sanity checks.
- Unseen categorical values compared to saved vocabularies.
- Human-readable and JSON reports.

**Section sources**
- [src/feature_validator.py:37-100](file://src/feature_validator.py#L37-L100)
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [src/feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [src/feature_validator.py:350-436](file://src/feature_validator.py#L350-L436)

### Dashboard Frontend
The dashboard provides:
- Health polling for the backend.
- Traffic prediction form with typed feature inputs.
- Batch CSV upload and result table.
- Baseline performance view and attack category reference.
- Provenance-aware sample loading from CSV rows.

**Section sources**
- [dashboard/src/App.tsx:96-255](file://dashboard/src/App.tsx#L96-L255)
- [dashboard/src/App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [dashboard/src/App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)

## Detailed Component Analysis

### Backend API Flow
The API lifecycle loads model artifacts once, then routes requests to either single-row prediction or batch classification. Errors are converted into explicit HTTP responses so the dashboard can distinguish client input problems from server failures.

```mermaid
sequenceDiagram
participant Client as "Client or Dashboard"
participant FastAPI as "FastAPI Router"
participant Lifespan as "Startup Lifespan"
participant Model as "Model Loader"
participant Predictor as "Single-Row Predictor"
participant Batch as "Batch Analyzer"
Client->>FastAPI : "GET /health"
FastAPI->>Lifespan : "Check loaded artifacts"
Lifespan-->>FastAPI : "Artifacts available or None"
FastAPI-->>Client : "200 OK or 503 Service Unavailable"
Client->>FastAPI : "POST /predict"
FastAPI->>Predictor : "Validate features and predict"
Predictor-->>FastAPI : "Class name and ID"
FastAPI-->>Client : "200 OK"
Client->>FastAPI : "POST /predict/batch"
FastAPI->>Batch : "Parse CSV and classify chunks"
Batch-->>FastAPI : "BatchSummary"
FastAPI-->>Client : "200 OK"
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)

**Section sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)

### Batch Classification Algorithm
Batch classification uses chunked processing to avoid loading entire large CSVs into memory unnecessarily. When chunk prediction fails due to incompatible rows, it retries row by row to attribute rejections precisely.

```mermaid
flowchart TD
Start(["Start analyse_csv"]) --> ReadHeader["Read CSV header"]
ReadHeader --> ValidateColumns{"All 33 model features present?"}
ValidateColumns --> |No| RaiseInvalid["Raise InvalidCsvError"]
ValidateColumns --> |Yes| DetectLabel["Detect label column if unambiguous"]
DetectLabel --> ChunkReader["Read CSV in chunks"]
ChunkReader --> PredictChunk["Predict chunk with pipeline.predict"]
PredictChunk --> ChunkSuccess{"Chunk succeeded?"}
ChunkSuccess --> |Yes| MapResults["Map class IDs to names"]
ChunkSuccess --> |No| FallbackRows["Retry each row individually"]
FallbackRows --> RecordRejection["Record rejection reason"]
MapResults --> Accumulate["Accumulate counts and records"]
RecordRejection --> Accumulate
Accumulate --> NextChunk{"More chunks?"}
NextChunk --> |Yes| ChunkReader
NextChunk --> |No| BuildSummary["Build BatchSummary"]
BuildSummary --> End(["Return summary"])
```

**Diagram sources**
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-196](file://backend/batch.py#L168-L196)

**Section sources**
- [backend/batch.py:71-206](file://backend/batch.py#L71-L206)

### Feature Extraction Command Building
The extractor constructs a deterministic TShark command:
- Input file path.
- Optional decode-as mapping.
- Display filter.
- Field export mode with CSV-like formatting.
- One `-e` argument per required feature.

```mermaid
flowchart TD
Init["Initialize FeatureExtractor"] --> LoadFeatures["Load features from JSON or defaults"]
LoadFeatures --> VerifyTShark["Verify TShark version"]
VerifyTShark --> BuildCmd["Build TShark command"]
BuildCmd --> AddDecodeAs{"decode_as provided?"}
AddDecodeAs --> |Yes| AppendDecode["Append -d mapping"]
AddDecodeAs --> |No| AddFilter["Add display filter"]
AppendDecode --> AddFilter
AddFilter --> AddFields["Append -e for each feature"]
AddFields --> Execute["Execute subprocess.run"]
Execute --> ParseOutput["Parse CSV output into DataFrame"]
ParseOutput --> ValidateCols["Validate column count and order"]
ValidateCols --> WriteCSV["Write output CSV"]
```

**Diagram sources**
- [src/feature_extractor.py:79-113](file://src/feature_extractor.py#L79-L113)
- [src/feature_extractor.py:115-164](file://src/feature_extractor.py#L115-L164)
- [src/feature_extractor.py:273-295](file://src/feature_extractor.py#L273-L295)
- [src/feature_extractor.py:297-380](file://src/feature_extractor.py#L297-L380)

**Section sources**
- [src/feature_extractor.py:79-380](file://src/feature_extractor.py#L79-L380)

### Dashboard Prediction Form
The dashboard enforces feature contracts before sending requests:
- All 33 features must be filled.
- Mixed-type features allow choosing numeric or string input.
- Known categories restrict selection where applicable.
- Numeric values must be finite and may require integers.
- The response shape is validated before displaying prediction results.

```mermaid
sequenceDiagram
participant User as "User"
participant Form as "Prediction Form"
participant Metadata as "Model Metadata"
participant API as "FastAPI /predict"
User->>Form : "Enter feature values"
Form->>Metadata : "Resolve feature types and known values"
Form->>Form : "Validate required fields and types"
Form->>API : "POST /predict with features object"
API-->>Form : "prediction and class_id"
Form-->>User : "Show predicted class and class ID"
```

**Diagram sources**
- [dashboard/src/App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)

**Section sources**
- [dashboard/src/App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)

## Coding Standards and Contribution Workflow
### Code Organization
- Keep backend logic focused on API routing, request validation, model loading, and batch processing.
- Keep feature extraction logic isolated under `src/` with clear separation between TShark execution, parsing, and validation.
- Keep dashboard UI logic separate from backend implementation; communicate via REST endpoints.
- Place tests near the code they exercise: backend tests under `backend/tests`, Python engine tests under `tests`.

### Python Style and Dependencies
- Use type hints and structured models (Pydantic, dataclasses).
- Pin dependency versions in `backend/requirements.txt` to match the saved model environment.
- Avoid importing heavy libraries inside hot paths unless necessary; the current code already defers some imports.

### JavaScript/TypeScript Style and Dependencies
- Use React components and TypeScript for type safety.
- Keep dashboard scripts declarative: dev, build, preview, unit tests, and Playwright E2E tests.
- Do not hardcode absolute paths in shared modules; rely on Vite proxying and environment variables where needed.

### Testing Strategy
- Backend tests should mock model loading to avoid requiring the full model artifact tree.
- Feature extraction tests should mock TShark subprocess calls and validate command construction, parsing, and error handling.
- Dashboard unit tests cover CSV tools and batch helpers; E2E tests cover real backend integration.

**Section sources**
- [backend/README.md:18-23](file://backend/README.md#L18-L23)
- [dashboard/package.json:6-13](file://dashboard/package.json#L6-L13)
- [tests/test_feature_extractor.py:1-20](file://tests/test_feature_extractor.py#L1-L20)

## Debugging, Profiling, and Performance Analysis
### Backend Debugging
- Use Uvicorn reload mode during development.
- Inspect `/health` to confirm model loading.
- Check logs for model load failures, prediction failures, and batch prediction failures.
- For batch issues, inspect the `rejected` list and `rejection_reason` fields to identify encoder or preprocessing failures.

**Section sources**
- [backend/README.md:42-51](file://backend/README.md#L42-L51)
- [backend/main.py:41-83](file://backend/main.py#L41-L83)
- [backend/batch.py:117-145](file://backend/batch.py#L117-L145)

### Feature Extraction Debugging
- Verify TShark installation and version before running extraction.
- Use display filters to reduce packet scope.
- Inspect warnings about missing MQTT packets, unexpected file extensions, or column mismatches.
- Use the validation report to detect unseen categories and missing values.

**Section sources**
- [src/README.md:397-443](file://src/README.md#L397-L443)
- [src/feature_extractor.py:115-164](file://src/feature_extractor.py#L115-L164)
- [src/feature_extractor.py:237-248](file://src/feature_extractor.py#L237-L248)
- [src/feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)

### Dashboard Debugging
- Confirm the dashboard can reach `/health`.
- Check network requests for `/predict` and `/predict/batch`.
- Use the CSV sample loader to verify feature mapping and ground-truth labels.
- Review the connection pill and sidebar health indicator for backend status.

**Section sources**
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [dashboard/src/App.tsx:443-551](file://dashboard/src/App.tsx#L443-L551)

### Performance Considerations
- Batch classification processes CSVs in chunks of 2000 rows.
- Per-record detail is limited to the first 20,000 rows and the first 500 rejections.
- Upload size is capped at 50 MB.
- Feature extraction throughput depends on TShark performance and PCAP size.
- Large PCAPs may consume significant memory when pandas reads the output CSV for validation.

**Section sources**
- [backend/batch.py:21-24](file://backend/batch.py#L21-L24)
- [backend/batch.py:147-165](file://backend/batch.py#L147-L165)
- [src/README.md:469-496](file://src/README.md#L469-L496)

## Extending Functionality and Backwards Compatibility
### Adding New Features
- If adding new model features, update the exact 33-feature contract carefully. The current extractor and validator both encode the expected feature list.
- Any change to feature names, order, or semantics requires matching updates in:
  - Feature extraction defaults.
  - Feature validation expectations.
  - Backend model metadata loading.
  - Dashboard feature metadata and input forms.
- Prefer introducing a migration layer rather than silently changing the frozen model contract.

### Adding New Prediction Classes
- Update `label_mapping.json` and ensure the saved pipeline supports the new class.
- Update dashboard category definitions and baseline evaluation data.
- Ensure batch summaries correctly map legitimate vs suspicious classes.

### Extending the Batch API
- Extend `BatchSummary` fields only when the response contract remains backwards compatible.
- Preserve `row_number` stability so clients can trace results back to source CSV rows.
- Keep rejection reasons attached to rejected records.

### Extending the Feature Extraction Engine
- Add new TShark fields only if they remain compatible with the model contract.
- Preserve empty-string handling for absent packet-specific features.
- Maintain strict validation of column count and ordering.

**Section sources**
- [src/feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [src/feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [backend/model.py:46-70](file://backend/model.py#L46-L70)
- [backend/batch.py:51-69](file://backend/batch.py#L51-L69)
- [dashboard/src/App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)

## Code Review, Commit Conventions, and Documentation Standards
### Code Review Checklist
- Does the change preserve the 33-feature contract?
- Are model artifacts treated as frozen and never refit or rewritten?
- Are error messages safe and not leaking internal exceptions?
- Are tests updated for new behavior?
- Is documentation updated for setup, usage, or API changes?
- Are external tool dependencies (TShark, Mosquitto) documented when relevant?

### Commit Conventions
- Use clear commit messages describing the component changed and why.
- Separate infrastructure changes (dependencies, configs) from feature changes.
- Reference related experiments or design documents when extending protocol handling or fixtures.

### Documentation Standards
- Keep README files aligned with actual commands and paths.
- Document assumptions about TShark behavior, especially around malformed packets and multi-PDU frames.
- Treat experimental design documents as authoritative references for future protocol and fixture work.

**Section sources**
- [backend/README.md:1-23](file://backend/README.md#L1-L23)
- [src/README.md:1-14](file://src/README.md#L1-L14)
- [experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md:13-33](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L13-L33)

## Troubleshooting Guide
### Backend Issues
- **Model unavailable**: `/health` returns 503. Check model directory existence and artifact integrity.
- **Invalid features**: Single-row prediction returns 422 when required features are missing or have unsupported types.
- **Unsupported feature values**: Frozen preprocessing rejects unseen categories; fix input data or retrain the model.
- **Batch upload too large**: Requests over 50 MB return 413.
- **Non-UTF-8 CSV**: Batch endpoint rejects binary or invalid text uploads.

**Section sources**
- [backend/main.py:57-83](file://backend/main.py#L57-L83)
- [backend/main.py:98-121](file://backend/main.py#L98-L121)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)

### Feature Extraction Issues
- **TShark not found**: Install Wireshark/TShark or provide the correct path.
- **TShark version check failed**: Verify `tshark -v` works manually.
- **No MQTT packets found**: Adjust display filter or verify capture contains MQTT traffic.
- **Unseen categories**: Indicates protocol version or vocabulary mismatch; filter traffic or retrain.
- **Column count mismatch**: TShark version or filter may not support all fields.

**Section sources**
- [src/README.md:397-443](file://src/README.md#L397-L443)
- [src/feature_extractor.py:115-164](file://src/feature_extractor.py#L115-L164)

### Dashboard Issues
- **Backend disconnected**: Ensure FastAPI is running and reachable at the expected URL.
- **Evaluation data not loaded**: Check static data files under `dashboard/public/data`.
- **E2E tests fail**: Verify Playwright Chromium installation and Python executable path.

**Section sources**
- [dashboard/README.md:26-50](file://dashboard/README.md#L26-L50)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

### Golden Fixture and Protocol Edge Cases
Golden fixture design emphasizes deterministic verification of TCP reassembly, MQTT framing, malformed packets, and conditional feature applicability. Important constraints include:
- One reconstructed MQTT PDU is the atomic prediction unit.
- Missingness states must be preserved and not coerced silently.
- Malformed packets should preserve independently decoded TCP features while marking application-layer features as unable to decode.
- Multi-PDU frames require detailed TShark output methods for accurate counting.

**Section sources**
- [experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md:13-33](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L13-L33)
- [experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md:636-710](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L710)

## Conclusion
MQTTGuard’s current architecture cleanly separates offline feature extraction, frozen-model prediction, and interactive visualization. Contributors should prioritize:
- Preserving the 33-feature contract.
- Treating model artifacts as immutable.
- Using TShark and validation tools responsibly.
- Writing tests that cover error paths and edge cases.
- Documenting assumptions about external tools and protocol behavior.

When extending the system, treat backward compatibility as a first-class requirement. Changes to features, classes, or protocol handling should be coordinated across extraction, validation, backend, and dashboard layers, and should be supported by tests and documentation.