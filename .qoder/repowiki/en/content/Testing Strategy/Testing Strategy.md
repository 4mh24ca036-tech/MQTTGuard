# Testing Strategy

<cite>
**Referenced Files in This Document**   
- [test_api.py](file://backend/tests/test_api.py)
- [test_batch.py](file://backend/tests/test_batch.py)
- [batchTools.test.mjs](file://dashboard/tests/batchTools.test.mjs)
- [csvTools.test.mjs](file://dashboard/tests/csvTools.test.mjs)
- [dashboard.spec.ts](file://dashboard/tests/e2e/dashboard.spec.ts)
- [test_feature_extractor.py](file://tests/test_feature_extractor.py)
- [test_feature_validator.py](file://tests/test_feature_validator.py)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md)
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
This document explains MQTTGuard’s multi-layered testing strategy and how it is implemented across the backend, dashboard utilities, feature extraction pipeline, and end-to-end UI flows. It covers:

- Backend unit tests for FastAPI endpoints and batch CSV processing.
- Frontend component tests for batch result formatting and CSV sample mapping.
- End-to-end Playwright tests for dashboard navigation, prediction, and batch analysis.
- Test data management using golden fixture design, real CSV samples, and synthetic fixtures.
- Patterns for API validation, feature extraction logic verification, and UI interaction testing.
- Guidance for writing new tests, maintaining test data, debugging failures, and integrating with continuous integration.

The goal is to make the testing approach reproducible, deterministic where possible, and resilient to environment differences such as missing external tools or model artifacts.

## Project Structure
MQTTGuard organizes tests by layer and technology:

| Layer | Location | Purpose |
|---|---|---|
| Backend API unit tests | `backend/tests` | Validate FastAPI endpoints, error handling, and batch CSV processing using a stubbed model pipeline. |
| Feature extraction unit tests | `tests` | Validate PCAP parsing, TShark command building, output parsing, column validation, and CLI behavior without requiring live TShark execution. |
| Dashboard utility tests | `dashboard/tests` | Validate frontend helpers for CSV validation, result CSV generation, class distribution, and row mapping against model metadata. |
| Dashboard E2E tests | `dashboard/tests/e2e` | Validate user workflows through Playwright, including health checks, traffic prediction, and batch analysis. |
| Golden fixture design | `experiments/phase_3b_golden_fixtures` | Define deterministic PCAP fixture contracts, expected PDU counts, missingness states, and independent verification strategies. |

```mermaid
graph TB
subgraph "Backend"
B_API["FastAPI /health<br/>and /predict"]
B_BATCH["Batch CSV endpoint"]
B_TESTS["backend/tests"]
end
subgraph "Feature Pipeline"
F_EXTRACT["PCAP feature extraction"]
F_VALIDATE["Feature compatibility validation"]
F_TESTS["tests"]
end
subgraph "Dashboard"
D_UTILS["Frontend utilities"]
D_E2E["Playwright E2E"]
D_TESTS["dashboard/tests"]
end
subgraph "Golden Fixtures"
G_DESIGN["Fixture contract and expected outputs"]
end
B_TESTS --> B_API
B_TESTS --> B_BATCH
F_TESTS --> F_EXTRACT
F_TESTS --> F_VALIDATE
D_TESTS --> D_UTILS
D_E2E --> D_UTILS
D_E2E --> B_API
G_DESIGN --> F_EXTRACT
G_DESIGN --> F_VALIDATE
```

**Diagram sources**
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)

**Section sources**
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)

## Core Components
The testing strategy centers on four core components:

1. **Backend API tests**: Use `TestClient` to exercise `/health`, `/predict`, and `/predict/batch`. They inject a stub pipeline to avoid loading heavy model artifacts while still validating request validation, response shape, and error propagation.
2. **Feature extraction and validation tests**: Mock subprocess calls and file I/O to validate TShark command construction, output parsing, column validation, category checking, and report generation.
3. **Dashboard utility tests**: Validate CSV file selection rules, result CSV generation, class ordering, percentage calculations, and CSV sample mapping against model metadata.
4. **End-to-end dashboard tests**: Drive the UI through Playwright, verify sidebar navigation, backend connectivity, single-row prediction, and full CSV batch analysis.

Key patterns include:
- Stubbing model pipelines instead of loading frozen artifacts when not required.
- Skipping tests when optional assets are unavailable.
- Using explicit fixtures and synthetic CSVs for deterministic assertions.
- Routing or mocking network responses in E2E tests to simulate backend errors.

**Section sources**
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)

## Architecture Overview
The testing architecture mirrors the application layers:

```mermaid
sequenceDiagram
participant TestRunner as "Test Runner"
participant BackendTests as "Backend Tests"
participant DashboardTests as "Dashboard Tests"
participant FeatureTests as "Feature Tests"
participant FastAPI as "FastAPI App"
participant ModelArtifacts as "Model Artifacts"
participant TShark as "TShark (Mocked)"
participant Browser as "Playwright Browser"
TestRunner->>BackendTests : Run API and batch tests
BackendTests->>FastAPI : Create app with stub model loader
BackendTests->>FastAPI : Send /health, /predict, /predict/batch
FastAPI->>ModelArtifacts : Load or reject model
ModelArtifacts-->>FastAPI : Predictions or errors
FastAPI-->>BackendTests : JSON responses
TestRunner->>FeatureTests : Run extraction and validation tests
FeatureTests->>TShark : Mock version check and field export
FeatureTests->>FeatureTests : Parse CSV, validate columns, categories
FeatureTests-->>TestRunner : Reports and summaries
TestRunner->>DashboardTests : Run E2E tests
DashboardTests->>Browser : Open dashboard pages
Browser->>FastAPI : Health and prediction requests
FastAPI-->>Browser : Status and predictions
Browser-->>DashboardTests : UI assertions
```

**Diagram sources**
- [test_api.py:25-30](file://backend/tests/test_api.py#L25-L30)
- [test_batch.py:48-52](file://backend/tests/test_batch.py#L48-L52)
- [test_feature_extractor.py:84-145](file://tests/test_feature_extractor.py#L84-L145)
- [test_feature_validator.py:24-78](file://tests/test_feature_validator.py#L24-L78)
- [dashboard.spec.ts:35-81](file://dashboard/tests/e2e/dashboard.spec.ts#L35-L81)

## Detailed Component Analysis

### Backend API Unit Tests
The backend tests focus on three areas:

- **Health endpoint**: Confirms that the app reports whether the model is loaded.
- **Single prediction endpoint**: Validates input schema enforcement, ignored extra fields, nested value rejection, and safe error responses.
- **Batch endpoint**: Validates CSV upload, row-level classification, rejected rows, label column detection, chunking behavior, and serialization.

```mermaid
flowchart TD
Start(["Request Received"]) --> ValidateInput["Validate Request Schema"]
ValidateInput --> InputValid{"Input Valid?"}
InputValid --> |No| Return422["Return 422 Validation Error"]
InputValid --> |Yes| LoadModel["Load Model Artifacts"]
LoadModel --> ModelLoaded{"Model Available?"}
ModelLoaded --> |No| Return503["Return 503 Service Unavailable"]
ModelLoaded --> |Yes| Predict["Run Pipeline Predict"]
Predict --> PredictSuccess{"Prediction Succeeded?"}
PredictSuccess --> |No| Return500["Return 500 Prediction Failed"]
PredictSuccess --> |Yes| ReturnOK["Return Class Name and ID"]
```

**Diagram sources**
- [test_api.py:33-47](file://backend/tests/test_api.py#L33-L47)
- [test_api.py:66-89](file://backend/tests/test_api.py#L66-L89)
- [test_batch.py:55-90](file://backend/tests/test_batch.py#L55-L90)

Key behaviors validated:

| Scenario | Expected Behavior |
|---|---|
| Missing required features | 422 with detail mentioning the missing field. |
| Nested unexpected feature values | 422 validation error. |
| Model load failure | 503 on health and prediction endpoints. |
| Internal prediction exception | 500 with safe detail message. |
| Batch CSV with unseen category | Row marked rejected with reason preserved. |
| Batch summary truncation | Total counts remain accurate even if result rows are capped. |

**Section sources**
- [test_api.py:33-89](file://backend/tests/test_api.py#L33-L89)
- [test_batch.py:55-187](file://backend/tests/test_batch.py#L55-L187)

### Batch Processing Logic Tests
The batch tests cover both HTTP-level behavior and direct `analyse_csv` logic. They assert:

- Every record is classified or explicitly rejected.
- Rejected rows retain row identity and rejection reasons.
- Missing required CSV columns produce validation errors.
- Empty uploads are rejected.
- Label column detection works only when unambiguous.
- Chunking preserves contiguous row numbers and correct totals.
- Summary serialization round-trips through JSON.

```mermaid
flowchart TD
Upload["Upload CSV"] --> ParseCSV["Parse CSV Rows"]
ParseCSV --> RequiredColumns{"Required Columns Present?"}
RequiredColumns --> |No| RejectCSV["Reject with Validation Error"]
RequiredColumns --> |Yes| ChunkRows["Process in Chunks"]
ChunkRows --> ClassifyRow["Classify Each Row"]
ClassifyRow --> RowOk{"Row Classified?"}
RowOk --> |No| MarkRejected["Mark Row Rejected"]
RowOk --> |Yes| AddRecord["Add Classified Record"]
MarkRejected --> NextRow["Next Row"]
AddRecord --> NextRow
NextRow --> MoreRows{"More Rows?"}
MoreRows --> |Yes| ChunkRows
MoreRows --> |No| BuildSummary["Build Batch Summary"]
BuildSummary --> ReturnJSON["Return JSON Summary"]
```

**Diagram sources**
- [test_batch.py:55-187](file://backend/tests/test_batch.py#L55-L187)

**Section sources**
- [test_batch.py:55-235](file://backend/tests/test_batch.py#L55-L235)

### Feature Extraction Unit Tests
These tests validate the PCAP feature extraction pipeline without requiring a live TShark installation. They use mocks for subprocess calls and temporary files for configuration inputs.

Important coverage areas:

- Initialization with default features, custom decode-as, and JSON feature lists.
- TShark version detection, caching, and error handling.
- Command construction with display filters and decode-as options.
- Parsing TShark CSV output and enforcing exact column counts.
- Column validation for missing, extra, or reordered columns.
- File-not-found handling, unexpected extensions, and TShark execution failures.
- CLI argument forwarding for decode-as.

```mermaid
classDiagram
class FeatureExtractor {
+features
+decode_as
+tshark_version
+verify_tshark_installed()
+extract_from_pcap(pcap_path, output_path)
-_get_tshark_version()
-_build_tshark_command(path, filter)
-_parse_tshark_output(output)
-_validate_columns(df, errors, warnings)
}
class ExtractionResult {
+input_file
+output_csv
+record_count
+tshark_version
+extraction_time_seconds
+errors
+warnings
}
FeatureExtractor --> ExtractionResult : "returns"
```

**Diagram sources**
- [test_feature_extractor.py:23-81](file://tests/test_feature_extractor.py#L23-L81)
- [test_feature_extractor.py:84-190](file://tests/test_feature_extractor.py#L84-L190)
- [test_feature_extractor.py:378-413](file://tests/test_feature_extractor.py#L378-L413)

**Section sources**
- [test_feature_extractor.py:23-413](file://tests/test_feature_extractor.py#L23-L413)

### Feature Validator Unit Tests
The validator tests ensure that extracted features are compatible with the model’s expectations. They validate:

- Loading categories from saved preprocessing artifacts.
- Closed behavior when categories cannot be loaded.
- Column count, missing columns, extra columns, and column order.
- Missing values, out-of-range values, and unseen categories.
- Full validation workflow producing a compatibility report.
- Summary text generation and JSON report saving.

```mermaid
flowchart TD
Start(["Validation Entry"]) --> LoadCategories["Load Saved Categories"]
LoadCategories --> CategoriesLoaded{"Categories Loaded?"}
CategoriesLoaded --> |No| ReportIncompatible["Report Incompatible"]
CategoriesLoaded --> |Yes| ValidateColumns["Validate Columns"]
ValidateColumns --> ValidateValues["Validate Values"]
ValidateValues --> ValidateCategories["Validate Categories"]
ValidateCategories --> BuildReport["Build Validation Report"]
BuildReport --> IsCompatible{"Compatible?"}
IsCompatible --> |No| SaveReport["Save Report"]
IsCompatible --> |Yes| SaveReport
SaveReport --> End(["Validation Complete"])
```

**Diagram sources**
- [test_feature_validator.py:41-78](file://tests/test_feature_validator.py#L41-L78)
- [test_feature_validator.py:80-173](file://tests/test_feature_validator.py#L80-L173)
- [test_feature_validator.py:254-343](file://tests/test_feature_validator.py#L254-L343)
- [test_feature_validator.py:345-413](file://tests/test_feature_validator.py#L345-L413)

**Section sources**
- [test_feature_validator.py:24-476](file://tests/test_feature_validator.py#L24-L476)

### Dashboard Utility Tests
The dashboard tests validate frontend helpers used for batch analysis and CSV sample mapping.

Key validations:

- CSV file selection rules: extension, emptiness, size limit.
- Class distribution chart uses the canonical class order.
- Attack distribution uses suspicious records as denominator.
- Result CSV preserves row identity, rejections, commas, and quotes.
- Visible table rows are capped while downloadable CSV includes all rows.
- Download filename derives from the analyzed file.
- Processing time formatting handles milliseconds, seconds, minutes, and invalid values.

```mermaid
flowchart TD
SelectFile["Select CSV File"] --> ValidateFile["Validate Extension, Size, Emptiness"]
ValidateFile --> Valid{"File Valid?"}
Valid --> |No| ShowError["Show Validation Error"]
Valid --> |Yes| MapRecords["Map Records to Model Features"]
MapRecords --> BuildCharts["Build Class and Attack Charts"]
BuildCharts --> BuildResultsCsv["Build Downloadable Results CSV"]
BuildResultsCsv --> DisplayTable["Display Capped Table"]
DisplayTable --> End(["Ready for User Interaction"])
```

**Diagram sources**
- [batchTools.test.mjs:51-114](file://dashboard/tests/batchTools.test.mjs#L51-L114)

**Section sources**
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)

### CSV Sample Mapping Tests
These tests validate how the dashboard maps raw CSV rows into model-ready features.

Coverage includes:

- Exact model feature order preservation.
- Scalar kind tracking for string and numeric features.
- Recognized label column detection.
- Imputation of blank values with missing/imputed feature tracking.
- Real CSV sample alignment for bruteforce and flood datasets.
- Malformed numeric values reported for correction.
- Missing required columns and malformed selected rows rejected.
- Robust CSV parsing for escaped quotes, commas, and newlines.
- Nonexistent row access and malformed quote handling.

```mermaid
flowchart TD
ReadRow["Read Selected CSV Row"] --> AlignHeaders["Align Headers with Model Features"]
AlignHeaders --> CheckLabels["Detect Ground Truth Label"]
CheckLabels --> FillBlanks["Fill Blank Values According to Preprocessing Rules"]
FillBlanks --> TrackMissing["Track Missing and Imputed Features"]
TrackMissing --> DetectInvalid["Detect Invalid Numeric Values"]
DetectInvalid --> MapOutput["Return Mapped Values and Kinds"]
```

**Diagram sources**
- [csvTools.test.mjs:21-36](file://dashboard/tests/csvTools.test.mjs#L21-L36)
- [csvTools.test.mjs:47-85](file://dashboard/tests/csvTools.test.mjs#L47-L85)
- [csvTools.test.mjs:100-135](file://dashboard/tests/csvTools.test.mjs#L100-L135)

**Section sources**
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)

### End-to-End Dashboard Tests
Playwright tests drive the dashboard through realistic user workflows:

- Verify initial page loads and overview elements.
- Open every sidebar section and confirm headings.
- Confirm backend health via Vite proxy.
- Load a real CSV row and populate aligned model features.
- Block classification when required features are missing.
- Submit a valid prediction and display class name and ID.
- Route API errors to readable form alerts.
- Keep dashboard usable when backend is offline.
- Analyse an entire CSV file and show results, charts, and download button.
- Report rejected rows while keeping dataset labels separate.

```mermaid
sequenceDiagram
participant User as "User"
participant Page as "Playwright Page"
participant Dashboard as "Dashboard UI"
participant Proxy as "Vite Proxy"
participant Backend as "FastAPI Backend"
User->>Page : Navigate to dashboard
Page->>Dashboard : Load overview
Dashboard->>Proxy : GET /health
Proxy->>Backend : GET /health
Backend-->>Proxy : Health status
Proxy-->>Dashboard : Connected or offline state
User->>Page : Open Traffic prediction
Page->>Dashboard : Load CSV row
Dashboard->>Proxy : POST /predict
Proxy->>Backend : POST /predict
Backend-->>Proxy : Prediction result
Proxy-->>Dashboard : Display predicted class and ID
User->>Page : Open Batch analysis
Page->>Dashboard : Upload CSV
Dashboard->>Proxy : POST /predict/batch
Proxy->>Backend : POST /predict/batch
Backend-->>Proxy : Batch summary
Proxy-->>Dashboard : Render metrics, tables, and download link
```

**Diagram sources**
- [dashboard.spec.ts:35-81](file://dashboard/tests/e2e/dashboard.spec.ts#L35-L81)
- [dashboard.spec.ts:83-132](file://dashboard/tests/e2e/dashboard.spec.ts#L83-L132)
- [dashboard.spec.ts:149-182](file://dashboard/tests/e2e/dashboard.spec.ts#L149-L182)

**Section sources**
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)

## Dependency Analysis
Testing dependencies can be grouped into runtime, mock, and asset layers:

| Dependency Type | Examples | Role in Testing |
|---|---|---|
| Runtime frameworks | Pytest, Node test runner, Playwright | Execute tests and drive browser interactions. |
| HTTP clients | FastAPI `TestClient` | Simulate API requests without running a server. |
| Data libraries | Pandas, joblib | Handle CSV data, model artifacts, and preprocessing structures. |
| External tools | TShark | Referenced by feature extraction; mocked in tests to avoid environment dependency. |
| Test assets | Real CSV samples, golden fixture design documents | Provide deterministic inputs and expected outcomes. |

```mermaid
graph TB
Pytest["Pytest"]
NodeTest["Node Test Runner"]
Playwright["Playwright"]
FastAPIClient["FastAPI TestClient"]
Pandas["Pandas"]
Joblib["Joblib"]
TShark["TShark"]
CSVFiles["Real CSV Samples"]
GoldenDesign["Golden Fixture Design"]
Pytest --> FastAPIClient
Pytest --> Pandas
Pytest --> Joblib
NodeTest --> Playwright
Playwright --> FastAPIClient
TShark --> FastAPIClient
CSVFiles --> FastAPIClient
GoldenDesign --> TShark
```

**Diagram sources**
- [test_api.py:5-10](file://backend/tests/test_api.py#L5-L10)
- [test_batch.py:5-14](file://backend/tests/test_batch.py#L5-L14)
- [test_feature_extractor.py:8-20](file://tests/test_feature_extractor.py#L8-L20)
- [test_feature_validator.py:8-21](file://tests/test_feature_validator.py#L8-L21)
- [dashboard.spec.ts:1-6](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L6)

**Section sources**
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)

## Performance Considerations
The current tests prioritize correctness and determinism over performance benchmarks. Recommended considerations:

- Prefer stubbed pipelines for API tests to avoid model loading overhead.
- Skip tests that depend on large model artifacts or external tools when they are unavailable.
- Cap visible table rows in UI tests while asserting full CSV output integrity.
- Use small synthetic CSVs for fast feedback loops.
- Reserve real CSV and golden fixture tests for regression and integration runs.
- Avoid unnecessary subprocess calls by mocking TShark in unit tests.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| Backend health returns 503 | Model loader raised an exception during startup. | Inspect model artifact paths and loader implementation; verify stub behavior in tests. |
| Prediction returns 422 | Missing or invalid feature fields. | Check request schema and frontend validation; add assertions for missing fields. |
| Batch endpoint rejects CSV | Missing required columns, empty upload, or unreadable content. | Validate headers and content before upload; inspect rejection details. |
| TShark-related tests fail | TShark not installed or subprocess call fails. | Install TShark or rely on mocked tests; do not assume local tool availability. |
| Category validation fails | Saved preprocessing categories missing or incompatible. | Ensure model directory contains expected preprocessing artifacts or handle missing categories gracefully. |
| Dashboard shows backend offline | Health endpoint returns unavailable status. | Verify proxy configuration and backend availability; route mock responses in E2E tests. |
| Batch analysis shows unexpected rejections | Unseen categories or malformed values in CSV. | Inspect rejection reasons and compare with model encoder behavior. |

**Section sources**
- [test_api.py:66-89](file://backend/tests/test_api.py#L66-L89)
- [test_batch.py:93-124](file://backend/tests/test_batch.py#L93-L124)
- [test_feature_extractor.py:107-145](file://tests/test_feature_extractor.py#L107-L145)
- [test_feature_validator.py:57-78](file://tests/test_feature_validator.py#L57-L78)
- [dashboard.spec.ts:121-147](file://dashboard/tests/e2e/dashboard.spec.ts#L121-L147)

## Conclusion
MQTTGuard’s testing strategy combines focused unit tests, component-level utility tests, and comprehensive end-to-end UI tests. The backend tests isolate API behavior with stubbed models, the feature tests protect extraction and validation logic without depending on external tools, and the dashboard tests ensure that users experience reliable prediction and batch analysis. Golden fixture design provides a strong foundation for future deterministic PCAP-based regression tests. Together, these layers create a robust safety net for protocol parsing, model compatibility, and user-facing workflows.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Writing New Tests
Follow these guidelines:

- For backend endpoints, prefer `TestClient` with a stub pipeline unless real model behavior is required.
- For feature extraction, mock subprocess calls and temporary files; avoid requiring TShark in unit tests.
- For dashboard utilities, assert function outputs directly and reuse existing synthetic fixtures.
- For E2E tests, interact through accessible roles and attributes; mock network routes for error scenarios.
- When adding tests that depend on optional assets, skip them gracefully rather than failing the suite.

**Section sources**
- [test_api.py:25-30](file://backend/tests/test_api.py#L25-L30)
- [test_batch.py:190-196](file://backend/tests/test_batch.py#L190-L196)
- [test_feature_extractor.py:84-145](file://tests/test_feature_extractor.py#L84-L145)
- [dashboard.spec.ts:121-147](file://dashboard/tests/e2e/dashboard.spec.ts#L121-L147)

### Maintaining Test Data
- Keep real CSV samples under `data/Data/CSV` and reference them from tests.
- Use synthetic CSV builders for fast, deterministic assertions.
- Treat golden fixture design as the authoritative contract for future PCAP-based tests.
- Update expected outputs when feature contracts change.
- Preserve provenance information for rejected rows and diagnostic records.

**Section sources**
- [test_batch.py:199-228](file://backend/tests/test_batch.py#L199-L228)
- [csvTools.test.mjs:59-98](file://dashboard/tests/csvTools.test.mjs#L59-L98)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:60-75](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L60-L75)

### Continuous Integration Considerations
- Run backend and feature tests with Python dependencies installed.
- Run dashboard utility tests with Node dependencies installed.
- Run Playwright E2E tests with a browser available.
- Skip tests that require frozen model artifacts or real CSV samples when those assets are absent.
- Pin external tool versions when golden fixtures are executed.
- Record test results and artifacts for regression analysis.

[No sources needed since this section provides general guidance]

### Test Coverage Expectations
Current tests emphasize:

- Correct API response codes and payloads.
- Robust error handling for model loading and prediction failures.
- Accurate batch summary aggregation and rejection reporting.
- Deterministic feature extraction and validation logic.
- Reliable dashboard navigation, health checks, and user workflows.
- Clear separation between visible UI rows and complete downloadable results.

Future improvements could include:

- Explicit coverage thresholds per layer.
- Golden fixture regression tests once PCAP generators are implemented.
- Performance regression checks for large CSV batch processing.
- Cross-browser E2E validation if supported by CI.

[No sources needed since this section provides general guidance]