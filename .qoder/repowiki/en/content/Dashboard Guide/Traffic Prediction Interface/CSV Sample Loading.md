# CSV Sample Loading

<cite>
**Referenced Files in This Document**
- [csvTools.ts](file://dashboard/src/csvTools.ts)
- [App.tsx](file://dashboard/src/App.tsx)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
- [main.py](file://backend/main.py)
- [model.py](file://backend/model.py)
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
This document explains the CSV sample loading functionality in the MQTTGuard prediction interface. It covers how users upload a PCAP-extracted CSV file, select a specific data row, and load feature values into the prediction form. It also documents validation, preprocessing behavior, data mapping to the model’s expected schema, and the sample information display that shows source filename, row number, ground truth label, and data quality indicators such as missing features, imputed values, and invalid entries. Finally, it provides guidance for preparing CSV files and troubleshooting common format issues.

## Project Structure
The CSV sample loading flow spans the frontend dashboard and the backend prediction API:

- The dashboard UI lets users choose a CSV file and a data row number.
- The frontend parses only through the requested row using a streaming CSV reader.
- The parsed row is mapped to the model’s 33 named features.
- Missing numeric features are automatically imputed with zero when supported by the saved preprocessing metadata.
- The resulting feature vector is submitted to the backend `/predict` endpoint.
- The backend validates the feature contract, runs the frozen Random Forest pipeline, and returns a class name and class ID.

```mermaid
graph TB
User["User"] --> UI["Prediction UI<br/>App.tsx"]
UI --> CsvTools["CSV parsing & mapping<br/>csvTools.ts"]
CsvTools --> Metadata["Model feature schema<br/>modelMetadata.ts"]
UI --> Api["FastAPI /predict<br/>main.py"]
Api --> ModelLoader["Model artifacts loader<br/>model.py"]
ModelLoader --> Features["features.json"]
ModelLoader --> Labels["label_mapping.json"]
ModelLoader --> Pipeline["Frozen RF pipeline"]
Api --> Result["Prediction result"]
UI --> Result
```

**Diagram sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

## Core Components
- CSV streaming parser and validator: reads UTF-8 text, handles quoted fields, validates headers, and extracts the selected data row.
- Feature mapper: maps CSV columns to the model’s 33 required features, detects missing or invalid values, applies blank-cell imputation where allowed, and identifies the dataset label column.
- Prediction UI: collects user input, loads a CSV sample, displays sample quality indicators, and submits the validated feature vector to the backend.
- Backend prediction endpoint: enforces the model feature contract, invokes the frozen pipeline, and returns the predicted class name and integer class ID.

Key responsibilities:
- File reading: stream-based, stops after the requested row.
- Row validation: ensures the requested row exists and has the same number of columns as the header.
- Schema validation: requires all 33 model feature names present in the CSV header.
- Preprocessing hints: uses `missingFillValue` from the frontend feature metadata to impute blanks for numeric features.
- Label detection: recognizes several standard label column names and falls back to “Unknown” if none is found.

**Section sources**
- [csvTools.ts:21-96](file://dashboard/src/csvTools.ts#L21-L96)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [model.py:81-117](file://backend/model.py#L81-L117)

## Architecture Overview
The end-to-end request flow for loading a CSV sample and running a prediction is shown below.

```mermaid
sequenceDiagram
participant User as "User"
participant UI as "Prediction UI<br/>App.tsx"
participant Parser as "CsvRecordParser<br/>csvTools.ts"
participant Mapper as "mapCsvSample<br/>csvTools.ts"
participant Api as "FastAPI /predict<br/>main.py"
participant Model as "predict_class<br/>model.py"
participant Artifacts as "ModelArtifacts<br/>model.py"
User->>UI : Choose CSV file and data row
UI->>UI : Validate row number >= 1
UI->>Parser : readCsvSample(file, rowIndex - 1)
Parser-->>UI : {headers, row, rowNumber}
UI->>Mapper : mapCsvSample(headers, row)
Mapper-->>UI : {values, valueKinds, missingFeatures,<br/>imputedFeatures, invalidFeatures, groundTruth}
UI->>Api : POST /predict {features}
Api->>Model : predict_class(artifacts, features)
Model->>Artifacts : validate feature contract
Artifacts-->>Model : frozen pipeline + labels
Model-->>Api : (class_name, class_id)
Api-->>UI : {prediction, class_id}
```

**Diagram sources**
- [App.tsx:443-551](file://dashboard/src/App.tsx#L443-L551)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

## Detailed Component Analysis

### CSV Streaming Reader and Row Selection
The CSV reader streams the uploaded file, decodes UTF-8 text, and parses records one at a time. It supports quoted fields, escaped quotes, and both Windows and Unix line endings. The first record is treated as the header; subsequent records are counted until the requested data row index is reached. Once the target row is found, the reader cancels further streaming and returns the header, row values, and the human-readable row number.

Important behaviors:
- Header validation rejects empty or duplicate column names.
- Row length must match the header length.
- Non-UTF-8 content raises a clear error.
- If the requested row does not exist, an explicit error is returned.

```mermaid
flowchart TD
Start(["Start readCsvSample"]) --> ValidateRow["Validate requested row number >= 1"]
ValidateRow --> OpenStream["Open file stream and UTF-8 decoder"]
OpenStream --> ParseHeader["Parse first record as header"]
ParseHeader --> ValidateHeaders{"Header valid?"}
ValidateHeaders --> |No| ErrorHeader["Throw header error"]
ValidateHeaders --> |Yes| CountRows["Count data rows until target index"]
CountRows --> FoundRow{"Target row found?"}
FoundRow --> |No| Continue["Continue reading next record"]
Continue --> CountRows
FoundRow --> |Yes| ValidateLength{"Row length equals header length?"}
ValidateLength --> |No| ErrorLength["Throw column count error"]
ValidateLength --> |Yes| ReturnSample["Return headers, row, rowNumber"]
ErrorHeader --> End(["End"])
ErrorLength --> End
ReturnSample --> End
```

**Diagram sources**
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)

**Section sources**
- [csvTools.ts:21-96](file://dashboard/src/csvTools.ts#L21-L96)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)

### Feature Mapping and Data Quality Indicators
After extracting the selected row, the mapper aligns CSV columns with the model’s required feature names. It then evaluates each feature:

- Missing detection: blank cells are detected by trimming whitespace.
- Imputation: if a feature defines a `missingFillValue`, the blank cell is replaced with that value and recorded as imputed.
- Value kind determination:
  - Fixed numeric or string features use their declared type.
  - Mixed features decide between numeric and string based on whether the value matches a known category or passes a numeric pattern test.
- Invalid numeric detection: non-finite numbers, integers where integers are required, or values failing the numeric pattern are marked invalid but preserved as read.
- Ground truth label detection: recognized label column names are searched; if exactly one is found and its value is not blank, that value becomes the dataset label; otherwise, the label is “Unknown”.

The resulting object includes:
- `values`: feature name to raw or imputed value.
- `valueKinds`: per-feature JSON value kind used for submission.
- `missingFeatures`: features whose original cell was blank.
- `imputedFeatures`: features whose blank value was filled according to metadata.
- `invalidFeatures`: features with invalid numeric values.
- `groundTruth`: dataset label or “Unknown”.

```mermaid
flowchart TD
Start(["Start mapCsvSample"]) --> CheckColumns["Check headers vs required features"]
CheckColumns --> BuildMap["Build header-to-index map"]
BuildMap --> IterateFeatures["Iterate model features"]
IterateFeatures --> ReadCell["Read CSV cell by header name"]
ReadCell --> IsBlank{"Cell blank?"}
IsBlank --> |Yes| MarkMissing["Mark feature as missing"]
MarkMissing --> HasFill{"Has missingFillValue?"}
HasFill --> |Yes| Impute["Use missingFillValue and mark imputed"]
HasFill --> |No| KeepBlank["Keep blank value"]
IsBlank --> |No| DetermineKind["Determine value kind"]
DetermineKind --> ValidateNumeric{"Is numeric kind?"}
ValidateNumeric --> |Yes| NumericCheck{"Valid number and integer rules?"}
NumericCheck --> |No| MarkInvalid["Mark feature as invalid"]
NumericCheck --> |Yes| StoreValue["Store value"]
ValidateNumeric --> |No| StoreValue
StoreValue --> NextFeature["Next feature"]
KeepBlank --> NextFeature
Impute --> NextFeature
NextFeature --> DoneMapping{"All features processed?"}
DoneMapping --> |No| IterateFeatures
DoneMapping --> DetectLabel["Detect dataset label column"]
DetectLabel --> ReturnMapped["Return mapped sample"]
```

**Diagram sources**
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)

**Section sources**
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)

### Prediction UI Integration and Sample Information Display
The prediction page integrates CSV loading into the feature input workflow:

- Users select a CSV file and enter a data row number starting at 1.
- The UI validates the row number before calling the parser.
- On success, the UI populates feature fields with mapped values and sets the value kinds.
- The sample status panel shows:
  - Source filename and data row number.
  - Dataset label, with a note when no unambiguous label was found.
  - Blank cells that were imputed to zero per saved preprocessing.
  - Missing features without a compatible fill value.
  - Invalid numeric values preserved as read.

When submitting a prediction, the UI:
- Requires every feature to have a non-blank value.
- Converts values according to the feature schema, including mixed-type handling and known-category checks.
- Sends a JSON payload to `/predict`.
- Displays the returned class name and class ID alongside the dataset label and source context.

```mermaid
sequenceDiagram
participant User as "User"
participant UI as "Prediction UI<br/>App.tsx"
participant Loader as "loadCsvSample<br/>App.tsx"
participant Parser as "readCsvSample<br/>csvTools.ts"
participant Mapper as "mapCsvSample<br/>csvTools.ts"
participant Form as "Feature fields"
participant Status as "Sample info panel"
User->>UI : Select CSV and row number
UI->>Loader : loadCsvSample()
Loader->>Parser : readCsvSample(file, rowIndex - 1)
Parser-->>Loader : CsvSample
Loader->>Mapper : mapCsvSample(headers, row)
Mapper-->>Loader : MappedCsvSample
Loader->>Form : setValues(values)
Loader->>Form : setValueKinds(valueKinds)
Loader->>Status : show fileName, rowNumber, groundTruth,<br/>missing/imputed/invalid indicators
User->>UI : Submit prediction
UI->>UI : Validate all features present and typed correctly
UI-->>User : Show prediction result and dataset label
```

**Diagram sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)

**Section sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)

### Backend Contract and Validation
The backend exposes:

- `/health`: reports whether the model artifacts loaded successfully.
- `/predict`: accepts a JSON object containing named feature values and returns the predicted class name and integer class ID.
- `/predict/batch`: processes an entire CSV body, but is separate from single-row sample loading.

For single-row prediction:
- The request must contain only the model’s required feature names.
- Values must be JSON scalars: string, number, boolean, or null.
- Float values must be finite.
- Unknown categories may be rejected by the frozen encoder.
- The response contains `prediction` and `class_id`.

```mermaid
flowchart TD
Request["POST /predict"] --> ValidatePayload["Validate JSON payload"]
ValidatePayload --> LoadArtifacts["Load ModelArtifacts"]
LoadArtifacts --> ValidateFeatures["Validate required features and types"]
ValidateFeatures --> RunPipeline["Run frozen pipeline"]
RunPipeline --> MapClassId["Map class ID to class name"]
MapClassId --> Response["Return {prediction, class_id}"]
```

**Diagram sources**
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

## Dependency Analysis
The CSV sample loading functionality depends on several coordinated pieces:

- Frontend CSV tools depend on the model feature metadata to know required names, value kinds, missing-value fill values, and known categories.
- The prediction UI depends on both CSV tools and the backend API.
- The backend depends on serialized model artifacts, including the ordered feature list, label mapping, and frozen pipeline.

```mermaid
graph LR
App["App.tsx"] --> CsvTools["csvTools.ts"]
CsvTools --> Metadata["modelMetadata.ts"]
App --> MainPy["main.py"]
MainPy --> ModelPy["model.py"]
ModelPy --> FeaturesJson["features.json"]
ModelPy --> LabelsJson["label_mapping.json"]
```

**Diagram sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [csvTools.ts:1-199](file://dashboard/src/csvTools.ts#L1-L199)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [csvTools.ts:1-199](file://dashboard/src/csvTools.ts#L1-L199)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

## Performance Considerations
- Streaming CSV read: the frontend reads only through the requested row and cancels the stream afterward, avoiding full-file parsing for single-sample loading.
- Header-only validation: header uniqueness and emptiness are checked early to fail fast.
- Minimal memory footprint: the parser processes characters incrementally and builds only the target row.
- Batch limit awareness: while single-row loading does not enforce the batch upload size, the batch tooling documents a 50 MB limit for bulk operations.

Recommendations:
- Prefer small, well-formed CSV files for interactive testing.
- Use the streaming approach for large files when selecting a single row.
- Avoid unnecessary transformations in the CSV generator; keep headers stable and aligned with the model feature order.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

Common errors and resolutions:

- Empty CSV file:
  - Cause: No header record was found.
  - Resolution: Ensure the file contains at least one header row.

- Invalid row number:
  - Cause: The requested row is less than 1 or not an integer.
  - Resolution: Enter a positive integer representing the first data row as 1.

- Row does not exist:
  - Cause: The requested row index exceeds the number of data rows.
  - Resolution: Verify the total number of rows in the CSV and adjust the row number.

- Column count mismatch:
  - Cause: The selected row has a different number of values than the header.
  - Resolution: Fix malformed rows, trailing commas, or inconsistent quoting.

- Missing required model features:
  - Cause: One or more of the 33 required feature names are absent from the CSV header.
  - Resolution: Add all required feature columns with exact names from the model schema.

- Duplicate or empty header names:
  - Cause: Headers contain duplicates or empty strings.
  - Resolution: Rename columns so every header is unique and non-empty.

- Non-UTF-8 CSV:
  - Cause: The file contains bytes that cannot be decoded as UTF-8.
  - Resolution: Save the CSV as UTF-8 text.

- Invalid numeric values:
  - Cause: A numeric field contains non-finite values, wrong integer/float type, or fails numeric validation.
  - Resolution: Correct the value or supply a valid number matching the feature’s numeric kind.

- Unknown dataset label:
  - Cause: No recognized label column was found, or the label cell is blank.
  - Resolution: Use one of the recognized label column names and ensure the cell contains a value.

- Category mismatch during prediction:
  - Cause: A categorical feature value is not among the saved categories learned by the frozen model.
  - Resolution: Use a value from the dropdown or match the exact saved category string or number.

Preparation checklist for optimal loading performance:
- Include all 33 model feature columns with exact names.
- Keep the header row clean: no duplicates, no empty names.
- Encode the file as UTF-8.
- Ensure each data row has exactly the same number of columns as the header.
- For numeric features requiring integers, provide whole numbers.
- For categorical features, use values from the saved vocabulary.
- If blank cells are acceptable for numeric features, rely on automatic imputation to zero; otherwise, fill them explicitly.

**Section sources**
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [App.tsx:443-551](file://dashboard/src/App.tsx#L443-L551)
- [batchTools.ts:44-51](file://dashboard/src/batchTools.ts#L44-L51)

## Conclusion
The CSV sample loading feature provides a safe, efficient way to import a single PCAP-extracted feature row into the MQTTGuard prediction interface. It validates structure early, maps CSV columns to the model’s required schema, applies preprocessing hints for missing numeric values, and surfaces data quality indicators to help users understand and correct their inputs. The backend enforces the model contract and returns a deterministic class prediction. By following the preparation guidelines and troubleshooting steps, users can reliably load CSV samples and obtain meaningful classification results.

[No sources needed since this section summarizes without analyzing specific files]