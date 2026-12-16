# Run Configuration (run_config.json)

<cite>
**Referenced Files in This Document**
- [run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [train_rf.py](file://models/rf_baseline_seed7/20261015_151127/train_rf.py)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [metrics.json](file://models/rf_baseline_seed7/20261015_151127/metrics.json)
- [dataset_manifest.json](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [classification_report.json](file://models/rf_baseline_seed7/20261015_151127/classification_report.json)
- [status.json](file://models/rf_baseline_seed7/20261015_151127/status.json)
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
This document explains the run configuration file used by the MQTTset Random Forest replication pipeline. The configuration captures preprocessing settings, dataset partitioning metadata, Random Forest hyperparameters, environment versions, experiment tracking information, and reproducibility caveats. It is generated automatically during training and serves as the canonical record for reproducing or validating a specific model run.

The configuration ensures reproducibility by recording:
- Random seeds for data mixing and splitting
- Dataset source order and row counts
- Feature set and label mapping
- Random Forest hyperparameters
- Python, platform, processor, and dependency versions
- Timing metrics and comparison to published targets
- Explicit caveats about differences from the original paper artifacts

## Project Structure
The run configuration lives inside a timestamped experiment directory alongside other artifacts produced by the training script. The most relevant files are:

```mermaid
graph TB
subgraph "Experiment Directory"
RC["run_config.json"]
METRICS["metrics.json"]
MANIFEST["dataset_manifest.json"]
FEATURES["features.json"]
LABELS["label_mapping.json"]
REPORT["classification_report.json"]
STATUS["status.json"]
PREPROC["preprocessing.py"]
TRAIN["train_rf.py"]
end
TRAIN --> RC
PREPROC --> TRAIN
PREPROC --> METRICS
PREPROC --> MANIFEST
PREPROC --> FEATURES
PREPROC --> LABELS
PREPROC --> REPORT
PREPROC --> STATUS
```

**Diagram sources**
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [preprocessing.py:1-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L79)

**Section sources**
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [preprocessing.py:1-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L79)

## Core Components
The run configuration contains several logical sections:

- Reproducibility and split metadata
  - `seed`, `mix_seed`, `split_seed`: control randomization for mixing and train/test splitting.
  - `test_size`, `shuffle`, `stratify`: describe how the held-out test set is derived.
  - `feature_count`, `n_all`, `n_train`, `n_test`: summarize dataset dimensions after processing.
  - `source_concat_order`: ordered list of raw CSV files and their labels used to build the full dataset.
  - `csv_low_memory`: indicates whether low-memory CSV reading was used.
  - `category_vocabulary_scope`: documents that the global category vocabulary is computed over all raw records before splitting.

- Model hyperparameters
  - `rf_parameters`: complete parameter snapshot of the scikit-learn Random Forest classifier used for training.

- Environment and provenance
  - `versions`: pinned dependency versions captured at runtime.
  - `python`, `platform`, `processor`: runtime environment details.
  - `paper_targets` and `paper_url`: target metrics and reference publication link.
  - `caveats`: explicit notes explaining differences from the original paper artifacts and replication limits.
  - `preprocessing_seconds`: time spent preparing features before model training.

These fields together form a compact but comprehensive record of how the model was trained and evaluated.

**Section sources**
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [train_rf.py:198-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L198-L215)

## Architecture Overview
The training script constructs the run configuration while orchestrating data loading, feature encoding, splitting, model training, evaluation, and artifact serialization. The configuration is written once the preprocessing phase completes and before the final model is persisted.

```mermaid
sequenceDiagram
participant User as "User"
participant Train as "train_rf.py"
participant Preproc as "preprocessing.py"
participant Disk as "Experiment Artifacts"
User->>Train : Execute training with data root
Train->>Preproc : Load SOURCES, FEATURES, CLASSES
Train->>Disk : Validate input CSV headers
Train->>Preproc : Compute global categories across all frames
Train->>Disk : Write dataset_manifest.json, features.json, label_mapping.json
Train->>Disk : Write run_config.json with preprocessing timing
Train->>Disk : Save encoded features and split indices
Train->>Disk : Train RandomForestClassifier
Train->>Disk : Evaluate metrics and classification report
Train->>Disk : Serialize frozen_pipeline.joblib and random_forest.joblib
Train->>Disk : Copy preprocessing.py and requirements-lock.txt
Train->>Disk : Write status.json and RESULTS.md
```

**Diagram sources**
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [preprocessing.py:1-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L79)

## Detailed Component Analysis

### Run Configuration Schema
The following table describes the primary keys in the run configuration and their purpose.

| Key | Type | Meaning | Reproducibility Impact |
|---|---|---|---|
| `seed` | integer | Base seed used by the pipeline | Controls deterministic behavior when combined with mix/split seeds |
| `mix_seed` | integer | Seed for shuffling concatenated rows | Ensures identical row ordering across runs |
| `split_seed` | integer | Seed for train/test split | Guarantees identical train/test partitions |
| `test_size` | float | Fraction of data reserved for testing | Determines size of held-out evaluation set |
| `shuffle` | boolean | Whether to shuffle before splitting | Affects which samples appear in each split |
| `stratify` | null or array | Stratification strategy for splitting | Currently disabled; affects class balance in splits |
| `feature_count` | integer | Number of retained features | Defines expected input dimensionality |
| `n_all` | integer | Total number of rows before splitting | Validates dataset completeness |
| `n_train` | integer | Number of rows in training split | Enables verification of split sizes |
| `n_test` | integer | Number of rows in test split | Enables verification of split sizes |
| `source_concat_order` | array of pairs | Ordered source files and labels | Preserves concatenation order and label assignment |
| `csv_low_memory` | boolean | Whether low-memory CSV reading was used | Can affect type inference and memory usage |
| `category_vocabulary_scope` | string | Documents scope of global category vocabulary | Explains why unseen categories fail at inference |
| `rf_parameters` | object | Random Forest hyperparameters | Directly determines model architecture and behavior |
| `versions` | object | Dependency versions | Required for exact environment reproduction |
| `python` | string | Python interpreter version | Impacts numeric and library behavior |
| `platform` | string | Operating system and kernel info | May influence performance and compatibility |
| `processor` | string | CPU architecture | Relevant for binary compatibility and performance |
| `paper_targets` | object | Published baseline metrics and timings | Used to compare replication results |
| `paper_url` | string | Reference publication URL | Provides provenance context |
| `caveats` | array of strings | Known differences and limitations | Important for interpreting results |
| `preprocessing_seconds` | float | Time spent building features | Useful for performance profiling |

**Section sources**
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)

### Data Preprocessing Configuration
The preprocessing stage reads six raw CSV files, selects the 33 retained features, fills missing values, converts columns to categorical codes using a global vocabulary, and writes intermediate artifacts. The configuration records:

- The fixed feature list length through `feature_count`.
- The source file order and label mapping through `source_concat_order`.
- The fact that the global category vocabulary is computed over all raw records before splitting.
- The use of low-memory CSV reading via `csv_low_memory`.

```mermaid
flowchart TD
Start(["Start Preprocessing"]) --> ReadCSV["Read selected CSV columns<br/>with low_memory=False"]
ReadCSV --> FillNA["Fill NaN with zero"]
FillNA --> CategoryEncode["Convert columns to categorical codes"]
CategoryEncode --> GlobalVocab["Build global category vocabulary<br/>across all raw frames"]
GlobalVocab --> Memmap["Write encoded features to disk"]
Memmap --> Split["Shuffle and split into train/test"]
Split --> Config["Record preprocessing metadata<br/>in run_config.json"]
Config --> End(["End Preprocessing"])
```

**Diagram sources**
- [train_rf.py:137-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L137-L215)
- [preprocessing.py:28-78](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L78)

**Section sources**
- [train_rf.py:137-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L137-L215)
- [preprocessing.py:1-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L79)

### Random Forest Hyperparameters
The `rf_parameters` section captures the complete Random Forest configuration. In this baseline run, notable defaults include:

- `n_estimators`: number of trees
- `max_features`: feature sampling strategy
- `min_samples_split` and `min_samples_leaf`: tree growth controls
- `random_state`: deterministic initialization
- `bootstrap`: bootstrap sampling behavior
- `oob_score`: out-of-bag scoring flag
- `class_weight`: class weighting strategy
- Other scikit-learn Random Forest parameters

These parameters directly determine the learned model structure and should be preserved exactly when reproducing or comparing results.

**Section sources**
- [run_config.json:40-60](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L60)
- [train_rf.py:119-124](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L119-L124)

### Dataset Information
The dataset manifest records each source CSV file, its label, row count, byte size, modification time, SHA-256 checksum, and column dtypes before category encoding. The run configuration summarizes these inputs through:

- `source_concat_order`
- `n_all`
- `n_train`
- `n_test`
- `feature_count`

The feature list is also persisted separately in `features.json`, and label names are mapped to integer classes in `label_mapping.json`.

```mermaid
erDiagram
SOURCE_CSV {
string file
string label
int rows
int bytes
string sha256
}
RUN_CONFIG {
int n_all
int n_train
int n_test
int feature_count
}
FEATURES {
string name
}
LABEL_MAPPING {
string class_name
int class_id
}
SOURCE_CSV ||--o{ RUN_CONFIG : "summarized by"
RUN_CONFIG ||--|| FEATURES : "uses"
RUN_CONFIG ||--|| LABEL_MAPPING : "maps classes"
```

**Diagram sources**
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)
- [run_config.json:12-37](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L12-L37)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

**Section sources**
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)
- [run_config.json:8-37](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L8-L37)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

### Experiment Tracking Details
The configuration includes experiment tracking fields that connect the run to published targets and runtime environment details:

- `paper_targets`: accuracy, weighted F1, training seconds, and inference seconds from the referenced paper.
- `paper_url`: link to the original publication.
- `versions`: dependency versions captured at runtime.
- `python`, `platform`, `processor`: environment metadata.
- `caveats`: documented differences between this replication and the original artifacts.
- `preprocessing_seconds`: preprocessing duration.

The training script also writes `metrics.json`, which compares current run metrics against the paper targets and reports per-class support differences.

**Section sources**
- [run_config.json:61-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L61-L86)
- [metrics.json:1-23](file://models/rf_baseline_seed7/20261015_151127/metrics.json#L1-L23)
- [train_rf.py:33-39](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L33-L39)

### Reproducibility Guarantees
Reproducibility relies on multiple layers:

1. Deterministic randomization through `seed`, `mix_seed`, and `split_seed`.
2. Fixed feature set and label ordering.
3. Global category vocabulary computed over all raw records before splitting.
4. Exact Random Forest hyperparameters recorded in `rf_parameters`.
5. Dependency and environment versions recorded in `versions`, `python`, `platform`, and `processor`.
6. Source file integrity tracked through `dataset_manifest.json` checksums and timestamps.
7. Explicit caveats documenting known differences from the original paper artifacts.

When re-running the pipeline with the same data and environment, these fields should produce equivalent preprocessing, splitting, and model behavior.

**Section sources**
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [train_rf.py:184-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L184-L215)
- [preprocessing.py:28-78](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L78)

### Relationship Between Run Configuration and Serialized Model Artifacts
The run configuration is tightly coupled to the serialized model artifacts:

- `preprocessing.joblib` stores the frozen category encoder, feature names, class names, seed, and missing value fill policy.
- `random_forest.joblib` stores the trained Random Forest model.
- `frozen_pipeline.joblib` stores a scikit-learn Pipeline combining the frozen encoder and the trained model.
- `features.json` and `label_mapping.json` define the expected input schema and output label semantics.
- `dataset_manifest.json` validates that source files have not changed since training.
- `status.json` records run completion and serialization validation.

```mermaid
classDiagram
class RunConfig {
+int seed
+int mix_seed
+int split_seed
+float test_size
+bool shuffle
+null_or_array stratify
+int feature_count
+int n_all
+int n_train
+int n_test
+array source_concat_order
+bool csv_low_memory
+string category_vocabulary_scope
+object rf_parameters
+object versions
+string python
+string platform
+string processor
+object paper_targets
+string paper_url
+array caveats
+float preprocessing_seconds
}
class FrozenPipeline {
+encoder
+model
+predict(dataframe)
}
class RandomForestModel {
+predict(features_matrix)
+get_params()
}
class FrozenEncoder {
+categories
+transform(dataframe)
}
class FeaturesSchema {
+list features
+dict label_mapping
}
RunConfig --> FrozenPipeline : "describes"
FrozenPipeline --> FrozenEncoder : "contains"
FrozenPipeline --> RandomForestModel : "contains"
RunConfig --> FeaturesSchema : "references"
```

**Diagram sources**
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [preprocessing.py:28-78](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L78)
- [train_rf.py:198-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L198-L252)

Changes to the run configuration can affect model compatibility:

- Changing `feature_count` or `source_concat_order` without updating the underlying data or encoder will cause shape or schema mismatches.
- Changing `rf_parameters` changes the model architecture and requires retraining.
- Changing `versions` without matching installed dependencies may alter numerical behavior or break serialization.
- Changing `category_vocabulary_scope` changes how categorical features are encoded and can invalidate existing models.
- Changing `seed`, `mix_seed`, or `split_seed` changes data ordering and splits, affecting both training and evaluation.

**Section sources**
- [train_rf.py:198-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L198-L252)
- [preprocessing.py:28-78](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L78)

### Evaluation Metrics and Outputs
The configuration references evaluation outputs stored alongside it:

- `metrics.json`: overall accuracy, weighted F1, macro F1, balanced accuracy, timing, and differences from paper targets.
- `classification_report.json`: per-class precision, recall, F1-score, and support.
- `status.json`: run status, completion timestamp, and serialization check result.

These artifacts complement the run configuration by providing measurable outcomes and validation signals.

**Section sources**
- [metrics.json:1-23](file://models/rf_baseline_seed7/20261015_151127/metrics.json#L1-L23)
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)
- [status.json:1-6](file://models/rf_baseline_seed7/20261015_151127/status.json#L1-L6)

## Dependency Analysis
The run configuration depends on and influences several components:

- Training script generates and writes the configuration.
- Preprocessing module defines the feature set, class order, and encoder behavior.
- Serialized artifacts depend on the configuration’s recorded hyperparameters and environment.
- Evaluation outputs depend on the split and model defined by the configuration.

```mermaid
graph LR
Preproc["preprocessing.py"] --> Train["train_rf.py"]
Train --> Config["run_config.json"]
Config --> Artifacts["Serialized Artifacts"]
Config --> Metrics["metrics.json"]
Config --> Report["classification_report.json"]
Config --> Status["status.json"]
```

**Diagram sources**
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [preprocessing.py:1-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L79)

**Section sources**
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [preprocessing.py:1-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L79)

## Performance Considerations
The configuration records preprocessing timing and model training/inference timing. These values help identify bottlenecks and compare hardware or environment performance. Keep in mind:

- `preprocessing_seconds` measures feature preparation time only.
- `paper_targets.training_seconds` and `paper_targets.inference_seconds` are included for comparison but may differ due to hardware and software differences.
- Large datasets benefit from the memory-mapped encoded features and categorical encoding strategy described in the preprocessing code.
- Random Forest training time scales with `n_estimators`, dataset size, and feature count.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues related to the run configuration and model compatibility:

- **Unseen categories at inference**: The frozen encoder expects the exact global category vocabulary. New or unexpected category values will raise an error. Ensure preprocessing uses the same vocabulary scope documented in `category_vocabulary_scope`.
- **Missing features**: The encoder requires the exact feature names and order recorded in `features.json`. Missing columns will cause validation errors.
- **Label mismatch**: Use `label_mapping.json` to map model output integers back to class names.
- **Version drift**: Mismatched dependency versions can change behavior or break serialization. Install versions from `requirements-lock.txt` if available, or match `versions` in the configuration.
- **Data integrity**: If source files change after training, the manifest checksums and timestamps will no longer match. Re-run validation or regenerate artifacts.
- **Configuration changes**: Do not modify `rf_parameters`, `feature_count`, `source_concat_order`, or `category_vocabulary_scope` without retraining and regenerating artifacts.

**Section sources**
- [preprocessing.py:28-78](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L78)
- [train_rf.py:244-256](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L256)
- [status.json:1-6](file://models/rf_baseline_seed7/20261015_151127/status.json#L1-L6)

## Conclusion
The run configuration is the central reproducibility contract for this Random Forest experiment. It documents preprocessing behavior, dataset composition, model hyperparameters, environment details, and evaluation context. When paired with the serialized artifacts and supporting JSON manifests, it enables reliable reproduction, validation, and safe deployment of the MQTTset classification pipeline. Always treat the configuration as immutable for a given run; any meaningful change requires retraining and regeneration of all dependent artifacts.