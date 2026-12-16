# Model Metadata Format

<cite>
**Referenced Files in This Document**
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [App.tsx](file://dashboard/src/App.tsx)
- [csvTools.ts](file://dashboard/src/csvTools.ts)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
- [model.py](file://backend/model.py)
- [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py)
- [train_rf_class_weighted.py](file://experiments/train_rf_class_weighted.py)
- [check_preprocessing_consistency.py](file://check_preprocessing_consistency.py)
- [feature_contract.json](file://experiments/experimental_v1/feature_contract.json)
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
9. [Versioning and Migration Strategy](#versioning-and-migration-strategy)
10. [Conclusion](#conclusion)

## Introduction
This document describes MQTTGuard’s model metadata format. It explains how the saved model artifacts are described by three JSON files: `features.json`, `label_mapping.json`, and `run_config.json`. It also documents the frontend’s `ModelFeature` schema, which is used to validate user input and render the prediction form. Finally, it clarifies how these metadata files relate to the serialized pipeline, how the backend validates requests, and how versioning and migration should be handled when the feature contract changes.

MQTTGuard currently ships a baseline Random Forest model with 33 ordered features and six traffic classes. The metadata files capture what the model expects, how class IDs map to names, and how the model was trained. The frontend uses a TypeScript interface derived from those artifacts to guide users through valid inputs.

## Project Structure
The relevant metadata lives under the model directory for the baseline run, while the frontend defines its own type-level representation of the same feature contract.

```mermaid
graph TB
subgraph "Saved Model Artifacts"
F["features.json"]
L["label_mapping.json"]
R["run_config.json"]
P["preprocessing.joblib"]
M["frozen_pipeline.joblib"]
end
subgraph "Frontend"
MM["modelMetadata.ts"]
APP["App.tsx"]
CSV["csvTools.ts"]
BATCH["batchTools.ts"]
end
subgraph "Backend"
MOD["model.py"]
end
F --> MOD
L --> MOD
P --> MOD
M --> MOD
F --> MM
L --> BATCH
MM --> APP
CSV --> APP
```

**Diagram sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [App.tsx:1-800](file://dashboard/src/App.tsx#L1-L800)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [batchTools.ts:1-200](file://dashboard/src/batchTools.ts#L1-L200)
- [model.py:48-109](file://backend/model.py#L48-L109)

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [App.tsx:1-800](file://dashboard/src/App.tsx#L1-L800)

## Core Components
MQTTGuard’s metadata consists of three complementary artifacts:

| File | Purpose | Key Properties | Consumers |
|---|---|---|---|
| `features.json` | Declares the ordered list of 33 feature names expected by the model | Array of strings; order matters | Backend validation, experiments, frontend feature ordering |
| `label_mapping.json` | Maps human-readable class names to integer class IDs | Object with string keys and integer values | Backend class lookup, dashboard batch tools |
| `run_config.json` | Records training configuration, dataset split metadata, preprocessing parameters, environment versions, and performance notes | Nested object including `rf_parameters`, `versions`, `source_concat_order`, `paper_targets` | Reproducibility checks, experiment scripts, documentation |

The frontend does not load these files at runtime. Instead, `modelMetadata.ts` defines a `ModelFeature` interface and an array of feature definitions that mirror the saved model’s schema. This allows the dashboard to validate inputs, show examples, and render category-aware controls without requiring network access to the model directory.

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)

## Architecture Overview
The metadata format connects three layers:

1. **Saved artifacts**: `features.json`, `label_mapping.json`, `run_config.json`, plus serialized pipelines.
2. **Backend loader**: Reads metadata and the frozen pipeline, validates structure, and exposes prediction logic.
3. **Frontend console**: Uses a TypeScript definition of the feature contract to validate user input and display guidance.

```mermaid
sequenceDiagram
participant User as "Dashboard User"
participant Frontend as "App.tsx"
participant Metadata as "modelMetadata.ts"
participant Backend as "model.py"
participant Pipeline as "frozen_pipeline.joblib"
User->>Frontend : Enter feature values
Frontend->>Metadata : Resolve feature types and known categories
Frontend->>Frontend : Validate required fields, numeric kinds, known values
Frontend->>Backend : POST /predict with feature object
Backend->>Backend : Validate required feature names and scalar types
Backend->>Pipeline : Predict on DataFrame row
Pipeline-->>Backend : Class ID
Backend->>Backend : Map class ID to name using label_mapping.json
Backend-->>Frontend : Prediction and class ID
Frontend-->>User : Display predicted class
```

**Diagram sources**
- [App.tsx:480-550](file://dashboard/src/App.tsx#L480-L550)
- [modelMetadata.ts:13-63](file://dashboard/src/modelMetadata.ts#L13-L63)
- [model.py:48-109](file://backend/model.py#L48-L109)

## Detailed Component Analysis

### `features.json`: Ordered Feature Names
`features.json` is a JSON array containing exactly 33 feature names. The order is significant because the saved preprocessing pipeline expects features in this exact sequence.

Key characteristics:
- Contains only strings.
- Must have no duplicates.
- Order must match the preprocessing transformer’s internal feature order.
- Includes TCP transport features and MQTT control-packet features such as flags, lengths, identifiers, and protocol fields.

Validation behavior:
- The backend requires a non-empty list of unique, non-empty strings.
- Experiment scripts check that the saved feature list matches the baseline preprocessing contract.
- Consistency checks compare the saved pipeline’s feature order against `features.json`.

```mermaid
flowchart TD
Start(["Load features.json"]) --> CheckArray["Is value a JSON array?"]
CheckArray --> |No| ErrorArray["Reject: expected array"]
CheckArray --> |Yes| CheckNames["Check each entry is a non-empty string"]
CheckNames --> Unique{"All names unique?"}
Unique --> |No| ErrorDuplicate["Reject: duplicate feature names"]
Unique --> |Yes| MatchPipeline["Compare order with saved preprocessing categories"]
MatchPipeline --> |Mismatch| ErrorOrder["Reject: feature order mismatch"]
MatchPipeline --> |Match| Accept["Accept as model feature contract"]
```

**Diagram sources**
- [model.py:52-58](file://backend/model.py#L52-L58)
- [representation_probe.py:242-265](file://experiments/phase_2c_representation_probe/representation_probe.py#L242-L265)
- [check_preprocessing_consistency.py:103-107](file://check_preprocessing_consistency.py#L103-L107)

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [model.py:52-58](file://backend/model.py#L52-L58)
- [representation_probe.py:242-265](file://experiments/phase_2c_representation_probe/representation_probe.py#L242-L265)
- [check_preprocessing_consistency.py:103-107](file://check_preprocessing_consistency.py#L103-L107)

### `label_mapping.json`: Class ID Mapping
`label_mapping.json` maps class names to integer IDs. In the current baseline, the mapping includes legitimate traffic and five anomaly classes.

Key characteristics:
- Keys are class names.
- Values are integer class IDs.
- The backend uses this mapping to convert model output into readable class names.
- Experiment scripts verify that the label mapping order matches the baseline class order.

```mermaid
classDiagram
class LabelMapping {
+string bruteforce
+string dos
+string flood
+string legitimate
+string malformed
+string slowite
}
class BackendLoader {
+load_model_artifacts()
+class_name_for(class_id) string
}
BackendLoader --> LabelMapping : "reads and validates"
```

**Diagram sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:48-78](file://backend/model.py#L48-L78)
- [train_rf_class_weighted.py:62-73](file://experiments/train_rf_class_weighted.py#L62-L73)

**Section sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [model.py:48-78](file://backend/model.py#L48-L78)
- [train_rf_class_weighted.py:62-73](file://experiments/train_rf_class_weighted.py#L62-L73)

### `run_config.json`: Training and Preprocessing Configuration
`run_config.json` records the full context needed to reproduce or audit the baseline run. Important sections include:

| Section | Meaning |
|---|---|
| `seed`, `mix_seed`, `split_seed` | Random seeds for data mixing and train/test splitting |
| `test_size`, `shuffle`, `stratify` | Train/test split settings |
| `feature_count`, `n_all`, `n_train`, `n_test` | Dataset size metadata |
| `source_concat_order` | Ordered source datasets and their assigned labels |
| `rf_parameters` | Scikit-learn Random Forest hyperparameters |
| `versions` | Dependency versions used during training |
| `python`, `platform`, `processor` | Runtime environment information |
| `paper_targets` | Recorded accuracy, weighted F1, and timing metrics |
| `preprocessing_seconds` | Time spent preprocessing data |

This file is primarily for reproducibility, auditing, and experimental comparison rather than direct runtime inference.

```mermaid
flowchart TD
Config["run_config.json"] --> DataSplit["Data split metadata<br/>test_size, shuffle, stratify"]
Config --> Sources["Source concatenation order"]
Config --> RF["Random Forest parameters"]
Config --> Versions["Dependency and Python versions"]
Config --> Metrics["Paper targets and timing"]
Config --> Environment["Platform and processor info"]
```

**Diagram sources**
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)

**Section sources**
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)

### Frontend `ModelFeature` Schema
The dashboard defines a TypeScript interface called `ModelFeature`. Its properties describe how each feature should be validated and displayed:

| Property | Type | Required | Meaning |
|---|---|---:|---|
| `name` | `string` | Yes | Feature name matching `features.json` |
| `inputKind` | `"number" \| "string" \| "mixed"` | Yes | Expected JSON value kind |
| `numericKind` | `"integer" \| "number"` | No | Numeric subtype; used for integer-only validation |
| `categoryCount` | `number` | Yes | Number of observed categories for display and UX hints |
| `missingFillValue` | `JsonScalar` | No | Fill value used by preprocessing for missing entries |
| `knownValues` | `JsonScalar[]` | No | Low-cardinality allowed values shown as selectable options |
| `examples` | `JsonScalar[]` | Yes | Example values shown in placeholders |

Important implementation details:
- `inputKind === "mixed"` means the field can be either a number or a string depending on the user-selected type.
- `knownValues` drives dropdown selection for low-cardinality features.
- `examples` populate placeholder text so users understand acceptable formats.
- The frontend enforces finite numbers, integer constraints, and exact category matches before sending a request to the backend.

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
class DashboardForm {
+validateFeature(feature, rawValue)
+renderFeatureField(feature)
+submitPrediction(payload)
}
DashboardForm --> ModelFeature : "validates and renders"
```

**Diagram sources**
- [modelMetadata.ts:1-63](file://dashboard/src/modelMetadata.ts#L1-L63)
- [App.tsx:480-550](file://dashboard/src/App.tsx#L480-L550)
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)

**Section sources**
- [modelMetadata.ts:1-63](file://dashboard/src/modelMetadata.ts#L1-L63)
- [App.tsx:480-550](file://dashboard/src/App.tsx#L480-L550)
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)

### How the Frontend Uses Metadata for Validation and Display
The dashboard composes the feature contract from `modelMetadata.ts` and uses it in several ways:

1. **Feature list generation**: The form iterates over `features` to build input groups for TCP and MQTT fields.
2. **Type selection**: For mixed-type features, the UI shows a type selector between numeric and string values.
3. **Category selection**: If `knownValues` exists, the UI renders a dropdown instead of a free-text field.
4. **Placeholder hints**: `examples` and `categoryCount` inform users about expected formats and cardinality.
5. **Pre-submission validation**: The form rejects unknown feature names, non-finite numbers, non-integer values where required, and values not present in `knownValues`.
6. **CSV import support**: `csvTools.ts` uses the same feature contract to map CSV headers and rows into the expected model input shape.

```mermaid
sequenceDiagram
participant User as "User"
participant Form as "Prediction form"
participant Meta as "ModelFeature schema"
participant CSV as "csvTools.ts"
participant API as "Backend /predict"
User->>Form : Select CSV row
Form->>CSV : Read headers and row
CSV-->>Form : Mapped values and kinds
User->>Form : Edit feature values
Form->>Meta : Validate kind, integer constraint, known values
Form->>API : Send feature payload
API-->>Form : Prediction result
Form-->>User : Show predicted class
```

**Diagram sources**
- [App.tsx:443-503](file://dashboard/src/App.tsx#L443-L503)
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)

**Section sources**
- [App.tsx:418-550](file://dashboard/src/App.tsx#L418-L550)
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)

### Relationship Between Metadata Files and Serialized Model Artifacts
The metadata files do not contain the model weights themselves. They describe the contract around the serialized pipeline:

- `features.json` declares the expected feature names and order.
- `label_mapping.json` declares the class name-to-ID mapping.
- `run_config.json` documents how the model was prepared and trained.
- `preprocessing.joblib` contains fitted transformers, including category encoders and feature ordering.
- `frozen_pipeline.joblib` contains the final scikit-learn pipeline used for inference.

The backend loads both the metadata and the serialized pipeline together. It validates that:
- `features.json` contains unique, non-empty strings.
- `label_mapping.json` maps names to integers.
- The pipeline has a usable `predict` method.

Experiment scripts perform stricter checks:
- The saved feature list must match the baseline preprocessing contract.
- The label mapping order must match the baseline class order.
- The source concatenation order must match the baseline preprocessing configuration.
- The saved pipeline’s feature order must match `features.json`.

```mermaid
graph LR
F["features.json"] --> V["Backend validation"]
L["label_mapping.json"] --> V
R["run_config.json"] --> A["Audit and reproducibility"]
P["preprocessing.joblib"] --> I["Inference pipeline"]
M["frozen_pipeline.joblib"] --> I
V --> I
```

**Diagram sources**
- [model.py:48-109](file://backend/model.py#L48-L109)
- [representation_probe.py:242-265](file://experiments/phase_2c_representation_probe/representation_probe.py#L242-L265)
- [train_rf_class_weighted.py:62-73](file://experiments/train_rf_class_weighted.py#L62-L73)
- [check_preprocessing_consistency.py:103-107](file://check_preprocessing_consistency.py#L103-L107)

**Section sources**
- [model.py:48-109](file://backend/model.py#L48-L109)
- [representation_probe.py:242-265](file://experiments/phase_2c_representation_probe/representation_probe.py#L242-L265)
- [train_rf_class_weighted.py:62-73](file://experiments/train_rf_class_weighted.py#L62-L73)
- [check_preprocessing_consistency.py:103-107](file://check_preprocessing_consistency.py#L103-L107)

## Dependency Analysis
The metadata format creates tight coupling between the saved artifacts and multiple consumers:

| Consumer | Dependency | Validation Rule |
|---|---|---|
| Backend | `features.json`, `label_mapping.json`, pipeline | Requires unique feature names, integer class IDs, and a callable predictor |
| Frontend | `modelMetadata.ts` | Enforces required fields, numeric kinds, and known categories |
| Experiment scripts | `features.json`, `label_mapping.json`, `run_config.json` | Compare saved artifacts against baseline preprocessing contracts |
| Consistency checker | Pipeline and metadata | Compares pipeline feature order with `features.json` |

```mermaid
graph TB
FE["Frontend App.tsx"] --> MF["modelMetadata.ts"]
BE["Backend model.py"] --> FM["features.json"]
BE --> LM["label_mapping.json"]
BE --> PL["frozen_pipeline.joblib"]
EXP["experiment scripts"] --> FM
EXP --> LM
EXP --> RC["run_config.json"]
CONS["consistency checker"] --> PL
CONS --> FM
```

**Diagram sources**
- [App.tsx:1-800](file://dashboard/src/App.tsx#L1-L800)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [model.py:48-109](file://backend/model.py#L48-L109)
- [train_rf_class_weighted.py:62-73](file://experiments/train_rf_class_weighted.py#L62-L73)
- [check_preprocessing_consistency.py:103-107](file://check_preprocessing_consistency.py#L103-L107)

**Section sources**
- [App.tsx:1-800](file://dashboard/src/App.tsx#L1-L800)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [model.py:48-109](file://backend/model.py#L48-L109)
- [train_rf_class_weighted.py:62-73](file://experiments/train_rf_class_weighted.py#L62-L73)
- [check_preprocessing_consistency.py:103-107](file://check_preprocessing_consistency.py#L103-L107)

## Performance Considerations
The metadata format itself is lightweight and does not dominate runtime performance. The main performance-relevant aspects are:

- `features.json` and `label_mapping.json` are small JSON objects loaded once during model initialization.
- `run_config.json` is primarily read by scripts and audits, not by the hot inference path.
- The frontend performs synchronous validation against an in-memory `ModelFeature` array, avoiding extra network calls.
- The expensive operations are model loading and pipeline prediction, not metadata parsing.

For large-scale batch evaluation, the frontend and backend rely on efficient JSON serialization and pandas-based DataFrame construction rather than per-feature heavy computation.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| Backend rejects feature names | Missing or extra feature names in the request | Ensure the request includes exactly the feature names from `features.json` |
| Backend rejects non-scalar values | Request contains arrays, objects, or unsupported types | Use strings, numbers, booleans, or null |
| Non-finite numeric error | Input contains `NaN`, `Infinity`, or `-Infinity` | Replace with valid finite numbers or appropriate missing fill values |
| Frontend rejects unknown category | Value not present in `knownValues` | Use one of the saved categories shown in the dropdown |
| Integer validation fails | Decimal value submitted for an integer-only feature | Truncate or round according to the preprocessing contract |
| Feature order mismatch | Saved pipeline and `features.json` disagree | Regenerate artifacts so the preprocessing transformer and metadata stay synchronized |
| Label mapping mismatch | Class ID returned by model is absent from `label_mapping.json` | Update or regenerate the mapping to match the model’s learned class order |

**Section sources**
- [model.py:81-109](file://backend/model.py#L81-L109)
- [App.tsx:480-503](file://dashboard/src/App.tsx#L480-L503)
- [representation_probe.py:242-265](file://experiments/phase_2c_representation_probe/representation_probe.py#L242-L265)

## Versioning and Migration Strategy
The repository already contains a forward-looking feature contract design that distinguishes between the baseline schema and an experimental schema.

### Current Baseline Contract
The baseline model uses a fixed set of 33 features. The current code treats this as a strict contract:
- The feature list must match the preprocessing module’s expected features.
- The label mapping order must match the baseline class order.
- The source concatenation order must match the baseline preprocessing configuration.

### Experimental Contract Design
The experimental contract introduces:
- A schema identifier and version.
- A frozen-reference baseline schema preserving feature names and order.
- An experimental schema with privacy-conscious candidate features.
- Explicit missingness states and propagation rules.
- Packet applicability rules per MQTT message type.

```mermaid
flowchart TD
Draft["experimental contract draft"] --> Frozen["Frozen baseline reference schema"]
Draft --> Experimental["Experimental candidate schema"]
Frozen --> Baseline["Baseline model compatibility"]
Experimental --> Future["Future extraction and modeling work"]
```

**Diagram sources**
- [feature_contract.json:1-140](file://experiments/experimental_v1/feature_contract.json#L1-L140)

### Recommended Versioning Strategy
When changing the metadata format:

1. **Preserve backward compatibility whenever possible.**
   - Add optional fields rather than removing required ones.
   - Keep existing feature names and order stable unless a breaking change is unavoidable.
   - Retain old class names and IDs if they remain semantically equivalent.

2. **Introduce explicit schema versions.**
   - Store a `schema_version` in metadata or a dedicated manifest.
   - Treat the current baseline as a frozen reference until the new schema is approved.

3. **Migrate incrementally.**
   - Generate migration scripts that transform older metadata into newer forms.
   - Validate migrated metadata against both old and new schemas during rollout.
   - Pin dependency versions in `run_config.json` when reproducing results.

4. **Validate consumers after migration.**
   - Re-run backend artifact loading.
   - Re-run experiment preflight checks.
   - Re-run consistency checks comparing pipeline feature order with metadata.
   - Verify frontend validation still accepts representative samples.

5. **Document breaking changes clearly.**
   - Record whether a change affects feature order, feature names, numeric types, category encoding, or class ID mapping.
   - Provide migration examples showing before and after metadata shapes.

**Section sources**
- [feature_contract.json:1-140](file://experiments/experimental_v1/feature_contract.json#L1-L140)
- [train_rf_class_weighted.py:62-73](file://experiments/train_rf_class_weighted.py#L62-L73)
- [check_preprocessing_consistency.py:103-107](file://check_preprocessing_consistency.py#L103-L107)

## Conclusion
MQTTGuard’s model metadata format is intentionally minimal but strict. `features.json` defines the ordered feature contract, `label_mapping.json` maps class IDs to names, and `run_config.json` captures training and environment context. The frontend’s `ModelFeature` schema mirrors this contract to provide safe, guided input validation. The backend and experiment scripts enforce compatibility between metadata and serialized pipelines.

For future evolution, the experimental contract provides a useful foundation: it separates the frozen baseline from candidate improvements, defines missingness semantics, and documents packet applicability. Any schema change should preserve backward compatibility, introduce explicit versions, and validate all consumers before deployment.