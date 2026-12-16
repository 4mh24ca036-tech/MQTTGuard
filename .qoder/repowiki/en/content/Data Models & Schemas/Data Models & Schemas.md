# Data Models & Schemas

<cite>
**Referenced Files in This Document**
- [backend/model.py](file://backend/model.py)
- [backend/main.py](file://backend/main.py)
- [backend/batch.py](file://backend/batch.py)
- [dashboard/src/modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [dashboard/src/csvTools.ts](file://dashboard/src/csvTools.ts)
- [dashboard/src/batchTools.ts](file://dashboard/src/batchTools.ts)
- [models/rf_baseline_seed7/20261015_151127/features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [feature_design.json](file://feature_design.json)
- [experiments/experimental_v1/feature_contract.json](file://experiments/experimental_v1/feature_contract.json)
- [data/Data/CSV/flood.csv](file://data/Data/CSV/flood.csv)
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
This document defines the data models and schemas used by MQTTGuard for prediction, batch processing, CSV input, and model metadata. It focuses on:

- The 33-feature vector schema required by the saved baseline model.
- Field semantics, validation rules, missingness handling, and compatibility constraints.
- Prediction request/response formats.
- Batch CSV upload format and result structure.
- Frontend TypeScript interfaces and their relationship to backend Python models.
- Model metadata including feature definitions, label mappings, and preprocessing constraints.
- Versioning, migration strategy, and backwards compatibility considerations.

MQTTGuard’s production model is a frozen Random Forest pipeline with a fixed 33-field feature contract. New or experimental representations are documented separately and must not replace the baseline artifacts.

## Project Structure
The data model spans several layers:

- **Backend Python**: FastAPI endpoints, Pydantic request/response models, artifact loading, validation, and batch CSV analysis.
- **Frontend TypeScript**: Feature metadata, CSV parsing/mapping, and batch result types.
- **Model Artifacts**: Saved feature order, label mapping, and preprocessing pipeline.
- **Design Contracts**: Baseline reference schema and an experimental future schema.
- **Sample Data**: TShark-exported CSV containing the full historical field set.

```mermaid
graph TB
Client["Client or Dashboard"] --> API["FastAPI /predict and /predict/batch"]
API --> ModelLoader["Load ModelArtifacts"]
ModelLoader --> Features["features.json"]
ModelLoader --> Labels["label_mapping.json"]
API --> Batch["Batch CSV Analysis"]
Batch --> Pipeline["Frozen Preprocessing + Random Forest"]
DashboardTS["Dashboard TypeScript Types"] --> API
DashboardTS --> Metadata["modelMetadata.ts"]
DesignContract["Experimental Feature Contract"] --> FutureSchema["Future Schema (not deployed)"]
SampleCSV["flood.csv"] --> Batch
```

**Diagram sources**
- [backend/main.py:30-123](file://backend/main.py#L30-L123)
- [backend/model.py:21-70](file://backend/model.py#L21-L70)
- [backend/batch.py:51-69](file://backend/batch.py#L51-L69)
- [dashboard/src/modelMetadata.ts:13-63](file://dashboard/src/modelMetadata.ts#L13-L63)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [backend/main.py:1-133](file://backend/main.py#L1-L133)
- [backend/model.py:1-118](file://backend/model.py#L1-L118)
- [backend/batch.py:1-206](file://backend/batch.py#L1-L206)
- [dashboard/src/modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [dashboard/src/csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [dashboard/src/batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [feature_design.json:1-695](file://feature_design.json#L1-L695)
- [experiments/experimental_v1/feature_contract.json:1-998](file://experiments/experimental_v1/feature_contract.json#L1-L998)
- [data/Data/CSV/flood.csv:1-200](file://data/Data/CSV/flood.csv#L1-L200)

## Core Components
The core data contracts are:

| Contract | Purpose | Key Fields | Validation Rule |
|---|---|---|---|
| Single-row prediction request | Submit one feature row | `features` dictionary | Extra fields forbidden; values must be string, number, boolean, or null; numbers must be finite |
| Single-row prediction response | Return class name and ID | `prediction`, `class_id` | Class name must map to a known integer ID |
| Batch CSV input | Upload a feature table | Required 33 feature columns plus optional label column | UTF-8 text; header must contain all required features; duplicate headers rejected by frontend sample parser |
| Batch result summary | Aggregate classification results | Counts, performance metrics, per-row records, rejected rows | Truncation flags indicate when output was limited |
| Frontend feature metadata | Describe expected feature types and examples | `name`, `inputKind`, `numericKind`, `categoryCount`, `missingFillValue`, `knownValues`, `examples` | Used for client-side validation and display |
| Model artifacts | Frozen model inputs and labels | `pipeline`, `features`, `label_mapping` | Feature names unique and non-empty; label IDs integers |

**Section sources**
- [backend/main.py:30-85](file://backend/main.py#L30-L85)
- [backend/model.py:21-118](file://backend/model.py#L21-L118)
- [backend/batch.py:29-69](file://backend/batch.py#L29-L69)
- [dashboard/src/modelMetadata.ts:1-63](file://dashboard/src/modelMetadata.ts#L1-L63)
- [dashboard/src/csvTools.ts:6-19](file://dashboard/src/csvTools.ts#L6-L19)
- [dashboard/src/batchTools.ts:3-35](file://dashboard/src/batchTools.ts#L3-L35)

## Architecture Overview
The data flow for prediction and batch processing is:

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "FastAPI"
participant Loader as "ModelArtifacts"
participant Validator as "Feature Validator"
participant Pipeline as "Frozen Pipeline"
participant Mapper as "Label Mapping"
Client->>API : POST /predict {features}
API->>Loader : load_artifacts()
Loader-->>API : ModelArtifacts
API->>Validator : predict_class(features)
Validator->>Pipeline : predict(DataFrame[row])
Pipeline-->>Validator : class_id
Validator->>Mapper : reverse lookup
Mapper-->>Validator : class_name
Validator-->>API : (class_name, class_id)
API-->>Client : {prediction, class_id}
```

**Diagram sources**
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/model.py:81-118](file://backend/model.py#L81-L118)

For batch processing:

```mermaid
flowchart TD
Start(["Upload CSV"]) --> Decode["Decode UTF-8-SIG Text"]
Decode --> ParseHeader["Parse Header Columns"]
ParseHeader --> CheckRequired{"All 33 Required Features Present?"}
CheckRequired --> |No| RejectMissing["Reject: Missing Required Features"]
CheckRequired --> |Yes| DetectLabel["Detect Optional Label Column"]
DetectLabel --> ChunkRead["Read CSV in Chunks"]
ChunkRead --> PredictChunk["Predict Chunk"]
PredictChunk --> ChunkSuccess{"Chunk Success?"}
ChunkSuccess --> |Yes| MapResults["Map Class Names and IDs"]
ChunkSuccess --> |No| FallbackRow["Fallback Row-by-Row Prediction"]
FallbackRow --> RecordOutcome["Record Classified or Rejected"]
MapResults --> RecordOutcome
RecordOutcome --> Accumulate["Accumulate Summary Counts"]
Accumulate --> LimitOutput{"Exceeds Output Limits?"}
LimitOutput --> |Yes| Truncate["Set Truncated Flags"]
LimitOutput --> |No| ReturnSummary["Return BatchSummary"]
Truncate --> ReturnSummary
RejectMissing --> End(["Error Response"])
ReturnSummary --> End
```

**Diagram sources**
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-196](file://backend/batch.py#L168-L196)

## Detailed Component Analysis

### 33-Feature Vector Schema
The baseline model requires exactly these 33 features in this order:

1. `tcp.flags`
2. `tcp.time_delta`
3. `tcp.len`
4. `mqtt.conack.flags`
5. `mqtt.conack.flags.reserved`
6. `mqtt.conack.flags.sp`
7. `mqtt.conack.val`
8. `mqtt.conflag.cleansess`
9. `mqtt.conflag.passwd`
10. `mqtt.conflag.qos`
11. `mqtt.conflag.reserved`
12. `mqtt.conflag.retain`
13. `mqtt.conflag.uname`
14. `mqtt.conflag.willflag`
15. `mqtt.conflags`
16. `mqtt.dupflag`
17. `mqtt.hdrflags`
18. `mqtt.kalive`
19. `mqtt.len`
20. `mqtt.msg`
21. `mqtt.msgid`
22. `mqtt.msgtype`
23. `mqtt.proto_len`
24. `mqtt.protoname`
25. `mqtt.qos`
26. `mqtt.retain`
27. `mqtt.sub.qos`
28. `mqtt.suback.qos`
29. `mqtt.ver`
30. `mqtt.willmsg`
31. `mqtt.willmsg_len`
32. `mqtt.willtopic`
33. `mqtt.willtopic_len`

#### Field Semantics and Validation Rules

| Group | Feature | Business Meaning | Expected Type / Representation | Validation Rule |
|---|---|---|---|---|
| TCP transport | `tcp.flags` | TCP control-flag mask exported as hexadecimal text | String or numeric representation accepted by the saved encoder | Must be present; exact category membership enforced by the frozen encoder |
| TCP transport | `tcp.time_delta` | Time from previous frame in the same TCP stream | Finite numeric seconds | Must be finite; missingness should be distinct from zero unless proven by capture context |
| TCP transport | `tcp.len` | TCP payload length in bytes | Nonnegative integer | Must be finite; valid zero is distinct from missing |
| CONNACK | `mqtt.conack.flags` | CONNACK flags byte | Integer mask or compatible hex string | Only applicable to decoded CONNACK |
| CONNACK | `mqtt.conack.flags.reserved` | Reserved bit in CONNACK flags | Boolean-like value | Only applicable to CONNACK |
| CONNACK | `mqtt.conack.flags.sp` | Session Present flag | Boolean-like value | Only applicable to CONNACK |
| CONNACK | `mqtt.conack.val` | CONNACK return/result code | Nominal categorical code | Only applicable to CONNACK |
| CONNECT flags | `mqtt.conflag.cleansess` | Clean Session indicator | Boolean-like value | Only applicable to CONNECT |
| CONNECT flags | `mqtt.conflag.passwd` | Password presence indicator | Boolean-like value; credential contents excluded | Only applicable to CONNECT |
| CONNECT flags | `mqtt.conflag.qos` | Will QoS level | Small discrete protocol code | Conditional on Will semantics |
| CONNECT flags | `mqtt.conflag.reserved` | Reserved bit | Boolean-like value | Only applicable to CONNECT |
| CONNECT flags | `mqtt.conflag.retain` | Will Retain indicator | Boolean-like value | Conditional on Will semantics |
| CONNECT flags | `mqtt.conflag.uname` | Username presence indicator | Boolean-like value; username contents excluded | Only applicable to CONNECT |
| CONNECT flags | `mqtt.conflag.willflag` | Will-present indicator | Boolean-like value | Only applicable to CONNECT |
| CONNECT mask | `mqtt.conflags` | CONNECT flags byte | Integer mask or compatible hex string | Only applicable to CONNECT |
| Fixed-header flags | `mqtt.dupflag` | DUP indicator where defined | Boolean-like value | Packet-dependent applicability |
| Fixed-header flags | `mqtt.hdrflags` | MQTT fixed-header flags byte | Integer mask or compatible hex string | Only applicable to decoded MQTT control packets |
| CONNECT options | `mqtt.kalive` | Keep Alive interval | Numeric seconds | Only applicable to CONNECT |
| MQTT length | `mqtt.len` | MQTT Remaining Length in bytes | Nonnegative integer | Only applicable to decoded MQTT control packets |
| Payload | `mqtt.msg` | Application payload content | High-cardinality string or encoded payload representation | Exact categories may reject unseen payloads |
| Message identifier | `mqtt.msgid` | Protocol message identifier | Integer identifier | Packet/QoS-dependent applicability |
| Packet type | `mqtt.msgtype` | MQTT control packet type | Nominal categorical code | Should be present for decoded MQTT packets |
| Protocol name length | `mqtt.proto_len` | Protocol-name length in bytes | Nonnegative integer | Only applicable to CONNECT |
| Protocol name | `mqtt.protoname` | Decoded protocol name | Categorical identifier | Only applicable to CONNECT |
| QoS | `mqtt.qos` | Quality of Service code | Discrete protocol code | Packet-dependent applicability |
| Retain | `mqtt.retain` | Retain flag | Boolean-like value | Packet-dependent applicability |
| Subscription QoS | `mqtt.sub.qos` | Requested QoS in subscription | Discrete protocol code | Only applicable to SUBSCRIBE |
| SUBACK QoS | `mqtt.suback.qos` | Granted QoS or result code | Discrete protocol code | Only applicable to SUBACK |
| Protocol version | `mqtt.ver` | MQTT protocol version | Nominal categorical code | Only applicable to CONNECT |
| Will payload | `mqtt.willmsg` | Will message content | No non-null training values observed | Conditional on Will present |
| Will payload length | `mqtt.willmsg_len` | Will message length | No non-null training values observed | Conditional on Will present |
| Will topic | `mqtt.willtopic` | Will topic name | No non-null training values observed | Conditional on Will present |
| Will topic length | `mqtt.willtopic_len` | Will topic length | No non-null training values observed | Conditional on Will present |

**Section sources**
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [feature_design.json:19-382](file://feature_design.json#L19-L382)
- [experiments/experimental_v1/feature_contract.json:60-94](file://experiments/experimental_v1/feature_contract.json#L60-L94)
- [data/Data/CSV/flood.csv:1-200](file://data/Data/CSV/flood.csv#L1-L200)

### Prediction Request and Response Format

#### Single-Row Prediction Request
- **Endpoint**: `POST /predict`
- **Body**: JSON object with a single key `features`.
- **Constraints**:
  - Extra keys are forbidden.
  - Each feature value must be a string, number, boolean, or null.
  - Numbers must be finite.
  - All 33 required feature names must be present.
  - Unknown categories may be rejected by the frozen preprocessing.

Example shape (conceptual):
```json
{
  "features": {
    "tcp.flags": "0x00000010",
    "tcp.time_delta": 0.000012,
    "tcp.len": 0,
    "mqtt.msgtype": 3,
    "mqtt.hdrflags": "0x00000030",
    "mqtt.len": 16,
    "mqtt.msg": "2d31",
    "mqtt.qos": 0,
    "mqtt.retain": 0,
    "mqtt.dupflag": 0,
    "mqtt.msgid": null,
    "mqtt.ver": 4,
    "mqtt.protoname": "MQTT",
    "mqtt.proto_len": 4,
    "mqtt.kalive": 60,
    "mqtt.conflags": "0x00000002",
    "mqtt.conflag.cleansess": 0,
    "mqtt.conflag.passwd": 0,
    "mqtt.conflag.qos": 0,
    "mqtt.conflag.reserved": 0,
    "mqtt.conflag.retain": 0,
    "mqtt.conflag.uname": 0,
    "mqtt.conflag.willflag": 0,
    "mqtt.conack.flags": "0x00000000",
    "mqtt.conack.flags.reserved": 0,
    "mqtt.conack.flags.sp": 0,
    "mqtt.conack.val": 0,
    "mqtt.sub.qos": 0,
    "mqtt.suback.qos": 0,
    "mqtt.willmsg": null,
    "mqtt.willmsg_len": 0,
    "mqtt.willtopic": null,
    "mqtt.willtopic_len": 0
  }
}
```

#### Single-Row Prediction Response
- **Fields**:
  - `prediction`: predicted class name.
  - `class_id`: integer class ID mapped by `label_mapping.json`.

Example shape (conceptual):
```json
{
  "prediction": "legitimate",
  "class_id": 3
}
```

**Section sources**
- [backend/main.py:30-85](file://backend/main.py#L30-L85)
- [backend/model.py:81-118](file://backend/model.py#L81-L118)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

### Batch Processing Result Structure

#### Batch Input
- **Endpoint**: `POST /predict/batch`
- **Content-Type**: Raw UTF-8 text CSV.
- **Size limit**: 50 MB.
- **Required columns**: All 33 model features.
- **Optional label column**: One of `label`, `class`, `class_name`, `attack`, `attack_type`, `target`. Ambiguous or multiple label columns are ignored.

#### Batch Result Summary
| Field | Type | Meaning |
|---|---|---|
| `file_name` | string | Sanitized uploaded file name |
| `total_records` | int | Total rows processed |
| `classified_records` | int | Rows successfully classified |
| `rejected_records` | int | Rows rejected by preprocessing or model |
| `prediction_counts` | dict | Count per class name |
| `legitimate_records` | int | Count of legitimate predictions |
| `suspicious_records` | int | Classified minus legitimate |
| `processing_seconds` | float | Rounded processing time |
| `records_per_second` | float | Throughput estimate |
| `label_column` | string or null | Detected label column name |
| `chunk_size` | int | Internal chunk size used |
| `records` | list | Per-row results, truncated if needed |
| `records_truncated` | bool | Whether more records exist than returned |
| `rejected` | list | Rejection reasons, truncated if needed |
| `rejected_truncated` | bool | Whether more rejections exist than returned |

#### Per-Row Result
| Field | Type | Meaning |
|---|---|---|
| `row_number` | int | 1-based row index |
| `dataset_label` | string or null | Optional ground truth label |
| `status` | enum | `classified` or `rejected` |
| `prediction` | string or null | Predicted class name |
| `class_id` | int or null | Mapped class ID |
| `rejection_reason` | string or null | Encoder or model rejection reason |

**Section sources**
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/batch.py:29-69](file://backend/batch.py#L29-L69)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-206](file://backend/batch.py#L168-L206)

### CSV Data Specifications

#### Backend CSV Handling
- Accepts UTF-8 text with optional BOM.
- Empty files raise an error.
- Missing required model features raise an error.
- Reads CSV in chunks of 2,000 rows.
- Falls back to row-by-row prediction when a chunk fails, so each rejection can be attributed to a specific row.
- Maximum result rows: 20,000.
- Maximum rejected rows reported: 500.

#### Frontend CSV Sample Parsing
- Uses a streaming parser that supports quoted fields and escaped quotes.
- Validates:
  - UTF-8 encoding.
  - Non-empty header.
  - No empty column names.
  - No duplicate column names.
  - Selected row has the correct number of fields.
- Maps CSV strings to feature values using `modelMetadata.ts`.
- Applies `missingFillValue` for features that allow it.
- Tracks missing, imputed, and invalid features.
- Recognizes label columns and returns `"Unknown"` when no label is available.

**Section sources**
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-206](file://backend/batch.py#L168-L206)
- [dashboard/src/csvTools.ts:21-96](file://dashboard/src/csvTools.ts#L21-L96)
- [dashboard/src/csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [dashboard/src/csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

### Frontend TypeScript Interfaces vs Backend Python Models

| Frontend Concept | Backend Equivalent | Relationship |
|---|---|---|
| `ModelFeature` | `features.json` + preprocessing vocabulary | Defines expected feature names, kinds, and examples |
| `classIds` | `label_mapping.json` | Maps class names to integer IDs |
| `CsvSample` / `MappedCsvSample` | Uploaded CSV rows | Frontend parses and validates before sending to backend |
| `BatchRecord` | `BatchRecord` Pydantic model | Mirrors backend per-row result structure |
| `RejectedRecord` | `RejectedRecord` Pydantic model | Mirrors backend rejection trace |
| `BatchSummary` | `BatchSummary` Pydantic model | Mirrors backend aggregate result |

```mermaid
classDiagram
class ModelFeature {
+string name
+string inputKind
+string numericKind
+number categoryCount
+JsonScalar missingFillValue
+JsonScalar[] knownValues
+JsonScalar[] examples
}
class CsvSample {
+string[] headers
+string[] row
+number rowNumber
}
class MappedCsvSample {
+Record~string,string~ values
+Record~string,"number"|"string"~ valueKinds
+string[] missingFeatures
+string[] imputedFeatures
+string[] invalidFeatures
+string groundTruth
}
class BatchRecord {
+number row_number
+string dataset_label
+string status
+string prediction
+number class_id
+string rejection_reason
}
class BatchSummary {
+string file_name
+number total_records
+number classified_records
+number rejected_records
+Record~string,number~ prediction_counts
+number legitimate_records
+number suspicious_records
+number processing_seconds
+number records_per_second
+string label_column
+number chunk_size
+BatchRecord[] records
+boolean records_truncated
+RejectedRecord[] rejected
+boolean rejected_truncated
}
ModelFeature <.. MappedCsvSample : "used for validation"
BatchSummary o--> BatchRecord : "contains"
```

**Diagram sources**
- [dashboard/src/modelMetadata.ts:13-63](file://dashboard/src/modelMetadata.ts#L13-L63)
- [dashboard/src/csvTools.ts:6-19](file://dashboard/src/csvTools.ts#L6-L19)
- [dashboard/src/batchTools.ts:3-35](file://dashboard/src/batchTools.ts#L3-L35)
- [backend/batch.py:33-69](file://backend/batch.py#L33-L69)

**Section sources**
- [dashboard/src/modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [dashboard/src/csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [dashboard/src/batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [backend/batch.py:33-69](file://backend/batch.py#L33-L69)

### Model Metadata Format

#### Feature Definitions
- `features.json` defines the canonical ordered list of 33 feature names.
- `modelMetadata.ts` derives frontend feature metadata from the saved model and preprocessing vocabulary.
- Some features have `missingFillValue` defined in the frontend; currently only `tcp.flags` is explicitly given a fill value of zero in the derived metadata.
- `categoryCount` reflects the number of distinct categories seen during preprocessing.
- `knownValues` includes low-cardinality categories for UI guidance.

#### Label Mappings
- `label_mapping.json` maps six classes to integer IDs:
  - bruteforce: 0
  - dos: 1
  - flood: 2
  - legitimate: 3
  - malformed: 4
  - slowite: 5

#### Preprocessing Constraints
- The saved pipeline uses a `FrozenCategoryEncoder`.
- Categories not seen during training are rejected.
- Missing parsed values were filled with numeric zero before category encoding.
- Extra request fields are ignored after validation.
- The model expects a DataFrame row with exactly the saved feature order.

**Section sources**
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [dashboard/src/modelMetadata.ts:23-63](file://dashboard/src/modelMetadata.ts#L23-L63)
- [backend/model.py:39-70](file://backend/model.py#L39-L70)
- [backend/model.py:96-101](file://backend/model.py#L96-L101)

### Valid Data Instances and Transformation Rules

#### Valid Feature Instance
A valid instance must include all 33 feature names. Values may be:
- Strings, such as hexadecimal flag masks.
- Numbers, including integers and floats.
- Booleans.
- Null, where the field is absent or unavailable.

Examples of acceptable patterns:
- Hexadecimal TCP or MQTT flag masks: `"0x00000010"`, `"0x00000002"`.
- Numeric lengths and intervals: `0`, `16`, `60`.
- Protocol codes: `0`, `1`, `2`, `3`, `4`, `5`, `8`, `9`, `12`, `13`, `14`.
- Protocol names: `"MQTT"`.
- Payload strings or encoded payload values.
- Null for unavailable identifiers or fields not applicable to the current packet type.

#### Transformation Rules
- Frontend CSV mapping converts raw strings into typed values based on `inputKind` and `numericKind`.
- Mixed-type features accept either known strings or numeric-looking values.
- Invalid numeric values are flagged but do not automatically block submission; backend validation still applies.
- Missing values may be imputed with `missingFillValue` in the frontend.
- Backend rejects:
  - Missing required features.
  - Non-finite numbers.
  - Unsupported value types.
  - Categories not recognized by the frozen encoder.

**Section sources**
- [dashboard/src/csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [backend/model.py:81-95](file://backend/model.py#L81-L95)
- [backend/model.py:96-101](file://backend/model.py#L96-L101)

### Compatibility Constraints

#### Backwards Compatibility
- The baseline 33-feature schema is frozen.
- Adding new features does not change the saved model.
- Extra request fields are ignored by the model after validation.
- Changing feature order would break the saved pipeline because the DataFrame is constructed from the saved feature list.

#### Experimental Schema
- The experimental contract defines a separate future schema with privacy-conscious derived features.
- It excludes raw sensitive fields such as application payload, Will payload, Will topic, password contents, and username contents.
- It introduces structured missingness states and provenance metadata.
- It is not approved for training or deployment until further review.

**Section sources**
- [feature_design.json:1-18](file://feature_design.json#L1-L18)
- [feature_design.json:384-509](file://feature_design.json#L384-L509)
- [experiments/experimental_v1/feature_contract.json:96-140](file://experiments/experimental_v1/feature_contract.json#L96-L140)
- [experiments/experimental_v1/feature_contract.json:141-251](file://experiments/experimental_v1/feature_contract.json#L141-L251)

### Data Versioning, Migration Strategies, and Backwards Compatibility

#### Current Versioning
- The baseline model directory is pinned: `models/rf_baseline_seed7/20261015_151127`.
- `features.json` is the source of truth for feature order.
- `label_mapping.json` is the source of truth for class names and IDs.
- The design contract marks the baseline schema as a frozen reference.

#### Migration Strategy
- Do not modify the saved baseline artifacts.
- Introduce new schemas under experimental directories.
- Maintain explicit compatibility checks between frontend metadata, backend feature list, and model artifacts.
- Use the experimental contract to plan future changes without breaking the production model.
- When migrating, preserve:
  - Feature ordering.
  - Category encodings.
  - Label mappings.
  - Missingness semantics.
  - Provenance and auditability.

#### Backwards Compatibility Considerations
- Clients must send all 33 required features.
- Clients may send extra fields, but they are ignored by the model.
- New feature extraction pipelines should validate against both the baseline contract and the experimental contract.
- Any change to `features.json` or `label_mapping.json` requires model retraining and artifact versioning.
- Frontend `modelMetadata.ts` must stay synchronized with the deployed model metadata.

**Section sources**
- [backend/model.py:13-18](file://backend/model.py#L13-L18)
- [feature_design.json:1-18](file://feature_design.json#L1-L18)
- [feature_design.json:677-695](file://feature_design.json#L677-L695)
- [experiments/experimental_v1/feature_contract.json:1-23](file://experiments/experimental_v1/feature_contract.json#L1-L23)

## Dependency Analysis

```mermaid
graph LR
MainPy["main.py"] --> BatchPy["batch.py"]
MainPy --> ModelPy["model.py"]
ModelPy --> FeaturesJson["features.json"]
ModelPy --> LabelMappingJson["label_mapping.json"]
DashboardTs["modelMetadata.ts"] --> CsvToolsTs["csvTools.ts"]
DashboardTs --> BatchToolsTs["batchTools.ts"]
FloodCsv["flood.csv"] --> BatchPy
```

**Diagram sources**
- [backend/main.py:13-24](file://backend/main.py#L13-L24)
- [backend/model.py:46-50](file://backend/model.py#L46-L50)
- [dashboard/src/modelMetadata.ts:1-63](file://dashboard/src/modelMetadata.ts#L1-L63)
- [dashboard/src/csvTools.ts:1-19](file://dashboard/src/csvTools.ts#L1-L19)
- [dashboard/src/batchTools.ts:1-35](file://dashboard/src/batchTools.ts#L1-L35)
- [data/Data/CSV/flood.csv:1-200](file://data/Data/CSV/flood.csv#L1-L200)

**Section sources**
- [backend/main.py:1-133](file://backend/main.py#L1-L133)
- [backend/batch.py:1-206](file://backend/batch.py#L1-L206)
- [backend/model.py:1-118](file://backend/model.py#L1-L118)
- [dashboard/src/modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [dashboard/src/csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [dashboard/src/batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [data/Data/CSV/flood.csv:1-200](file://data/Data/CSV/flood.csv#L1-L200)

## Performance Considerations
- Batch processing uses chunked CSV reading to avoid loading entire files into memory at once.
- Chunk size is 2,000 rows.
- Large uploads are capped at 50 MB.
- Output is truncated to 20,000 records and 500 rejected rows to keep responses manageable.
- If a whole chunk fails, the system falls back to row-by-row prediction to preserve attribution.
- Processing throughput is reported as `records_per_second`.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Errors

| Symptom | Likely Cause | Resolution |
|---|---|---|
| `/health` returns 503 | Model artifacts failed to load | Check model directory path and serialized pipeline availability |
| `/predict` returns 422 | Missing or invalid features | Ensure all 33 features are present and values are finite |
| `/predict` returns 422 with unsupported feature values | Frozen encoder rejected unseen categories | Align input with saved preprocessing vocabulary |
| `/predict/batch` returns 422 | CSV missing required features | Add all 33 model feature columns |
| `/predict/batch` returns 422 | Not UTF-8 text | Encode CSV as UTF-8 |
| `/predict/batch` returns 413 | File too large | Reduce CSV size below 50 MB |
| Batch result shows many rejections | Unseen categories or malformed preprocessing input | Inspect `rejected` list and compare with `features.json` |
| Frontend CSV sample shows invalid features | Numeric formatting or integer constraint mismatch | Fix decimal notation or ensure integer fields are whole numbers |

**Section sources**
- [backend/main.py:57-85](file://backend/main.py#L57-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [dashboard/src/csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)

## Conclusion
MQTTGuard’s data model centers on a frozen 33-feature vector, a strict label mapping, and a conservative preprocessing pipeline. The backend enforces feature completeness and value validity, while the frontend provides type-aware validation and user-friendly metadata. Batch processing adds robustness through chunked I/O, per-row attribution, and truncation controls. The experimental contract documents a future direction with richer missingness semantics and privacy-conscious derived features, but it remains separate from the deployed baseline. Maintaining alignment among `features.json`, `label_mapping.json`, backend models, and frontend TypeScript interfaces is essential for reliable operation and safe evolution.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Appendix A: Prediction Flow Decision Logic

```mermaid
flowchart TD
Start(["Prediction Entry"]) --> LoadArtifacts["Load ModelArtifacts"]
LoadArtifacts --> ValidateFeatures["Validate Required Features"]
ValidateFeatures --> TypeCheck{"Types Valid?"}
TypeCheck --> |No| RejectType["Reject: Invalid Feature Type"]
TypeCheck --> |Yes| FiniteCheck{"Numbers Finite?"}
FiniteCheck --> |No| RejectFinite["Reject: Non-Finite Number"]
FiniteCheck --> |Yes| BuildRow["Build Feature Row"]
BuildRow --> Predict["Call Frozen Pipeline"]
Predict --> ClassIdCheck{"Class ID Valid?"}
ClassIdCheck --> |No| RejectClassId["Reject: Invalid Class ID"]
ClassIdCheck --> |Yes| LookupName["Lookup Class Name"]
LookupName --> ReturnResult["Return Prediction and Class ID"]
RejectType --> End(["Error Response"])
RejectFinite --> End
RejectClassId --> End
ReturnResult --> End
```

**Diagram sources**
- [backend/model.py:81-118](file://backend/model.py#L81-L118)

### Appendix B: CSV Validation Flow

```mermaid
flowchart TD
Start(["CSV Input"]) --> ReadSample["Read Headers and Sample Row"]
ReadSample --> ValidateEncoding{"UTF-8 Valid?"}
ValidateEncoding --> |No| ErrorEncoding["Error: Invalid Encoding"]
ValidateEncoding --> |Yes| ValidateHeaders["Validate Headers"]
ValidateHeaders --> HasEmptyHeader{"Empty Header?"}
HasEmptyHeader --> |Yes| ErrorEmptyHeader["Error: Empty Column Name"]
HasEmptyHeader --> |Yes| DuplicateHeaders{"Duplicate Headers?"}
DuplicateHeaders --> |Yes| ErrorDuplicates["Error: Duplicate Column Names"]
DuplicateHeaders --> |No| MatchFeatures{"Matches Required Features?"}
MatchFeatures --> |No| ErrorMissing["Error: Missing Required Features"]
MatchFeatures --> |Yes| MapValues["Map Values and Kinds"]
MapValues --> ImputeMissing["Apply Missing Fill Values"]
ImputeMissing --> ValidateNumeric["Validate Numeric Values"]
ValidateNumeric --> DetectLabel["Detect Label Column"]
DetectLabel --> ReturnMapped["Return Mapped Sample"]
ErrorEncoding --> End(["Error"])
ErrorEmptyHeader --> End
ErrorDuplicates --> End
ErrorMissing --> End
ReturnMapped --> End
```

**Diagram sources**
- [dashboard/src/csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)