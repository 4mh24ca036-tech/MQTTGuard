# Prediction Response Format

<cite>
**Referenced Files in This Document**   
- [main.py](file://backend/main.py)
- [model.py](file://backend/model.py)
- [batch.py](file://backend/batch.py)
- [README.md](file://backend/README.md)
- [App.tsx](file://dashboard/src/App.tsx)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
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
This document describes MQTTGuard’s prediction response format and how the backend, model layer, dashboard, and saved model metadata work together to produce and consume it. It covers:

- The single prediction response returned by `POST /predict`.
- The batch prediction response returned by `POST /predict/batch`.
- The class mapping between numeric IDs and class names.
- Example successful responses, error responses, and edge cases.
- How the dashboard visualizes prediction results.
- JSON serialization behavior, error handling patterns, and HTTP status codes.

The API is a FastAPI service that loads an already-trained Random Forest pipeline and its metadata from a saved model directory. It does not capture live traffic; callers must supply feature values produced by the same feature extraction process expected by the model.

## Project Structure
The prediction response contract spans three main layers:

| Layer | Responsibility | Relevant Files |
|---|---|---|
| API layer | Defines endpoints, validates requests, converts exceptions to HTTP responses | [main.py](file://backend/main.py), [README.md](file://backend/README.md) |
| Model layer | Loads artifacts, validates features, predicts class ID, maps ID to name | [model.py](file://backend/model.py), [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json) |
| Dashboard layer | Sends requests, parses responses, renders classification UI | [App.tsx](file://dashboard/src/App.tsx), [modelMetadata.ts](file://dashboard/src/modelMetadata.ts), [batchTools.ts](file://dashboard/src/batchTools.ts) |

```mermaid
graph TB
Client["Client or Dashboard"] --> API["FastAPI Endpoints<br/>/health, /predict, /predict/batch"]
API --> ModelLayer["Model Artifacts Loader<br/>Feature Validation"]
ModelLayer --> Pipeline["Saved Random Forest Pipeline"]
ModelLayer --> LabelMap["Label Mapping<br/>bruteforce..slowite"]
API --> Dashboard["React Dashboard<br/>Prediction & Batch UI"]
```

**Diagram sources**
- [main.py:38-123](file://backend/main.py#L38-L123)
- [model.py:21-70](file://backend/model.py#L21-L70)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [main.py:1-133](file://backend/main.py#L1-L133)
- [model.py:1-118](file://backend/model.py#L1-L118)
- [README.md:1-126](file://backend/README.md#L1-L126)

## Core Components
MQTTGuard exposes two prediction-related endpoints:

| Endpoint | Purpose | Request Shape | Success Response Shape |
|---|---|---|---|
| `POST /predict` | Classify one feature row | JSON object with `features` map | JSON object with `prediction` and `class_id` |
| `POST /predict/batch` | Classify every row of an uploaded CSV | Raw UTF-8 CSV body | JSON object conforming to `BatchSummary` |

### Single Prediction Response
A successful `/predict` response contains:

| Field | Type | Description | Value Range |
|---|---:|---|---|
| `prediction` | String | Human-readable class name returned by the model | One of the keys in `label_mapping.json`: `bruteforce`, `dos`, `flood`, `legitimate`, `malformed`, `slowite` |
| `class_id` | Integer | Numeric class identifier used internally by the classifier | One of the integer values in `label_mapping.json`: `0`, `1`, `2`, `3`, `4`, `5` |

Important notes:

- There is no `confidence_score` field in the single prediction response. The dashboard explicitly states that no confidence score is provided by this API.
- The response uses standard JSON serialization through FastAPI and Pydantic.
- The dashboard expects exactly these two fields and rejects responses missing either one.

### Batch Prediction Response
A successful `/predict/batch` response conforms to the `BatchSummary` schema. Its most relevant fields are:

| Field | Type | Description |
|---|---:|---|
| `file_name` | String | Cleaned base file name used for reporting |
| `total_records` | Integer | Total number of data rows processed |
| `classified_records` | Integer | Number of rows successfully classified |
| `rejected_records` | Integer | Number of rows rejected by preprocessing or the frozen encoder |
| `prediction_counts` | Object | Count of each predicted class name among classified records |
| `legitimate_records` | Integer | Number of rows predicted as `legitimate` |
| `suspicious_records` | Integer | Classified rows minus legitimate rows |
| `processing_seconds` | Number | Rounded elapsed processing time |
| `records_per_second` | Number | Throughput estimate based on total records and elapsed time |
| `label_column` | String or null | Recognized dataset label column if present |
| `chunk_size` | Integer | Chunk size used while reading the CSV |
| `records` | Array | Per-record details for up to 20,000 rows |
| `records_truncated` | Boolean | Whether more than 20,000 rows were processed |
| `rejected` | Array | Rejection details for up to 500 rows |
| `rejected_truncated` | Boolean | Whether more than 500 rejections occurred |

Each item in `records` follows this shape:

| Field | Type | Description |
|---|---:|---|
| `row_number` | Integer | 1-based row number in the uploaded CSV |
| `dataset_label` | String or null | Label value from the recognized label column, if available |
| `status` | String | Either `classified` or `rejected` |
| `prediction` | String or null | Predicted class name when classified |
| `class_id` | Integer or null | Predicted class ID when classified |
| `rejection_reason` | String or null | Encoder or preprocessing rejection reason when rejected |

Each item in `rejected` follows this shape:

| Field | Type | Description |
|---|---:|---|
| `row_number` | Integer | 1-based row number in the uploaded CSV |
| `reason` | String | First line of the exception message raised during preprocessing or prediction |

**Section sources**
- [main.py:64-85](file://backend/main.py#L64-L85)
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:33-69](file://backend/batch.py#L33-L69)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-196](file://backend/batch.py#L168-L196)
- [batchTools.ts:5-35](file://dashboard/src/batchTools.ts#L5-L35)

## Architecture Overview
The prediction flow connects the dashboard, FastAPI endpoint, model loader, and saved model artifacts.

```mermaid
sequenceDiagram
participant Dashboard as "Dashboard App"
participant API as "FastAPI /predict"
participant Model as "Model Artifacts"
participant Pipeline as "Saved Pipeline"
participant LabelMap as "Label Mapping"
Dashboard->>API : POST /predict with features
API->>Model : predict_class(features)
Model->>Pipeline : predict(feature row)
Pipeline-->>Model : class ID
Model->>LabelMap : resolve class name from ID
LabelMap-->>Model : class name
Model-->>API : (class_name, class_id)
API-->>Dashboard : {prediction, class_id}
```

**Diagram sources**
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

For batch processing, the flow adds CSV parsing, chunked prediction, and aggregation:

```mermaid
flowchart TD
Start(["Upload CSV"]) --> ValidateSize["Validate upload size"]
ValidateSize --> ParseCSV["Parse CSV header and columns"]
ParseCSV --> CheckFeatures["Check required model features"]
CheckFeatures --> ReadChunks["Read CSV in chunks"]
ReadChunks --> PredictChunk["Predict chunk"]
PredictChunk --> Fallback{"Chunk failed?"}
Fallback --> |Yes| RowFallback["Retry per row"]
Fallback --> |No| Aggregate["Aggregate counts and records"]
RowFallback --> Aggregate
Aggregate --> BuildSummary["Build BatchSummary"]
BuildSummary --> Return(["Return JSON response"])
```

**Diagram sources**
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-196](file://backend/batch.py#L168-L196)

## Detailed Component Analysis

### Single Prediction Response Contract
The `/predict` endpoint accepts a JSON request with a `features` map containing all 33 model features. On success, it returns a JSON object with:

- `prediction`: the class name string.
- `class_id`: the integer class ID.

There is no confidence score. The model pipeline returns a hard class assignment, and the code does not compute or expose probabilities.

#### Data Types and Value Ranges
| Field | JSON Type | Backend Type | Allowed Values |
|---|---|---|---|
| `prediction` | String | `str` | Keys from `label_mapping.json` |
| `class_id` | Number | `int` | Integer values from `label_mapping.json` |

#### Successful Response Examples
A successful response looks like this:

```json
{
  "prediction": "legitimate",
  "class_id": 3
}
```

Another example:

```json
{
  "prediction": "flood",
  "class_id": 2
}
```

These examples use real class names and IDs defined in the saved label mapping.

#### Error Responses
Error responses follow FastAPI’s default JSON error structure and include a `detail` field. Common cases:

| Condition | HTTP Status | Response Body Pattern |
|---|---:|---|
| Model not loaded at startup | 503 | `{"detail": "Model is unavailable"}` |
| Missing or invalid feature values | 422 | `{"detail": "<validation message>"}` |
| Feature values unsupported by frozen categories | 422 | `{"detail": "Feature values are not supported by the saved model"}` |
| Unexpected internal failure | 500 | `{"detail": "Prediction failed"}` |

The dashboard treats any non-OK HTTP response as an error and displays the `detail` message when available.

#### Edge Cases
- **Missing features**: The model layer checks for required feature names and raises a validation error before calling the pipeline.
- **Unsupported category values**: If a categorical feature has a value unseen by the frozen preprocessing, the pipeline raises an error, which becomes HTTP 422.
- **Non-finite numbers**: Float features must be finite; infinite or NaN values are rejected.
- **Unknown class ID**: If the pipeline returns an ID not present in `label_mapping.json`, the model layer raises a runtime error.
- **Extra request fields**: The request model forbids extra fields, so unknown top-level keys cause validation errors.

```mermaid
flowchart TD
Input["POST /predict<br/>features map"] --> ValidateRequest["Pydantic validation"]
ValidateRequest --> LoadArtifacts["Check model artifacts"]
LoadArtifacts --> CallPredict["Call predict_class"]
CallPredict --> ValidateFeatures["Check required features<br/>types and finiteness"]
ValidateFeatures --> RunPipeline["Run saved pipeline"]
RunPipeline --> MapID["Map class ID to class name"]
MapID --> Success["Return {prediction, class_id}"]
ValidateRequest --> |Invalid| Error422["HTTP 422"]
LoadArtifacts --> |Unavailable| Error503["HTTP 503"]
RunPipeline --> |Failure| Error422Or500["HTTP 422 or 500"]
```

**Diagram sources**
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [main.py:30-85](file://backend/main.py#L30-L85)
- [model.py:30-117](file://backend/model.py#L30-L117)
- [README.md:53-103](file://backend/README.md#L53-L103)
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)

### Batch Prediction Response Contract
The `/predict/batch` endpoint reads the raw request body as UTF-8 CSV. It validates size, encoding, headers, and required model features before processing.

#### Response Structure
The response is a `BatchSummary` object. Key sections:

1. **Processing metadata**
   - `file_name`, `chunk_size`, `processing_seconds`, `records_per_second`, `label_column`.
2. **Aggregate statistics**
   - `total_records`, `classified_records`, `rejected_records`, `prediction_counts`, `legitimate_records`, `suspicious_records`.
3. **Per-record detail**
   - `records`: up to 20,000 rows with status, prediction, class ID, and rejection reason.
   - `records_truncated`: indicates whether the full record list was not included.
4. **Rejection trace**
   - `rejected`: up to 500 rows with row number and rejection reason.
   - `rejected_truncated`: indicates whether more rejections exist.

#### Statistics Semantics
- `prediction_counts` counts only classified rows.
- `legitimate_records` is derived from the count of `legitimate` predictions.
- `suspicious_records` equals `classified_records - legitimate_records`.
- `records_per_second` is zero when elapsed time is zero.

#### Successful Batch Response Example
```json
{
  "file_name": "test.csv",
  "total_records": 100,
  "classified_records": 95,
  "rejected_records": 5,
  "prediction_counts": {
    "legitimate": 60,
    "flood": 15,
    "dos": 10,
    "bruteforce": 5,
    "malformed": 3,
    "slowite": 2
  },
  "legitimate_records": 60,
  "suspicious_records": 35,
  "processing_seconds": 0.42,
  "records_per_second": 238.1,
  "label_column": "label",
  "chunk_size": 2000,
  "records": [
    {
      "row_number": 1,
      "dataset_label": "legitimate",
      "status": "classified",
      "prediction": "legitimate",
      "class_id": 3,
      "rejection_reason": null
    }
  ],
  "records_truncated": false,
  "rejected": [
    {
      "row_number": 42,
      "reason": "Unseen category in feature X"
    }
  ],
  "rejected_truncated": false
}
```

#### Error Responses
| Condition | HTTP Status | Behavior |
|---|---:|---|
| Upload larger than 50 MB | 413 | Returns a detail explaining the batch limit |
| Non-UTF-8 body | 422 | Rejects with a UTF-8 text requirement |
| Empty CSV | 422 | Reports empty file |
| Missing required features | 422 | Lists missing feature names |
| Invalid CSV | 422 | Wraps pandas parser error |
| Internal batch failure | 500 | Logs and returns generic failure detail |

**Section sources**
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:21-27](file://backend/batch.py#L21-L27)
- [batch.py:29-69](file://backend/batch.py#L29-L69)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-206](file://backend/batch.py#L168-L206)
- [README.md:105-126](file://backend/README.md#L105-L126)
- [batchTools.ts:19-35](file://dashboard/src/batchTools.ts#L19-L35)

### Class Mapping Between Numeric IDs and Class Names
The canonical mapping comes from the saved model metadata:

| Class Name | Numeric ID | Meaning |
|---|---:|---|
| `bruteforce` | 0 | Repeated credential-guessing behavior |
| `dos` | 1 | Denial-of-service traffic patterns |
| `flood` | 2 | High-volume flooding behavior |
| `legitimate` | 3 | Expected MQTT communication with no detected anomaly |
| `malformed` | 4 | Malformed or protocol-invalid MQTT traffic |
| `slowite` | 5 | Slow-rate MQTT connection behavior |

The dashboard also defines the same mapping in TypeScript for consistent ordering and display.

```mermaid
erDiagram
CLASS_MAPPING {
string name PK
int id PK
}
CLASS_MAPPING ||--|| MODEL : "uses"
```

**Diagram sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)

**Section sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:73-78](file://backend/model.py#L73-L78)
- [model.py:114-117](file://backend/model.py#L114-L117)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)

### Relationship Between Prediction Results and Dashboard Visualization
The dashboard consumes both single and batch responses:

- **Single prediction page**
  - Sends `POST /predict` with a `features` map.
  - Parses the response into `{prediction, class_id}`.
  - Displays the human-readable class label, class ID, and a tone-colored tag.
  - Shows a disclaimer that no confidence score is provided.

- **Batch analysis page**
  - Uses `BatchSummary` types to render aggregate metrics, distribution bars, and per-row tables.
  - Renders `prediction_counts` as class distribution bars.
  - Highlights legitimate vs suspicious records.
  - Exports results using the `records` array.

```mermaid
graph LR
Result["Backend Response"] --> Parser["Dashboard Parser"]
Parser --> SingleUI["Single Prediction UI"]
Parser --> BatchUI["Batch Analysis UI"]
SingleUI --> ClassTag["Class Tag<br/>prediction + class_id"]
BatchUI --> Distribution["Distribution Bars<br/>prediction_counts"]
BatchUI --> Table["Results Table<br/>records"]
```

**Diagram sources**
- [App.tsx:418-551](file://dashboard/src/App.tsx#L418-L551)
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)
- [batchTools.ts:74-99](file://dashboard/src/batchTools.ts#L74-L99)

**Section sources**
- [App.tsx:418-551](file://dashboard/src/App.tsx#L418-L551)
- [App.tsx:667-707](file://dashboard/src/App.tsx#L667-L707)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)

## Dependency Analysis
The prediction response depends on several components:

```mermaid
graph TB
Main["backend/main.py"] --> Model["backend/model.py"]
Main --> Batch["backend/batch.py"]
Model --> LabelMapping["models/.../label_mapping.json"]
Dashboard["dashboard/src/App.tsx"] --> Metadata["dashboard/src/modelMetadata.ts"]
Dashboard --> BatchTools["dashboard/src/batchTools.ts"]
Model --> Pipeline["Saved Random Forest Pipeline"]
```

**Diagram sources**
- [main.py:13-24](file://backend/main.py#L13-L24)
- [model.py:13-50](file://backend/model.py#L13-L50)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [App.tsx:3-18](file://dashboard/src/App.tsx#L3-L18)

Key relationships:

- `main.py` imports `predict_class` and `ModelArtifacts` from `model.py`, and `BatchSummary` and `analyse_csv` from `batch.py`.
- `model.py` loads `label_mapping.json` and uses it to translate class IDs to names.
- The dashboard imports `classIds` and `features` from `modelMetadata.ts` and uses `BatchSummary` types from `batchTools.ts`.
- Both backend and frontend agree on class names, but the authoritative mapping is the saved `label_mapping.json`.

**Section sources**
- [main.py:13-24](file://backend/main.py#L13-L24)
- [model.py:13-70](file://backend/model.py#L13-L70)
- [App.tsx:3-18](file://dashboard/src/App.tsx#L3-L18)
- [modelMetadata.ts:1-11](file://dashboard/src/modelMetadata.ts#L1-L11)
- [batchTools.ts:1-35](file://dashboard/src/batchTools.ts#L1-L35)

## Performance Considerations
- **Single prediction latency** depends on loading the saved pipeline and running inference on one feature row.
- **Batch throughput** is controlled by chunk size and model inference speed. The implementation reads CSV in chunks of 2,000 rows and reports `records_per_second`.
- **Memory usage** is reduced by chunked CSV reading rather than loading the entire file into memory.
- **Result truncation** prevents large responses:
  - Up to 20,000 per-record rows.
  - Up to 500 rejection entries.
  - Aggregates still cover the full file even when detail arrays are truncated.

Recommendations:

- For very large files, rely on aggregate statistics rather than inspecting all `records`.
- Monitor `records_truncated` and `rejected_truncated` to detect incomplete detail output.
- Use `processing_seconds` and `records_per_second` to benchmark performance across runs.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| Health check returns 503 | Model artifacts could not load | Check model directory path and saved pipeline file |
| `/predict` returns 422 | Missing, invalid, or unsupported feature values | Ensure all 33 features are present and match saved categories |
| `/predict` returns 500 | Unexpected internal error | Inspect backend logs |
| Batch returns 413 | Uploaded CSV exceeds 50 MB | Split or reduce input size |
| Batch returns 422 | CSV encoding, parsing, or schema issue | Verify UTF-8 encoding and required feature columns |
| Dashboard shows “no confidence score” | API does not return confidence scores | Treat prediction as a hard class assignment |
| Batch table shows fewer rows than expected | Detail arrays are truncated | Check `records_truncated` and `rejected_truncated` |

Error handling patterns:

- The backend catches known validation errors and returns HTTP 422 with a human-readable `detail`.
- Unhandled exceptions become HTTP 500 responses after logging.
- The dashboard parses response bodies as JSON and surfaces `detail` messages to users.
- Batch processing falls back to per-row prediction when a chunk fails, preserving attribution for rejected rows.

**Section sources**
- [main.py:57-85](file://backend/main.py#L57-L85)
- [main.py:87-121](file://backend/main.py#L87-L121)
- [model.py:30-94](file://backend/model.py#L30-L94)
- [batch.py:168-196](file://backend/batch.py#L168-L196)
- [App.tsx:526-551](file://dashboard/src/App.tsx#L526-L551)

## Conclusion
MQTTGuard’s prediction API provides a clear, minimal response contract:

- Single predictions return `prediction` and `class_id` without confidence scores.
- Batch predictions return structured aggregates, per-record outcomes, and rejection traces.
- Class names and IDs are anchored in the saved `label_mapping.json`.
- The dashboard consumes these responses to render classification results, distributions, and tables.
- Errors are communicated through standard HTTP status codes and JSON `detail` messages.

When integrating with this API, clients should validate feature inputs against the saved model’s feature contract, handle 422/500/503 responses, and treat predictions as deterministic class assignments rather than probabilistic scores.