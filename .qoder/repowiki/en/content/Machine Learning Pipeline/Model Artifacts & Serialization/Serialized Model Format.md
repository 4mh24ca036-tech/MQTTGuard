# Serialized Model Format

<cite>
**Referenced Files in This Document**
- [model.py](file://backend/model.py)
- [train_rf.py](file://models/mqtt_rf_source/train_rf.py)
- [preprocessing.py](file://models/mqtt_rf_source/preprocessing.py)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [inspect_pipeline.py](file://inspect_pipeline.py)
- [test_model.py](file://test_model.py)
- [check_preprocessing_consistency.py](file://check_preprocessing_consistency.py)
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
This document explains the serialized Random Forest model format used by MQTTGuard. The production model is a scikit-learn `Pipeline` containing a frozen preprocessing transformer and a trained `RandomForestClassifier`. It is persisted with `joblib`, which serializes Python objects, including NumPy arrays, pandas categoricals, and custom transformers.

The repository ships a concrete model run under `models/rf_baseline_seed7/20261015_151127`. That directory contains:
- A frozen pipeline artifact for inference.
- Human-readable feature and label metadata.
- Training configuration, dependency versions, and replication notes.
- Copies of the training script and preprocessing module required to deserialize the pipeline.

MQTTGuard’s runtime loader does not train or modify the model. It loads the frozen pipeline, validates the expected feature contract, and returns class names using the saved label mapping.

## Project Structure
The serialized model format spans several files:

| Artifact | Purpose |
|---|---|
| `frozen_pipeline.joblib` | Serialized scikit-learn `Pipeline` containing preprocessing and the Random Forest classifier. |
| `random_forest.joblib` | Standalone serialized `RandomForestClassifier`, without preprocessing. |
| `features.json` | Ordered list of 33 feature names expected by the model. |
| `label_mapping.json` | Mapping from human-readable class names to integer class IDs. |
| `preprocessing.joblib` | Saved preprocessing vocabulary and configuration, used during training and inspection. |
| `run_config.json` | Training parameters, dependency versions, dataset sizes, and replication caveats. |
| `preprocessing.py` | Custom `FrozenCategoryEncoder` transformer referenced by the serialized pipeline. |
| `train_rf.py` | Script that trains the model and writes all artifacts. |
| `backend/model.py` | Production loader that reads artifacts and performs prediction. |
| `inspect_pipeline.py` | Diagnostic script for inspecting the loaded pipeline. |
| `test_model.py` | Minimal verification script for loading the model and metadata. |
| `check_preprocessing_consistency.py` | Validation script that checks features, labels, and pipeline structure. |

```mermaid
graph TB
subgraph "Model Artifacts"
FP["frozen_pipeline.joblib"]
RF["random_forest.joblib"]
FJ["features.json"]
LM["label_mapping.json"]
PJ["preprocessing.joblib"]
RC["run_config.json"]
end
subgraph "Runtime Loader"
ML["backend/model.py"]
end
subgraph "Training Artifacts"
TR["train_rf.py"]
PR["preprocessing.py"]
end
subgraph "Diagnostics"
IP["inspect_pipeline.py"]
TM["test_model.py"]
CPC["check_preprocessing_consistency.py"]
end
TR --> FP
TR --> RF
TR --> FJ
TR --> LM
TR --> PJ
TR --> RC
TR --> PR
ML --> FP
ML --> FJ
ML --> LM
IP --> FP
TM --> FP
TM --> FJ
TM --> LM
CPC --> FP
CPC --> FJ
CPC --> LM
```

**Diagram sources**
- [train_rf.py:244-256](file://models/mqtt_rf_source/train_rf.py#L244-L256)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [inspect_pipeline.py:14-61](file://inspect_pipeline.py#L14-L61)
- [test_model.py:16-31](file://test_model.py#L16-L31)
- [check_preprocessing_consistency.py:85-104](file://check_preprocessing_consistency.py#L85-L104)

**Section sources**
- [train_rf.py:244-256](file://models/mqtt_rf_source/train_rf.py#L244-L256)
- [model.py:34-70](file://backend/model.py#L34-L70)

## Core Components
The core serialized model consists of three cooperating parts:

1. **Frozen Pipeline**: A scikit-learn `Pipeline` with two steps:
   - `preprocess`: A `FrozenCategoryEncoder` transformer that converts named DataFrame columns into fixed category codes.
   - `rf`: A trained `RandomForestClassifier`.

2. **Feature Contract**: `features.json` defines the exact ordered set of 33 feature names accepted by the model. Extra request fields are ignored; missing or invalid fields cause validation errors.

3. **Label Contract**: `label_mapping.json` maps class names such as `bruteforce`, `dos`, `flood`, `legitimate`, `malformed`, and `slowite` to integer IDs.

The production loader wraps these into a `ModelArtifacts` dataclass so callers receive the pipeline, feature list, and label mapping together.

```mermaid
classDiagram
class ModelArtifacts {
+pipeline
+features
+label_mapping
}
class FrozenPipeline {
+predict(dataframe)
+named_steps
}
class FrozenCategoryEncoder {
+categories
+fit(X,y)
+transform(X)
}
class RandomForestClassifier {
+n_estimators
+classes_
+feature_importances_
+predict(X)
}
class FeaturesJson {
+list_of_feature_names
}
class LabelMappingJson {
+name_to_id_map
}
ModelArtifacts --> FrozenPipeline : "contains"
FrozenPipeline --> FrozenCategoryEncoder : "step preprocess"
FrozenPipeline --> RandomForestClassifier : "step rf"
ModelArtifacts --> FeaturesJson : "reads"
ModelArtifacts --> LabelMappingJson : "reads"
```

**Diagram sources**
- [model.py:21-28](file://backend/model.py#L21-L28)
- [preprocessing.py:28-60](file://models/mqtt_rf_source/preprocessing.py#L28-L60)
- [train_rf.py:244-247](file://models/mqtt_rf_source/train_rf.py#L244-L247)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [model.py:21-70](file://backend/model.py#L21-L70)
- [preprocessing.py:28-60](file://models/mqtt_rf_source/preprocessing.py#L28-L60)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

## Architecture Overview
The serialized model is designed for safe, reproducible inference:

- Training creates a `Pipeline` that combines preprocessing and classification.
- The pipeline is serialized with `joblib.dump(..., compress=3)`.
- The loader adds the model directory to `sys.path` so the custom `FrozenCategoryEncoder` can be imported during deserialization.
- The loader validates metadata before trusting predictions.
- Inference expects a pandas DataFrame with the correct feature names.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Loader as "backend/model.py"
participant Joblib as "joblib"
participant Pipeline as "frozen_pipeline.joblib"
participant Metadata as "features.json / label_mapping.json"
Caller->>Loader : load_artifacts()
Loader->>Metadata : read features.json
Loader->>Metadata : read label_mapping.json
Loader->>Joblib : joblib.load(frozen_pipeline.joblib)
Joblib-->>Loader : Pipeline object
Loader->>Loader : validate features and label mapping
Loader-->>Caller : ModelArtifacts(pipeline, features, label_mapping)
Caller->>Loader : predict_class(artifacts, feature_values)
Loader->>Loader : validate feature names and types
Loader->>Pipeline : predict(DataFrame[row])
Pipeline-->>Loader : class ID
Loader->>Metadata : resolve class name from label_mapping.json
Loader-->>Caller : (class_name, class_id)
```

**Diagram sources**
- [model.py:34-117](file://backend/model.py#L34-L117)
- [train_rf.py:244-252](file://models/mqtt_rf_source/train_rf.py#L244-L252)

## Detailed Component Analysis

### Serialized Pipeline Structure
The frozen pipeline has two named steps:

| Step Name | Type | Responsibility |
|---|---|---|
| `preprocess` | `FrozenCategoryEncoder` | Converts DataFrame columns into fixed category codes using a global vocabulary. |
| `rf` | `RandomForestClassifier` | Performs classification on encoded numeric features. |

The pipeline exposes `predict`, `steps`, and `named_steps`. Inspection scripts access individual components through `named_steps["preprocess"]` and `named_steps["rf"]`.

```mermaid
flowchart TD
Start(["Load frozen_pipeline.joblib"]) --> CheckSteps["Check pipeline.steps"]
CheckSteps --> PreprocessStep["named_steps['preprocess']"]
CheckSteps --> RfStep["named_steps['rf']"]
PreprocessStep --> InspectPreprocessor["Inspect FrozenCategoryEncoder attributes"]
RfStep --> InspectRF["Inspect RandomForestClassifier attributes"]
InspectPreprocessor --> End(["Pipeline inspection complete"])
InspectRF --> End
```

**Diagram sources**
- [inspect_pipeline.py:14-61](file://inspect_pipeline.py#L14-L61)
- [train_rf.py:244-247](file://models/mqtt_rf_source/train_rf.py#L244-L247)

**Section sources**
- [inspect_pipeline.py:14-61](file://inspect_pipeline.py#L14-L61)
- [train_rf.py:244-247](file://models/mqtt_rf_source/train_rf.py#L244-L247)

### Frozen Preprocessing Concept
`FrozenCategoryEncoder` is intentionally non-learning at inference time:

- Its `fit` method returns itself without changing state.
- Its `transform` method requires a pandas DataFrame with the expected feature names.
- It fills missing values with zero.
- It uses a precomputed global category vocabulary.
- Unknown categories raise an explicit error rather than silently mapping to unknown codes.

This design ensures that preprocessing behavior is deterministic and cannot drift between training and deployment.

```mermaid
flowchart TD
Input["DataFrame with named features"] --> ValidateType["Validate input is DataFrame"]
ValidateType --> CheckColumns["Check required feature names"]
CheckColumns --> Missing{"Missing features?"}
Missing --> |Yes| ErrorMissing["Raise ValueError about missing features"]
Missing --> |No| EncodeLoop["Encode each feature column"]
EncodeLoop --> FillNaN["Fill NaN with 0"]
FillNaN --> Categorical["Map values using saved categories"]
Categorical --> Unknown{"Unknown category?"}
Unknown --> |Yes| ErrorUnknown["Raise ValueError about unseen category"]
Unknown --> |No| NumericArray["Return float32 array"]
NumericArray --> Output["Encoded feature matrix"]
```

**Diagram sources**
- [preprocessing.py:28-60](file://models/mqtt_rf_source/preprocessing.py#L28-L60)

**Section sources**
- [preprocessing.py:28-60](file://models/mqtt_rf_source/preprocessing.py#L28-L60)

### Random Forest Classifier Storage
The Random Forest classifier is stored inside the pipeline. The repository also saves a standalone `random_forest.joblib` file, but production inference uses the full pipeline because it includes preprocessing.

Key classifier attributes relevant to inspection include:

| Attribute | Meaning |
|---|---|
| `n_estimators` | Number of trees in the forest. |
| `classes_` | Integer class labels used by the classifier. |
| `feature_importances_` | Array of importance scores for each encoded feature. |
| `n_features_in_` | Number of input features expected by the classifier. |

The training configuration records `n_estimators=100`, `random_state=7`, and other default scikit-learn parameters.

```mermaid
classDiagram
class RandomForestClassifier {
+int n_estimators
+array classes_
+array feature_importances_
+int n_features_in_
+predict(X)
}
class Pipeline {
+list steps
+dict named_steps
+predict(X)
}
Pipeline --> RandomForestClassifier : "step 'rf'"
```

**Diagram sources**
- [train_rf.py:244-247](file://models/mqtt_rf_source/train_rf.py#L244-L247)
- [run_config.json:40-60](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L60)
- [inspect_pipeline.py:46-51](file://inspect_pipeline.py#L46-L51)

**Section sources**
- [train_rf.py:244-247](file://models/mqtt_rf_source/train_rf.py#L244-L247)
- [run_config.json:40-60](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L60)
- [inspect_pipeline.py:46-51](file://inspect_pipeline.py#L46-L51)

### Feature Importance Arrays
Feature importances are stored inside the Random Forest estimator. Because the pipeline applies categorical encoding before classification, the importance array corresponds to the encoded feature order, not directly to raw feature names.

To map importances back to readable names:

1. Load the pipeline.
2. Access the `rf` step.
3. Read `feature_importances_`.
4. Use the same feature ordering as the model’s internal representation.
5. If you need raw feature names, align them with the preprocessing encoder’s expected column order.

The current codebase does not provide a direct helper that maps encoded feature indices to raw feature names. Consumers should use the known feature order from `features.json` and the preprocessing contract documented in `preprocessing.py`.

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:6-16](file://models/mqtt_rf_source/preprocessing.py#L6-L16)
- [inspect_pipeline.py:46-51](file://inspect_pipeline.py#L46-L51)

### Class Labels Storage
Class labels are stored in two places:

| Location | Content |
|---|---|
| `label_mapping.json` | Maps class names to integer IDs. |
| Random Forest `classes_` attribute | Stores the integer labels used internally by the classifier. |

The production loader prefers `label_mapping.json` for human-readable class names. It raises an error if the pipeline returns a class ID absent from the mapping.

```mermaid
flowchart TD
Prediction["Pipeline.predict returns class ID"] --> Lookup["Lookup class ID in label_mapping.json"]
Lookup --> Found{"ID found?"}
Found --> |Yes| Name["Return class name"]
Found --> |No| Error["Raise RuntimeError about missing class ID"]
```

**Diagram sources**
- [model.py:73-78](file://backend/model.py#L73-L78)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [model.py:73-78](file://backend/model.py#L73-L78)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

### Model Loading Procedures
The recommended loading procedure is:

1. Ensure the model directory is importable so `preprocessing.FrozenCategoryEncoder` can be resolved.
2. Load `features.json` and `label_mapping.json`.
3. Load `frozen_pipeline.joblib` with `joblib.load`.
4. Validate that the pipeline has a callable `predict` method.
5. Wrap the result in `ModelArtifacts`.

For minimal verification, `test_model.py` loads the pipeline and prints the feature list and label mapping. For deeper inspection, `inspect_pipeline.py` prints pipeline steps, component types, and selected attributes.

```mermaid
sequenceDiagram
participant App as "Application"
participant Loader as "backend/model.py"
participant FS as "Filesystem"
participant Joblib as "joblib"
App->>FS : Read features.json
FS-->>App : Feature list
App->>FS : Read label_mapping.json
FS-->>App : Label mapping
App->>Joblib : joblib.load(frozen_pipeline.joblib)
Joblib-->>App : Pipeline object
App->>App : Validate predict method
App-->>App : Return ModelArtifacts
```

**Diagram sources**
- [model.py:34-70](file://backend/model.py#L34-L70)
- [test_model.py:16-31](file://test_model.py#L16-L31)

**Section sources**
- [model.py:34-70](file://backend/model.py#L34-L70)
- [test_model.py:16-31](file://test_model.py#L16-L31)

### Version Compatibility Requirements
The training script records dependency versions in `run_config.json`. The recorded versions include:

| Dependency | Recorded Version |
|---|---|
| numpy | 2.1.3 |
| pandas | 2.3.3 |
| scikit-learn | 1.6.1 |
| joblib | 1.6.0 |
| matplotlib | 3.10.0 |

Because the pipeline contains a custom transformer defined in `preprocessing.py`, successful deserialization requires:

- The same Python package path for `preprocessing.FrozenCategoryEncoder`.
- Compatible versions of scikit-learn, pandas, and NumPy.
- The model directory available on `sys.path` when loading.

The training script also copies `preprocessing.py` and `train_rf.py` into the output directory and writes `requirements-lock.txt`, which helps reproduce the environment.

**Section sources**
- [run_config.json:61-67](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L61-L67)
- [train_rf.py:254-256](file://models/mqtt_rf_source/train_rf.py#L254-L256)
- [model.py:39-42](file://backend/model.py#L39-L42)

### Migration Strategies Between Model Versions
There is no automatic version field in the serialized pipeline. Migration must therefore be handled explicitly:

1. **Keep one model directory per version.** Do not overwrite previous artifacts.
2. **Record compatibility metadata.** Use `run_config.json`, `requirements-lock.txt`, and a separate manifest describing feature schema changes.
3. **Validate the feature contract before inference.** Reject inputs that do not match the expected feature list.
4. **Validate the label contract before inference.** Reject class IDs not present in `label_mapping.json`.
5. **Pin dependencies.** Install the versions recorded in `requirements-lock.txt` or equivalent lockfile.
6. **Test serialization round-trips.** Reproduce the training script’s check that reloads the pipeline and compares predictions.
7. **Migrate preprocessing separately if needed.** If the feature set or encoding changes, create a new pipeline and keep the old one available for backward compatibility.

```mermaid
flowchart TD
NewModel["New model version created"] --> CompareSchema["Compare features.json and label_mapping.json"]
CompareSchema --> SchemaChanged{"Schema changed?"}
SchemaChanged --> |No| KeepOld["Keep old model directory"]
SchemaChanged --> |Yes| CreateNew["Create new model directory"]
CreateNew --> Validate["Validate preprocessing and pipeline"]
Validate --> ArchiveOld["Archive old model artifacts"]
ArchiveOld --> DeployNew["Deploy new model with migration logic"]
KeepOld --> DeployNew
```

[No sources needed since this diagram shows conceptual workflow, not actual code structure]

### Model Inspection Methods
Useful inspection patterns include:

- Load the pipeline with `joblib.load`.
- Print `type(pipeline).__name__`.
- Iterate `pipeline.steps` to see step names and component types.
- Access `pipeline.named_steps["preprocess"]` and `pipeline.named_steps["rf"]`.
- Read `pipeline.feature_names_in_` and `pipeline.n_features_in_` when available.
- Read `preprocessor.categories_` or related category attributes.
- Read `rf.classes_` and `rf.feature_importances_`.

These patterns are demonstrated in `inspect_pipeline.py`.

**Section sources**
- [inspect_pipeline.py:14-61](file://inspect_pipeline.py#L14-L61)

### Accessing Individual Trees
The Random Forest estimator stores its trees in an attribute commonly named `estimators_`. Each tree is a decision tree object that may expose attributes such as `tree_.node_count`, `tree_.feature`, and `tree_.threshold`.

Because the model is embedded in a pipeline, access the estimator first:

1. Load the pipeline.
2. Get `pipeline.named_steps["rf"]`.
3. Access the estimator’s tree collection.
4. Inspect individual tree nodes and splits.

Note that the feature indices refer to the encoded feature space produced by `FrozenCategoryEncoder`, not necessarily to raw CSV column positions.

**Section sources**
- [train_rf.py:244-247](file://models/mqtt_rf_source/train_rf.py#L244-L247)
- [inspect_pipeline.py:46-51](file://inspect_pipeline.py#L46-L51)

### Extracting Feature Importances
Feature importances are available from the Random Forest estimator:

1. Load the pipeline.
2. Get `pipeline.named_steps["rf"]`.
3. Read `feature_importances_`.
4. Align indices with the model’s encoded feature order.
5. Map to readable names using the known feature order from `features.json` and the preprocessing contract.

The repository does not provide a built-in function that automatically maps encoded indices to raw feature names.

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:6-16](file://models/mqtt_rf_source/preprocessing.py#L6-L16)
- [inspect_pipeline.py:46-51](file://inspect_pipeline.py#L46-L51)

## Dependency Analysis
The serialized model depends on several layers:

| Layer | Dependency | Role |
|---|---|---|
| Serialization | `joblib` | Serializes Python objects, NumPy arrays, and pandas structures. |
| Machine Learning | `scikit-learn` | Provides `Pipeline`, `RandomForestClassifier`, and estimator attributes. |
| Data Structures | `pandas` | Provides DataFrame and categorical handling. |
| Numerical Computing | `numpy` | Provides arrays and numerical operations. |
| Custom Code | `preprocessing.FrozenCategoryEncoder` | Encodes categorical features deterministically. |
| Metadata | `features.json`, `label_mapping.json`, `run_config.json` | Documents feature contract, label contract, and training context. |

```mermaid
graph TB
Joblib["joblib"] --> PipelineObj["Serialized Pipeline Object"]
Scikit["scikit-learn"] --> PipelineObj
Pandas["pandas"] --> Preprocessor["FrozenCategoryEncoder"]
Numpy["numpy"] --> Preprocessor
Preprocessor --> PipelineObj
RF["RandomForestClassifier"] --> PipelineObj
Features["features.json"] --> Runtime["Runtime Loader"]
Labels["label_mapping.json"] --> Runtime
Config["run_config.json"] --> Runtime
```

**Diagram sources**
- [train_rf.py:244-256](file://models/mqtt_rf_source/train_rf.py#L244-L256)
- [preprocessing.py:28-60](file://models/mqtt_rf_source/preprocessing.py#L28-L60)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [run_config.json:61-67](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L61-L67)

**Section sources**
- [train_rf.py:244-256](file://models/mqtt_rf_source/train_rf.py#L244-L256)
- [preprocessing.py:28-60](file://models/mqtt_rf_source/preprocessing.py#L28-L60)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [run_config.json:61-67](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L61-L67)

## Performance Considerations
The repository uses compression when saving the serialized models:

- `random_forest.joblib` is saved with `compress=3`.
- `frozen_pipeline.joblib` is saved with `compress=3`.

Compression reduces disk size but adds CPU overhead during save and load. The trade-off is generally favorable for large scikit-learn models because Random Forest estimators store many NumPy arrays and tree structures.

Other performance-related details:

- The training script uses `np.savez_compressed` for auxiliary arrays such as split indices and test predictions.
- During training, category-encoded features are written to a memory-mapped temporary file to reduce peak RAM usage.
- The frozen pipeline avoids refitting preprocessing, making inference predictable.
- The loader validates feature types and rejects non-finite floats before calling the pipeline.

Recommended practices:

- Use the frozen pipeline for inference unless you have a specific reason to bypass preprocessing.
- Pin dependency versions matching the recorded versions.
- Benchmark load time and prediction latency in your deployment environment.
- Monitor memory usage when loading very large forests.
- Avoid unnecessary reconstruction of DataFrames around repeated predictions.

**Section sources**
- [train_rf.py:244-252](file://models/mqtt_rf_source/train_rf.py#L244-L252)
- [train_rf.py:165-182](file://models/mqtt_rf_source/train_rf.py#L165-L182)
- [model.py:81-117](file://backend/model.py#L81-L117)

## Troubleshooting Guide

### Common Loading Errors
| Symptom | Likely Cause | Resolution |
|---|---|---|
| `ModuleNotFoundError` for `preprocessing` | The model directory is not on `sys.path`. | Add the model directory to `sys.path` before loading, as done in `backend/model.py`. |
| `TypeError` about missing `predict` | The loaded object is not a valid pipeline or estimator. | Verify that `frozen_pipeline.joblib` was produced by the training script. |
| `ValueError` about missing features | Input DataFrame lacks required feature names. | Supply exactly the features listed in `features.json`. |
| `InvalidFeaturesError` | Input contains missing required features or invalid types. | Validate feature names, types, and finite numeric values before prediction. |
| `RuntimeError` about missing class ID | The pipeline returned a class ID not in `label_mapping.json`. | Check label mapping consistency and ensure the model and metadata belong to the same run. |
| `ValueError` about unseen category | Input contains a categorical value not present in the saved vocabulary. | Rebuild or migrate the model with updated preprocessing, or restrict input to known categories. |

**Section sources**
- [model.py:34-117](file://backend/model.py#L34-L117)
- [check_preprocessing_consistency.py:85-104](file://check_preprocessing_consistency.py#L85-L104)
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)

### Validation Checklist
Before deploying a model version:

1. Confirm the model directory exists.
2. Load `features.json` and verify it contains unique, non-empty feature names.
3. Load `label_mapping.json` and verify it maps string names to integer IDs.
4. Load `frozen_pipeline.joblib` and confirm it has a callable `predict` method.
5. Run a small sample prediction and compare against expected results.
6. Record dependency versions and environment details.
7. Keep the old model directory until the new version is validated in production.

**Section sources**
- [model.py:34-70](file://backend/model.py#L34-L70)
- [check_preprocessing_consistency.py:85-104](file://check_preprocessing_consistency.py#L85-L104)
- [train_rf.py:248-252](file://models/mqtt_rf_source/train_rf.py#L248-L252)

## Conclusion
MQTTGuard’s serialized model format centers on a frozen scikit-learn pipeline that guarantees consistent preprocessing and classification behavior. The format relies on `joblib` for object serialization, a strict feature contract defined by `features.json`, and a stable label contract defined by `label_mapping.json`. The training script documents dependency versions and preserves the preprocessing source, enabling reproducible loading and migration.

For reliable operation:

- Always load the frozen pipeline rather than reconstructing preprocessing manually.
- Preserve the model directory layout and metadata files.
- Pin dependency versions.
- Validate inputs against the documented feature and label contracts.
- Treat each model version as immutable and archive previous artifacts during migration.