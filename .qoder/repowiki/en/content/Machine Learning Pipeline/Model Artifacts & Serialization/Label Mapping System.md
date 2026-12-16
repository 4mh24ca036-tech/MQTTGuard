# Label Mapping System

<cite>
**Referenced Files in This Document**
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [model.py](file://backend/model.py)
- [batch.py](file://backend/batch.py)
- [check_preprocessing_consistency.py](file://check_preprocessing_consistency.py)
- [train_rf_class_weighted.py](file://experiments/train_rf_class_weighted.py)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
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
This document explains the label mapping system used by MQTTGuard to convert between model class indices and human-readable traffic categories. The system centers on a JSON file that maps six traffic classes to integer indices: `bruteforce`, `dos`, `flood`, `legitimate`, `malformed`, and `slowite`. These mappings are consumed during training, validation, inference, batch processing, and dashboard visualization so that numerical predictions can be consistently interpreted as meaningful attack or legitimate traffic labels.

The documentation covers:
- The structure and meaning of the label mapping.
- How it is loaded and validated.
- How prediction indices are converted back to class names.
- How consistency between the model’s internal ordering and the external mapping is checked.
- Examples of how prediction outputs are transformed from numbers to readable labels.
- Common issues caused by label ordering mismatches and their resolution strategies.

## Project Structure
The label mapping is part of a saved model artifact directory. It is read by both the backend inference layer and the experiment/training scripts, while the dashboard uses the same class identity to keep charts stable.

```mermaid
graph TB
LM["label_mapping.json"]
BPY["backend/model.py"]
BAPY["backend/batch.py"]
CPY["check_preprocessing_consistency.py"]
TPY["experiments/train_rf_class_weighted.py"]
DTS["dashboard/src/batchTools.ts"]
LM --> BPY
LM --> CPY
LM --> TPY
BPY --> BAPY
BPY --> DTS
```

**Diagram sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:13-70](file://backend/model.py#L13-L70)
- [batch.py:18-19](file://backend/batch.py#L18-L19)
- [check_preprocessing_consistency.py:85-108](file://check_preprocessing_consistency.py#L85-L108)
- [train_rf_class_weighted.py:62-69](file://experiments/train_rf_class_weighted.py#L62-L69)
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)

**Section sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:13-70](file://backend/model.py#L13-L70)
- [batch.py:18-19](file://backend/batch.py#L18-L19)
- [check_preprocessing_consistency.py:85-108](file://check_preprocessing_consistency.py#L85-L108)
- [train_rf_class_weighted.py:62-69](file://experiments/train_rf_class_weighted.py#L62-L69)
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)

## Core Components
The label mapping system has three main responsibilities:
1. Define the canonical set of traffic categories and their integer IDs.
2. Validate that the mapping is well-formed and consistent with the model artifacts.
3. Convert between model output indices and readable class names during training, evaluation, inference, and visualization.

### Label Mapping File
The file `label_mapping.json` contains a dictionary where each key is a lowercase class name and each value is an integer index. The six MQTTGuard traffic categories are:

| Class Name | Integer Index | Category Meaning |
|---|---:|---|
| `bruteforce` | 0 | Brute-force authentication attempts against MQTT brokers |
| `dos` | 1 | Denial-of-service behavior targeting MQTT availability |
| `flood` | 2 | High-volume flooding attacks |
| `legitimate` | 3 | Normal, expected MQTT traffic |
| `malformed` | 4 | Malformed or structurally invalid MQTT messages |
| `slowite` | 5 | Slow-rate probing or low-speed adversarial traffic |

These indices are not arbitrary; they must match the order expected by the saved preprocessing and classifier. During training, the script verifies that the saved label mapping order matches the baseline class list before allowing experiments to proceed.

**Section sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [train_rf_class_weighted.py:62-69](file://experiments/train_rf_class_weighted.py#L62-L69)

### Model Artifacts Container
The backend loads the label mapping together with the feature list and the frozen pipeline into a single `ModelArtifacts` container. This keeps the classification contract explicit:
- `pipeline`: the serialized scikit-learn pipeline used for prediction.
- `features`: the ordered list of required feature names.
- `label_mapping`: the class-name-to-index mapping.

During loading, the backend validates:
- The features list contains unique, non-empty strings.
- The label mapping is a dictionary whose values are integers.
- The pipeline exposes a callable `predict` method.

If any of these checks fail, loading raises a descriptive error rather than silently proceeding with potentially inconsistent metadata.

**Section sources**
- [model.py:21-70](file://backend/model.py#L21-L70)

### Inference Helpers
Two helper functions bridge the gap between raw model output and user-facing results:

- `class_name_for(artifacts, class_id)`: converts an integer class ID to its corresponding class name using the label mapping. If the ID is absent, it raises a runtime error indicating a mismatch between the model output and the mapping.
- `predict_class(artifacts, feature_values)`: validates input features, runs the pipeline, normalizes the returned class ID to a Python integer, looks up the class name through the label mapping, and returns both the readable name and the numeric ID.

This design ensures that callers always receive a stable, human-readable label even when the underlying model returns NumPy scalar types.

```mermaid
flowchart TD
Start(["Input feature dict"]) --> Validate["Validate required features and types"]
Validate --> Pipeline["Run frozen pipeline.predict()"]
Pipeline --> Normalize["Normalize prediction to Python int"]
Normalize --> Lookup["Look up class name in label_mapping"]
Lookup --> Valid{"ID present in mapping?"}
Valid --> |Yes| Return["Return (class_name, class_id)"]
Valid --> |No| Error["Raise RuntimeError about missing class ID"]
```

**Diagram sources**
- [model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [model.py:73-117](file://backend/model.py#L73-L117)

## Architecture Overview
The label mapping participates in multiple stages of the MQTTGuard pipeline.

```mermaid
sequenceDiagram
participant User as "User or Dashboard"
participant Batch as "backend/batch.py"
participant Model as "backend/model.py"
participant LM as "label_mapping.json"
participant Pipeline as "frozen_pipeline.joblib"
User->>Batch : Upload CSV or request prediction
Batch->>Model : Load artifacts
Model->>LM : Read class-to-index mapping
Model-->>Batch : ModelArtifacts(pipeline, features, label_mapping)
Batch->>Pipeline : Predict chunk or single row
Pipeline-->>Batch : Integer class ID(s)
Batch->>Model : class_name_for(class_id)
Model->>LM : Resolve class_id to class name
Model-->>Batch : Human-readable class name
Batch-->>User : Prediction result with name and ID
```

**Diagram sources**
- [batch.py:71-189](file://backend/batch.py#L71-L189)
- [model.py:34-117](file://backend/model.py#L34-L117)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

## Detailed Component Analysis

### Training and Experiment Validation
The experiment script reads the saved baseline artifacts and enforces several consistency rules before training or comparing models:

- It loads `features.json`, `run_config.json`, `dataset_manifest.json`, and `label_mapping.json`.
- It verifies that the saved feature list matches the baseline preprocessing contract.
- It verifies that the order of keys in `label_mapping.json` matches the baseline `CLASSES` list.
- It verifies source data integrity, split indices, and preprocessing artifacts.

This means the label mapping is not only used at inference time; it is also treated as a contract during training and comparison experiments. If the mapping order changes without updating the rest of the baseline artifacts, the script refuses to proceed.

```mermaid
flowchart TD
Start(["Start experiment preflight"]) --> Load["Load baseline artifacts<br/>features.json, run_config.json,<br/>dataset_manifest.json, label_mapping.json"]
Load --> CheckFeatures["Check saved features match baseline contract"]
CheckFeatures --> CheckMappingOrder["Check label_mapping key order equals CLASSES"]
CheckMappingOrder --> CheckSplits["Verify train/test split indices"]
CheckSplits --> CheckData["Verify dataset manifest and hashes"]
CheckData --> CheckPreprocessing["Verify preprocessing artifacts and category order"]
CheckPreprocessing --> Pass{"All checks pass?"}
Pass --> |Yes| Train["Proceed with training or comparison"]
Pass --> |No| Fail["Raise ValueError or RuntimeError"]
```

**Diagram sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)

### Batch Processing and Prediction Output Transformation
The batch module processes uploaded CSVs using the frozen model. For each row, it:
1. Checks that all required feature columns exist.
2. Optionally extracts a dataset label column if exactly one recognized label column is present.
3. Calls the pipeline to predict class IDs.
4. Converts each class ID to a class name using `class_name_for`.
5. Records both the readable prediction and the numeric `class_id`.

The summary includes:
- Total records, classified records, and rejected records.
- A count per predicted class name.
- Counts for legitimate versus suspicious traffic.
- Per-row details including rejection reasons when preprocessing rejects a row.

```mermaid
flowchart TD
Upload["Upload CSV"] --> Parse["Parse header and required features"]
Parse --> Missing{"Missing features?"}
Missing --> |Yes| RejectFile["Reject entire upload"]
Missing --> |No| Chunk["Read rows in chunks"]
Chunk --> Predict["Call pipeline.predict()"]
Predict --> Map["Map class_id to class_name via label_mapping"]
Map --> Record["Record prediction and class_id"]
Record --> Summary["Build batch summary with counts"]
Summary --> Output["Return structured result"]
```

**Diagram sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-189](file://backend/batch.py#L168-L189)
- [model.py:73-78](file://backend/model.py#L73-L78)

**Section sources**
- [batch.py:29-165](file://backend/batch.py#L29-L165)
- [batch.py:168-206](file://backend/batch.py#L168-L206)
- [model.py:73-117](file://backend/model.py#L73-L117)

### Dashboard Visualization Stability
The dashboard imports class identifiers from a metadata module and sorts them by their integer ID to produce a stable class order. This ensures that charts and tables remain consistent even if the underlying JSON object iteration order changes. The comment explicitly states that this order matches `label_mapping.json`.

Key behaviors:
- `classOrder` is derived from the class IDs and sorted numerically.
- Distribution bars include every saved class, including zero-count classes.
- Attack distribution excludes `legitimate` and computes percentages over suspicious records.
- Result tables export both the readable prediction and the numeric `class_id`.

```mermaid
flowchart TD
Metadata["Class IDs from model metadata"] --> Sort["Sort by integer ID"]
Sort --> StableOrder["Stable class order"]
StableOrder --> Charts["Render distribution charts"]
StableOrder --> Tables["Render result tables"]
Charts --> Export["Export CSV with prediction and class_id"]
Tables --> Export
```

**Diagram sources**
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)
- [batchTools.ts:74-120](file://dashboard/src/batchTools.ts#L74-L120)

**Section sources**
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)
- [batchTools.ts:74-120](file://dashboard/src/batchTools.ts#L74-L120)

### Consistency Checking Between Direct Pipeline and API
The consistency checker compares direct predictions from the saved pipeline with predictions from the running API. It:
- Loads `features.json`, `label_mapping.json`, and the frozen pipeline.
- Validates that the feature list has exactly 33 unique names.
- Validates that the label mapping exists.
- Verifies that the preprocessing transformer’s category order matches the saved feature list.
- Builds an inverse mapping from class ID to class name.
- Samples datasets, transforms features, predicts, and compares direct and API results.

This script is especially important for detecting subtle mismatches between how the model encodes features and how the API prepares inputs.

```mermaid
flowchart TD
Start(["Start consistency check"]) --> Load["Load features.json, label_mapping.json, frozen pipeline"]
Load --> Validate["Validate feature count and label mapping"]
Validate --> PreprocessCheck["Check preprocessing category order equals features"]
PreprocessCheck --> Sample["Sample test datasets"]
Sample --> Direct["Direct pipeline prediction"]
Sample --> API["API prediction request"]
Direct --> Compare["Compare direct and API predictions"]
API --> Compare
Compare --> Report["Write CSV report and print summary"]
```

**Diagram sources**
- [check_preprocessing_consistency.py:80-108](file://check_preprocessing_consistency.py#L80-L108)
- [check_preprocessing_consistency.py:142-222](file://check_preprocessing_consistency.py#L142-L222)

**Section sources**
- [check_preprocessing_consistency.py:80-108](file://check_preprocessing_consistency.py#L80-L108)
- [check_preprocessing_consistency.py:142-222](file://check_preprocessing_consistency.py#L142-L222)

## Dependency Analysis
The label mapping is a shared contract across multiple layers:

| Component | Responsibility | Dependency on Label Mapping |
|---|---|---|
| `label_mapping.json` | Canonical class-to-index definition | Source of truth |
| `backend/model.py` | Load artifacts, validate mapping, convert IDs to names | Reads and validates mapping; builds ID-to-name lookup |
| `backend/batch.py` | Batch CSV classification | Uses mapped class names and IDs in results |
| `check_preprocessing_consistency.py` | Inference-path validation | Uses mapping to convert IDs to names and verify consistency |
| `experiments/train_rf_class_weighted.py` | Baseline comparison and training guardrails | Validates mapping order against baseline classes |
| `dashboard/src/batchTools.ts` | Stable chart/table ordering | Sorts classes by ID to match mapping semantics |

```mermaid
graph LR
LM["label_mapping.json"] --> MPY["backend/model.py"]
LM --> CPY["check_preprocessing_consistency.py"]
LM --> TPY["experiments/train_rf_class_weighted.py"]
MPY --> BAPY["backend/batch.py"]
MPY --> DTS["dashboard/src/batchTools.ts"]
```

**Diagram sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:34-117](file://backend/model.py#L34-L117)
- [batch.py:18-19](file://backend/batch.py#L18-L19)
- [check_preprocessing_consistency.py:85-108](file://check_preprocessing_consistency.py#L85-L108)
- [train_rf_class_weighted.py:62-69](file://experiments/train_rf_class_weighted.py#L62-L69)
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)

**Section sources**
- [model.py:34-117](file://backend/model.py#L34-L117)
- [batch.py:18-19](file://backend/batch.py#L18-L19)
- [check_preprocessing_consistency.py:85-108](file://check_preprocessing_consistency.py#L85-L108)
- [train_rf_class_weighted.py:62-69](file://experiments/train_rf_class_weighted.py#L62-L69)
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)

## Performance Considerations
The label mapping itself is small and does not introduce significant computational overhead. Its main performance impact is indirect:
- Correct mapping ensures that downstream systems do not need fallback logic or repeated lookups.
- Stable class ordering reduces confusion in dashboards and reports.
- Validation at load time prevents expensive inference failures later.

For large batches, the bottleneck is usually CSV parsing, preprocessing, and model prediction rather than label conversion. The batch module already processes rows in chunks and limits result rows to avoid excessive memory use.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Symptom: Runtime Error About Missing Class ID
**Cause:** The model returned a class ID that is not present in `label_mapping.json`.  
**Likely Reasons:**
- The saved pipeline was trained with a different label ordering.
- The label mapping file was edited manually without updating the rest of the baseline artifacts.
- A newer model artifact was deployed alongside an older mapping file.

**Resolution:**
- Verify that `label_mapping.json` matches the saved preprocessing and pipeline.
- Use the experiment preflight or consistency checker to detect mismatches early.
- Avoid changing class names or indices without regenerating and redeploying the full model bundle.

**Section sources**
- [model.py:73-78](file://backend/model.py#L73-L78)
- [model.py:114-117](file://backend/model.py#L114-L117)

### Symptom: Training Script Refuses to Proceed
**Cause:** The saved label mapping key order does not match the baseline `CLASSES` list.  
**Likely Reasons:**
- The mapping was reordered.
- A new class was added or removed without updating the baseline contract.
- An experimental run replaced artifacts inconsistently.

**Resolution:**
- Restore the original baseline label mapping order.
- Regenerate the baseline artifacts if the class set intentionally changed.
- Run the experiment script in check-only mode first to validate inputs.

**Section sources**
- [train_rf_class_weighted.py:62-69](file://experiments/train_rf_class_weighted.py#L62-L69)

### Symptom: Direct and API Predictions Differ
**Cause:** Feature encoding or feature order differs between direct pipeline usage and the API path.  
**Likely Reasons:**
- Missing or extra features.
- Different NaN handling or type coercion.
- Preprocessing transformer state mismatch.

**Resolution:**
- Run `check_preprocessing_consistency.py` to compare encoded representations and predictions.
- Inspect the generated CSV report for differing encoded features and HTTP status codes.
- Ensure the API receives exactly the feature columns expected by the saved preprocessing.

**Section sources**
- [check_preprocessing_consistency.py:85-108](file://check_preprocessing_consistency.py#L85-L108)
- [check_preprocessing_consistency.py:142-222](file://check_preprocessing_consistency.py#L142-L222)

### Symptom: Dashboard Charts Show Unstable Class Order
**Cause:** Chart rendering depends on object key order instead of numeric class IDs.  
**Resolution:**
- Ensure the dashboard derives class order from class IDs and sorts them numerically.
- Confirm that the exported CSV includes both `prediction` and `class_id`.

**Section sources**
- [batchTools.ts:41-42](file://dashboard/src/batchTools.ts#L41-L42)
- [batchTools.ts:74-120](file://dashboard/src/batchTools.ts#L74-L120)

### Symptom: Batch Upload Reports Missing Required Features
**Cause:** The uploaded CSV does not contain all feature columns required by the model.  
**Resolution:**
- Compare the CSV header with `artifacts.features`.
- Add missing columns or regenerate the feature extraction pipeline.
- Do not rely on implicit column reordering; the backend expects exact feature names.

**Section sources**
- [batch.py:90-93](file://backend/batch.py#L90-L93)

## Conclusion
The MQTTGuard label mapping system is a small but critical contract that connects model internals to human-readable traffic categories. It defines six classes—`bruteforce`, `dos`, `flood`, `legitimate`, `malformed`, and `slowite`—and assigns each a stable integer index. The backend validates and consumes this mapping during artifact loading and prediction, the batch processor uses it to produce readable results, the consistency checker relies on it to verify inference correctness, the experiment script treats it as a training contract, and the dashboard uses it to keep visualizations stable.

Maintaining consistency across these components is essential. Any change to class names, indices, or ordering should be coordinated across the label mapping file, preprocessing artifacts, model artifacts, and downstream consumers. When mismatches occur, the existing validation and diagnostic tools provide clear signals to locate and resolve the problem before deploying or interpreting predictions.