# Prediction Results Display

<cite>
**Referenced Files in This Document**   
- [App.tsx](file://dashboard/src/App.tsx)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [csvTools.ts](file://dashboard/src/csvTools.ts)
- [styles.css](file://dashboard/src/styles.css)
- [main.py](file://backend/main.py)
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
This document explains the prediction results display component used by the MQTTGuard dashboard. It covers how classification outputs are shown, how CSV sample loading compares model predictions with dataset ground truth labels, how the API contract for `POST /predict` is presented, and how result states evolve from empty awaiting input through loading to a successful prediction. It also provides guidance on interpreting confidence (or the absence of confidence) and understanding the limitations of the model output.

## Project Structure
The prediction results display is implemented primarily in the React dashboard frontend, with the backend FastAPI service providing the `/predict` endpoint. The relevant files are:

- Dashboard UI logic and presentation: `dashboard/src/App.tsx`
- Model feature schema and class ID mapping: `dashboard/src/modelMetadata.ts`
- CSV row reading and label mapping: `dashboard/src/csvTools.ts`
- Visual styling and tone classes: `dashboard/src/styles.css`
- Backend prediction endpoint: `backend/main.py`

```mermaid
graph TB
subgraph "Dashboard Frontend"
App["App.tsx<br/>Prediction component"]
Metadata["modelMetadata.ts<br/>Features and class IDs"]
CsvTools["csvTools.ts<br/>CSV parsing and label mapping"]
Styles["styles.css<br/>Tone classes and layout"]
end
subgraph "Backend Service"
Api["main.py<br/>FastAPI /predict"]
end
App --> Metadata
App --> CsvTools
App --> Api
App --> Styles
```

**Diagram sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [styles.css:181-186](file://dashboard/src/styles.css#L181-L186)
- [main.py:64-85](file://backend/main.py#L64-L85)

**Section sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [styles.css:181-186](file://dashboard/src/styles.css#L181-L186)
- [main.py:64-85](file://backend/main.py#L64-L85)

## Core Components
The prediction results display is centered around the `Prediction` component in the dashboard. Its responsibilities include:

- Collecting 33 required model features from the user or a loaded CSV row.
- Validating feature values according to the saved model schema.
- Sending a JSON payload to the backend `/predict` endpoint.
- Rendering the predicted class name, class ID, and color-coded visual indicators.
- Showing dataset ground truth when a CSV sample is loaded.
- Presenting the API request contract.
- Managing result states: empty, loading, success, and error.

Key data structures involved:

| Data structure | Purpose | Source |
|---|---|---|
| `prediction` | Predicted class key returned by the API | `App.tsx` state after successful response |
| `class_id` | Numeric class identifier returned by the API | `App.tsx` state after successful response |
| `sampleInfo` | CSV source context including file name, row number, and ground truth label | `App.tsx` state populated by CSV loading |
| `categories` | Class names, keys, descriptions, and tone mappings | `App.tsx` local definition |
| `classIds` | Mapping from class key to numeric ID | `modelMetadata.ts` |
| `features` | Required model feature definitions and value constraints | `modelMetadata.ts` |
| `MappedCsvSample` | Mapped CSV values, kinds, missing/imputed/invalid fields, and ground truth | `csvTools.ts` |

**Section sources**
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [modelMetadata.ts:13-64](file://dashboard/src/modelMetadata.ts#L13-L64)
- [csvTools.ts:6-19](file://dashboard/src/csvTools.ts#L6-L19)

## Architecture Overview
The prediction flow connects the dashboard form to the backend inference endpoint.

```mermaid
sequenceDiagram
participant User as "User"
participant Dashboard as "App.tsx Prediction"
participant CsvTools as "csvTools.ts"
participant Backend as "main.py /predict"
User->>Dashboard : "Load CSV row"
Dashboard->>CsvTools : "readCsvSample(file, row)"
CsvTools-->>Dashboard : "headers, row, rowNumber"
Dashboard->>Dashboard : "mapCsvSample(headers, row)"
Dashboard-->>User : "Feature values and dataset label"
User->>Dashboard : "Submit feature vector"
Dashboard->>Dashboard : "Validate all 33 features"
Dashboard->>Backend : "POST /predict { features }"
Backend-->>Dashboard : "{ prediction, class_id }"
Dashboard-->>User : "Predicted class, class ID, tone tag"
```

**Diagram sources**
- [App.tsx:443-551](file://dashboard/src/App.tsx#L443-L551)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [main.py:64-85](file://backend/main.py#L64-L85)

## Detailed Component Analysis

### Classification Result Presentation
When the backend returns a successful prediction, the dashboard renders:

- **Predicted class name**: The raw class key is converted to a human-readable name using the local `categories` list.
- **Class ID**: The numeric `class_id` from the API response is displayed under “CLASS ID”.
- **Color-coded tone indicator**: A small dot and tag use a tone derived from the matching category entry. Supported tones include green, blue, red, amber, purple, and orange.
- **Confidence disclaimer**: The interface explicitly states that no confidence score is provided by this API.

```mermaid
flowchart TD
Start(["Successful API Response"]) --> HasResult["Set result state with prediction and class_id"]
HasResult --> RenderPanel["Render result panel"]
RenderPanel --> ShowName["Show classLabel(prediction)"]
ShowName --> ShowId["Show class_id"]
ShowId --> ShowTag["Apply tone based on categories"]
ShowTag --> Disclaimer["Display 'no confidence score' notice"]
Disclaimer --> End(["Result visible to user"])
```

**Diagram sources**
- [App.tsx:525-545](file://dashboard/src/App.tsx#L525-L545)
- [App.tsx:670-686](file://dashboard/src/App.tsx#L670-L686)
- [App.tsx:73-86](file://dashboard/src/App.tsx#L73-L86)
- [styles.css:181-186](file://dashboard/src/styles.css#L181-L186)

**Section sources**
- [App.tsx:525-545](file://dashboard/src/App.tsx#L525-L545)
- [App.tsx:670-686](file://dashboard/src/App.tsx#L670-L686)
- [App.tsx:73-86](file://dashboard/src/App.tsx#L73-L86)
- [styles.css:181-186](file://dashboard/src/styles.css#L181-L186)

### CSV Sample Loading and Ground Truth Comparison
When a CSV file and row number are provided, the dashboard reads only through the requested row, maps headers to model features, and shows contextual information about the source data.

Key behaviors:

| Behavior | Description |
|---|---|
| Row selection | Reads the CSV stream until the requested row is found. |
| Header validation | Rejects empty or duplicate header column names. |
| Feature mapping | Requires all 33 model feature columns; otherwise throws an error. |
| Missing value handling | Applies saved fill values where available and reports imputed features. |
| Invalid numeric handling | Reports invalid numeric values without changing them. |
| Ground truth detection | Looks for recognized label columns such as `label`, `class`, `class_name`, `attack`, `attack_type`, or `target`. If none or blank, it shows “Unknown”. |
| Result comparison | When a prediction exists, the result panel shows the dataset label alongside the prediction and source file/row metadata. |

```mermaid
flowchart TD
LoadStart["User selects CSV and row"] --> ValidateRow["Validate row number"]
ValidateRow --> ReadStream["Read CSV stream to target row"]
ReadStream --> ParseHeaders["Parse and validate headers"]
ParseHeaders --> MapValues["Map headers to model features"]
MapValues --> HandleMissing["Handle missing and imputed values"]
HandleMissing --> DetectLabel["Detect ground truth label column"]
DetectLabel --> ShowContext["Show file name, row number, and dataset label"]
ShowContext --> SubmitOrEdit["User submits or edits features"]
```

**Diagram sources**
- [App.tsx:443-478](file://dashboard/src/App.tsx#L443-L478)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

**Section sources**
- [App.tsx:443-478](file://dashboard/src/App.tsx#L443-L478)
- [App.tsx:614-627](file://dashboard/src/App.tsx#L614-L627)
- [App.tsx:676-680](file://dashboard/src/App.tsx#L676-L680)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

### API Contract Display
The prediction results panel includes a dedicated API contract section showing:

- HTTP method: `POST`
- Endpoint path: `/predict`
- Request body shape: a JSON object containing a `features` map of named scalar values
- Requirement note: all 33 named features are required and must be JSON scalars

The frontend constructs the request body exactly as `{ features: { feature_name: value } }`, enforcing type rules per feature before sending.

```mermaid
flowchart TD
FormReady["All 33 features filled"] --> BuildPayload["Build features map from modelMetadata schema"]
BuildPayload --> ValidateTypes["Validate string categories, integers, numbers, and known values"]
ValidateTypes --> SendRequest["POST /predict with JSON body"]
SendRequest --> ParseResponse["Parse JSON response"]
ParseResponse --> CheckShape["Ensure prediction and class_id exist"]
CheckShape --> DisplayResult["Display prediction result"]
```

**Diagram sources**
- [App.tsx:480-551](file://dashboard/src/App.tsx#L480-L551)
- [App.tsx:697-701](file://dashboard/src/App.tsx#L697-L701)
- [modelMetadata.ts:13-64](file://dashboard/src/modelMetadata.ts#L13-L64)
- [main.py:30-35](file://backend/main.py#L30-L35)
- [main.py:64-85](file://backend/main.py#L64-L85)

**Section sources**
- [App.tsx:480-551](file://dashboard/src/App.tsx#L480-L551)
- [App.tsx:697-701](file://dashboard/src/App.tsx#L697-L701)
- [modelMetadata.ts:13-64](file://dashboard/src/modelMetadata.ts#L13-L64)
- [main.py:30-35](file://backend/main.py#L30-L35)
- [main.py:64-85](file://backend/main.py#L64-L85)

### Result States and Loading Indicators
The prediction component manages several distinct states:

| State | UI behavior | Meaning |
|---|---|---|
| Empty awaiting input | Shows “Awaiting feature vector” and local endpoint hint | No prediction has been submitted yet. |
| CSV loading | Button text changes to “Reading row…” and CSV controls are disabled | The dashboard is streaming and parsing the selected CSV row. |
| Validation error | Displays a red error banner | Missing or invalid feature values, unknown categories, or malformed CSV. |
| Submitting | Submit button is disabled and shows “Classifying…” | The dashboard is waiting for the backend `/predict` response. |
| Successful prediction | Shows checkmark, predicted class name, class ID, tone tag, and optional dataset label | The backend returned a valid prediction. |
| API error | Displays error message from the backend or network failure | The request failed or returned an unexpected response. |

```mermaid
stateDiagram-v2
[*] --> Empty
Empty --> CsvLoading : "Load CSV row"
CsvLoading --> Empty : "Error or reset"
CsvLoading --> Filled : "Row mapped successfully"
Filled --> Submitting : "Submit prediction"
Submitting --> Success : "Valid response"
Submitting --> Error : "Invalid response or network error"
Success --> Empty : "Clear form"
Error --> Empty : "Clear form"
```

**Diagram sources**
- [App.tsx:418-430](file://dashboard/src/App.tsx#L418-L430)
- [App.tsx:443-478](file://dashboard/src/App.tsx#L443-L478)
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [App.tsx:667-695](file://dashboard/src/App.tsx#L667-L695)

**Section sources**
- [App.tsx:418-430](file://dashboard/src/App.tsx#L418-L430)
- [App.tsx:443-478](file://dashboard/src/App.tsx#L443-L478)
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [App.tsx:667-695](file://dashboard/src/App.tsx#L667-L695)

### Color-Coded Tone Classes
The dashboard uses a shared category list to assign tone classes to traffic classes. The supported tones are:

| Class key | Human-readable name | Tone |
|---|---|---|
| legitimate | Legitimate | green |
| slowite | Slowite | blue |
| dos | DoS | red |
| malformed | Malformed | amber |
| flood | Flood | purple |
| bruteforce | Bruteforce | orange |

These tones are applied to dots, tags, distribution bars, and other visual elements so users can quickly associate a prediction with its semantic category.

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [styles.css:181-186](file://dashboard/src/styles.css#L181-L186)

### Confidence Interpretation and Limitations
The prediction result panel includes a clear disclaimer: the API returns only a predicted class and class ID, with no confidence score. Users should interpret the output as a categorical classification rather than a probability or severity estimate.

Additional limitations documented in the dashboard include:

- Predictions are exploratory and should not be used as the sole security control.
- A predicted class is a model classification from supplied feature values.
- False negatives are possible; a prediction does not prove traffic is safe or malicious.
- Inputs must come from the expected feature extraction process; unseen categories may be rejected.
- Evaluation scopes differ between baseline metrics and API samples.

**Section sources**
- [App.tsx:685-685](file://dashboard/src/App.tsx#L685-L685)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [App.tsx:1207-1230](file://dashboard/src/App.tsx#L1207-L1230)

## Dependency Analysis
The prediction results display depends on several modules:

- `App.tsx` imports `features` and `classIds` from `modelMetadata.ts`.
- `App.tsx` imports CSV utilities from `csvTools.ts`.
- `App.tsx` defines local category and tone mappings used across the prediction result view.
- `styles.css` defines tone classes and layout styles for the prediction panel.
- `main.py` defines the FastAPI application, health endpoint, and `/predict` endpoint.

```mermaid
graph LR
AppTs["App.tsx"] --> MetaTs["modelMetadata.ts"]
AppTs --> CsvTs["csvTools.ts"]
AppTs --> StylesCss["styles.css"]
AppTs --> MainPy["backend/main.py"]
```

**Diagram sources**
- [App.tsx:1-18](file://dashboard/src/App.tsx#L1-L18)
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [main.py:1-24](file://backend/main.py#L1-L24)
- [main.py:64-85](file://backend/main.py#L64-L85)

**Section sources**
- [App.tsx:1-18](file://dashboard/src/App.tsx#L1-L18)
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)
- [main.py:1-24](file://backend/main.py#L1-L24)
- [main.py:64-85](file://backend/main.py#L64-L85)

## Performance Considerations
- CSV loading streams the file and stops reading once the requested row is found, avoiding full-file parsing.
- The prediction form requires all 33 features, which increases validation overhead but ensures compatibility with the frozen model pipeline.
- The backend raises explicit errors for unsupported feature values, preventing ambiguous partial predictions.
- Batch endpoints are separate from single-row prediction; the single-row `/predict` contract remains lightweight.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

| Symptom | Likely cause | Recommended action |
|---|---|---|
| “Enter a value for all features” | One or more of the 33 required features are empty | Fill every field or load a complete CSV row. |
| “Unknown model feature” or category mismatch | Input does not match the saved model schema | Use values produced by the expected feature extractor or select from known categories. |
| CSV error about empty or duplicate headers | Malformed CSV header row | Fix the CSV so each column has a unique non-empty name. |
| CSV error about missing model features | CSV lacks required feature columns | Add all 33 model feature columns. |
| Dataset label shows “Unknown” | No recognized label column or the label cell is blank | Ensure one of the recognized label columns contains a value. |
| “Prediction API returned an unreadable response” | Backend did not return valid JSON | Check backend logs and ensure the model artifacts are loaded. |
| “Model is unavailable” | Backend could not load the saved model | Restart the backend or verify model artifact paths. |
| Red error banner after submission | Validation or backend error | Review feature types, known categories, and backend status. |

**Section sources**
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [main.py:57-85](file://backend/main.py#L57-L85)

## Conclusion
The prediction results display component presents a clear, stateful workflow for inspecting MQTT traffic classifications. It shows the predicted class name, class ID, and color-coded tone indicators while explicitly communicating that no confidence score is provided. When CSV samples are loaded, it enriches the result with dataset provenance and ground truth labels, helping users assess whether the model’s prediction aligns with the source data. The API contract is visible directly in the interface, reinforcing the required `POST /predict` request shape. Users should treat predictions as categorical model outputs subject to feature quality, category vocabulary constraints, and broader evaluation limitations.