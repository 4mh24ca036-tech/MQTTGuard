# Model Artifacts & Serialization

<cite>
**Referenced Files in This Document**
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [dataset_manifest.json](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json)
- [run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [train_rf.py](file://models/rf_baseline_seed7/20261015_151127/train_rf.py)
- [model.py](file://backend/model.py)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [inspect_pipeline.py](file://inspect_pipeline.py)
- [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py)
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
This document explains the model artifact layout, serialization formats, and validation rules for the MQTTset Random Forest replication package. It focuses on:
- The structure of serialized artifacts, including the Random Forest classifier and the frozen preprocessing pipeline.
- The JSON metadata files that define features, labels, dataset provenance, and run configuration.
- The joblib serialization format, compression options, and version compatibility requirements.
- The loading procedure used by the backend service.
- Artifact validation, error handling, and migration guidance across model versions.
- The frozen pipeline concept and how it guarantees consistent preprocessing during inference.

## Project Structure
The relevant model artifacts live under a timestamped run directory inside `models/rf_baseline_seed7`. A typical run contains:
- Serialized model artifacts: `random_forest.joblib` and `frozen_pipeline.joblib`.
- Preprocessing metadata: `preprocessing.joblib`, `preprocessing.py`, and `requirements-lock.txt`.
- Feature contract: `features.json`.
- Label contract: `label_mapping.json`.
- Dataset provenance: `dataset_manifest.json`.
- Run configuration and metrics: `run_config.json`, `metrics.json`, `classification_report.json`, `confusion_matrix.csv`, etc.
- Auxiliary training outputs: `split_indices.npz`, `test_predictions.npz`, `class_supports.json`, `RESULTS.md`, and plots.

```mermaid
graph TB
subgraph "Model Run Directory"
RF["random_forest.joblib"]
FP["frozen_pipeline.joblib"]
PP["preprocessing.joblib"]
PF["preprocessing.py"]
FJ["features.json"]
LM["label_mapping.json"]
DM["dataset_manifest.json"]
RC["run_config.json"]
end
subgraph "Backend Loader"
ML["backend/model.py"]
end
subgraph "Dashboard UI"
MD["dashboard/src/modelMetadata.ts"]
end
RF --> FP
PP --> FP
PF --> FP
FJ --> ML
LM --> ML
FP --> ML
FJ --> MD
LM --> MD
```

**Diagram sources**
- [train_rf.py:244-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L252)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [modelMetadata.ts:23-63](file://dashboard/src/modelMetadata.ts#L23-L63)

**Section sources**
- [train_rf.py:126-280](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L126-L280)
- [model.py:13-70](file://backend/model.py#L13-L70)

## Core Components
The core components are:
- **Random Forest classifier**: trained on 33 numeric feature columns derived from categorical encoding.
- **Frozen preprocessing pipeline**: a scikit-learn `Pipeline` containing a category encoder and the trained classifier.
- **Preprocessing module**: defines the fixed feature list, class order, and a `FrozenCategoryEncoder` transformer.
- **JSON metadata**: describes the feature schema, label mapping, dataset provenance, and run configuration.
- **Backend loader**: loads artifacts, validates contracts, and exposes prediction utilities.
- **Dashboard metadata**: mirrors the expected feature types and categories for frontend validation.

Key responsibilities:
- Training writes all artifacts into a unique timestamped directory.
- Inference uses only the frozen pipeline and JSON metadata; no training occurs at load time.
- Validation ensures feature names, label IDs, and pipeline behavior match expectations.

**Section sources**
- [preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)
- [train_rf.py:19-31](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L19-L31)
- [model.py:21-70](file://backend/model.py#L21-L70)

## Architecture Overview
The artifact lifecycle has two phases: training and inference.

```mermaid
sequenceDiagram
participant Trainer as "train_rf.py"
participant Encoder as "FrozenCategoryEncoder"
participant RF as "RandomForestClassifier"
participant Joblib as "joblib"
participant Backend as "backend/model.py"
participant Dashboard as "modelMetadata.ts"
Trainer->>Encoder : Build global categories
Trainer->>RF : Fit on encoded training matrix
Trainer->>Joblib : Save random_forest.joblib
Trainer->>Joblib : Save frozen_pipeline.joblib
Trainer->>Trainer : Write features.json, label_mapping.json, dataset_manifest.json, run_config.json
Backend->>Joblib : Load frozen_pipeline.joblib
Backend->>Backend : Validate features.json and label_mapping.json
Dashboard->>Dashboard : Read features.json and label_mapping.json
```

**Diagram sources**
- [train_rf.py:165-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L165-L252)
- [model.py:44-70](file://backend/model.py#L44-L70)
- [modelMetadata.ts:23-63](file://dashboard/src/modelMetadata.ts#L23-L63)

## Detailed Component Analysis

### Serialized Random Forest Model
The trained classifier is saved as a standalone joblib artifact. It expects a NumPy array with exactly 33 float32 columns in the fixed feature order.

- File: `random_forest.joblib`
- Expected input shape: `(n_samples, 33)`
- Output: integer class indices aligned with `label_mapping.json`
- Compression: saved with `compress=3`

```mermaid
flowchart TD
Start(["Load random_forest.joblib"]) --> CheckShape["Check input has 33 columns"]
CheckShape --> Valid{"Valid shape?"}
Valid --> |No| Error["Raise shape or dtype error"]
Valid --> |Yes| Predict["Predict class indices"]
Predict --> MapLabel["Map index to class name using label_mapping.json"]
MapLabel --> End(["Return class name and ID"])
```

**Diagram sources**
- [train_rf.py:244-246](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L246)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [train_rf.py:244-246](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L246)

### Frozen Preprocessing Pipeline
The frozen pipeline bundles the preprocessing encoder and the trained classifier. It accepts a pandas DataFrame with named features and returns integer class predictions.

- File: `frozen_pipeline.joblib`
- Input: pandas DataFrame with columns matching `features.json`
- Steps:
  - `preprocess`: `FrozenCategoryEncoder` converts each column to category codes using the saved vocabulary.
  - `rf`: Random Forest predicts class indices.
- Missing values: filled with `0` before encoding.
- Unknown categories: raise explicit errors because the baseline does not handle unseen categories.

```mermaid
classDiagram
class Pipeline {
+predict(dataframe) int[]
+named_steps
}
class FrozenCategoryEncoder {
+categories dict
+fit(X, y=None) self
+transform(X) float32[]
}
class RandomForestClassifier {
+predict(X) int[]
}
Pipeline --> FrozenCategoryEncoder : "step 'preprocess'"
Pipeline --> RandomForestClassifier : "step 'rf'"
```

**Diagram sources**
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [train_rf.py:246-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L246-L252)

**Section sources**
- [preprocessing.py:28-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L79)
- [train_rf.py:244-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L252)

### Features Schema: features.json
`features.json` defines the exact 33-column contract consumed by the model. The order matters because the Random Forest was trained on a fixed column sequence.

- Type: JSON array of strings.
- Length: 33.
- Values: feature names such as TCP flags, MQTT header fields, and derived lengths.
- Validation rule enforced by the backend:
  - Must be a non-empty list.
  - Each element must be a non-empty string.
  - All names must be unique.

```mermaid
flowchart TD
LoadFJ["Load features.json"] --> IsList{"Is list?"}
IsList --> |No| Err1["Error: features.json must be a list"]
IsList --> |Yes| NonEmpty{"Non-empty?"}
NonEmpty --> |No| Err2["Error: features.json must contain at least one feature"]
NonEmpty --> StringNames{"All elements are non-empty strings?"}
StringNames --> |No| Err3["Error: invalid feature name"]
StringNames --> Unique{"All names unique?"}
Unique --> |No| Err4["Error: duplicate feature names"]
Unique --> OK["Contract valid"]
```

**Diagram sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [model.py:52-58](file://backend/model.py#L52-L58)

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [model.py:52-58](file://backend/model.py#L52-L58)

### Label Mapping: label_mapping.json
`label_mapping.json` maps human-readable class names to integer indices used by the Random Forest.

- Type: JSON object.
- Keys: class names such as `bruteforce`, `dos`, `flood`, `legitimate`, `malformed`, `slowite`.
- Values: integers starting from `0`.
- Backend validation:
  - Must be a dictionary.
  - Keys must be strings.
  - Values must be integers.

```mermaid
flowchart TD
LoadLM["Load label_mapping.json"] --> IsDict{"Is dictionary?"}
IsDict --> |No| ErrA["Error: label_mapping.json must be a dictionary"]
IsDict --> |Yes| KeysOK{"Keys are strings?"}
KeysOK --> |No| ErrB["Error: invalid key type"]
KeysOK --> |Yes| ValuesOK{"Values are integers?"}
ValuesOK --> |No| ErrC["Error: invalid value type"]
ValuesOK --> OKLM["Contract valid"]
```

**Diagram sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:59-66](file://backend/model.py#L59-L66)

**Section sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:59-66](file://backend/model.py#L59-L66)

### Dataset Provenance: dataset_manifest.json
`dataset_manifest.json` records the source CSV files used to train the model. Each entry includes:
- Absolute file path.
- Assigned label.
- Row count.
- Source row offset within the concatenated dataset.
- File size in bytes.
- Modification time in nanoseconds.
- SHA-256 checksum.
- Column data types before category encoding.

This manifest enables reproducibility checks and detects whether source data changed after training.

```mermaid
flowchart TD
StartM["Read dataset_manifest.json"] --> VerifyFiles["Verify file paths exist"]
VerifyFiles --> CheckSize["Compare stored bytes and mtime_ns"]
CheckSize --> CheckHash["Optionally recompute sha256"]
CheckHash --> Dtypes["Validate dtypes_before_category_encoding"]
Dtypes --> Result{"Provenance intact?"}
Result --> |No| Alert["Alert about changed or missing source data"]
Result --> |Yes| Proceed["Proceed with confidence"]
```

**Diagram sources**
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)
- [train_rf.py:157-160](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L157-L160)
- [train_rf.py:258-262](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L258-L262)

**Section sources**
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)
- [train_rf.py:157-160](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L157-L160)
- [train_rf.py:258-262](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L258-L262)

### Run Configuration: run_config.json
`run_config.json` captures the training environment and hyperparameters. Important fields include:
- Seeds for mixing and splitting.
- Train/test split ratio and shuffle settings.
- Feature count and record counts.
- Source concatenation order.
- Random Forest hyperparameters.
- Dependency versions for NumPy, pandas, scikit-learn, joblib, and matplotlib.
- Python interpreter and platform details.
- Paper targets and timing metrics.
- Caveats explaining replication differences from the original paper.

```mermaid
flowchart TD
LoadRC["Load run_config.json"] --> CheckVersions["Check dependency versions"]
CheckVersions --> CheckParams["Check RF parameters"]
CheckParams --> CheckCounts["Check feature_count and n_train/n_test"]
CheckCounts --> ComparePaper["Compare metrics with paper_targets"]
ComparePaper --> Decision{"Compatible enough?"}
Decision --> |No| Warn["Warn about version or metric drift"]
Decision --> |Yes| Accept["Accept configuration"]
```

**Diagram sources**
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [train_rf.py:200-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L200-L215)

**Section sources**
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [train_rf.py:200-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L200-L215)

### Joblib Serialization Format and Compression
The project uses joblib for serializing both the Random Forest classifier and the full pipeline.

- `random_forest.joblib`: stores the trained estimator.
- `frozen_pipeline.joblib`: stores a scikit-learn `Pipeline` with steps `preprocess` and `rf`.
- `preprocessing.joblib`: stores the category vocabulary and related preprocessing state.
- Compression: model artifacts are saved with `compress=3`.
- Version compatibility:
  - The run configuration pins dependency versions.
  - The backend imports joblib at load time and relies on the same scikit-learn pipeline structure.
  - Experiments also load `preprocessing.joblib` and inspect pipeline steps, so downstream code should remain compatible with the saved step names and attributes.

```mermaid
flowchart TD
Serialize["Serialize with joblib.dump(..., compress=3)"] --> Store["Store .joblib files"]
Store --> Load["Deserialize with joblib.load()"]
Load --> Validate["Validate predict method and pipeline steps"]
Validate --> Ready["Ready for inference"]
```

**Diagram sources**
- [train_rf.py:244-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L252)
- [model.py:44-50](file://backend/model.py#L44-L50)
- [representation_probe.py:263-268](file://experiments/phase_2c_representation_probe/representation_probe.py#L263-L268)

**Section sources**
- [train_rf.py:244-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L252)
- [model.py:44-50](file://backend/model.py#L44-L50)
- [representation_probe.py:263-268](file://experiments/phase_2c_representation_probe/representation_probe.py#L263-L268)

### Model Loading Procedure
The backend loader performs these steps:
1. Resolve the model directory.
2. Ensure the model directory is importable so the pickle can resolve `FrozenCategoryEncoder`.
3. Load `features.json` and `label_mapping.json`.
4. Load `frozen_pipeline.joblib`.
5. Validate the feature list and label mapping.
6. Confirm the pipeline exposes a callable `predict` method.
7. Return a `ModelArtifacts` object containing the pipeline, features, and label mapping.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Loader as "load_artifacts()"
participant FS as "Filesystem"
participant Joblib as "joblib"
Caller->>Loader : load_artifacts()
Loader->>FS : Open features.json
Loader->>FS : Open label_mapping.json
Loader->>Joblib : Load frozen_pipeline.joblib
Loader->>Loader : Validate features and label mapping
Loader-->>Caller : ModelArtifacts(pipeline, features, label_mapping)
```

**Diagram sources**
- [model.py:34-70](file://backend/model.py#L34-L70)

**Section sources**
- [model.py:34-70](file://backend/model.py#L34-L70)

### Artifact Validation Rules
Validation occurs at multiple layers:

- Backend loader:
  - Ensures `features.json` is a list of unique, non-empty strings.
  - Ensures `label_mapping.json` maps string keys to integer values.
  - Ensures the loaded pipeline has a `predict` method.
- Preprocessing encoder:
  - Requires a pandas DataFrame.
  - Requires all 33 feature columns.
  - Fills missing values with `0`.
  - Rejects unknown categories explicitly.
- Prediction wrapper:
  - Validates required feature names.
  - Validates allowed value types and finite numbers.
  - Converts the result to an integer class ID.
  - Maps the ID back to a class name using `label_mapping.json`.

```mermaid
flowchart TD
Input["Feature dict"] --> Required["Check required features"]
Required --> Types["Check value types and finiteness"]
Types --> DF["Build DataFrame in feature order"]
DF --> Encode["FrozenCategoryEncoder.transform()"]
Encode --> Predict["Pipeline.predict()"]
Predict --> ID["Extract integer class ID"]
ID --> Name["Map ID to class name"]
Name --> Output["Return (class_name, class_id)"]
```

**Diagram sources**
- [model.py:81-117](file://backend/model.py#L81-L117)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

**Section sources**
- [model.py:81-117](file://backend/model.py#L81-L117)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

### Migration Between Model Versions
When migrating between runs or experiments:
- Treat each timestamped run directory as a distinct model version.
- Always load `features.json` and `label_mapping.json` alongside the serialized artifacts.
- Compare `run_config.json` versions and RF parameters before deploying a new model.
- If changing feature extraction logic, update `preprocessing.py`, regenerate `preprocessing.joblib`, and rebuild `frozen_pipeline.joblib`.
- Use `dataset_manifest.json` to verify source data integrity before retraining or validating results.
- For dashboard integration, keep `modelMetadata.ts` synchronized with the actual feature types and categories.

Recommended migration checklist:
- Verify feature count matches `feature_count` in `run_config.json`.
- Verify label set and indices match `label_mapping.json`.
- Re-run serialization verification if available.
- Compare performance metrics against `paper_targets` or previous run metrics.
- Pin dependency versions using `requirements-lock.txt` when reproducing results.

**Section sources**
- [run_config.json:40-67](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L67)
- [train_rf.py:254-256](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L254-L256)
- [modelMetadata.ts:23-63](file://dashboard/src/modelMetadata.ts#L23-L63)

## Dependency Analysis
The main dependencies and their roles:
- `joblib`: serializes and deserializes estimators and pipelines.
- `scikit-learn`: provides `Pipeline`, `RandomForestClassifier`, and base estimator interfaces.
- `pandas`: supplies DataFrames and categorical encoding used by the preprocessing encoder.
- `numpy`: provides numeric arrays and memory-mapped scratch storage during training.
- `matplotlib`: generates confusion matrices and comparison plots during training.

```mermaid
graph LR
Joblib["joblib"] --> Serializer["Serializer"]
SKLearn["scikit-learn"] --> Pipeline["Pipeline"]
SKLearn --> RF["RandomForestClassifier"]
Pandas["pandas"] --> Encoder["FrozenCategoryEncoder"]
Numpy["numpy"] --> Matrix["Numeric training matrix"]
Matplotlib["matplotlib"] --> Plots["Training plots"]
```

**Diagram sources**
- [train_rf.py:17-27](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L17-L27)
- [preprocessing.py:2-4](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L2-L4)

**Section sources**
- [train_rf.py:17-27](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L17-L27)
- [preprocessing.py:2-4](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L2-L4)

## Performance Considerations
- Training uses a memory-mapped scratch file to store encoded features, reducing peak RAM usage while still requiring sufficient memory for the Random Forest trees.
- Category encoding is performed once per source file, then combined into a single numeric matrix.
- Compression level `3` balances artifact size and load speed.
- Inference expects a single-row DataFrame and returns a scalar class ID.
- The dashboard metadata includes category counts and example values to help validate inputs without loading heavy model artifacts.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Model directory not found:
  - Ensure the backend points to the correct timestamped run directory.
  - Verify `MODEL_DIR` resolves to a directory containing `frozen_pipeline.joblib`, `features.json`, and `label_mapping.json`.

- Pickle cannot resolve `FrozenCategoryEncoder`:
  - Ensure the model directory is added to `sys.path` before loading the pipeline.
  - Keep `preprocessing.py` importable from the model directory.

- Missing features:
  - Validate that the incoming feature dict contains all names from `features.json`.
  - Extra request fields are ignored by the saved preprocessing.

- Invalid feature types:
  - Only strings, numbers, booleans, and null are accepted.
  - Float values must be finite.

- Unknown categories:
  - The frozen encoder rejects unseen category values.
  - Update feature extraction or preprocessing vocabulary if new categories appear.

- Class ID not in label mapping:
  - Verify `label_mapping.json` matches the model’s class ordering.
  - Rebuild artifacts if classes change.

- Version incompatibility:
  - Compare dependency versions in `run_config.json`.
  - Reproduce with pinned versions from `requirements-lock.txt`.

- Source data changed:
  - Compare `bytes`, `mtime_ns`, and `sha256` in `dataset_manifest.json`.
  - Regenerate artifacts if provenance is broken.

**Section sources**
- [model.py:34-70](file://backend/model.py#L34-L70)
- [model.py:81-117](file://backend/model.py#L81-L117)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)
- [train_rf.py:258-262](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L258-L262)

## Conclusion
The MQTTset Random Forest replication package packages its model and preprocessing into deterministic, versioned artifacts. The frozen pipeline guarantees consistent preprocessing during inference by embedding the category vocabulary and feature order. JSON metadata files provide a clear contract for features, labels, dataset provenance, and run configuration. The backend loader enforces strict validation to prevent mismatched inputs and incompatible artifacts. When migrating models, treat each timestamped run as a distinct version, synchronize metadata, pin dependency versions, and validate provenance before deployment.