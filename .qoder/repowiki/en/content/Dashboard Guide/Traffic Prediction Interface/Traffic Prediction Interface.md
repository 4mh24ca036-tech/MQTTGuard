# Traffic Prediction Interface

<cite>
**Referenced Files in This Document**   
- [App.tsx](file://dashboard/src/App.tsx)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [csvTools.ts](file://dashboard/src/csvTools.ts)
- [main.py](file://backend/main.py)
- [model.py](file://backend/model.py)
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
The traffic prediction interface is a form-based dashboard component that lets users submit one MQTT feature vector to a saved Random Forest classifier and receive a predicted class. The interface exposes 33 required model features grouped into TCP features, MQTT connection fields, and MQTT packet fields. It also supports loading a single CSV row from PCAP-extracted feature files, validating the data, handling missing values according to the saved preprocessing contract, and displaying the predicted class, class ID, and dataset label comparison.

The frontend is implemented as a React application. The backend is a FastAPI service that loads frozen model artifacts and returns a class name and integer class ID for valid input.

## Project Structure
The traffic prediction feature spans two main layers:

- Frontend layer:
  - `dashboard/src/App.tsx` implements the prediction page, form state, CSV sample loading, field rendering, submission, and result display.
  - `dashboard/src/modelMetadata.ts` defines the 33 model features, their input types, numeric kinds, known categories, examples, and missing-value fill behavior.
  - `dashboard/src/csvTools.ts` parses CSV files, maps headers to model features, validates rows, and reports missing/imputed/invalid values.

- Backend layer:
  - `backend/main.py` exposes `/health`, `/predict`, and `/predict/batch`.
  - `backend/model.py` loads the saved pipeline, feature order, and label mapping, then performs validation and prediction.

```mermaid
graph TB
UI["React Dashboard<br/>Traffic prediction page"] --> FE_API["Frontend fetch calls"]
FE_API --> BE_HEALTH["GET /health"]
FE_API --> BE_PREDICT["POST /predict"]
BE_PREDICT --> MODEL["Saved Random Forest Pipeline"]
MODEL --> LABELS["Label Mapping"]
UI --> CSV["CSV Row Loader"]
CSV --> METADATA["Feature Metadata"]
```

**Diagram sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [main.py:57-85](file://backend/main.py#L57-L85)
- [model.py:34-117](file://backend/model.py#L34-L117)

**Section sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [modelMetadata.ts:1-63](file://dashboard/src/modelMetadata.ts#L1-L63)
- [csvTools.ts:1-199](file://dashboard/src/csvTools.ts#L1-L199)
- [main.py:1-133](file://backend/main.py#L1-L133)
- [model.py:1-118](file://backend/model.py#L1-L118)

## Core Components
The traffic prediction interface is built around five core components:

| Component | Responsibility | Key Behavior |
|---|---|---|
| Prediction form | Collects all 33 model features | Groups fields by TCP, MQTT connection, and MQTT packet prefixes; marks every field required |
| Feature metadata | Defines schema for each feature | Declares input kind, numeric kind, known categories, examples, and missing-value fill |
| CSV loader | Reads one selected row from a CSV file | Validates UTF-8, header uniqueness, column count, and required feature names |
| Field renderer | Renders numeric, string, or mixed inputs | Shows dropdowns for low-cardinality known values and type selectors for mixed fields |
| Submission handler | Builds JSON payload and calls the API | Validates missing values, converts scalars, handles errors, and displays prediction results |

**Section sources**
- [App.tsx:418-779](file://dashboard/src/App.tsx#L418-L779)
- [modelMetadata.ts:13-63](file://dashboard/src/modelMetadata.ts#L13-L63)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)

## Architecture Overview
The prediction workflow connects the browser form to the FastAPI endpoint and the frozen model.

```mermaid
sequenceDiagram
participant User as "User"
participant Form as "Prediction Form"
participant CSV as "CSV Loader"
participant API as "FastAPI /predict"
participant Model as "Saved Pipeline"
participant Labels as "Label Mapping"
User->>Form : Enter or load 33 feature values
Form->>Form : Validate missing fields
Form->>Form : Convert values to JSON scalars
Form->>API : POST {features}
API->>Model : predict_class(features)
Model->>Labels : Resolve class_id to class_name
Model-->>API : (class_name, class_id)
API-->>Form : {prediction, class_id}
Form-->>User : Show predicted class, class ID, and dataset label
```

**Diagram sources**
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

## Detailed Component Analysis

### Feature Schema and Grouping
The interface renders exactly 33 features defined in the frontend metadata. Features are grouped by prefix:

| Group | Prefix | Purpose |
|---|---|---|
| TCP FEATURES | `tcp.` | Low-level transport characteristics such as flags, timing delta, and length |
| MQTT CONNECTION | `mqtt.con` | CONNECT-related flags, options, and connection metadata |
| MQTT PACKET | `mqtt.` excluding `mqtt.con` | Packet-level MQTT control fields such as message type, QoS, retain, protocol version, and payload-related fields |

The grouping logic filters features by prefix and excludes the connection group from the general MQTT packet group.

```mermaid
flowchart TD
Start(["Features List"]) --> TCP["Group by tcp.*"]
Start --> CONN["Group by mqtt.con*"]
Start --> PKT["Group by mqtt.* minus mqtt.con*"]
TCP --> RenderTCP["Render TCP fields"]
CONN --> RenderCONN["Render MQTT connection fields"]
PKT --> RenderPKT["Render MQTT packet fields"]
```

**Diagram sources**
- [App.tsx:431-435](file://dashboard/src/App.tsx#L431-L435)
- [App.tsx:631-654](file://dashboard/src/App.tsx#L631-L654)
- [modelMetadata.ts:25-59](file://dashboard/src/modelMetadata.ts#L25-L59)

**Section sources**
- [App.tsx:431-435](file://dashboard/src/App.tsx#L431-L435)
- [App.tsx:631-654](file://dashboard/src/App.tsx#L631-L654)
- [modelMetadata.ts:25-59](file://dashboard/src/modelMetadata.ts#L25-L59)

### CSV Sample Loading
The CSV loader allows users to import a single row from a PCAP-extracted feature CSV. It performs these steps:

1. **File selection**: The user selects a `.csv` file.
2. **Row selection**: The user enters a 1-based data row number.
3. **Streaming parse**: The file is read through a streaming reader until the requested row is found.
4. **Header validation**:
   - Empty header columns are rejected.
   - Duplicate header names are rejected.
   - UTF-8 decoding errors are converted into a readable error.
5. **Column alignment**: The selected row must have the same number of columns as the header.
6. **Required feature check**: All 33 model feature names must be present in the CSV headers.
7. **Value mapping**:
   - Blank cells are treated as missing.
   - Missing values with a configured fill value are imputed as strings representing that fill value.
   - Mixed-type fields infer whether the value should be treated as a string or number based on known string categories and decimal-number matching.
   - Numeric values are validated against the expected integer or float semantics.
8. **Ground truth extraction**: A recognized label column is used to show the dataset label; otherwise, the label is shown as unknown.

```mermaid
flowchart TD
Select["Select CSV file and row number"] --> ReadStream["Stream CSV bytes"]
ReadStream --> ParseHeaders["Parse and validate headers"]
ParseHeaders --> FindRow["Find requested data row"]
FindRow --> CheckColumns{"Row column count matches header?"}
CheckColumns --> |No| ColumnError["Throw column-count error"]
CheckColumns --> |Yes| MapValues["Map headers to model features"]
MapValues --> CheckFeatures{"All 33 features present?"}
CheckFeatures --> |No| MissingFeatureError["Throw missing-feature error"]
CheckFeatures --> |Yes| HandleMissing["Handle missing and imputed values"]
HandleMissing --> ValidateNumeric["Validate numeric values"]
ValidateNumeric --> ExtractLabel["Extract dataset label"]
ExtractLabel --> ReturnSample["Return mapped sample"]
```

**Diagram sources**
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

**Section sources**
- [App.tsx:443-478](file://dashboard/src/App.tsx#L443-L478)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)

### Feature Field Components
Each feature is rendered by a field component that adapts to its declared input kind:

| Input Kind | UI Behavior | Validation Rules |
|---|---|---|
| `number` | Numeric text input with decimal mode when appropriate | Must parse to a finite number; integers must be whole numbers |
| `string` | Text input | Must match one of the saved string categories if known |
| `mixed` | Type selector plus either a category dropdown or text input | Chooses between numeric and string interpretation at runtime |

When a feature has known values of the current type, the component renders a dropdown instead of free text. The hint shows how many saved categories exist. For mixed fields, the user chooses whether the value is numeric or a string category before entering it.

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
class FeatureField {
+feature ModelFeature
+string value
+string valueKind
+boolean preserveRawValue
+onValueChange(name, value)
+onKindChange(name, kind)
}
class CsvLoader {
+readCsvSample(file, rowIndex)
+mapCsvSample(headers, row)
}
FeatureField --> ModelFeature : "renders"
CsvLoader --> ModelFeature : "validates"
```

**Diagram sources**
- [modelMetadata.ts:13-21](file://dashboard/src/modelMetadata.ts#L13-L21)
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

**Section sources**
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)
- [modelMetadata.ts:13-63](file://dashboard/src/modelMetadata.ts#L13-L63)

### Prediction Submission Workflow
The prediction submission follows this sequence:

1. The user submits the form.
2. The frontend checks that all 33 feature names have non-empty values.
3. Each value is converted into a JSON scalar using the feature metadata:
   - String features must match known string categories.
   - Numeric features must be finite.
   - Integer features must be whole numbers.
   - Known numeric categories must match exactly.
4. The frontend builds a JSON object with a `features` map.
5. The request is sent to `POST /predict` with `Content-Type: application/json`.
6. The backend validates the model artifacts, feature presence, and scalar types.
7. The saved pipeline predicts a class ID.
8. The backend resolves the class ID to a class name using the label mapping.
9. The frontend displays the predicted class, class ID, and dataset label when available.

```mermaid
sequenceDiagram
participant User as "User"
participant Form as "Prediction Form"
participant Validator as "makePayloadValue"
participant API as "FastAPI /predict"
participant Model as "predict_class"
User->>Form : Submit
Form->>Form : Check missing fields
Form->>Validator : Convert each feature value
Validator-->>Form : JSON scalar or validation error
Form->>API : POST {features}
API->>Model : Validate and predict
Model-->>API : (class_name, class_id)
API-->>Form : {prediction, class_id}
Form-->>User : Result panel
```

**Diagram sources**
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

### API Request and Response Contract
| Aspect | Specification |
|---|---|
| Endpoint | `POST /predict` |
| Content-Type | `application/json` |
| Request body | `{ "features": { "feature_name": value } }` |
| Allowed scalar types | String, number, boolean, null |
| Required keys | Exactly the 33 model feature names |
| Response body | `{ "prediction": string, "class_id": number }` |
| Error responses | HTTP status codes with `detail` messages for invalid input, unavailable model, or internal failures |

The backend rejects requests when:
- The model is not loaded.
- Required features are missing.
- Values are not JSON scalars.
- Numeric values are infinite.
- The frozen encoder rejects unseen categories.
- The pipeline returns an unexpected result.

**Section sources**
- [main.py:30-85](file://backend/main.py#L30-L85)
- [model.py:30-117](file://backend/model.py#L30-L117)

### Result Display and Dataset Label Comparison
After a successful prediction, the result panel shows:

- Predicted class name.
- Class ID returned by the model.
- Dataset label when a CSV sample was loaded.
- Source file name and data row number.
- A disclaimer that the output is model-only and does not include confidence scores.

If no result is available, the panel explains that the user must complete all 33 fields and submit to receive a classification.

**Section sources**
- [App.tsx:667-707](file://dashboard/src/App.tsx#L667-L707)

## Dependency Analysis
The traffic prediction interface depends on several tightly coupled modules:

```mermaid
graph LR
App["App.tsx"] --> Metadata["modelMetadata.ts"]
App --> CSV["csvTools.ts"]
App --> API["backend/main.py"]
API --> Model["backend/model.py"]
CSV --> Metadata
```

**Diagram sources**
- [App.tsx:1-5](file://dashboard/src/App.tsx#L1-L5)
- [csvTools.ts:1](file://dashboard/src/csvTools.ts#L1)
- [main.py:19-24](file://backend/main.py#L19-L24)

Key dependency relationships:

- `App.tsx` imports feature metadata and CSV tools.
- `csvTools.ts` uses feature metadata to validate required columns and interpret mixed values.
- `backend/main.py` imports model loading and prediction utilities.
- `backend/model.py` reads `features.json`, `label_mapping.json`, and the frozen pipeline.

Potential coupling concerns:

- The frontend assumes the backend returns exactly `prediction` and `class_id`.
- The backend assumes the saved pipeline provides a `predict` method and returns a single integer class ID.
- Both sides depend on the 33-feature contract being stable.

**Section sources**
- [App.tsx:1-5](file://dashboard/src/App.tsx#L1-L5)
- [csvTools.ts:1](file://dashboard/src/csvTools.ts#L1)
- [main.py:19-24](file://backend/main.py#L19-L24)
- [model.py:13-70](file://backend/model.py#L13-L70)

## Performance Considerations
- CSV loading streams the file rather than reading the entire file into memory, stopping once the requested row is found.
- The prediction form stores raw string values and per-field value kinds separately, avoiding repeated parsing until submission.
- Health checks run periodically to detect backend availability without blocking user interaction.
- Batch analysis is separate from single-row prediction and uses a different endpoint designed for larger uploads.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Missing Features
**Symptoms:**
- CSV loader reports missing required model features.
- Backend returns a 422 error indicating missing required features.

**Likely causes:**
- The CSV does not contain all 33 feature columns.
- Header names differ from the expected feature names.
- The wrong CSV export was selected.

**Resolution:**
- Verify that the CSV contains the exact feature names expected by the model.
- Ensure the CSV was produced by the same feature extraction process used during training.
- Re-export the data if column names differ.

**Section sources**
- [csvTools.ts:155-158](file://dashboard/src/csvTools.ts#L155-L158)
- [model.py:83-85](file://backend/model.py#L83-L85)

### Invalid Values
**Symptoms:**
- Frontend validation errors such as “must be a finite number,” “must be a whole number,” or “must match one of the saved categories.”
- Backend 422 errors about unsupported feature values.

**Likely causes:**
- A numeric field contains text, infinity, NaN, or a fractional value where an integer is required.
- A string field contains a value not present in the saved vocabulary.
- A mixed field was interpreted as the wrong type.

**Resolution:**
- Use the CSV loader’s missing/imputed/invalid indicators to identify problematic fields.
- Correct invalid numeric values.
- Choose a category that exactly matches the saved vocabulary.
- For mixed fields, select the correct value type before entering the value.

**Section sources**
- [App.tsx:480-503](file://dashboard/src/App.tsx#L480-L503)
- [csvTools.ts:176-189](file://dashboard/src/csvTools.ts#L176-L189)
- [main.py:71-83](file://backend/main.py#L71-L83)
- [model.py:87-94](file://backend/model.py#L87-L94)

### Missing or Imputed Values
**Symptoms:**
- CSV loader reports imputed features or missing features left blank.
- Prediction fails because required fields are empty after loading.

**Likely causes:**
- The CSV contains blank cells.
- Some features have a configured missing fill value, while others do not.
- The saved preprocessing fills some blanks with zero but cannot infer a compatible category for others.

**Resolution:**
- Review the CSV sample status for imputed and missing features.
- Fill missing features that were not automatically imputed.
- Do not assume a blank cell means a valid zero unless the feature’s missing fill value indicates so.

**Section sources**
- [App.tsx:465-472](file://dashboard/src/App.tsx#L465-L472)
- [csvTools.ts:166-174](file://dashboard/src/csvTools.ts#L166-L174)
- [modelMetadata.ts:61-63](file://dashboard/src/modelMetadata.ts#L61-L63)

### API Connectivity Problems
**Symptoms:**
- Dashboard shows “Backend offline” or “API disconnected.”
- Health check fails.
- Prediction request returns an unreadable response or network error.

**Likely causes:**
- The FastAPI service is not running.
- The backend could not load the model artifacts.
- Network access to `127.0.0.1:8000` is blocked.
- The backend returned HTML or another non-JSON response.

**Resolution:**
- Start the backend service.
- Check the health endpoint.
- Confirm the model artifact directory exists and contains the expected files.
- Inspect the backend logs for model-loading or prediction failures.

**Section sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [App.tsx:527-550](file://dashboard/src/App.tsx#L527-L550)
- [main.py:41-62](file://backend/main.py#L41-L62)
- [model.py:34-70](file://backend/model.py#L34-L70)

### Unseen Categories
**Symptoms:**
- Backend returns a 422 error stating feature values are not supported by the saved model.
- Frontend validation rejects a string or numeric category.

**Likely causes:**
- The input contains a category learned by the frozen encoder.
- The feature extraction process produced a representation variant not seen during training.
- The CSV contains a value outside the saved vocabulary.

**Resolution:**
- Use the exact representation expected by the saved pipeline.
- Avoid normalizing or translating categories unless the same transformation was applied during training.
- Investigate whether the feature extractor changed between training and inference.

**Section sources**
- [main.py:71-80](file://backend/main.py#L71-L80)
- [App.tsx:484-501](file://dashboard/src/App.tsx#L484-L501)

## Conclusion
The traffic prediction interface provides a structured, schema-driven way to inspect and classify MQTT traffic using a saved Random Forest model. Its 33 required features are organized into TCP, MQTT connection, and MQTT packet groups. The CSV loader integrates with the same preprocessing contract used by the model, reporting missing, imputed, and invalid values so users can correct inputs before prediction. The submission workflow enforces strict JSON scalar validation, communicates with the FastAPI endpoint, and displays the predicted class, class ID, and dataset label context. Reliable operation requires a running backend, correctly named and typed features, and values consistent with the frozen model’s learned vocabulary.