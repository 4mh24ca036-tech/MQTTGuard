# Testing Best Practices

<cite>
**Referenced Files in This Document**
- [test_feature_extractor.py](file://tests/test_feature_extractor.py)
- [test_feature_validator.py](file://tests/test_feature_validator.py)
- [test_api.py](file://backend/tests/test_api.py)
- [test_batch.py](file://backend/tests/test_batch.py)
- [README.md](file://backend/README.md)
- [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py)
- [test_representation_probe.py](file://experiments/phase_2c_representation_probe/test_representation_probe.py)
- [phase_2d_investigation.py](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py)
- [test_phase_2d_investigation.py](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py)
- [dashboard.spec.ts](file://dashboard/tests/e2e/dashboard.spec.ts)
- [batchTools.test.mjs](file://dashboard/tests/batchTools.test.mjs)
- [csvTools.test.mjs](file://dashboard/tests/csvTools.test.mjs)
- [playwright.config.ts](file://dashboard/playwright.config.ts)
- [package.json](file://dashboard/package.json)
- [README.md](file://dashboard/README.md)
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
This document explains MQTTGuard’s testing best practices and conventions across its Python backend, feature extraction/validation pipeline, experimental analysis scripts, and the Playwright-based dashboard. It focuses on how tests are organized, how dependencies are isolated for testability, which mocking and assertion strategies are used, and how continuous integration, coverage expectations, performance profiling, debugging, and maintenance should be approached.

The codebase uses a layered approach:
- Python unit tests validate feature extraction, validation logic, API endpoints, batch processing, and experimental utilities.
- JavaScript/TypeScript unit tests validate dashboard data transformation and presentation helpers.
- End-to-end tests drive the real FastAPI backend through the Vite proxy using Playwright.

## Project Structure
Tests are colocated with their features where practical, but also include a top-level `tests` directory for shared or cross-module validation. The main locations are:

| Area | Test Location | Purpose |
|---|---|---|
| Feature extraction | `tests/test_feature_extractor.py` | Validates TShark command building, output parsing, column validation, CLI behavior, and external process isolation. |
| Feature validation | `tests/test_feature_validator.py` | Validates model compatibility checks, category vocabulary handling, missing values, and report generation. |
| Backend API | `backend/tests/test_api.py` | Validates single-row prediction endpoints using a stub pipeline. |
| Batch processing | `backend/tests/test_batch.py` | Validates CSV upload, chunking, rejection reporting, label column handling, and optional real-artifact comparison. |
| Experimental probes | `experiments/.../test_*.py` | Validates representation probe and incompatibility investigation utilities without requiring live network traffic. |
| Dashboard unit tests | `dashboard/tests/*.test.mjs` | Validates CSV mapping, batch result formatting, chart distributions, and file validation. |
| Dashboard E2E tests | `dashboard/tests/e2e/dashboard.spec.ts` | Drives the UI, real backend health, prediction flow, error display, and batch analysis. |

```mermaid
graph TB
subgraph "Python Tests"
FE["Feature Extractor Tests"]
FV["Feature Validator Tests"]
API["Backend API Tests"]
BATCH["Batch Processing Tests"]
EXP_A["Representation Probe Tests"]
EXP_B["Incompatibility Investigation Tests"]
end
subgraph "Dashboard Tests"
JS_UNIT["CSV/Batch Unit Tests"]
E2E["Playwright E2E Tests"]
end
FE --> |"Mocks subprocess<br/>and temp files"| FV
API --> |"Stub pipeline fixture"| BATCH
JS_UNIT --> |"Uses model metadata"| E2E
E2E --> |"Starts backend via Playwright config"| API
```

**Diagram sources**
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [test_representation_probe.py:1-115](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L1-L115)
- [test_phase_2d_investigation.py:1-91](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L1-L91)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)

**Section sources**
- [README.md:21-22](file://backend/README.md#L21-L22)
- [README.md:35-40](file://backend/README.md#L35-L40)
- [README.md:105-126](file://backend/README.md#L105-L126)
- [README.md:26-42](file://dashboard/README.md#L26-L42)
- [README.md:50-51](file://dashboard/README.md#L50-L51)

## Core Components
MQTTGuard’s testing strategy centers on four core components:

1. **Feature extraction tests** verify that PCAP decoding is deterministic, reproducible, and isolated from system tools. They mock `subprocess.run`, use temporary files, assert exact TShark argument construction, and validate CSV parsing and column-count constraints.
2. **Feature validation tests** ensure ML feature compatibility by checking expected columns, value ranges, missing-value statistics, unseen categories, and saved preprocessing vocabularies. They construct minimal DataFrames and validate report structures.
3. **Backend API tests** avoid loading the full model by injecting a `StubPipeline` through `create_app(model_loader=...)`. They assert HTTP status codes, JSON shapes, safe error responses, and model-loading failure paths.
4. **Dashboard tests** combine lightweight Node.js unit tests for data helpers with Playwright E2E tests that start the backend and frontend, route selected requests, and assert visible UI state.

Key conventions observed:
- Use explicit fixtures or helper functions to create small, predictable inputs.
- Prefer `pytest.raises` and structured assertions over implicit success.
- Mock external processes and filesystem interactions when they are not under test.
- Keep E2E tests focused on user workflows while isolating flaky integrations through routing or conditional skips.

**Section sources**
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)

## Architecture Overview
The testing architecture mirrors the runtime architecture:

```mermaid
sequenceDiagram
participant Dev as "Developer"
participant PyTest as "pytest"
participant API as "FastAPI App"
participant Model as "ModelArtifacts / StubPipeline"
participant Client as "TestClient"
participant Browser as "Playwright"
participant Frontend as "Vite Dashboard"
participant Backend as "Local FastAPI"
Dev->>PyTest : Run backend tests
PyTest->>API : create_app(model_loader=...)
API->>Model : Load artifacts or stub
PyTest->>Client : POST /predict
Client->>API : Validate request shape
API->>Model : predict(frame)
Model-->>API : class_id
API-->>Client : {prediction, class_id}
Client-->>PyTest : Assert status and JSON
Dev->>Browser : Run E2E tests
Browser->>Frontend : Start Vite server
Browser->>Backend : Start uvicorn
Browser->>Frontend : Navigate to pages
Frontend->>Backend : GET /health, POST /predict
Backend-->>Frontend : Health and predictions
Frontend-->>Browser : Render results
Browser-->>Dev : Assertions pass/fail
```

**Diagram sources**
- [test_api.py:25-30](file://backend/tests/test_api.py#L25-L30)
- [test_api.py:33-90](file://backend/tests/test_api.py#L33-L90)
- [playwright.config.ts:24-43](file://dashboard/playwright.config.ts#L24-L43)
- [dashboard.spec.ts:75-147](file://dashboard/tests/e2e/dashboard.spec.ts#L75-L147)

## Detailed Component Analysis

### Python Feature Extraction Tests
These tests isolate the interaction with TShark and validate the deterministic construction of commands and parsing of output.

- Dependency injection pattern:
  - `subprocess.run` is patched to simulate successful, missing, and timed-out executions.
  - Temporary files are created and cleaned up explicitly.
  - CLI behavior is tested by patching `sys.argv` and asserting `SystemExit`.
- Assertion style:
  - Exact command arguments are checked.
  - Column counts must match the expected 33-feature contract.
  - Errors raise specific exceptions with meaningful messages.

```mermaid
flowchart TD
Start(["Extract PCAP Test"]) --> BuildCmd["Build TShark Command"]
BuildCmd --> CheckDecodeAs{"decode-as configured?"}
CheckDecodeAs --> |Yes| AddDecodeAs["Add -d option"]
CheckDecodeAs --> |No| SkipDecodeAs["Skip decode-as"]
AddDecodeAs --> RunMock["Run mocked subprocess"]
SkipDecodeAs --> RunMock
RunMock --> ParseOutput["Parse CSV output"]
ParseOutput --> ValidateColumns["Validate 33 columns"]
ValidateColumns --> Result["Return ExtractionResult"]
```

**Diagram sources**
- [test_feature_extractor.py:148-190](file://tests/test_feature_extractor.py#L148-L190)
- [test_feature_extractor.py:236-280](file://tests/test_feature_extractor.py#L236-L280)
- [test_feature_extractor.py:325-376](file://tests/test_feature_extractor.py#L325-L376)

**Section sources**
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)

### Python Feature Validation Tests
These tests validate ML feature compatibility without requiring a live model load in every case.

- Category vocabulary loading:
  - Tests construct a minimal `preprocessing.joblib` dictionary layout and assert that 33 categories are loaded.
  - Missing vocabularies cause compatibility to fail closed.
- Value validation:
  - Empty rows, missing values, out-of-range values, and unseen categories are detected and reported.
- Report structure:
  - `ValidationReport` fields such as `total_records`, `valid_records`, `incompatible_records`, `is_compatible`, and detailed errors/warnings are asserted.

```mermaid
classDiagram
class FeatureValidator {
+model_dir
+categories
+validate(df, input_file)
+generate_summary(report)
+save_report(report, path)
-_validate_columns(df, report)
-_validate_values(df, report)
-_validate_categories(df, report)
}
class ValidationReport {
+input_file
+validation_time
+total_records
+valid_records
+incompatible_records
+is_compatible
+missing_value_stats
+unseen_category_stats
+column_errors
+value_errors
+warnings
}
FeatureValidator --> ValidationReport : "creates"
```

**Diagram sources**
- [test_feature_validator.py:24-78](file://tests/test_feature_validator.py#L24-L78)
- [test_feature_validator.py:80-174](file://tests/test_feature_validator.py#L80-L174)
- [test_feature_validator.py:176-343](file://tests/test_feature_validator.py#L176-L343)
- [test_feature_validator.py:345-476](file://tests/test_feature_validator.py#L345-L476)

**Section sources**
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)

### Backend API Tests
The API tests demonstrate dependency injection for testability by replacing the real model loader with a stub.

- Fixture pattern:
  - A `client` fixture constructs `ModelArtifacts` with a `StubPipeline` and passes it to `create_app(model_loader=lambda: artifacts)`.
- Contract testing:
  - `/health` returns a loaded-model status.
  - `/predict` validates required features, rejects nested objects, and returns class name and ID.
  - Model-loading failures return 503.
  - Internal prediction errors are sanitized to a safe response.

```mermaid
sequenceDiagram
participant Test as "test_api.py"
participant Fixture as "client fixture"
participant App as "create_app"
participant Artifacts as "ModelArtifacts"
participant Stub as "StubPipeline"
participant Client as "TestClient"
Test->>Fixture : Construct client
Fixture->>App : create_app(model_loader=...)
App->>Artifacts : Load stub artifacts
Test->>Client : POST /predict
Client->>Artifacts : predict(frame)
Artifacts->>Stub : predict(frame)
Stub-->>Artifacts : [class_id]
Artifacts-->>Client : {prediction, class_id}
Client-->>Test : Assert status and body
```

**Diagram sources**
- [test_api.py:17-30](file://backend/tests/test_api.py#L17-L30)
- [test_api.py:33-90](file://backend/tests/test_api.py#L33-L90)

**Section sources**
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [README.md:21-22](file://backend/README.md#L21-L22)

### Backend Batch Processing Tests
Batch tests validate row-level reporting, rejection handling, chunk boundaries, label column detection, and optional real-artifact consistency.

- Stub pipeline behavior:
  - Rejects rows with unseen categories to mirror frozen encoder behavior.
- Row identity:
  - `row_number` remains stable and contiguous across chunks.
- Aggregation vs truncation:
  - Aggregate counts cover all records even when returned detail rows are capped.
- Real artifact comparison:
  - Uses `pytest.skip` when baseline artifacts or sample CSVs are unavailable.

```mermaid
flowchart TD
Upload["POST /predict/batch"] --> ReadCSV["Read CSV text"]
ReadCSV --> Chunk["Process in chunks"]
Chunk --> Predict["Call model.predict(row)"]
Predict --> Success{"Prediction succeeds?"}
Success --> |Yes| Classify["Classified record"]
Success --> |No| Reject["Rejected record with reason"]
Classify --> Aggregate["Update totals and counts"]
Reject --> Aggregate
Aggregate --> Truncate{"Exceed result cap?"}
Truncate --> |Yes| ReturnTruncated["Return truncated records"]
Truncate --> |No| ReturnFull["Return full records"]
```

**Diagram sources**
- [test_batch.py:27-52](file://backend/tests/test_batch.py#L27-L52)
- [test_batch.py:55-125](file://backend/tests/test_batch.py#L55-L125)
- [test_batch.py:127-188](file://backend/tests/test_batch.py#L127-L188)
- [test_batch.py:190-235](file://backend/tests/test_batch.py#L190-L235)

**Section sources**
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [README.md:105-126](file://backend/README.md#L105-L126)

### Experimental Pipeline Tests
Experimental tests validate representation conversion and incompatibility investigation utilities without requiring live network capture.

- Representation probe:
  - Hex, numeric, and boolean conversions assert strict parsing, preservation of empty payloads, and stage outputs.
  - End-to-end report asserts experiment stages and generated files.
- Incompatibility investigation:
  - Decimal precision, timing distribution, payload decoding, packet key normalization, and CSV scanning are validated.

```mermaid
flowchart TD
Input["Source CSV / DataFrame"] --> StageA["Stage A conversions"]
StageA --> StageB["Stage B conversions"]
StageB --> Categories["Category matching"]
Categories --> Output["Transformed CSV / Summary"]
Output --> Report["Probe report and markdown"]
```

**Diagram sources**
- [test_representation_probe.py:13-64](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L13-L64)
- [test_representation_probe.py:74-115](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L74-L115)
- [test_phase_2d_investigation.py:13-91](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L13-L91)

**Section sources**
- [test_representation_probe.py:1-115](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L1-L115)
- [representation_probe.py:204-241](file://experiments/phase_2c_representation_probe/representation_probe.py#L204-L241)
- [test_phase_2d_investigation.py:1-91](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L1-L91)

### Dashboard Unit Tests
Dashboard unit tests validate data transformation and presentation helpers using Node’s built-in test runner.

- CSV mapping:
  - Maps headers and rows to model feature order.
  - Tracks missing, imputed, and invalid features.
  - Preserves ground truth labels only when unambiguous.
- Batch helpers:
  - Validates file selection rules, class and attack distributions, CSV export, table row caps, filename generation, and time formatting.

```mermaid
flowchart TD
File["Selected CSV File"] --> ReadSample["readCsvSample"]
ReadSample --> MapSample["mapCsvSample"]
MapSample --> Features["Aligned model features"]
MapSample --> Labels["Ground truth label"]
MapSample --> Diagnostics["Missing/imputed/invalid diagnostics"]
Features --> Chart["Chart distributions"]
Diagnostics --> UI["Form validation and status"]
```

**Diagram sources**
- [csvTools.test.mjs:21-85](file://dashboard/tests/csvTools.test.mjs#L21-L85)
- [csvTools.test.mjs:87-135](file://dashboard/tests/csvTools.test.mjs#L87-L135)
- [batchTools.test.mjs:51-115](file://dashboard/tests/batchTools.test.mjs#L51-L115)

**Section sources**
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [package.json:6-14](file://dashboard/package.json#L6-L14)

### Dashboard End-to-End Tests
Playwright E2E tests drive the real backend through the Vite proxy and assert UI behavior.

- Backend lifecycle:
  - Playwright starts the FastAPI backend and Vite dev server.
  - Existing services are reused locally unless running in CI.
- User flows:
  - Sidebar navigation, health status, single-row prediction, API error display, backend offline resilience, and batch analysis.
- Isolation:
  - Some API calls are intercepted to simulate unsupported categories or backend unavailability.

```mermaid
sequenceDiagram
participant PW as "Playwright"
participant Config as "playwright.config.ts"
participant Vite as "Vite Server"
participant Uvicorn as "FastAPI Server"
participant Page as "Browser Page"
PW->>Config : Load configuration
Config->>Uvicorn : Start backend on port 8000
Config->>Vite : Start dashboard on port 4173
PW->>Page : Navigate to "/"
Page->>Uvicorn : GET /health
Uvicorn-->>Page : Connected status
Page->>Uvicorn : POST /predict
Uvicorn-->>Page : Prediction result
Page-->>PW : Assertions pass
```

**Diagram sources**
- [playwright.config.ts:11-43](file://dashboard/playwright.config.ts#L11-L43)
- [dashboard.spec.ts:35-81](file://dashboard/tests/e2e/dashboard.spec.ts#L35-L81)
- [dashboard.spec.ts:109-182](file://dashboard/tests/e2e/dashboard.spec.ts#L109-L182)

**Section sources**
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)
- [playwright.config.ts:1-45](file://dashboard/playwright.config.ts#L1-L45)
- [README.md:26-42](file://dashboard/README.md#L26-L42)

## Dependency Analysis
Testing dependencies follow clear separation between unit, integration, and E2E layers:

| Layer | Dependencies | Isolation Strategy |
|---|---|---|
| Feature extraction | `unittest.mock`, `pytest`, `pandas`, `tempfile` | Mock `subprocess.run`; use temporary files; assert exact CLI arguments. |
| Feature validation | `joblib`, `pandas`, `pytest` | Construct minimal `preprocessing.joblib` layouts; assert report fields. |
| Backend API | `fastapi.testclient.TestClient` | Inject `StubPipeline` via `create_app(model_loader=...)`. |
| Batch processing | `fastapi.testclient.TestClient`, pandas CSV text helpers | Stub pipeline mimics encoder rejection; skip real artifacts when unavailable. |
| Experimental scripts | `importlib.util`, `pandas`, `pathlib` | Load modules dynamically; assert intermediate reports and outputs. |
| Dashboard unit tests | Node `assert` and `node:test` | Pure function tests against model metadata and synthetic summaries. |
| Dashboard E2E tests | Playwright, Vite, uvicorn | Start servers via Playwright config; intercept routes selectively. |

```mermaid
graph LR
FE_Tests["Feature Extractor Tests"] --> Mocks["subprocess mocks"]
FV_Tests["Feature Validator Tests"] --> Joblib["joblib fixtures"]
API_Tests["Backend API Tests"] --> TestClient["TestClient"]
API_Tests --> StubPipeline["StubPipeline"]
Batch_Tests["Batch Tests"] --> TestClient
Batch_Tests --> StubPipeline
Exp_Tests["Experimental Tests"] --> ImportLib["importlib.util"]
JS_Tests["Dashboard Unit Tests"] --> NodeAssert["Node assert"]
E2E_Tests["Playwright E2E"] --> PlaywrightCfg["playwright.config.ts"]
E2E_Tests --> Vite["Vite"]
E2E_Tests --> Uvicorn["uvicorn"]
```

**Diagram sources**
- [test_feature_extractor.py:8-20](file://tests/test_feature_extractor.py#L8-L20)
- [test_feature_validator.py:8-21](file://tests/test_feature_validator.py#L8-L21)
- [test_api.py:5-10](file://backend/tests/test_api.py#L5-L10)
- [test_batch.py:5-14](file://backend/tests/test_batch.py#L5-L14)
- [test_representation_probe.py:1-10](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L1-L10)
- [batchTools.test.mjs:1-15](file://dashboard/tests/batchTools.test.mjs#L1-L15)
- [dashboard.spec.ts:1-9](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L9)
- [playwright.config.ts:1-10](file://dashboard/playwright.config.ts#L1-L10)

**Section sources**
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [test_representation_probe.py:1-115](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L1-L115)
- [test_phase_2d_investigation.py:1-91](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L1-L91)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)
- [playwright.config.ts:1-45](file://dashboard/playwright.config.ts#L1-L45)

## Performance Considerations
- Avoid heavy model loads in unit tests:
  - Backend tests use a stub pipeline instead of loading the full Random Forest pipeline.
  - Optional real-artifact tests skip when artifacts are missing.
- Control I/O cost:
  - Feature extraction tests use temporary files and mock subprocess calls.
  - Batch tests operate on small CSV strings rather than large datasets.
- E2E stability:
  - Playwright disables parallel workers and retries once in CI to reduce flakiness.
  - Local runs reuse existing backend and Vite servers.
- Profiling guidance:
  - For batch processing, measure chunk size and result truncation behavior.
  - For feature extraction, profile TShark command execution and CSV parsing separately.
  - For dashboard rendering, use Playwright traces on failure and browser devtools for UI bottlenecks.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and recommended approaches:

| Issue | Symptom | Recommended Action |
|---|---|---|
| TShark not installed | `RuntimeError` during version check or extraction | Mock `subprocess.run` in tests; install TShark for integration tests; verify environment variables and PATH. |
| Wrong feature count | `ValueError` about expected 33 columns | Ensure extracted CSV matches the model’s feature contract; add tests for extra/missing columns. |
| Missing model artifacts | 503 from `/health` and `/predict` | Verify model directory exists; use stub pipelines in unit tests; skip real-artifact tests conditionally. |
| Unseen categories | Rejected records with encoder reasons | Validate categories against saved preprocessing; add tests for unseen category stats and rejection reasons. |
| Flaky E2E tests | Intermittent backend startup or UI timeouts | Use Playwright retries in CI; keep workers sequential; inspect traces and HTML reports. |
| Dashboard CSV mapping errors | Incorrect feature alignment or label inference | Assert header order, recognized label columns, and preprocessing fills; add edge cases for malformed rows. |

**Section sources**
- [test_feature_extractor.py:84-146](file://tests/test_feature_extractor.py#L84-L146)
- [test_feature_extractor.py:325-376](file://tests/test_feature_extractor.py#L325-L376)
- [test_feature_validator.py:41-78](file://tests/test_feature_validator.py#L41-L78)
- [test_api.py:66-90](file://backend/tests/test_api.py#L66-L90)
- [test_batch.py:190-235](file://backend/tests/test_batch.py#L190-L235)
- [dashboard.spec.ts:121-147](file://dashboard/tests/e2e/dashboard.spec.ts#L121-L147)
- [playwright.config.ts:11-23](file://dashboard/playwright.config.ts#L11-L23)

## Conclusion
MQTTGuard’s testing strategy emphasizes isolation, determinism, and clear contracts:
- External dependencies like TShark and the model pipeline are mocked or stubbed in unit tests.
- API and batch tests validate both happy paths and error conditions with structured assertions.
- Experimental scripts are tested independently to support reproducibility and auditability.
- Dashboard tests separate pure data transformations from interactive UI flows.
For new contributions, follow these conventions:
- Keep tests small, focused, and independent.
- Use fixtures and helpers for reusable inputs.
- Mock filesystem, subprocess, and network calls when appropriate.
- Add E2E tests only for user-facing workflows that require real backend integration.
- Document skipped tests and their prerequisites clearly.

[No sources needed since this section summarizes without analyzing specific files]