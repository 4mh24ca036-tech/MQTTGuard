# CSV Data Specifications

<cite>
**Referenced Files in This Document**   
- [feature_extractor.py](file://src/feature_extractor.py)
- [feature_validator.py](file://src/feature_validator.py)
- [csvTools.ts](file://dashboard/src/csvTools.ts)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [batch.py](file://backend/batch.py)
- [model.py](file://backend/model.py)
- [flood.csv](file://data/Data/CSV/flood.csv)
- [mqttguard_test_features.csv](file://results/pcap_validation_20261108_1852/mqttguard_test_features.csv)
- [predictions.csv](file://results/api_evaluation/run_20261031_095835/predictions.csv)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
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
This document defines the CSV data specifications used by MQTTGuard for both input feature vectors and output predictions. It explains:
- The required 33-column input schema that matches the trained Random Forest model.
- The expected column ordering, data types, encoding, and missing-value behavior.
- How CSV parsing, validation, and transformation work across the Python backend and TypeScript dashboard.
- How the CSV format relates to the underlying feature extraction pipeline from PCAP files.
- Performance considerations for large datasets, memory management, and batch processing.

MQTTGuard’s model expects exactly 33 features extracted from TCP and MQTT packet fields. Input CSVs must provide these features in the exact order defined by the model contract. Output CSVs contain per-row predictions plus optional dataset labels and status information.

## Project Structure
The CSV specification is enforced at multiple layers:
- Feature extraction produces a canonical 33-column CSV from PCAP files.
- The Python backend validates and classifies uploaded CSVs using frozen model artifacts.
- The dashboard parses and maps user-uploaded CSV samples against the same feature contract.
- Saved model metadata defines the exact feature names and label mapping.

```mermaid
graph TB
PCAP["PCAP / PCAPNG"] --> Extractor["FeatureExtractor<br/>src/feature_extractor.py"]
Extractor --> InputCSV["Input CSV<br/>33 model features"]
InputCSV --> Backend["Batch classifier<br/>backend/batch.py"]
Backend --> ModelArtifacts["Frozen model artifacts<br/>backend/model.py"]
ModelArtifacts --> Predictions["Output CSV<br/>predictions.csv"]
Dashboard["Dashboard CSV parser<br/>dashboard/src/csvTools.ts"] --> InputCSV
Metadata["Model metadata<br/>features.json, label_mapping.json"] --> ModelArtifacts
```

**Diagram sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

## Core Components
MQTTGuard uses three main components around CSV handling:

| Component | Responsibility | Key Contract |
|---|---|---|
| Feature extractor | Converts PCAP/PCAPNG into a canonical 33-column CSV | Exactly 33 columns in model-defined order |
| Batch classifier | Reads CSV, validates required features, predicts classes | Required feature names match `features.json` |
| Dashboard CSV parser | Parses user-uploaded CSV samples and maps them to model features | Same 33-feature contract with type rules |

The model artifact directory contains:
- `features.json`: ordered list of 33 feature names.
- `label_mapping.json`: mapping from class name to integer ID.
- Frozen pipeline used for prediction without retraining.

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

## Architecture Overview
The end-to-end flow connects raw network captures to CSV-based predictions.

```mermaid
sequenceDiagram
participant User as "User"
participant TShark as "TShark"
participant Extractor as "FeatureExtractor"
participant CSV as "Input CSV"
participant Backend as "Batch Classifier"
participant Model as "Frozen Pipeline"
participant Output as "Predictions CSV"
User->>Extractor : "Extract features from PCAP"
Extractor->>TShark : "Run field extraction"
TShark-->>Extractor : "Tabular field values"
Extractor->>CSV : "Write 33-column CSV"
User->>Backend : "Upload CSV"
Backend->>Backend : "Validate headers and required features"
Backend->>Model : "Predict chunk or row"
Model-->>Backend : "Class ID"
Backend->>Output : "Write prediction results"
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [model.py:81-117](file://backend/model.py#L81-L117)

## Detailed Component Analysis

### Input CSV Schema: 33 Model Features
The input CSV must contain exactly the 33 features defined by the model. The canonical order is:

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

These names come directly from the saved model metadata and are enforced by both the feature extractor and validator.

#### Column Ordering Requirements
- The backend requires the header names to include all 33 model features.
- The feature extractor writes the DataFrame with columns renamed to the expected feature names.
- The dashboard checks that every required model feature exists in the uploaded CSV header.
- Extra columns are tolerated by some parsers but are not part of the model contract.

#### Data Type Constraints
The dashboard metadata defines how each feature should be interpreted:

| Feature group | Expected kind | Notes |
|---|---|---|
| `tcp.flags` | String | Hexadecimal flag representation |
| `tcp.time_delta` | Number | Floating-point time difference |
| `tcp.len` | Integer number | TCP payload length |
| MQTT control flags | Mixed or number | Some fields accept string hex or numeric forms |
| MQTT message content | Mixed | May be hexadecimal string or empty |
| MQTT protocol metadata | Number or mixed | Includes version, QoS, lengths, and protocol name |

The dashboard performs additional validation:
- Numeric fields must parse as finite numbers.
- Integer fields must be whole numbers.
- Missing values may be imputed when a default fill value is defined.
- Known categorical values are recognized for low-cardinality fields.

#### Encoding Standards
- The dashboard reads CSV bytes using UTF-8 decoding.
- Invalid UTF-8 raises an error.
- A leading UTF-8 byte order mark is stripped before header parsing.
- The Python feature extractor preserves empty strings rather than converting them to NaN during initial parsing.

#### Missing Values and Imputation
- Empty or whitespace-only values are treated as missing.
- For `tcp.flags`, the dashboard applies a default fill value when missing.
- Other features may have their own missing-fill behavior based on metadata.
- The backend treats missing label values as unknown rather than inferring them.

#### Example Valid Input CSVs
Valid inputs can represent different traffic patterns:

- **Flood attack**: High-volume MQTT publish/subscribe traffic with repeated connection patterns and large payloads.
- **Legitimate traffic**: Normal MQTT client-server exchanges with CONNECT, CONNACK, PUBLISH, SUBSCRIBE, and PUBACK sequences.
- **Malformed traffic**: Incomplete or inconsistent MQTT frames, unexpected flag combinations, or truncated messages.
- **Bruteforce or DoS patterns**: Repeated authentication attempts or resource exhaustion patterns reflected in timing, length, and message-type distributions.

Example reference files:
- Flood capture-derived CSV: [flood.csv](file://data/Data/CSV/flood.csv)
- Canonical 33-column test CSV: [mqttguard_test_features.csv](file://results/pcap_validation_20261108_1852/mqttguard_test_features.csv)

Note: The flood CSV shown in the repository includes many extra Wireshark/TShark columns beyond the 33 model features. Only the 33 model-feature columns are consumed by the model; other columns are ignored by the classifier.

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [flood.csv:1-1](file://data/Data/CSV/flood.csv#L1-L1)
- [mqttguard_test_features.csv:1-1](file://results/pcap_validation_20261108_1852/mqttguard_test_features.csv#L1-L1)

### CSV Parsing Logic

#### Python Backend Parser
The backend:
1. Removes a leading UTF-8 BOM if present.
2. Rejects empty files.
3. Reads only the header row first to validate required features.
4. Requires all model feature names to be present in the header.
5. Detects an optional label column by matching normalized lowercase names such as `label`, `class`, `class_name`, `attack`, `attack_type`, or `target`.
6. Reads the file in chunks to avoid loading the entire dataset into memory.
7. Selects only the required model-feature columns before prediction.

```mermaid
flowchart TD
Start(["Start analyse_csv"]) --> StripBOM["Strip UTF-8 BOM"]
StripBOM --> CheckEmpty{"File empty?"}
CheckEmpty --> |Yes| RaiseEmpty["Raise InvalidCsvError"]
CheckEmpty --> |No| ReadHeader["Read header row"]
ReadHeader --> ValidateHeaders{"All model features present?"}
ValidateHeaders --> |No| RaiseMissing["Raise InvalidCsvError"]
ValidateHeaders --> |Yes| DetectLabel["Detect optional label column"]
DetectLabel --> ChunkRead["Read CSV in chunks"]
ChunkRead --> PredictChunk["Predict chunk"]
PredictChunk --> RowFallback{"Chunk failed?"}
RowFallback --> |Yes| RowByRow["Retry one row at a time"]
RowFallback --> |No| CollectResults["Collect classified or rejected records"]
RowByRow --> CollectResults
CollectResults --> Summary["Build BatchSummary"]
```

**Diagram sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-189](file://backend/batch.py#L168-L189)

#### Dashboard Parser
The dashboard implements a streaming CSV record parser:
- It handles quoted fields, escaped quotes, and line endings.
- It validates that the header has no empty or duplicate column names.
- It enforces that the selected sample row has the same number of columns as the header.
- It maps CSV columns to model features by name.
- It rejects rows missing required model features.
- It determines whether each value is numeric or string according to feature metadata.
- It identifies missing, imputed, and invalid features.
- It extracts ground-truth labels from recognized label columns.

```mermaid
flowchart TD
DStart(["readCsvSample"]) --> ValidateRowIndex["Validate row index"]
ValidateRowIndex --> StreamCSV["Stream CSV bytes"]
StreamCSV --> ParseHeader["Parse header"]
ParseHeader --> ValidateHeader["Check empty and duplicate headers"]
ValidateHeader --> FindTargetRow["Find target data row"]
FindTargetRow --> MapSample["mapCsvSample"]
MapSample --> CheckRequired["Check required model features"]
CheckRequired --> ClassifyValues["Classify values as number or string"]
ClassifyValues --> TrackIssues["Track missing, imputed, invalid features"]
TrackIssues --> ExtractLabel["Extract optional label"]
ExtractLabel --> ReturnSample["Return mapped sample"]
```

**Diagram sources**
- [csvTools.ts:21-96](file://dashboard/src/csvTools.ts#L21-L96)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

**Section sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [csvTools.ts:21-96](file://dashboard/src/csvTools.ts#L21-L96)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)

### Error Handling for Malformed Data

#### Header Errors
- Missing required model features raise an error.
- Duplicate header names are rejected by the dashboard.
- Empty header column names are rejected by the dashboard.
- Row length mismatch between header and data rows is rejected.

#### Value Errors
- Non-finite numeric values are rejected.
- Integer fields must be whole numbers.
- Unseen categorical values cause rejection through the frozen preprocessing pipeline.
- Completely empty rows are flagged as incompatible.

#### File-Level Errors
- Empty CSV files raise an error.
- Non-UTF-8 text raises an error.
- Malformed CSV syntax raises a parser error.
- TShark execution failures during feature extraction are logged and reported.

```mermaid
flowchart TD
EStart(["Malformed data detected"]) --> HeaderIssue{"Header issue?"}
HeaderIssue --> |Yes| HeaderError["Report missing/duplicate/empty headers"]
HeaderIssue --> |No| RowIssue{"Row issue?"}
RowIssue --> |Yes| RowError["Report column count mismatch"]
RowIssue --> |No| ValueIssue{"Value issue?"}
ValueIssue --> |Yes| ValueError["Report invalid, unseen, or non-finite values"]
ValueIssue --> |No| ParserIssue{"Parser issue?"}
ParserIssue --> |Yes| ParserError["Report CSV parsing failure"]
ParserIssue --> |No| ExtractionIssue{"Extraction issue?"}
ExtractionIssue --> |Yes| ExtractionError["Report TShark or extraction failure"]
ExtractionIssue --> |No| Unknown["Unknown error"]
```

**Diagram sources**
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [batch.py:71-145](file://backend/batch.py#L71-L145)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [feature_extractor.py:206-271](file://src/feature_extractor.py#L206-L271)

**Section sources**
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [batch.py:71-145](file://backend/batch.py#L71-L145)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [feature_extractor.py:206-271](file://src/feature_extractor.py#L206-L271)

### Data Transformation Rules During Processing
- The feature extractor converts TShark output into a pandas DataFrame and renames columns to the exact 33-feature schema.
- The dashboard maps CSV columns to model features by header name, not position.
- Missing values may be replaced by configured defaults, especially for `tcp.flags`.
- Numeric conversion is validated against feature-specific integer or floating-point requirements.
- The backend selects only the required model-feature columns before calling the frozen pipeline.
- Prediction outputs are converted from integer class IDs to class names using `label_mapping.json`.

```mermaid
flowchart TD
RawCSV["Raw CSV"] --> HeaderMap["Map headers to model features"]
HeaderMap --> FillMissing["Apply missing-value defaults"]
FillMissing --> TypeCheck["Validate numeric and integer types"]
TypeCheck --> SelectFeatures["Select required 33 features"]
SelectFeatures --> Encode["Frozen preprocessing encoding"]
Encode --> Predict["Random Forest prediction"]
Predict --> MapLabels["Map class ID to class name"]
MapLabels --> Output["Prediction result"]
```

**Diagram sources**
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [batch.py:108-143](file://backend/batch.py#L108-L143)
- [batch.py:168-189](file://backend/batch.py#L168-L189)
- [model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [batch.py:108-189](file://backend/batch.py#L108-L189)
- [model.py:81-117](file://backend/model.py#L81-L117)

### Relationship Between CSV Format and Feature Extraction Pipeline
The CSV format is tightly coupled to the feature extraction pipeline:
- The extractor uses TShark to extract the same 33 fields used by the model.
- The extractor ensures the output DataFrame has exactly those 33 columns.
- The validator compares extracted features against the preprocessing pipeline’s category vocabulary when available.
- The model metadata defines the canonical feature list used throughout the system.

```mermaid
graph LR
PCAP["PCAP"] --> TSharkFields["TShark 33 fields"]
TSharkFields --> DataFrame["pandas DataFrame"]
DataFrame --> Renamed["Renamed to model feature names"]
Renamed --> CSV["33-column CSV"]
CSV --> Validator["FeatureValidator"]
Validator --> ModelContract["Model contract"]
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

**Section sources**
- [feature_extractor.py:166-337](file://src/feature_extractor.py#L166-L337)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

## Dependency Analysis
The CSV specification depends on shared metadata and consistent parsing logic across frontend and backend.

```mermaid
graph TB
FeaturesJSON["features.json"] --> BackendModel["backend/model.py"]
LabelMapping["label_mapping.json"] --> BackendModel
BackendModel --> Batch["backend/batch.py"]
ModelMetadata["dashboard/modelMetadata.ts"] --> CSVTools["dashboard/csvTools.ts"]
CSVTools --> Dashboard["Dashboard UI"]
Batch --> Results["Predictions CSV"]
```

**Diagram sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [csvTools.ts:1-5](file://dashboard/src/csvTools.ts#L1-L5)

**Section sources**
- [model.py:34-70](file://backend/model.py#L34-L70)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [csvTools.ts:1-5](file://dashboard/src/csvTools.ts#L1-L5)

## Performance Considerations
The system is designed to handle large datasets without loading everything into memory at once.

| Area | Behavior | Recommendation |
|---|---|---|
| Backend CSV reading | Uses chunked CSV reading with a default chunk size of 2000 rows | Keep chunk size reasonable; larger chunks reduce overhead but increase memory use |
| Result truncation | Limits total result rows and rejected rows to prevent oversized responses | Use pagination or filtering when analyzing very large uploads |
| Upload limit | Enforces a maximum upload size | Split extremely large datasets into multiple files |
| Prediction fallback | Falls back to row-by-row prediction when chunk prediction fails | Accept slower performance for malformed data |
| Memory usage | Avoids full-file loads where possible | Prefer streaming or chunked processing |
| Dashboard parsing | Streams CSV bytes and cancels the reader after extracting the requested sample | Use sample inspection rather than loading entire files in the browser |

Key constants and limits:
- Default chunk size: 2000 rows.
- Maximum result rows: 20,000.
- Maximum rejected rows: 500.
- Maximum upload bytes: 50 MB.

**Section sources**
- [batch.py:21-26](file://backend/batch.py#L21-L26)
- [batch.py:108-165](file://backend/batch.py#L108-L165)
- [batch.py:168-189](file://backend/batch.py#L168-L189)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)

## Troubleshooting Guide

### Common Input CSV Problems
| Symptom | Likely Cause | Resolution |
|---|---|---|
| Missing required model features | Header does not include all 33 model features | Add or rename columns to match `features.json` |
| Wrong number of columns in a row | Malformed CSV or inconsistent delimiters | Fix row structure so every data row has the same number of fields as the header |
| Invalid numeric value | Non-finite or incorrectly typed number | Correct the value or remove it if missing is acceptable |
| Integer field not whole | Decimal value in an integer-typed feature | Convert to integer or replace with missing/default |
| Unseen category | New categorical value not known to the frozen encoder | Update preprocessing artifacts or normalize the value |
| Empty file | Uploaded CSV has no content | Provide a valid CSV with at least a header row |
| UTF-8 decoding error | File contains invalid UTF-8 bytes | Save or convert the file to valid UTF-8 |

### Diagnosing Validation Reports
Use the feature validator when you need detailed compatibility checks:
- Missing columns are reported explicitly.
- Unexpected columns generate warnings.
- Column order mismatches generate warnings.
- Missing values are counted per column.
- Unseen categories are listed by feature.
- Compatibility is marked false when critical errors exist.

**Section sources**
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [feature_validator.py:350-405](file://src/feature_validator.py#L350-L405)

## Conclusion
MQTTGuard’s CSV specifications are centered on a strict 33-feature contract derived from TCP and MQTT packet fields. Input CSVs must provide these features in the correct order, with appropriate numeric, string, or mixed types, and valid UTF-8 encoding. The backend and dashboard enforce this contract through header validation, type checking, missing-value handling, and frozen model preprocessing. Output CSVs contain per-row predictions and optional dataset labels, with clear status and error reporting. For large datasets, chunked processing, upload limits, and result truncation help maintain performance and stability. When preparing data, always align with `features.json`, respect the type rules in the dashboard metadata, and use the validator to confirm compatibility with the trained model.