# Label Mapping Format (label_mapping.json)

<cite>
**Referenced Files in This Document**
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [model.py](file://backend/model.py)
- [main.py](file://backend/main.py)
- [batch.py](file://backend/batch.py)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [App.tsx](file://dashboard/src/App.tsx)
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
This document explains the `label_mapping.json` format used by MQTTGuard to map numerical model class IDs to human-readable attack categories. The mapping defines six classes: `bruteforce`, `dos`, `flood`, `legitimate`, `malformed`, and `slowite`. It is central to keeping training, inference, backend validation, and frontend display consistent.

The file is a JSON object where each key is a lowercase class name and each value is an integer class ID. The backend loads this mapping when loading model artifacts, validates its structure, and uses it to convert raw prediction IDs back into readable class names. The frontend maintains a parallel mapping for ordering, distribution calculations, and user-facing labels.

## Project Structure
The label mapping lives inside a saved model artifact directory alongside other model metadata such as feature names and the frozen pipeline. The backend reads it at startup, while the dashboard contains a TypeScript copy used for UI behavior.

```mermaid
graph TB
ModelDir["Model Artifact Directory<br/>rf_baseline_seed7/20261015_151127"]
LabelMapping["label_mapping.json"]
FeaturesJson["features.json"]
Pipeline["frozen_pipeline.joblib"]
BackendModel["backend/model.py"]
BackendMain["backend/main.py"]
DashboardMeta["dashboard/src/modelMetadata.ts"]
DashboardApp["dashboard/src/App.tsx"]
ModelDir --> LabelMapping
ModelDir --> FeaturesJson
ModelDir --> Pipeline
BackendModel --> LabelMapping
BackendModel --> FeaturesJson
BackendModel --> Pipeline
BackendMain --> BackendModel
DashboardMeta --> DashboardApp
```

**Diagram sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [model.py:13-70](file://backend/model.py#L13-L70)
- [main.py:38-85](file://backend/main.py#L38-L85)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)

**Section sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:13-70](file://backend/model.py#L13-L70)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)

## Core Components
The label mapping has three main responsibilities:

| Responsibility | Where it applies | What it ensures |
|---|---|---|
| Class identity | Training and inference | Each attack category has one stable integer ID. |
| Backend validation | `backend/model.py` | The loaded mapping is a dictionary with string keys and integer values. |
| Frontend display | `dashboard/src/modelMetadata.ts` and `dashboard/src/App.tsx` | The UI can order classes, compute distributions, and show readable names. |

The current mapping covers:

| Class key | Integer ID | Human meaning |
|---|---:|---|
| `bruteforce` | 0 | Repeated credential-guessing behavior. |
| `dos` | 1 | Denial-of-service traffic patterns. |
| `flood` | 2 | High-volume flooding behavior. |
| `legitimate` | 3 | Expected MQTT communication with no detected anomaly. |
| `malformed` | 4 | Malformed or protocol-invalid MQTT traffic. |
| `slowite` | 5 | Slow-rate MQTT connection behavior. |

These six classes are explicitly represented in both the backend’s loaded mapping and the frontend’s `classIds` record.

**Section sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:48-66](file://backend/model.py#L48-L66)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)

## Architecture Overview
The label mapping participates in a clear data flow from model artifacts through the backend API to the frontend display.

```mermaid
sequenceDiagram
participant User as "Dashboard User"
participant App as "App.tsx"
participant Meta as "modelMetadata.ts"
participant API as "FastAPI /predict"
participant Model as "backend/model.py"
participant Artifacts as "label_mapping.json + features.json"
User->>App : Submit feature vector
App->>Meta : Read feature schema and class IDs
App->>API : POST /predict with features
API->>Model : predict_class(features)
Model->>Artifacts : Load label_mapping.json
Model->>Model : Validate mapping and features
Model->>Model : Run frozen pipeline prediction
Model->>Model : Convert class_id to class_name
Model-->>API : {prediction, class_id}
API-->>App : {prediction, class_id}
App->>Meta : Resolve display label using classIds
App-->>User : Show readable attack category
```

**Diagram sources**
- [App.tsx:505-550](file://dashboard/src/App.tsx#L505-L550)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

## Detailed Component Analysis

### Backend Loading and Validation
The backend loads model artifacts from a fixed model directory. During load, it reads `label_mapping.json` and validates that:

- The mapping is a dictionary.
- Every key is a non-empty string.
- Every value is an integer.
- The mapping is paired with a valid list of feature names and a pipeline that supports prediction.

If validation fails, startup raises a descriptive error rather than silently accepting an incompatible mapping.

```mermaid
flowchart TD
Start(["Load model artifacts"]) --> CheckDir["Check model directory exists"]
CheckDir --> ReadFeatures["Read features.json"]
ReadFeatures --> ReadMapping["Read label_mapping.json"]
ReadMapping --> LoadPipeline["Load frozen pipeline"]
LoadPipeline --> ValidateFeatures["Validate feature names"]
ValidateFeatures --> ValidateMapping["Validate label mapping types"]
ValidateMapping --> Valid{"All checks pass?"}
Valid --> |Yes| ReturnArtifacts["Return ModelArtifacts"]
Valid --> |No| RaiseError["Raise ValueError or TypeError"]
```

**Diagram sources**
- [model.py:34-70](file://backend/model.py#L34-L70)

**Section sources**
- [model.py:13-70](file://backend/model.py#L13-L70)

### Prediction Output Conversion
When a prediction is made, the backend converts the raw numeric class ID returned by the frozen pipeline into a class name using the inverse of `label_mapping.json`. If the model returns an ID not present in the mapping, the backend raises a runtime error indicating that the model output does not match the expected label contract.

```mermaid
flowchart TD
Input(["Feature row"]) --> ValidateInput["Validate required features and types"]
ValidateInput --> Predict["Run pipeline.predict()"]
Predict --> ExtractId["Extract class_id"]
ExtractId --> NormalizeId["Normalize numpy or scalar ID to Python int"]
NormalizeId --> LookupName["Lookup class_id in label_mapping.json"]
LookupName --> Found{"ID found?"}
Found --> |Yes| ReturnPair["Return (class_name, class_id)"]
Found --> |No| RaiseMissing["Raise RuntimeError about missing class ID"]
```

**Diagram sources**
- [model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [model.py:81-117](file://backend/model.py#L81-L117)

### API Contract
The FastAPI endpoint `/predict` receives a JSON body containing named feature values. It delegates classification to `predict_class`, then returns both the readable class name and the underlying integer class ID. Errors from invalid inputs or unsupported feature values are converted into HTTP 422 responses; unexpected failures become HTTP 500 responses.

```mermaid
sequenceDiagram
participant Client as "Frontend"
participant FastAPI as "FastAPI /predict"
participant Predictor as "predict_class"
participant Mapper as "label_mapping.json"
Client->>FastAPI : POST /predict {features}
FastAPI->>Predictor : validate and predict
Predictor->>Mapper : resolve class_id to class_name
Predictor-->>FastAPI : (class_name, class_id)
FastAPI-->>Client : {prediction, class_id}
```

**Diagram sources**
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [main.py:30-85](file://backend/main.py#L30-L85)
- [model.py:81-117](file://backend/model.py#L81-L117)

### Frontend Display and Ordering
The dashboard contains a TypeScript record called `classIds` that mirrors the backend’s label mapping. It is used to:

- Sort classes by their integer ID.
- Compute class distributions.
- Map class keys to human-friendly display names.
- Apply consistent tones and descriptions across pages.

The `categories` array in `App.tsx` provides readable names, descriptions, and visual tones for each class key. The `classLabel` function resolves a class key to its display name.

```mermaid
flowchart TD
Result["API response {prediction, class_id}"] --> ResolveKey["Use prediction key"]
ResolveKey --> DisplayName["Resolve display name via categories"]
DisplayName --> Render["Render class tag and result text"]
Result --> Order["Sort classes by classIds[key]"]
Order --> Distribution["Compute per-class counts"]
```

**Diagram sources**
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [App.tsx:73-86](file://dashboard/src/App.tsx#L73-L86)
- [App.tsx:505-550](file://dashboard/src/App.tsx#L505-L550)

**Section sources**
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [App.tsx:73-86](file://dashboard/src/App.tsx#L73-L86)
- [App.tsx:505-550](file://dashboard/src/App.tsx#L505-L550)

### Batch Processing Integration
Batch analysis also relies on the same class identity contract. It initializes prediction counters using the keys from `artifacts.label_mapping`, ensuring that batch summaries reflect only the classes defined in the loaded mapping.

**Section sources**
- [batch.py:99-136](file://backend/batch.py#L99-L136)

## Dependency Analysis
The label mapping is a shared contract between training artifacts, backend inference, and frontend visualization.

```mermaid
graph LR
LabelMapping["label_mapping.json"]
FeaturesJson["features.json"]
BackendModel["backend/model.py"]
BackendMain["backend/main.py"]
DashboardMeta["dashboard/src/modelMetadata.ts"]
DashboardApp["dashboard/src/App.tsx"]
LabelMapping --> BackendModel
FeaturesJson --> BackendModel
BackendModel --> BackendMain
DashboardMeta --> DashboardApp
BackendMain --> DashboardApp
```

**Diagram sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [model.py:13-70](file://backend/model.py#L13-L70)
- [main.py:38-85](file://backend/main.py#L38-L85)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [App.tsx:73-86](file://dashboard/src/App.tsx#L73-L86)

**Section sources**
- [model.py:13-70](file://backend/model.py#L13-L70)
- [main.py:38-85](file://backend/main.py#L38-L85)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)

## Performance Considerations
The label mapping is small and read once during artifact loading. Its primary performance impact is negligible compared to model loading and prediction. However, consistency matters more than speed here:

- Duplicate class IDs would break reverse lookup and could cause misclassification display.
- Non-integer values would fail backend validation.
- Missing classes in the frontend mapping would cause incorrect sorting or missing distribution entries.
- Extra classes without corresponding training support would create mismatched expectations between backend and dashboard.

For large-scale batch processing, the backend already initializes counters based on the loaded mapping keys, so adding or removing classes should be done carefully to avoid empty or stale buckets.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

| Symptom | Likely cause | Resolution |
|---|---|---|
| Backend fails to start with a validation error about `label_mapping.json` | Keys are not strings or values are not integers. | Ensure every key is a lowercase class name and every value is an integer. |
| Prediction returns a runtime error about a missing class ID | The frozen model returned an ID not present in `label_mapping.json`. | Verify that the model was trained with the same class set and IDs. |
| Frontend shows wrong order or missing categories | `classIds` in `modelMetadata.ts` does not match `label_mapping.json`. | Update the frontend mapping to match the backend mapping. |
| Batch summary misses a class | The class was added to the model but not reflected in batch initialization. | Ensure batch code uses the loaded mapping keys. |
| Dashboard displays unknown class name | The prediction key is not present in the `categories` array. | Add the new class key to the frontend category definitions. |

**Section sources**
- [model.py:59-78](file://backend/model.py#L59-L78)
- [model.py:114-117](file://backend/model.py#L114-L117)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [App.tsx:73-86](file://dashboard/src/App.tsx#L73-L86)

## Conclusion
The `label_mapping.json` file is the single source of truth for how MQTTGuard associates model class IDs with attack categories. The backend validates and uses it to convert raw predictions into readable names, while the frontend mirrors the mapping to sort, distribute, and display results consistently. Maintaining exact alignment between training, inference, backend, and frontend is essential. When adding or modifying attack categories, update the mapping, the frontend `classIds`, and any UI category definitions together, and ensure versioning practices preserve backward compatibility for existing dashboards and evaluation outputs.

[No sources needed since this section summarizes without analyzing specific files]