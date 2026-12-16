# Unit Testing

<cite>
**Referenced Files in This Document**
- [test_api.py](file://backend/tests/test_api.py)
- [test_batch.py](file://backend/tests/test_batch.py)
- [main.py](file://backend/main.py)
- [model.py](file://backend/model.py)
- [batch.py](file://backend/batch.py)
- [csvTools.test.mjs](file://dashboard/tests/csvTools.test.mjs)
- [batchTools.test.mjs](file://dashboard/tests/batchTools.test.mjs)
- [csvTools.ts](file://dashboard/src/csvTools.ts)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
- [test_feature_extractor.py](file://tests/test_feature_extractor.py)
- [test_feature_validator.py](file://tests/test_feature_validator.py)
- [feature_extractor.py](file://src/feature_extractor.py)
- [feature_validator.py](file://src/feature_validator.py)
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
This document explains MQTTGuard’s unit testing implementation across the backend API, frontend utility tools, and feature extraction/validation pipeline. It covers:

- Pytest-based FastAPI endpoint tests using `TestClient` and stub model artifacts.
- Frontend Mocha/Node test suite for CSV parsing and batch result utilities.
- Feature extraction and validation tests that enforce data integrity against the expected 33-feature contract.
- Test fixtures, mocking strategies, assertion patterns, and guidance for writing new tests consistently.

The goal is to help contributors understand how each layer is tested and how to extend coverage without depending on external tools like TShark or large serialized models.

## Project Structure
MQTTGuard organizes tests near their corresponding source modules:

- Backend API tests live under `backend/tests`.
- Frontend utility tests live under `dashboard/tests`.
- Core feature extraction and validation tests live under `tests`.

```mermaid
graph TB
subgraph "Backend Tests"
B_API["backend/tests/test_api.py"]
B_BATCH["backend/tests/test_batch.py"]
end
subgraph "Frontend Tests"
F_CSV["dashboard/tests/csvTools.test.mjs"]
F_BATCH["dashboard/tests/batchTools.test.mjs"]
end
subgraph "Pipeline Tests"
P_EXTRACT["tests/test_feature_extractor.py"]
P_VALIDATOR["tests/test_feature_validator.py"]
end
subgraph "Source Modules"
S_MAIN["backend/main.py"]
S_MODEL["backend/model.py"]
S_BATCH["backend/batch.py"]
S_CSVTOOLS["dashboard/src/csvTools.ts"]
S_BATCHEXT["dashboard/src/batchTools.ts"]
S_EXTRACT["src/feature_extractor.py"]
S_VALIDATOR["src/feature_validator.py"]
end
B_API --> S_MAIN
B_API --> S_MODEL
B_BATCH --> S_BATCH
B_BATCH --> S_MAIN
F_CSV --> S_CSVTOOLS
F_BATCH --> S_BATCHEXT
P_EXTRACT --> S_EXTRACT
P_VALIDATOR --> S_VALIDATOR
```

**Diagram sources**
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)

**Section sources**
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)

## Core Components
This section summarizes the main components under test and how they are exercised by the test suites.

### Backend API and Batch Endpoints
- The FastAPI application exposes `/health`, `/predict`, and `/predict/batch`.
- Tests inject a lightweight `ModelArtifacts` object with a stub `predict` method so endpoints can be validated without loading the real model.
- Batch processing validates CSV structure, preserves rejected rows, and returns a structured `BatchSummary`.

**Section sources**
- [main.py:38-123](file://backend/main.py#L38-L123)
- [model.py:21-118](file://backend/model.py#L21-L118)
- [batch.py:21-206](file://backend/batch.py#L21-L206)
- [test_api.py:17-30](file://backend/tests/test_api.py#L17-L30)
- [test_batch.py:27-52](file://backend/tests/test_batch.py#L27-L52)

### Frontend CSV and Batch Utilities
- `csvTools.ts` parses CSV streams and maps raw values into model-ready features, tracking missing, imputed, and invalid fields.
- `batchTools.ts` formats results, computes distributions, caps table rows, and builds downloadable CSVs.
- Tests assert exact mapping behavior, label column detection, error messages, and output formatting.

**Section sources**
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [csvTools.test.mjs:21-135](file://dashboard/tests/csvTools.test.mjs#L21-L135)
- [batchTools.test.mjs:17-115](file://dashboard/tests/batchTools.test.mjs#L17-L115)

### Feature Extraction and Validation
- `FeatureExtractor` builds TShark commands, parses tabular output, and validates column contracts.
- `FeatureValidator` checks columns, value ranges, missing values, and unseen categories against saved preprocessing vocabularies.
- Tests mock subprocess calls and use temporary files to validate initialization, command building, parsing, and reporting.

**Section sources**
- [feature_extractor.py:21-380](file://src/feature_extractor.py#L21-L380)
- [feature_validator.py:21-436](file://src/feature_validator.py#L21-L436)
- [test_feature_extractor.py:23-413](file://tests/test_feature_extractor.py#L23-L413)
- [test_feature_validator.py:24-476](file://tests/test_feature_validator.py#L24-L476)

## Architecture Overview
The testing architecture isolates slow or external dependencies behind stubs, mocks, and small fixtures:

```mermaid
sequenceDiagram
participant Test as "Pytest / Node Test"
participant Client as "FastAPI TestClient"
participant App as "create_app()"
participant Artifacts as "ModelArtifacts"
participant Pipeline as "StubPipeline.predict"
participant Batch as "analyse_csv"
Test->>App : create_app(model_loader=...)
App-->>Test : FastAPI app
Test->>Client : GET /health
Client->>App : health()
App-->>Client : {"status" : "ok","model_loaded" : true}
Test->>Client : POST /predict
Client->>App : predict(features)
App->>Artifacts : predict_class(...)
Artifacts->>Pipeline : predict(DataFrame)
Pipeline-->>Artifacts : [class_id]
Artifacts-->>App : (class_name, class_id)
App-->>Client : {"prediction" : "legitimate","class_id" : 3}
Test->>Client : POST /predict/batch (CSV body)
Client->>App : predict_batch()
App->>Batch : analyse_csv(text, artifacts, file_name)
Batch-->>App : BatchSummary
App-->>Client : JSON summary
```

**Diagram sources**
- [test_api.py:25-47](file://backend/tests/test_api.py#L25-L47)
- [test_batch.py:48-70](file://backend/tests/test_batch.py#L48-L70)
- [main.py:38-123](file://backend/main.py#L38-L123)
- [model.py:81-118](file://backend/model.py#L81-L118)
- [batch.py:71-165](file://backend/batch.py#L71-L165)

## Detailed Component Analysis

### Backend API Tests Using Stub Models and TestClient
The backend API tests verify request validation, prediction responses, and error handling without loading the full model.

Key patterns:
- A `StubPipeline` implements `predict` and asserts the DataFrame shape and row values.
- A `client` fixture constructs an app with a custom `model_loader` returning `ModelArtifacts(StubPipeline(), FEATURES, LABELS)`.
- Assertions cover successful health checks, correct prediction payloads, missing feature validation, nested value rejection, model unavailability, and safe internal error responses.

```mermaid
flowchart TD
Start(["POST /predict"]) --> Validate["Validate payload schema<br/>and required features"]
Validate --> Valid{"Features valid?"}
Valid --> |No| Return422["Return 422 with detail"]
Valid --> |Yes| Predict["Call ModelArtifacts.predict_class"]
Predict --> Success{"Prediction succeeded?"}
Success --> |No| HandleError["Log and return 500"]
Success --> |Yes| Return200["Return {prediction, class_id}"]
```

**Diagram sources**
- [test_api.py:40-89](file://backend/tests/test_api.py#L40-L89)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-118](file://backend/model.py#L81-L118)

**Section sources**
- [test_api.py:17-30](file://backend/tests/test_api.py#L17-L30)
- [test_api.py:33-89](file://backend/tests/test_api.py#L33-L89)
- [main.py:38-85](file://backend/main.py#L38-L85)
- [model.py:81-118](file://backend/model.py#L81-L118)

### Backend Batch Endpoint Tests
Batch tests validate CSV upload, chunked classification, rejection reporting, label column handling, truncation behavior, and compatibility with real artifacts when available.

Key patterns:
- A helper `csv_text(rows, header)` creates minimal CSV strings.
- A module-scoped `real_artifacts` fixture skips tests if the frozen model is unavailable.
- Tests assert total/classified/rejected counts, per-row status, rejection reasons, label preservation, chunk boundaries, and JSON serialization round-trips.

```mermaid
flowchart TD
Upload["POST /predict/batch with CSV"] --> Decode["Decode UTF-8 text"]
Decode --> Parse["Parse CSV headers and chunks"]
Parse --> CheckColumns{"Required features present?"}
CheckColumns --> |No| Reject422["Raise InvalidCsvError -> 422"]
CheckColumns --> |Yes| Classify["Predict chunk or fall back to row-by-row"]
Classify --> Record["Build BatchRecord per row"]
Record --> Summarize["Compute totals, counts, truncation flags"]
Summarize --> Return["Return BatchSummary"]
```

**Diagram sources**
- [test_batch.py:55-187](file://backend/tests/test_batch.py#L55-L187)
- [main.py:87-123](file://backend/main.py#L87-L123)
- [batch.py:71-165](file://backend/batch.py#L71-L165)

**Section sources**
- [test_batch.py:44-52](file://backend/tests/test_batch.py#L44-L52)
- [test_batch.py:55-187](file://backend/tests/test_batch.py#L55-L187)
- [test_batch.py:190-235](file://backend/tests/test_batch.py#L190-L235)
- [batch.py:71-165](file://backend/batch.py#L71-L165)

### Frontend CSV Utility Tests
The CSV tool tests ensure that sample reading and mapping align with the model’s feature contract.

Key patterns:
- Tests construct synthetic headers and rows based on `features` metadata.
- They assert exact feature ordering, value kinds, missing/imputed/invalid feature lists, and ground truth label detection.
- Real CSV samples from `data/Data/CSV` validate streaming parsing, escaped quotes, commas, newlines, malformed rows, and boundary errors.

```mermaid
flowchart TD
Read["readCsvSample(file, rowIndex)"] --> Stream["Stream CSV bytes"]
Stream --> Parse["CsvRecordParser handles quotes, commas, newlines"]
Parse --> ValidateHeaders["Validate unique non-empty headers"]
ValidateHeaders --> MatchRow{"Found requested row?"}
MatchRow --> |No| ErrorRow["Throw row does not exist"]
MatchRow --> |Yes| Map["mapCsvSample(headers, row)"]
Map --> CheckMissing["Check required model features"]
CheckMissing --> ApplyFill["Apply missing fill values"]
ApplyFill --> InferKind["Infer number/string/mixed kind"]
InferKind --> DetectInvalid["Detect malformed numeric values"]
DetectInvalid --> Label["Detect unambiguous label column"]
Label --> Result["Return MappedCsvSample"]
```

**Diagram sources**
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [csvTools.test.mjs:21-135](file://dashboard/tests/csvTools.test.mjs#L21-L135)

**Section sources**
- [csvTools.test.mjs:11-19](file://dashboard/tests/csvTools.test.mjs#L11-L19)
- [csvTools.test.mjs:21-85](file://dashboard/tests/csvTools.test.mjs#L21-L85)
- [csvTools.test.mjs:87-135](file://dashboard/tests/csvTools.test.mjs#L87-L135)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)

### Frontend Batch Utility Tests
The batch utility tests validate file selection rules, distribution calculations, CSV export, table row capping, naming conventions, and time formatting.

Key patterns:
- Helper functions `record(...)` and `summary(...)` build consistent fixtures.
- Assertions check stable class order, suspicious-record denominators, CSV escaping, visible vs downloadable row counts, and edge cases for zero denominators and NaN seconds.

```mermaid
flowchart TD
Select["validateCsvFile(file)"] --> Rules["Check name, size, emptiness, limit"]
Rules --> Valid{"Valid file?"}
Valid --> |No| Message["Return user-facing message"]
Valid --> |Yes| Compute["classDistribution / attackDistribution"]
Compute --> Format["formatSeconds / formatCount"]
Format --> Export["buildResultsCsv(summary)"]
Export --> Name["resultFileName(summary)"]
```

**Diagram sources**
- [batchTools.test.mjs:17-115](file://dashboard/tests/batchTools.test.mjs#L17-L115)
- [batchTools.ts:44-121](file://dashboard/src/batchTools.ts#L44-L121)

**Section sources**
- [batchTools.test.mjs:17-57](file://dashboard/tests/batchTools.test.mjs#L17-L57)
- [batchTools.test.mjs:59-115](file://dashboard/tests/batchTools.test.mjs#L59-L115)
- [batchTools.ts:44-121](file://dashboard/src/batchTools.ts#L44-L121)

### Feature Extraction Tests
These tests cover initialization, TShark version detection, command building, CLI decode-as forwarding, output parsing, column validation, PCAP extraction failures, and `ExtractionResult` creation.

Key patterns:
- `unittest.mock.patch` replaces `subprocess.run` and object methods to avoid requiring TShark.
- Temporary files simulate feature JSON configuration and unexpected file extensions.
- Assertions verify exact command arguments, cached version calls, error propagation, and warning capture.

```mermaid
flowchart TD
Init["FeatureExtractor.__init__"] --> LoadFeatures["_load_features"]
LoadFeatures --> Default{"JSON path provided?"}
Default --> |No| UseDefault["Use DEFAULT_FEATURES"]
Default --> |Yes| ValidateJson["Validate length == 33"]
UseDefault --> Verify["verify_tshark_installed"]
ValidateJson --> Verify
Verify --> BuildCmd["_build_tshark_command"]
BuildCmd --> Execute["subprocess.run(tshark ...)"]
Execute --> Parse["_parse_tshark_output"]
Parse --> ValidateCols["_validate_columns"]
ValidateCols --> Write["Write CSV"]
```

**Diagram sources**
- [test_feature_extractor.py:23-233](file://tests/test_feature_extractor.py#L23-L233)
- [feature_extractor.py:79-295](file://src/feature_extractor.py#L79-L295)

**Section sources**
- [test_feature_extractor.py:23-82](file://tests/test_feature_extractor.py#L23-L82)
- [test_feature_extractor.py:84-146](file://tests/test_feature_extractor.py#L84-L146)
- [test_feature_extractor.py:148-233](file://tests/test_feature_extractor.py#L148-L233)
- [test_feature_extractor.py:236-375](file://tests/test_feature_extractor.py#L236-L375)
- [feature_extractor.py:79-295](file://src/feature_extractor.py#L79-L295)

### Feature Validation Tests
These tests validate column contracts, value ranges, missing values, unseen categories, report generation, and JSON saving.

Key patterns:
- Temporary directories and `joblib` artifacts simulate saved preprocessing dictionaries.
- Assertions confirm closed-failure behavior when vocabularies cannot be loaded, category mismatch detection, and summary content.
- `ValidationReport` construction and persistence are explicitly verified.

```mermaid
flowchart TD
Init["FeatureValidator.__init__"] --> LoadCategories["_load_categories"]
LoadCategories --> Ready{"Categories loaded?"}
Ready --> |No| Warn["Set category_load_error"]
Ready --> |Yes| Validate["validate(df)"]
Validate --> Columns["_validate_columns"]
Columns --> Values["_validate_values"]
Values --> Categories{"Categories available?"}
Categories --> |No| ReportFail["_report_category_load_failure"]
Categories --> |Yes| CatCheck["_validate_categories"]
CatCheck --> Summary["generate_summary / save_report"]
ReportFail --> Summary
```

**Diagram sources**
- [test_feature_validator.py:24-173](file://tests/test_feature_validator.py#L24-L173)
- [test_feature_validator.py:176-343](file://tests/test_feature_validator.py#L176-L343)
- [test_feature_validator.py:345-476](file://tests/test_feature_validator.py#L345-L476)
- [feature_validator.py:82-211](file://src/feature_validator.py#L82-L211)
- [feature_validator.py:308-436](file://src/feature_validator.py#L308-L436)

**Section sources**
- [test_feature_validator.py:24-78](file://tests/test_feature_validator.py#L24-L78)
- [test_feature_validator.py:80-173](file://tests/test_feature_validator.py#L80-L173)
- [test_feature_validator.py:176-343](file://tests/test_feature_validator.py#L176-L343)
- [test_feature_validator.py:345-476](file://tests/test_feature_validator.py#L345-L476)
- [feature_validator.py:82-211](file://src/feature_validator.py#L82-L211)
- [feature_validator.py:308-436](file://src/feature_validator.py#L308-L436)

## Dependency Analysis
The tests depend on specific source modules and isolate external systems:

```mermaid
graph LR
T_API["test_api.py"] --> M_MAIN["main.py"]
T_API --> M_MODEL["model.py"]
T_BATCH["test_batch.py"] --> M_BATCH["batch.py"]
T_BATCH --> M_MAIN
F_CSV["csvTools.test.mjs"] --> D_CSV["csvTools.ts"]
F_BATCH["batchTools.test.mjs"] --> D_BATCH["batchTools.ts"]
P_EXT["test_feature_extractor.py"] --> S_EXT["feature_extractor.py"]
P_VAL["test_feature_validator.py"] --> S_VAL["feature_validator.py"]
```

**Diagram sources**
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)

**Section sources**
- [test_api.py:1-90](file://backend/tests/test_api.py#L1-L90)
- [test_batch.py:1-235](file://backend/tests/test_batch.py#L1-L235)
- [csvTools.test.mjs:1-135](file://dashboard/tests/csvTools.test.mjs#L1-L135)
- [batchTools.test.mjs:1-115](file://dashboard/tests/batchTools.test.mjs#L1-L115)
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [test_feature_validator.py:1-476](file://tests/test_feature_validator.py#L1-L476)

## Performance Considerations
- Backend batch tests rely on chunked processing (`chunk_size`) and capped result rows (`max_result_rows`) to keep assertions fast while validating correctness at boundaries.
- Frontend tests operate on small in-memory structures and avoid heavy I/O; only selected tests open real CSV files from disk.
- Feature extraction tests mock subprocess calls to avoid long-running TShark executions.
- When adding new tests, prefer stubs and small fixtures over loading large models or running external binaries.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and how the tests surface them:

- Missing required features in single-row predictions:
  - Backend returns HTTP 422 with details listing missing features.
  - See assertion paths for `/predict` validation.

- Nested or unsupported feature values:
  - Backend rejects non-scalar types and raises 422 or 500 depending on whether the failure occurs during preprocessing or internal prediction.

- Empty or malformed CSV uploads:
  - Backend raises `InvalidCsvError` and returns 422; tests assert error messages include “empty” or parser-related details.

- Unseen categories in batch processing:
  - Batch falls back to row-by-row prediction to identify the exact failing row and includes `rejection_reason`.

- Missing preprocessing vocabularies:
  - Validator marks compatibility as false and reports that model category vocabularies could not be loaded.

- TShark not installed or timeout:
  - Extractor tests assert `RuntimeError` for missing executable and timeout conditions.

**Section sources**
- [test_api.py:50-89](file://backend/tests/test_api.py#L50-L89)
- [test_batch.py:93-124](file://backend/tests/test_batch.py#L93-L124)
- [test_batch.py:185-187](file://backend/tests/test_batch.py#L185-L187)
- [test_feature_validator.py:41-78](file://tests/test_feature_validator.py#L41-L78)
- [test_feature_extractor.py:107-146](file://tests/test_feature_extractor.py#L107-L146)

## Conclusion
MQTTGuard’s test suite uses clear isolation strategies:

- Backend API tests use `TestClient` and stub pipelines to validate endpoint contracts and error handling.
- Frontend tests assert deterministic behavior for CSV parsing, mapping, and batch result utilities.
- Pipeline tests mock external tools and validate strict feature contracts, ensuring data integrity before model consumption.

Following these patterns helps maintain fast, reliable tests that do not depend on TShark or large model artifacts.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Writing New Unit Tests: Patterns and Conventions

#### Backend API Tests
- Create a `StubPipeline` implementing `predict` and asserting DataFrame shape/values.
- Use a pytest fixture to construct `ModelArtifacts` and pass it via `create_app(model_loader=...)`.
- Assert HTTP status codes and JSON bodies for success, validation errors, and server errors.
- Example reference paths:
  - Fixture and stub setup: [test_api.py:17-30](file://backend/tests/test_api.py#L17-L30)
  - Health and prediction assertions: [test_api.py:33-47](file://backend/tests/test_api.py#L33-L47)
  - Error handling assertions: [test_api.py:66-89](file://backend/tests/test_api.py#L66-L89)

#### Backend Batch Tests
- Use `csv_text` helpers to generate minimal CSV inputs.
- Assert `total_records`, `classified_records`, `rejected_records`, per-row statuses, and rejection reasons.
- Test label column detection and ambiguous label scenarios.
- Test truncation flags and JSON serialization round-trips.
- Example reference paths:
  - Basic batch classification: [test_batch.py:55-70](file://backend/tests/test_batch.py#L55-L70)
  - Rejection reporting: [test_batch.py:74-90](file://backend/tests/test_batch.py#L74-L90)
  - Label column handling: [test_batch.py:127-148](file://backend/tests/test_batch.py#L127-L148)
  - Truncation and chunking: [test_batch.py:151-187](file://backend/tests/test_batch.py#L151-L187)
  - JSON round-trip: [test_batch.py:231-235](file://backend/tests/test_batch.py#L231-L235)

#### Frontend CSV and Batch Tests
- Construct fixtures using helper functions like `record` and `summary`.
- Assert exact feature ordering, value kinds, missing/imputed/invalid lists, and ground truth detection.
- Validate CSV export escaping, table row capping, and time formatting.
- Example reference paths:
  - CSV mapping assertions: [csvTools.test.mjs:21-85](file://dashboard/tests/csvTools.test.mjs#L21-L85)
  - CSV parsing edge cases: [csvTools.test.mjs:87-135](file://dashboard/tests/csvTools.test.mjs#L87-L135)
  - Batch utility assertions: [batchTools.test.mjs:51-115](file://dashboard/tests/batchTools.test.mjs#L51-L115)

#### Feature Extraction and Validation Tests
- Mock `subprocess.run` and object methods to avoid external dependencies.
- Use temporary files/directories for JSON configs and joblib artifacts.
- Assert initialization constraints, command building, parsing, validation, and report outputs.
- Example reference paths:
  - Initialization and config loading: [test_feature_extractor.py:23-82](file://tests/test_feature_extractor.py#L23-L82)
  - TShark version and command building: [test_feature_extractor.py:84-189](file://tests/test_feature_extractor.py#L84-L189)
  - Output parsing and column validation: [test_feature_extractor.py:236-323](file://tests/test_feature_extractor.py#L236-L323)
  - Category vocabulary loading and validation: [test_feature_validator.py:41-78](file://tests/test_feature_validator.py#L41-L78)
  - Value and category checks: [test_feature_validator.py:176-343](file://tests/test_feature_validator.py#L176-L343)
  - Report generation and saving: [test_feature_validator.py:386-476](file://tests/test_feature_validator.py#L386-L476)

**Section sources**
- [test_api.py:17-89](file://backend/tests/test_api.py#L17-L89)
- [test_batch.py:55-235](file://backend/tests/test_batch.py#L55-L235)
- [csvTools.test.mjs:21-135](file://dashboard/tests/csvTools.test.mjs#L21-L135)
- [batchTools.test.mjs:51-115](file://dashboard/tests/batchTools.test.mjs#L51-L115)
- [test_feature_extractor.py:23-375](file://tests/test_feature_extractor.py#L23-L375)
- [test_feature_validator.py:41-476](file://tests/test_feature_validator.py#L41-L476)