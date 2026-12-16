# Single Prediction Endpoint

<cite>
**Referenced Files in This Document**
- [backend/main.py](file://backend/main.py)
- [backend/model.py](file://backend/model.py)
- [backend/README.md](file://backend/README.md)
- [models/rf_baseline_seed7/20261015_151127/features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [src/feature_validator.py](file://src/feature_validator.py)
- [backend/tests/test_api.py](file://backend/tests/test_api.py)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Endpoint Summary](#endpoint-summary)
3. [Request Schema](#request-schema)
4. [Response Schema](#response-schema)
5. [Validation Rules](#validation-rules)
6. [Error Handling](#error-handling)
7. [Concrete Examples](#concrete-examples)
8. [Architecture Overview](#architecture-overview)
9. [Detailed Component Analysis](#detailed-component-analysis)
10. [Performance Considerations](#performance-considerations)
11. [Rate Limiting Recommendations](#rate-limiting-recommendations)
12. [Troubleshooting Guide](#troubleshooting-guide)
13. [Conclusion](#conclusion)

## Introduction
This document describes the `/predict` endpoint used by MQTTGuard to classify a single feature vector into one of the model’s predefined categories. The endpoint is part of a FastAPI service that loads an existing Random Forest pipeline and its metadata, validates incoming features, runs inference, and returns both the human-readable class name and its integer ID.

The endpoint does not capture network traffic itself; it consumes pre-extracted MQTT/TCP features produced by the project’s feature extraction process and validated against the saved preprocessing contract.

## Endpoint Summary
- **Path:** `/predict`
- **Method:** `POST`
- **Content-Type:** `application/json`
- **Purpose:** Predict a single MQTT/TCP observation using the saved model.
- **Success response:** HTTP 200 with prediction class name and class ID.
- **Client validation failures:** HTTP 422 for missing or invalid features.
- **Unsupported feature values:** HTTP 422 when feature values are incompatible with the frozen model vocabulary.
- **Service-level failures:** HTTP 503 when the model artifacts are unavailable, HTTP 500 for unexpected internal errors.

**Section sources**
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/README.md:53-103](file://backend/README.md#L53-L103)

## Request Schema
The request body is a JSON object with exactly one required field:

| Field | Type | Required | Description |
|---|---|---:|---|
| `features` | Dictionary | Yes | Mapping from feature name to value. Must include all 33 model features. |

### Feature Contract
The model expects these 33 features:

| # | Feature Name | Expected Meaning |
|---:|---|---|
| 1 | `tcp.flags` | TCP flags field |
| 2 | `tcp.time_delta` | Time delta between related packets |
| 3 | `tcp.len` | TCP payload length |
| 4 | `mqtt.conack.flags` | CONACK flags representation |
| 5 | `mqtt.conack.flags.reserved` | Reserved CONACK flag bit |
| 6 | `mqtt.conack.flags.sp` | Session Present CONACK flag |
| 7 | `mqtt.conack.val` | CONACK return code value |
| 8 | `mqtt.conflag.cleansess` | Clean Session flag |
| 9 | `mqtt.conflag.passwd` | Password flag |
| 10 | `mqtt.conflag.qos` | QoS-related connection flag |
| 11 | `mqtt.conflag.reserved` | Reserved connection flag bit |
| 12 | `mqtt.conflag.retain` | Retain flag |
| 13 | `mqtt.conflag.uname` | Username flag |
| 14 | `mqtt.conflag.willflag` | Will flag |
| 15 | `mqtt.conflags` | Combined connection flags |
| 16 | `mqtt.dupflag` | DUP flag |
| 17 | `mqtt.hdrflags` | Header flags |
| 18 | `mqtt.kalive` | Keep-alive interval |
| 19 | `mqtt.len` | MQTT message length |
| 20 | `mqtt.msg` | Message identifier or encoded message value |
| 21 | `mqtt.msgid` | MQTT message ID |
| 22 | `mqtt.msgtype` | MQTT message type |
| 23 | `mqtt.proto_len` | Protocol length field |
| 24 | `mqtt.protoname` | Protocol name string |
| 25 | `mqtt.qos` | Quality of Service level |
| 26 | `mqtt.retain` | Retain flag at message level |
| 27 | `mqtt.sub.qos` | Subscribe QoS |
| 28 | `mqtt.suback.qos` | Suback QoS |
| 29 | `mqtt.ver` | MQTT protocol version |
| 30 | `mqtt.willmsg` | Will message content |
| 31 | `mqtt.willmsg_len` | Will message length |
| 32 | `mqtt.willtopic` | Will topic string |
| 33 | `mqtt.willtopic_len` | Will topic length |

These names come directly from the saved model’s feature list.

**Section sources**
- [backend/main.py:30-35](file://backend/main.py#L30-L35)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [src/feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)

## Response Schema
On success, the endpoint returns HTTP 200 with this JSON structure:

| Field | Type | Description |
|---|---|---|
| `prediction` | String | Human-readable class name returned by the model. |
| `class_id` | Integer | Numeric class ID mapped from the model’s label mapping. |

Supported class names and IDs are defined by the saved label mapping:

| Class Name | Class ID |
|---|---:|
| `bruteforce` | 0 |
| `dos` | 1 |
| `flood` | 2 |
| `legitimate` | 3 |
| `malformed` | 4 |
| `slowite` | 5 |

**Section sources**
- [backend/main.py:85-85](file://backend/main.py#L85-L85)
- [backend/model.py:73-78](file://backend/model.py#L73-L78)
- [backend/model.py:114-117](file://backend/model.py#L114-L117)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

## Validation Rules

### Structural Validation
- The request must be valid JSON.
- The root object must contain a `features` dictionary.
- Extra top-level fields are ignored by the endpoint handler because Pydantic is configured to forbid extra fields at the request model level, but the model layer only uses the expected feature keys.
- All 33 feature names from `features.json` must be present in `features`.

### Value Type Validation
Each feature value must be one of:
- `null`
- String
- Integer
- Float
- Boolean

Nested objects, arrays, or other unsupported types are rejected.

### Numeric Constraints
- Float values must be finite. NaN and infinity are rejected.
- Null values are allowed and are handled by the saved preprocessing pipeline.

### Category Validation
- Categorical features use a frozen category encoder from the saved preprocessing pipeline.
- If a categorical value was not seen during training, the request is rejected as unsupported by the saved model.
- This check happens during model inference rather than through a separate client-side validator.

### Unknown Feature Keys
- Additional keys inside `features` are ignored by the model layer because only the expected feature names are passed to the pipeline.

**Section sources**
- [backend/main.py:30-35](file://backend/main.py#L30-L35)
- [backend/model.py:81-97](file://backend/model.py#L81-L97)
- [backend/README.md:55-58](file://backend/README.md#L55-L58)
- [backend/tests/test_api.py:50-63](file://backend/tests/test_api.py#L50-L63)

## Error Handling

| Condition | HTTP Status | Behavior |
|---|---:|---|
| Model artifacts cannot be loaded | 503 | `/health` and `/predict` report that the model is unavailable. |
| Missing required features | 422 | Returns a detail describing which features are missing. |
| Invalid feature value type | 422 | Rejects nested objects, arrays, or unsupported types. |
| Non-finite float value | 422 | Rejects NaN or infinity. |
| Unsupported categorical value | 422 | Rejects values not present in the frozen model vocabulary. |
| Unexpected internal error | 500 | Logs the exception and returns a safe generic error message. |

### Error Response Details
- Client-facing errors generally include a `detail` field explaining the problem.
- Internal exceptions are logged on the server but are not exposed verbatim to clients.
- A successful response never contains a `detail` field; it contains `prediction` and `class_id`.

**Section sources**
- [backend/main.py:41-49](file://backend/main.py#L41-L49)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/model.py:30-32](file://backend/model.py#L30-L32)
- [backend/model.py:81-97](file://backend/model.py#L81-L97)
- [backend/tests/test_api.py:50-89](file://backend/tests/test_api.py#L50-L89)

## Concrete Examples

### Valid Request
A valid request includes all 33 features. The example below shows the required shape and representative values consistent with the model’s feature contract.

```json
{
  "features": {
    "tcp.flags": 0,
    "tcp.time_delta": 0.001,
    "tcp.len": 64,
    "mqtt.conack.flags": "0",
    "mqtt.conack.flags.reserved": 0,
    "mqtt.conack.flags.sp": 0,
    "mqtt.conack.val": 0,
    "mqtt.conflag.cleansess": 1,
    "mqtt.conflag.passwd": 0,
    "mqtt.conflag.qos": 0,
    "mqtt.conflag.reserved": 0,
    "mqtt.conflag.retain": 0,
    "mqtt.conflag.uname": 0,
    "mqtt.conflag.willflag": 0,
    "mqtt.conflags": 2,
    "mqtt.dupflag": 0,
    "mqtt.hdrflags": 16,
    "mqtt.kalive": 60,
    "mqtt.len": 12,
    "mqtt.msg": 0,
    "mqtt.msgid": 0,
    "mqtt.msgtype": 2,
    "mqtt.proto_len": 4,
    "mqtt.protoname": "MQTT",
    "mqtt.qos": 0,
    "mqtt.retain": 0,
    "mqtt.sub.qos": 0,
    "mqtt.suback.qos": 0,
    "mqtt.ver": 4,
    "mqtt.willmsg": 0,
    "mqtt.willmsg_len": 0,
    "mqtt.willtopic": 0,
    "mqtt.willtopic_len": 0
  }
}
```

### Successful Response
```json
{
  "prediction": "legitimate",
  "class_id": 3
}
```

### Missing Feature Request
If `mqtt.ver` is omitted, the response is HTTP 422 with a detail indicating the missing feature.

### Unsupported Category Request
If a categorical feature such as `mqtt.protoname` contains a value not seen during training, the response is HTTP 422 with a detail indicating that the feature values are not supported by the saved model.

### Internal Failure Request
If the model pipeline raises an unexpected exception, the response is HTTP 500 with a generic failure detail.

**Section sources**
- [backend/README.md:60-103](file://backend/README.md#L60-L103)
- [backend/tests/test_api.py:40-89](file://backend/tests/test_api.py#L40-L89)

## Architecture Overview
The `/predict` endpoint follows a layered design:

```mermaid
graph TB
Client["HTTP Client"]
FastAPI["FastAPI /predict Handler"]
Artifacts["ModelArtifacts<br/>pipeline, features, label_mapping"]
Validator["Feature Validation<br/>missing keys, types, finiteness"]
Pipeline["Saved ML Pipeline<br/>pandas DataFrame predict"]
LabelMap["Label Mapping<br/>class_id to class_name"]
Client --> FastAPI
FastAPI --> Artifacts
FastAPI --> Validator
Validator --> Pipeline
Pipeline --> LabelMap
LabelMap --> FastAPI
FastAPI --> Client
```

**Diagram sources**
- [backend/main.py:38-85](file://backend/main.py#L38-L85)
- [backend/model.py:21-70](file://backend/model.py#L21-L70)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)

## Detailed Component Analysis

### FastAPI Application and `/predict` Handler
The application creates a FastAPI instance, loads model artifacts during startup, and exposes `/health`, `/predict`, and `/predict/batch`.

Key responsibilities:
- Load `ModelArtifacts` into `app.state.artifacts`.
- Check whether the model is available before processing predictions.
- Validate the request body using a Pydantic model.
- Call `predict_class` with the validated features.
- Map validation and model errors to appropriate HTTP status codes.
- Return a stable response containing `prediction` and `class_id`.

```mermaid
sequenceDiagram
participant Client as "HTTP Client"
participant App as "FastAPI App"
participant Handler as "/predict Handler"
participant Model as "predict_class"
participant Pipeline as "Saved Pipeline"
participant Labels as "Label Mapping"
Client->>App : POST /predict
App->>Handler : Parse PredictionRequest
Handler->>Handler : Check app.state.artifacts
alt Model unavailable
Handler-->>Client : 503 Model unavailable
else Model available
Handler->>Model : predict_class(artifacts, features)
Model->>Pipeline : predict(DataFrame[row])
Pipeline-->>Model : class_id
Model->>Labels : Resolve class_id to name
Labels-->>Model : class_name
Model-->>Handler : (class_name, class_id)
Handler-->>Client : 200 {prediction, class_id}
end
```

**Diagram sources**
- [backend/main.py:38-85](file://backend/main.py#L38-L85)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [backend/main.py:38-85](file://backend/main.py#L38-L85)

### Model Artifacts and Prediction Logic
The model layer loads serialized artifacts without training or modifying them. It validates the artifact metadata and then performs feature validation and inference.

Key responsibilities:
- Load `features.json`, `label_mapping.json`, and the frozen pipeline.
- Validate artifact integrity.
- Ensure all required features are present.
- Enforce allowed value types and finiteness.
- Build a one-row pandas DataFrame from the expected feature order.
- Run `pipeline.predict`.
- Convert the returned class ID to an integer.
- Map the class ID back to a class name.

```mermaid
flowchart TD
Start(["predict_class Entry"]) --> CheckMissing["Check Missing Features"]
CheckMissing --> Missing{"Missing Features?"}
Missing --> |Yes| RaiseMissing["Raise InvalidFeaturesError"]
Missing --> |No| IterateFeatures["Iterate Expected Features"]
IterateFeatures --> TypeCheck["Validate Value Type"]
TypeCheck --> FiniteCheck["Validate Finite Float"]
FiniteCheck --> NextFeature{"More Features?"}
NextFeature --> |Yes| IterateFeatures
NextFeature --> |No| BuildDataFrame["Build One-Row DataFrame"]
BuildDataFrame --> Predict["Call Pipeline.predict"]
Predict --> ValidatePrediction["Validate Prediction Length and Type"]
ValidatePrediction --> MapClass["Map class_id to class_name"]
MapClass --> Return(["Return class_name, class_id"])
RaiseMissing --> End(["Exit"])
Return --> End
```

**Diagram sources**
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)

### Feature Validation Contract
Although the API endpoint performs basic validation, the broader project also includes a dedicated feature validator used for dataset compatibility checks. It defines the same 33 expected features and provides detailed diagnostics for missing columns, value issues, and unseen categories.

Key responsibilities:
- Define the expected feature list.
- Validate column presence, count, ordering, and unexpected columns.
- Detect completely empty rows and missing values.
- Perform sanity range checks for selected numeric features.
- Compare categorical values against saved vocabularies when available.
- Generate structured validation reports.

```mermaid
classDiagram
class FeatureValidator {
+EXPECTED_FEATURES : string[]
+validate(df, input_file) ValidationReport
-_load_categories() void
-_validate_columns(df, report) void
-_validate_values(df, report) void
-_validate_categories(df, report) void
+generate_summary(report) string
+save_report(report, output_path) void
}
class ValidationReport {
+input_file : string
+validation_time : string
+total_records : int
+valid_records : int
+incompatible_records : int
+missing_value_stats : dict
+unseen_category_stats : dict
+column_errors : string[]
+value_errors : string[]
+warnings : string[]
+is_compatible : bool
}
FeatureValidator --> ValidationReport : "produces"
```

**Diagram sources**
- [src/feature_validator.py:21-34](file://src/feature_validator.py#L21-L34)
- [src/feature_validator.py:37-211](file://src/feature_validator.py#L37-L211)

**Section sources**
- [src/feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [src/feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)

## Dependency Analysis
The `/predict` endpoint depends on several layers:

```mermaid
graph LR
Main["backend/main.py"]
Model["backend/model.py"]
FeaturesJSON["features.json"]
LabelMapping["label_mapping.json"]
PipelineArtifact["frozen_pipeline.joblib"]
Tests["backend/tests/test_api.py"]
Main --> Model
Model --> FeaturesJSON
Model --> LabelMapping
Model --> PipelineArtifact
Tests --> Main
Tests --> Model
```

**Diagram sources**
- [backend/main.py:19-24](file://backend/main.py#L19-L24)
- [backend/model.py:13-50](file://backend/model.py#L13-L50)
- [backend/tests/test_api.py:9-30](file://backend/tests/test_api.py#L9-L30)

**Section sources**
- [backend/main.py:19-24](file://backend/main.py#L19-L24)
- [backend/model.py:13-70](file://backend/model.py#L13-L70)
- [backend/tests/test_api.py:1-30](file://backend/tests/test_api.py#L1-L30)

## Performance Considerations
- The endpoint processes one feature row per request.
- Each request constructs a one-row pandas DataFrame and calls the saved pipeline’s `predict` method.
- Model loading occurs once at application startup; requests do not reload artifacts.
- The batch endpoint exists for bulk classification and uses chunked CSV processing, but `/predict` remains single-row.
- Because each call invokes the full pipeline, high-throughput clients should consider batching where possible or implementing client-side caching if repeated identical requests are common.

[No sources needed since this section provides general guidance]

## Rate Limiting Recommendations
The repository does not implement built-in rate limiting for `/predict`. Recommended operational practices include:

- Apply a reverse-proxy rate limiter (for example, Nginx, Traefik, or a cloud gateway) around the FastAPI service.
- Use per-client limits based on IP address or authenticated identity.
- Set reasonable request-per-second and burst limits for single-row prediction workloads.
- Monitor 422 and 500 responses to detect malformed or abusive traffic.
- Combine rate limiting with health checks so unhealthy deployments can be drained or removed from load balancers.
- For high-volume scenarios, prefer `/predict/batch` where appropriate to reduce per-request overhead.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common 422 Errors
- **Missing features:** Ensure all 33 features from `features.json` are included.
- **Invalid value type:** Remove nested objects or arrays; use strings, numbers, booleans, or null.
- **Non-finite float:** Replace NaN or infinity with finite numbers or null.
- **Unsupported categorical value:** Verify that categorical values match those seen during training.

### Debugging Steps
1. Confirm the request body is valid JSON.
2. Verify the `features` dictionary contains all 33 expected keys.
3. Check that no feature value is a nested object or array.
4. Ensure float values are finite.
5. Use `/health` to verify the model is loaded.
6. If categorical values are unknown, compare them against the saved preprocessing vocabulary.
7. For dataset-level validation, use the feature validator to inspect missing columns, unseen categories, and value warnings.

### Health and Availability Checks
- `/health` returns HTTP 200 when the model is loaded.
- `/health` returns HTTP 503 when model artifacts are unavailable.
- `/predict` returns HTTP 503 when the model is unavailable.
- Internal prediction failures return HTTP 500 with a safe generic detail.

**Section sources**
- [backend/main.py:41-49](file://backend/main.py#L41-L49)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/model.py:81-97](file://backend/model.py#L81-L97)
- [backend/tests/test_api.py:50-89](file://backend/tests/test_api.py#L50-L89)
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)

## Conclusion
The `/predict` endpoint provides a focused interface for classifying a single MQTT/TCP feature vector using the saved Random Forest model. Clients must supply all 33 features with allowed JSON scalar types and values compatible with the frozen preprocessing vocabulary. Successful responses include both the predicted class name and its integer ID. The endpoint enforces clear validation rules, returns meaningful HTTP 422 errors for client-side problems, and isolates internal failures behind HTTP 500. For production use, operators should add rate limiting, monitor error rates, and consider batch endpoints or client-side optimizations for high-throughput scenarios.