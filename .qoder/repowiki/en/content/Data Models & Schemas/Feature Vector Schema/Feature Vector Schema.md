# Feature Vector Schema

<cite>
**Referenced Files in This Document**
- [feature_design.json](file://feature_design.json)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [feature_extractor.py](file://src/feature_extractor.py)
- [feature_validator.py](file://src/feature_validator.py)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [App.tsx](file://dashboard/src/App.tsx)
- [test_feature_validator.py](file://tests/test_feature_validator.py)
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
This document defines the MQTTGuard 33-feature vector schema used by the baseline Random Forest model. It specifies every feature field, its exact name, intended data type, validation rules, business semantics, and compatibility constraints across the frontend TypeScript interfaces and backend Python preprocessing pipeline.

The schema is anchored by:
- The saved feature order in the model directory.
- The frontend `ModelFeature` metadata describing input kinds, numeric kinds, category counts, known values, missing fill values, and examples.
- The backend `FeatureValidator`, which enforces column ordering and frozen-category membership.
- The frozen `FrozenCategoryEncoder`, which converts each feature into a fixed integer code before the model consumes it.

The design also documents packet applicability, missingness states, and future representation recommendations without changing the existing baseline artifacts.

## Project Structure
The feature contract is implemented across several layers:

```mermaid
graph TB
PCAP["PCAP / PCAPNG Capture"] --> Extractor["FeatureExtractor<br/>TShark field extraction"]
Extractor --> CSV["CSV DataFrame<br/>33 columns in strict order"]
CSV --> Validator["FeatureValidator<br/>Column + value + category checks"]
Validator --> Encoder["FrozenCategoryEncoder<br/>pandas Categorical codes"]
Encoder --> Model["Random Forest Model"]
Dashboard["Dashboard TypeScript UI<br/>ModelFeature metadata"] --> Validator
Dashboard --> Encoder
```

**Diagram sources**
- [feature_extractor.py:33-77](file://src/feature_extractor.py#L33-L77)
- [feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [modelMetadata.ts:13-21](file://dashboard/src/modelMetadata.ts#L13-L21)

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [feature_extractor.py:33-77](file://src/feature_extractor.py#L33-L77)
- [feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)
- [modelMetadata.ts:23-59](file://dashboard/src/modelMetadata.ts#L23-L59)

## Core Components
The core components that define and enforce the 33-feature schema are:

| Component | Responsibility | Key Contract |
|---|---|---|
| Saved feature list | Defines the canonical 33-field order | Exact string names and position |
| Frontend metadata | Declares input kind, numeric kind, category count, known values, missing fill value, and examples | `ModelFeature` interface |
| Feature extractor | Produces TShark-exported fields as strings | Column count and order |
| Feature validator | Checks columns, missing rows, ranges, and unseen categories | Frozen vocabulary compatibility |
| Frozen encoder | Converts features to float32 codes using pandas categorical codes | Missing values filled with zero; unknown categories rejected |

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [modelMetadata.ts:13-21](file://dashboard/src/modelMetadata.ts#L13-L21)
- [feature_extractor.py:33-77](file://src/feature_extractor.py#L33-L77)
- [feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

## Architecture Overview
The feature vector flows from capture through extraction, validation, encoding, and prediction.

```mermaid
sequenceDiagram
participant Source as "PCAP Source"
participant Extractor as "FeatureExtractor"
participant Validator as "FeatureValidator"
participant Encoder as "FrozenCategoryEncoder"
participant Model as "Random Forest"
Source->>Extractor : "Extract 33 TShark fields"
Extractor-->>Source : "CSV DataFrame"
Extractor->>Validator : "Validate columns and values"
Validator->>Encoder : "Apply frozen categories"
Encoder-->>Validator : "Float32 feature vector"
Validator-->>Model : "Compatible or incompatible report"
Encoder-->>Model : "Prediction-ready vector"
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

## Detailed Component Analysis

### Feature Input Kind Enum and Numeric Kind Specification
The frontend declares the allowed input representations for each feature:

- `FeatureInputKind`: `"number"`, `"string"`, or `"mixed"`.
- `numericKind`: `"integer"` or `"number"`.

These types control how the dashboard parses user input and how validation treats values before they reach the backend encoder.

| Field | Meaning | Validation Rule |
|---|---|---|
| `inputKind === "number"` | Value must be parsed as a finite number. | Reject non-finite numbers. |
| `inputKind === "string"` | Value must match one of the saved string categories when `knownValues` includes strings. | Reject unknown string categories. |
| `inputKind === "mixed"` | Value may be provided as either a number or a string. | Choose per-row kind; validate against both numeric and string categories. |
| `numericKind === "integer"` | Numeric values must be whole numbers. | Truncate only after rejecting fractional inputs where required. |
| `numericKind === "number"` | Numeric values may be fractional. | Accept finite floating-point values. |

**Section sources**
- [modelMetadata.ts:1-21](file://dashboard/src/modelMetadata.ts#L1-L21)
- [App.tsx:480-501](file://dashboard/src/App.tsx#L480-L501)

### Category Count, Known Values, Missing Fill Value, and Examples
Each `ModelFeature` entry provides:

- `categoryCount`: Number of distinct categories observed in the training artifact for that feature.
- `knownValues`: Low-cardinality categories included for frontend guidance and validation.
- `missingFillValue`: Default value applied when a feature is missing. For this schema, all features except `tcp.flags` use `0`.
- `examples`: Representative values shown in the dashboard.

Important constraints:
- `categoryCount` describes the saved vocabulary size; it does not guarantee that every valid protocol value is present.
- `knownValues` is advisory and limited to low-cardinality features; high-cardinality features such as `mqtt.msg` do not enumerate all possible values.
- `missingFillValue` is part of the frontend metadata; the backend encoder fills missing values with `0` before categorical encoding.
- `examples` are illustrative and should not be treated as an exhaustive allowed set unless `knownValues` explicitly constrains them.

**Section sources**
- [modelMetadata.ts:13-21](file://dashboard/src/modelMetadata.ts#L13-L21)
- [modelMetadata.ts:23-59](file://dashboard/src/modelMetadata.ts#L23-L59)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

### Feature Ordering Requirements
The 33 features must appear in the exact order defined by the saved model. Both the frontend metadata and backend implementations reference the same ordered list:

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

The backend validator warns if the column order differs but still requires the correct set of columns. The frozen encoder raises an error if any expected feature is missing.

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)

### Type Coercion Rules
Type coercion differs between the frontend and backend:

| Layer | Rule |
|---|---|
| Frontend dashboard | Parses string input into `Number`; rejects non-finite values; enforces integer requirement when `numericKind === "integer"`; truncates to integer when needed; validates against `knownValues` when available. |
| Backend extractor | Reads TShark output as strings initially, preserving original formatting. |
| Backend validator | Performs sanity checks on selected numeric ranges and reports missing values; relies on frozen categories for exact compatibility. |
| Frozen encoder | Fills missing values with `0`, then maps each value to a categorical code; unknown categories raise an explicit error. |

```mermaid
flowchart TD
Start(["Raw Feature Value"]) --> KindCheck{"Frontend inputKind?"}
KindCheck --> |"string"| StringCheck["Match saved string category"]
KindCheck --> |"number"| NumberParse["Parse finite number"]
KindCheck --> |"mixed"| MixedChoice["Choose number or string per row"]
NumberParse --> IntCheck{"numericKind integer?"}
IntCheck --> |"Yes"| IntegerCheck["Reject fractional values"]
IntCheck --> |"No"| RangeCheck["Accept finite number"]
MixedChoice --> StringCheck
MixedChoice --> NumberParse
StringCheck --> Backend["Backend frozen category check"]
IntegerCheck --> Backend
RangeCheck --> Backend
Backend --> Encode["Categorical code or error"]
```

**Diagram sources**
- [App.tsx:480-501](file://dashboard/src/App.tsx#L480-L501)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [feature_validator.py:260-348](file://src/feature_validator.py#L260-L348)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

**Section sources**
- [App.tsx:480-501](file://dashboard/src/App.tsx#L480-L501)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [feature_validator.py:260-348](file://src/feature_validator.py#L260-L348)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

### Compatibility Constraints Across Data Sources
Compatibility depends on three layers:

1. **Column contract**: Exactly 33 columns with the expected names and order.
2. **Value contract**: Values must belong to the frozen category vocabulary.
3. **Missing-value contract**: Missing values are filled with `0` before encoding; therefore, a missing value and a valid zero can become indistinguishable at the encoded stage.

The validator reports:
- Missing or extra columns.
- Completely empty rows.
- Missing value counts per column.
- Unseen categories that will cause encoding errors.
- Whether model category vocabularies could be loaded.

**Section sources**
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

### 33-Field Schema Definition

#### TCP Features

| Field | Name | Data Type | Validation Rules | Business Semantics |
|---|---|---|---|---|
| 1 | `tcp.flags` | String (hex mask) | Must be a hex-encoded TCP flag mask accepted by the saved vocabulary. | TCP control-flag mask exported as hexadecimal text. |
| 2 | `tcp.time_delta` | Number | Finite numeric seconds; no rounding rule is established by the baseline. | Time since the previous frame in the same TCP stream. |
| 3 | `tcp.len` | Integer | Nonnegative integer within reasonable TCP payload bounds; validated against frozen categories. | TCP payload length in bytes. |

**Section sources**
- [modelMetadata.ts:26-28](file://dashboard/src/modelMetadata.ts#L26-L28)
- [feature_design.json:19-52](file://feature_design.json#L19-L52)
- [feature_validator.py:279-306](file://src/feature_validator.py#L279-L306)

#### CONNACK Features

| Field | Name | Data Type | Validation Rules | Business Semantics |
|---|---|---|---|---|
| 4 | `mqtt.conack.flags` | Mixed | Integer or hex mask accepted by the saved vocabulary. | CONNACK flags byte. |
| 5 | `mqtt.conack.flags.reserved` | Number | Boolean-like numeric value accepted by the saved vocabulary. | Reserved bit within CONNACK flags. |
| 6 | `mqtt.conack.flags.sp` | Number | Boolean-like numeric value accepted by the saved vocabulary. | Session Present indicator in CONNACK. |
| 7 | `mqtt.conack.val` | Number | Discrete CONNACK return/result code accepted by the saved vocabulary. | CONNACK result code. |

**Section sources**
- [modelMetadata.ts:29-32](file://dashboard/src/modelMetadata.ts#L29-L32)
- [feature_design.json:53-96](file://feature_design.json#L53-L96)

#### CONNECT Flag Features

| Field | Name | Data Type | Validation Rules | Business Semantics |
|---|---|---|---|---|
| 8 | `mqtt.conflag.cleansess` | Number | Boolean-like numeric value accepted by the saved vocabulary. | CONNECT Clean Session indicator. |
| 9 | `mqtt.conflag.passwd` | Number | Boolean-like numeric value accepted by the saved vocabulary. | Password-present indicator in CONNECT. |
| 10 | `mqtt.conflag.qos` | Number | Small discrete Will QoS code accepted by the saved vocabulary. | CONNECT Will QoS level. |
| 11 | `mqtt.conflag.reserved` | Number | Boolean-like numeric value accepted by the saved vocabulary. | Reserved bit in CONNECT flags. |
| 12 | `mqtt.conflag.retain` | Number | Boolean-like numeric value accepted by the saved vocabulary. | Will Retain indicator in CONNECT. |
| 13 | `mqtt.conflag.uname` | Number | Boolean-like numeric value accepted by the saved vocabulary. | Username-present indicator in CONNECT. |
| 14 | `mqtt.conflag.willflag` | Number | Boolean-like numeric value accepted by the saved vocabulary. | Will-present indicator in CONNECT. |
| 15 | `mqtt.conflags` | Mixed | Integer or hex mask accepted by the saved vocabulary. | CONNECT flags byte. |

**Section sources**
- [modelMetadata.ts:33-40](file://dashboard/src/modelMetadata.ts#L33-L40)
- [feature_design.json:97-184](file://feature_design.json#L97-L184)

#### MQTT Packet-Level Features

| Field | Name | Data Type | Validation Rules | Business Semantics |
|---|---|---|---|---|
| 16 | `mqtt.dupflag` | Number | Boolean-like numeric value accepted by the saved vocabulary. | DUP indicator when applicable to the decoded packet. |
| 17 | `mqtt.hdrflags` | Mixed | Integer or hex mask accepted by the saved vocabulary. | MQTT fixed-header flags byte. |
| 18 | `mqtt.kalive` | Number | Finite numeric keep-alive seconds accepted by the saved vocabulary. | CONNECT Keep Alive duration. |
| 19 | `mqtt.len` | Number | Nonnegative MQTT Remaining Length accepted by the saved vocabulary. | MQTT remaining length in bytes. |
| 20 | `mqtt.msg` | Mixed | Payload represented as integer or hex-like string accepted by the saved vocabulary. | MQTT application payload; high cardinality. |
| 21 | `mqtt.msgid` | Number | Protocol message identifier accepted by the saved vocabulary. | Message identifier used for correlation. |
| 22 | `mqtt.msgtype` | Number | MQTT control-packet type code accepted by the saved vocabulary; range-checked as 1–15. | MQTT message type. |
| 23 | `mqtt.proto_len` | Number | Protocol-name length accepted by the saved vocabulary. | CONNECT protocol-name length. |
| 24 | `mqtt.protoname` | Mixed | Protocol name accepted by the saved vocabulary. | CONNECT protocol name. |
| 25 | `mqtt.qos` | Number | Discrete QoS code accepted by the saved vocabulary. | MQTT Quality of Service level. |
| 26 | `mqtt.retain` | Number | Boolean-like numeric value accepted by the saved vocabulary. | MQTT Retain flag. |

**Section sources**
- [modelMetadata.ts:41-51](file://dashboard/src/modelMetadata.ts#L41-L51)
- [feature_design.json:185-305](file://feature_design.json#L185-L305)
- [feature_validator.py:279-306](file://src/feature_validator.py#L279-L306)

#### Subscription and Will Features

| Field | Name | Data Type | Validation Rules | Business Semantics |
|---|---|---|---|---|
| 27 | `mqtt.sub.qos` | Number | Requested subscription QoS code accepted by the saved vocabulary. | SUBSCRIBE requested QoS. |
| 28 | `mqtt.suback.qos` | Number | SUBACK granted-QoS or result code accepted by the saved vocabulary. | SUBACK response code. |
| 29 | `mqtt.ver` | Number | MQTT protocol version code accepted by the saved vocabulary. | CONNECT protocol version. |
| 30 | `mqtt.willmsg` | Number | Will message value accepted by the saved vocabulary; training data contains no non-null values. | CONNECT Will message payload. |
| 31 | `mqtt.willmsg_len` | Number | Will message length accepted by the saved vocabulary; training data contains no non-null values. | CONNECT Will message length. |
| 32 | `mqtt.willtopic` | Number | Will topic accepted by the saved vocabulary; training data contains no non-null values. | CONNECT Will topic. |
| 33 | `mqtt.willtopic_len` | Number | Will topic length accepted by the saved vocabulary; training data contains no non-null values. | CONNECT Will topic length. |

**Section sources**
- [modelMetadata.ts:52-58](file://dashboard/src/modelMetadata.ts#L52-L58)
- [feature_design.json:306-382](file://feature_design.json#L306-L382)

### Concrete Valid Feature Vector Examples

A valid feature vector must contain exactly 33 values in the documented order. The following examples show proper formatting for different feature types:

| Example | Field | Value Format | Explanation |
|---|---|---|---|
| Hex mask | `tcp.flags` | `'0x00000002'` | Zero-padded hexadecimal TCP flag mask. |
| Hex mask variant | `mqtt.conflags` | `'0x00000002'` | CONNECT flags byte as hex string. |
| Integer flag | `mqtt.conflag.cleansess` | `0` or `1` | Boolean flag represented as integer. |
| Boolean-like flag | `mqtt.retain` | `0` or `1` | Retain flag represented as integer. |
| Numeric delta | `tcp.time_delta` | `0.000001` | Fractional seconds between TCP frames. |
| Integer length | `tcp.len` | `0` | TCP payload length in bytes. |
| Hex payload | `mqtt.msg` | `'2d31'` | Hex-like payload representation. |
| Integer payload | `mqtt.msg` | `0` | Zero-length or encoded payload representation. |
| Protocol version | `mqtt.ver` | `4` | MQTT protocol version code. |
| Message type | `mqtt.msgtype` | `3` | PUBLISH message type. |
| QoS | `mqtt.qos` | `0` | QoS level code. |

A minimal example row would look like:

`['0x00000002', '0.000001', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '3', '0', '4', 'MQTT', '0', '0', '0', '0', '4', '0', '0', '0']`

Note:
- Hex strings must match the saved vocabulary exactly.
- Boolean flags are represented as integers `0` or `1`.
- Numeric values must be finite and conform to `numericKind`.
- Missing values are filled with `0` by the backend encoder, so absent and valid-zero can collide after encoding.

**Section sources**
- [modelMetadata.ts:26-58](file://dashboard/src/modelMetadata.ts#L26-L58)
- [feature_design.json:19-382](file://feature_design.json#L19-L382)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

### Relationship Between Frontend TypeScript Interfaces and Backend Python Validation

```mermaid
classDiagram
class ModelFeature {
+string name
+FeatureInputKind inputKind
+string numericKind
+number categoryCount
+JsonScalar missingFillValue
+JsonScalar[] knownValues
+JsonScalar[] examples
}
class FeatureValidator {
+EXPECTED_FEATURES : string[]
+validate(df, input_file) ValidationReport
-_validate_columns(df, report) void
-_validate_values(df, report) void
-_validate_categories(df, report) void
}
class FrozenCategoryEncoder {
+categories : dict
+transform(X) ndarray
}
ModelFeature --> FeatureValidator : "metadata guides validation"
FeatureValidator --> FrozenCategoryEncoder : "checks frozen categories"
```

**Diagram sources**
- [modelMetadata.ts:13-21](file://dashboard/src/modelMetadata.ts#L13-L21)
- [feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

Key compatibility points:
- The frontend `ModelFeature.name` must correspond to the backend `EXPECTED_FEATURES` list.
- `inputKind` and `numericKind` guide frontend parsing; the backend relies on frozen categories for final compatibility.
- `categoryCount` reflects the saved vocabulary size; `knownValues` provide low-cardinality constraints for the UI.
- `missingFillValue` is `0` for all features except `tcp.flags` in the frontend metadata, while the backend encoder fills missing values with `0` globally.
- Unknown categories in the backend raise explicit errors because the baseline has no fallback policy.

**Section sources**
- [modelMetadata.ts:13-21](file://dashboard/src/modelMetadata.ts#L13-L21)
- [modelMetadata.ts:23-59](file://dashboard/src/modelMetadata.ts#L23-L59)
- [feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

### Missingness States and Packet Applicability
The design distinguishes multiple missingness states rather than treating blanks as zeros:

| State | Meaning | Representation Guidance |
|---|---|---|
| Present | Field was extracted and decoded with a valid value. | Value plus applicability/decode status. |
| Valid zero | Protocol field is present and equals zero. | Distinct from missing/unavailable. |
| Not applicable | Decoded packet type does not define the field. | Do not encode as zero or false. |
| Applicable but missing | Packet should carry the field, but no value was extracted. | Record as missing, not valid zero. |
| Could not decode | Evidence indicates decoding failed. | Preserve decode status separately. |
| Unknown | Cause of blank cannot be determined. | Do not infer not-applicable or decode failure. |

Packet applicability is message-type-aware:
- CONNECT: CONNECT-related flags, protocol name, version, keep-alive, and conditional Will fields.
- CONNACK: CONNACK flags, reserved bit, Session Present, and result code.
- PUBLISH: Header flags, length, payload, QoS, DUP, retain, and conditional message ID.
- SUBSCRIBE/SUBACK: Message type, header flags, length, message ID, and QoS-related fields.
- PINGREQ/PINGRESP/DISCONNECT: Minimal MQTT control fields.
- TCP without decoded MQTT: Only TCP-level features are reliable.

**Section sources**
- [feature_design.json:510-652](file://feature_design.json#L510-L652)

## Dependency Analysis

```mermaid
graph LR
Metadata["frontend/modelMetadata.ts"] --> DashboardUI["dashboard/src/App.tsx"]
Metadata --> SchemaDoc["Feature Vector Schema Documentation"]
Extractor["src/feature_extractor.py"] --> Validator["src/feature_validator.py"]
Validator --> Preprocessing["models/.../preprocessing.py"]
Preprocessing --> ModelArtifacts["saved categories & model"]
Tests["tests/test_feature_validator.py"] --> Validator
```

**Diagram sources**
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [App.tsx:469-750](file://dashboard/src/App.tsx#L469-L750)
- [feature_extractor.py:33-77](file://src/feature_extractor.py#L33-L77)
- [feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [test_feature_validator.py:24-476](file://tests/test_feature_validator.py#L24-L476)

Coupling and cohesion observations:
- The feature order is duplicated across frontend metadata, backend extractor, backend validator, and model preprocessing; changes require coordinated updates.
- The backend validator is loosely coupled to the frozen encoder through shared feature names and category behavior.
- The frontend metadata is independent of runtime model loading but must remain consistent with the saved schema.
- Tests verify column validation, value validation, category validation, and report generation.

**Section sources**
- [feature_extractor.py:33-77](file://src/feature_extractor.py#L33-L77)
- [feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [test_feature_validator.py:24-476](file://tests/test_feature_validator.py#L24-L476)

## Performance Considerations
- The frozen encoder produces a fixed-width float32 matrix, avoiding dynamic category expansion during prediction.
- High-cardinality features such as `mqtt.msg` rely on exact category matching in the baseline; new payloads are likely unseen and will be rejected unless the vocabulary is extended.
- Timing features like `tcp.time_delta` have many distinct values; future designs consider transforms and window statistics, but the baseline uses raw captured values.
- Validation adds overhead for column checks, missing-value counting, range checks, and category lookup; it is most useful for pre-prediction diagnostics.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

Common issues and their meanings:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| Missing columns error | Feature vector lacks one or more of the 33 required fields. | Add all required fields in the exact order. |
| Unexpected columns warning | Extra columns were supplied. | Remove extra columns or ensure only the 33 features are passed. |
| Column order warning | Columns exist but are reordered. | Reorder columns to match the saved feature list. |
| Completely empty rows | A row has no values across all features. | Remove or repair the row. |
| Unseen categories error | A value is not in the frozen vocabulary. | Use a value present in the saved categories or update the model artifacts. |
| Model category vocabularies could not be loaded | Required preprocessing artifact is missing or malformed. | Provide a valid `preprocessing.joblib` or categories file. |
| Out-of-range numeric warning | A numeric field falls outside sanity bounds. | Inspect extraction logic; this is a warning, not always fatal. |
| Hex string mismatch | `tcp.flags`, `mqtt.conflags`, or `mqtt.hdrflags` use unexpected padding or spelling. | Normalize to the exact hex format accepted by the saved vocabulary. |
| Boolean flag mismatch | Flags are provided as strings like `'True'` instead of numeric `0`/`1`. | Convert boolean-like flags to numeric values accepted by the backend. |

**Section sources**
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [test_feature_validator.py:100-173](file://tests/test_feature_validator.py#L100-L173)
- [test_feature_validator.py:195-251](file://tests/test_feature_validator.py#L195-L251)
- [test_feature_validator.py:274-342](file://tests/test_feature_validator.py#L274-L342)

## Conclusion
The MQTTGuard 33-feature vector schema is a frozen, order-sensitive contract between TShark-based extraction, frontend metadata, backend validation, and the Random Forest model. Correct usage requires:

- Exactly 33 fields in the documented order.
- Values compatible with the saved frozen categories.
- Proper handling of hex masks, boolean-like flags, and numeric types.
- Awareness that missing values are filled with `0` before encoding.
- Careful treatment of packet applicability and missingness states.
- Recognition that the current baseline does not normalize hex spellings, expand unknown categories, or generalize high-cardinality payloads.

Future improvements should preserve backward compatibility while moving toward normalized flag masks, explicit missingness metadata, bounded protocol codes, and robust payload summaries.

[No sources needed since this section summarizes without analyzing specific files]