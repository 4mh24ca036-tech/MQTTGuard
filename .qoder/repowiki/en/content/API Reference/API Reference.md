# API Reference

<cite>
**Referenced Files in This Document**
- [backend/main.py](file://backend/main.py)
- [backend/batch.py](file://backend/batch.py)
- [backend/model.py](file://backend/model.py)
- [models/rf_baseline_seed7/20261015_151127/features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [backend/tests/test_api.py](file://backend/tests/test_api.py)
- [backend/tests/test_batch.py](file://backend/tests/test_batch.py)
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
This document describes the MQTTGuard REST API for model-based classification of MQTT traffic features. The service exposes:

- A health check endpoint for verifying that the application and saved model are available.
- A single-row prediction endpoint for classifying one feature record at a time.
- A batch prediction endpoint for processing large CSV files containing many feature rows.

The API is built with FastAPI, uses JSON for single-row requests, and accepts raw UTF-8 CSV text for batch uploads. Authentication is not required.

## Project Structure
The API implementation lives under `backend/`. The main application defines routes, request models, lifespan handling, and error mapping. Batch processing is implemented separately to keep CSV parsing, chunking, and row-level reporting isolated from the HTTP layer. Model loading and validation are encapsulated so endpoints can be tested without loading the full model directly.

```mermaid
graph TB
Client["Client"] --> Main["FastAPI Application<br/>backend/main.py"]
Main --> Health["GET /health"]
Main --> Predict["POST /predict"]
Main --> Batch["POST /predict/batch"]
Predict --> Model["Model Artifacts & Validation<br/>backend/model.py"]
Batch --> BatchModule["CSV Analysis & Chunk Processing<br/>backend/batch.py"]
Model --> Features["features.json"]
Model --> Labels["label_mapping.json"]
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [backend/main.py:1-133](file://backend/main.py#L1-L133)
- [backend/batch.py:1-206](file://backend/batch.py#L1-L206)
- [backend/model.py:1-118](file://backend/model.py#L1-L118)

## Core Components
- **Application factory**: Creates the FastAPI app, loads model artifacts during startup, and registers routes.
- **Single-row request model**: Validates that the request contains a `features` object and forbids extra top-level fields.
- **Model artifacts**: Holds the frozen pipeline, expected feature names, and class ID-to-name mapping.
- **Batch summary model**: Describes aggregate results, per-row outcomes, rejection details, and performance metrics.

Key responsibilities:
- `/health` reports whether the model loaded successfully.
- `/predict` validates input features, maps them to the model’s expected schema, and returns the predicted class name and integer class ID.
- `/predict/batch` reads raw CSV text, enforces size limits, checks required columns, processes records in chunks, and returns a structured summary with per-row status.

**Section sources**
- [backend/main.py:30-35](file://backend/main.py#L30-L35)
- [backend/main.py:38-55](file://backend/main.py#L38-L55)
- [backend/model.py:21-28](file://backend/model.py#L21-L28)
- [backend/batch.py:33-69](file://backend/batch.py#L33-L69)

## Architecture Overview
The API follows a layered design:

- HTTP layer (`main.py`) handles routing, request/response serialization, and error mapping.
- Prediction layer (`model.py`) validates feature contracts and invokes the frozen pipeline.
- Batch layer (`batch.py`) parses CSV, aligns columns, predicts in chunks, and produces a traceable summary.

```mermaid
sequenceDiagram
participant Client as "Client"
participant App as "FastAPI App"
participant Health as "/health"
participant Predict as "/predict"
participant Batch as "/predict/batch"
participant Model as "ModelArtifacts"
participant Pipeline as "Frozen Pipeline"
Client->>App : GET /health
App->>Health : Check artifacts
alt Model unavailable
Health-->>Client : 503 Model is unavailable
else Model available
Health-->>Client : 200 {status : ok, model_loaded : true}
end
Client->>App : POST /predict {features}
App->>Predict : Validate features
Predict->>Model : predict_class(features)
Model->>Pipeline : predict([row])
Pipeline-->>Model : class_id
Model-->>Predict : (class_name, class_id)
Predict-->>Client : 200 {prediction, class_id}
Client->>App : POST /predict/batch (raw CSV)
App->>Batch : analyse_csv(text, artifacts)
Batch->>Pipeline : predict(chunk)
Pipeline-->>Batch : predictions or errors
Batch-->>Client : 200 BatchSummary
```

**Diagram sources**
- [backend/main.py:57-121](file://backend/main.py#L57-L121)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)

## Detailed Component Analysis

### Health Endpoint
- **Method**: `GET`
- **URL**: `/health`
- **Authentication**: None
- **Success response**: `200 OK`
- **Error responses**:
  - `503 Service Unavailable`: Model could not be loaded during application startup.

Response structure:
| Field | Type | Description |
|---|---|---|
| `status` | string | Always `"ok"` when the model is available. |
| `model_loaded` | boolean | `true` when the saved model artifacts were loaded successfully. |

Example success response:
```json
{
  "status": "ok",
  "model_loaded": true
}
```

Example failure response:
```json
{
  "detail": "Model is unavailable"
}
```

Validation rules:
- No request body is expected.
- The endpoint checks whether `app.state.artifacts` exists; if it is `None`, it returns `503`.

Operational notes:
- If model loading fails during startup, the application still starts so the health route remains observable.
- Clients should treat `503` as a transient service readiness issue and retry with backoff.

**Section sources**
- [backend/main.py:41-62](file://backend/main.py#L41-L62)
- [backend/tests/test_api.py:33-37](file://backend/tests/test_api.py#L33-L37)
- [backend/tests/test_api.py:66-73](file://backend/tests/test_api.py#L66-L73)

### Single-Row Prediction Endpoint
- **Method**: `POST`
- **URL**: `/predict`
- **Content-Type**: `application/json`
- **Authentication**: None
- **Success response**: `200 OK`
- **Error responses**:
  - `422 Unprocessable Entity`: Missing required features, unsupported feature value types, non-finite numeric values, or preprocessing/model incompatibility.
  - `500 Internal Server Error`: Unexpected prediction failure.
  - `503 Service Unavailable`: Model is unavailable.

Request body schema:
| Field | Type | Required | Description |
|---|---|---:|---|
| `features` | object | Yes | Named feature values matching the model’s 33-feature contract. Extra top-level request fields are forbidden by the Pydantic model. |

Feature value rules:
- Each feature must be present in the request.
- Allowed value types: string, number, boolean, or null.
- Numeric values must be finite; NaN and infinity are rejected.
- Unknown or nested objects are rejected.

Response structure:
| Field | Type | Description |
|---|---|---|
| `prediction` | string | Predicted class name such as `legitimate`, `bruteforce`, `dos`, `flood`, `malformed`, or `slowite`. |
| `class_id` | integer | Integer class ID mapped by `label_mapping.json`. |

Valid 33-feature request example:
```json
{
  "features": {
    "tcp.flags": 0,
    "tcp.time_delta": 0.001,
    "tcp.len": 120,
    "mqtt.conack.flags": 0,
    "mqtt.conack.flags.reserved": 0,
    "mqtt.conack.flags.sp": 0,
    "mqtt.conack.val": 0,
    "mqtt.conflag.cleansess": 0,
    "mqtt.conflag.passwd": 0,
    "mqtt.conflag.qos": 0,
    "mqtt.conflag.reserved": 0,
    "mqtt.conflag.retain": 0,
    "mqtt.conflag.uname": 0,
    "mqtt.conflag.willflag": 0,
    "mqtt.conflags": 0,
    "mqtt.dupflag": 0,
    "mqtt.hdrflags": 0,
    "mqtt.kalive": 60,
    "mqtt.len": 0,
    "mqtt.msg": "",
    "mqtt.msgid": 0,
    "mqtt.msgtype": 1,
    "mqtt.proto_len": 0,
    "mqtt.protoname": "MQTT",
    "mqtt.qos": 0,
    "mqtt.retain": 0,
    "mqtt.sub.qos": 0,
    "mqtt.suback.qos": 0,
    "mqtt.ver": 4,
    "mqtt.willmsg": "",
    "mqtt.willmsg_len": 0,
    "mqtt.willtopic": "",
    "mqtt.willtopic_len": 0
  }
}
```

Example success response:
```json
{
  "prediction": "legitimate",
  "class_id": 3
}
```

Example validation error response:
```json
{
  "detail": "Missing required features: mqtt.msgtype"
}
```

Null handling:
- Null values are allowed for any feature.
- During batch processing, blank CSV cells are treated as null and may be rejected by the frozen encoder if the model does not support missing values.

Data type constraints:
- Strings: free-form text accepted by the model’s preprocessing.
- Numbers: integers or floats; must be finite.
- Booleans: accepted but converted according to the model’s preprocessing behavior.
- Nested objects, arrays, or other complex types are rejected.

Rate limiting:
- No explicit rate limiting is implemented in the API code.
- Clients should implement client-side throttling and retries with exponential backoff.

**Section sources**
- [backend/main.py:30-35](file://backend/main.py#L30-L35)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)
- [backend/tests/test_api.py:40-63](file://backend/tests/test_api.py#L40-L63)
- [backend/tests/test_api.py:76-89](file://backend/tests/test_api.py#L76-L89)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

### Batch Prediction Endpoint
- **Method**: `POST`
- **URL**: `/predict/batch`
- **Content-Type**: `text/csv`
- **Authentication**: None
- **Success response**: `200 OK`
- **Error responses**:
  - `413 Payload Too Large`: Uploaded CSV exceeds the configured upload limit.
  - `422 Unprocessable Entity`: Empty file, unreadable CSV, wrong encoding, or missing required model features.
  - `500 Internal Server Error`: Unexpected batch prediction failure.
  - `503 Service Unavailable`: Model is unavailable.

Upload format:
- Raw UTF-8 CSV text sent as the request body.
- The first line is the header row.
- All 33 model feature columns must be present.
- An optional label column may be included to attach dataset ground truth to each row.

Supported label column names:
- `label`
- `class`
- `class_name`
- `attack`
- `attack_type`
- `target`

Only one unambiguous label column is used; if multiple candidate columns exist, labels are not inferred.

Batch processing limits:
| Limit | Value | Behavior |
|---|---:|---|
| Maximum upload size | 50 MB | Returns `413` if exceeded. |
| Chunk size | 2,000 rows | CSV is processed in chunks to reduce memory pressure. |
| Result rows retained | 20,000 | Additional rows beyond this limit are excluded from the `records` array, but counts remain accurate. |
| Rejected rows retained | 500 | Additional rejections are excluded from the `rejected` array, but totals remain accurate. |

Response structure:
| Field | Type | Description |
|---|---|---|
| `file_name` | string | Cleaned base name of the uploaded file. |
| `total_records` | integer | Total data rows parsed from the CSV. |
| `classified_records` | integer | Rows successfully classified. |
| `rejected_records` | integer | Rows rejected by preprocessing or the model. |
| `prediction_counts` | object | Count of each predicted class across all classified rows. |
| `legitimate_records` | integer | Number of rows predicted as `legitimate`. |
| `suspicious_records` | integer | Classified rows minus legitimate rows. |
| `processing_seconds` | number | Rounded elapsed processing time. |
| `records_per_second` | number | Throughput estimate based on total records and elapsed time. |
| `label_column` | string or null | Detected label column name, or null if none or ambiguous. |
| `chunk_size` | integer | Chunk size used for processing. |
| `records` | array | Per-row results up to the result row cap. |
| `records_truncated` | boolean | True if more than 20,000 rows were processed. |
| `rejected` | array | Detailed rejection reasons up to the rejection cap. |
| `rejected_truncated` | boolean | True if more than 500 rejections occurred. |

Per-record fields:
| Field | Type | Description |
|---|---|---|
| `row_number` | integer | One-based row number in the uploaded CSV. |
| `dataset_label` | string or null | Label value from the detected label column, or null if absent. |
| `status` | string | Either `"classified"` or `"rejected"`. |
| `prediction` | string or null | Predicted class name for classified rows. |
| `class_id` | integer or null | Integer class ID for classified rows. |
| `rejection_reason` | string or null | Human-readable reason for rejection. |

Example successful batch response shape:
```json
{
  "file_name": "sample.csv",
  "total_records": 3,
  "classified_records": 3,
  "rejected_records": 0,
  "prediction_counts": {
    "legitimate": 3
  },
  "legitimate_records": 3,
  "suspicious_records": 0,
  "processing_seconds": 0.012,
  "records_per_second": 250.0,
  "label_column": "target",
  "chunk_size": 2000,
  "records": [
    {
      "row_number": 1,
      "dataset_label": "flood",
      "status": "classified",
      "prediction": "legitimate",
      "class_id": 3,
      "rejection_reason": null
    },
    {
      "row_number": 2,
      "dataset_label": "legitimate",
      "status": "classified",
      "prediction": "legitimate",
      "class_id": 3,
      "rejection_reason": null
    },
    {
      "row_number": 3,
      "dataset_label": "bruteforce",
      "status": "classified",
      "prediction": "legitimate",
      "class_id": 3,
      "rejection_reason": null
    }
  ],
  "records_truncated": false,
  "rejected": [],
  "rejected_truncated": false
}
```

Example rejection response shape:
```json
{
  "file_name": "bad_rows.csv",
  "total_records": 2,
  "classified_records": 1,
  "rejected_records": 1,
  "prediction_counts": {
    "legitimate": 1
  },
  "legitimate_records": 1,
  "suspicious_records": 0,
  "processing_seconds": 0.005,
  "records_per_second": 400.0,
  "label_column": null,
  "chunk_size": 2000,
  "records": [
    {
      "row_number": 1,
      "dataset_label": null,
      "status": "classified",
      "prediction": "legitimate",
      "class_id": 3,
      "rejection_reason": null
    },
    {
      "row_number": 2,
      "dataset_label": null,
      "status": "rejected",
      "prediction": null,
      "class_id": null,
      "rejection_reason": "Unseen category in tcp.flags"
    }
  ],
  "records_truncated": false,
  "rejected": [
    {
      "row_number": 2,
      "reason": "Unseen category in tcp.flags"
    }
  ],
  "rejected_truncated": false
}
```

Validation rules:
- Empty CSV content is rejected.
- CSV must be readable by pandas.
- All 33 model feature columns must be present.
- Only UTF-8 text is supported; BOM is handled automatically.
- Rows that fail preprocessing or model prediction are marked as rejected rather than silently dropped.

**Section sources**
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/batch.py:21-26](file://backend/batch.py#L21-L26)
- [backend/batch.py:33-69](file://backend/batch.py#L33-L69)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-205](file://backend/batch.py#L168-L205)
- [backend/tests/test_batch.py:55-101](file://backend/tests/test_batch.py#L55-L101)
- [backend/tests/test_batch.py:127-148](file://backend/tests/test_batch.py#L127-L148)
- [backend/tests/test_batch.py:151-182](file://backend/tests/test_batch.py#L151-L182)
- [backend/tests/test_batch.py:199-228](file://backend/tests/test_batch.py#L199-L228)

## Dependency Analysis
The API depends on three core modules:

- `backend/main.py` defines routes and integrates batch and model logic.
- `backend/model.py` loads metadata and the frozen pipeline, validates feature contracts, and maps class IDs to names.
- `backend/batch.py` performs CSV parsing, chunked prediction, and summary generation.

```mermaid
graph LR
Main["backend/main.py"] --> Model["backend/model.py"]
Main --> Batch["backend/batch.py"]
Model --> Features["features.json"]
Model --> Labels["label_mapping.json"]
Batch --> Model
```

**Diagram sources**
- [backend/main.py:13-24](file://backend/main.py#L13-L24)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/batch.py:18-18](file://backend/batch.py#L18-L18)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [backend/main.py:13-24](file://backend/main.py#L13-L24)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/batch.py:18-18](file://backend/batch.py#L18-L18)

## Performance Considerations
- **Single-row predictions**: Each request constructs a small DataFrame and calls the frozen pipeline once. Keep payloads minimal and avoid unnecessary retries.
- **Batch predictions**:
  - Use CSV files no larger than 50 MB.
  - Expect chunked processing at 2,000 rows per chunk.
  - The response retains up to 20,000 per-row records and up to 500 rejection details.
  - Processing throughput is reported as `records_per_second`; use it to monitor performance.
- **Memory usage**: Batch processing avoids loading the entire CSV into memory by using chunked reading.
- **Encoding**: Upload UTF-8 CSV files. Non-UTF-8 content is rejected early.
- **No confidence scores**: The API returns only class names and integer IDs; do not infer confidence from the response.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common integration issues and how to resolve them:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| `503 Service Unavailable` on `/health` | Model artifacts failed to load during startup. | Verify the model directory and serialized pipeline exist. Retry after deployment stabilizes. |
| `422` on `/predict` with missing features | Request omitted one or more of the 33 required features. | Include every feature listed in `features.json`. |
| `422` on `/predict` with unsupported values | Feature values include nested objects, arrays, NaN, or infinity. | Convert values to strings, numbers, booleans, or null. Ensure numeric values are finite. |
| `422` on `/predict/batch` with missing features | CSV header lacks required model feature columns. | Align CSV columns with the 33-feature schema. |
| `422` on `/predict/batch` with empty file | Uploaded CSV has no content. | Send at least a header row and data rows. |
| `413` on `/predict/batch` | CSV exceeds 50 MB. | Split the dataset into smaller files. |
| Batch shows `records_truncated` or `rejected_truncated` | More than 20,000 records or 500 rejections were processed. | Inspect aggregate counts and the truncated flags; review upstream data quality. |
| Batch rejects rows while single-row succeeds | Frozen preprocessing rejects unseen categories or incompatible values. | Inspect `rejected` entries and `rejection_reason` to identify problematic features. |

Debugging recommendations:
- Start with `/health` to confirm service readiness.
- Validate the single-row `/predict` endpoint before uploading large batches.
- Compare batch `prediction_counts` with expected distributions to detect systematic misclassification.
- Use `processing_seconds` and `records_per_second` to detect performance regressions.
- For persistent `500` errors, inspect server logs because the API returns a safe generic message for internal failures.

**Section sources**
- [backend/main.py:57-85](file://backend/main.py#L57-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/tests/test_api.py:50-89](file://backend/tests/test_api.py#L50-L89)
- [backend/tests/test_batch.py:93-124](file://backend/tests/test_batch.py#L93-L124)

## Conclusion
MQTTGuard’s REST API provides a straightforward interface for real-time and batch classification of MQTT traffic features. The health endpoint enables readiness checks, the single-row endpoint supports low-latency inference with strict feature validation, and the batch endpoint offers scalable CSV processing with detailed per-row diagnostics. Clients should enforce correct feature schemas, handle nulls carefully, respect batch limits, and implement client-side retry and throttling strategies since no server-side authentication or rate limiting is defined.

[No sources needed since this section summarizes without analyzing specific files]