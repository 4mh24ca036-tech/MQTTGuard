# Model Architecture & Training

<cite>
**Referenced Files in This Document**   
- [train_rf_class_weighted.py](file://experiments/train_rf_class_weighted.py)
- [train_rf.py](file://models/mqtt_rf_source/train_rf.py)
- [preprocessing.py](file://models/mqtt_rf_source/preprocessing.py)
- [run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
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
This document explains the Random Forest classifier architecture and training process used for MQTT traffic classification. The system processes six security-relevant categories: Legitimate, Slowite, DoS, Malformed, Flood, and Bruteforce. It integrates a frozen preprocessing pipeline that performs category encoding and missing-value handling, followed by memory-mapped feature storage and scikit-learn Random Forest training. Two entry points are documented:

- The unbalanced baseline training script, which trains a standard Random Forest without class weighting.
- The controlled class-weighted experiment script, which compares against the saved baseline while enforcing exact data provenance and split reproducibility.

The documentation covers model configuration, class weighting strategies for imbalanced MQTT datasets, preprocessing integration, CSV ingestion through memory-mapped arrays, final model serialization, hyperparameter tuning guidance, performance optimization techniques, and troubleshooting steps.

## Project Structure
At a high level, the relevant code is organized into three layers:

- Preprocessing layer: defines the 33 MQTT/TCP features, source file order, class labels, and a frozen category encoder.
- Baseline training layer: loads raw CSVs, encodes categories globally, materializes a disk-backed feature matrix, splits data, trains an unweighted Random Forest, and serializes artifacts.
- Experiment layer: validates baseline inputs, reuses the baseline preprocessing contract, encodes data with memory mapping, applies balanced class weights, evaluates metrics, and writes comparison results.

```mermaid
graph TB
subgraph "Preprocessing"
PRE["preprocessing.py"]
FEAT["features.json"]
LABEL["label_mapping.json"]
end
subgraph "Baseline Training"
BASE_TRAIN["models/mqtt_rf_source/train_rf.py"]
RUN_CFG["run_config.json"]
end
subgraph "Class-Weighted Experiment"
EXP_TRAIN["experiments/train_rf_class_weighted.py"]
end
DATA["data/Data/CSV/*.csv"]
OUT_BASE["models/rf_baseline_seed7/*/"]
OUT_EXP["models/rf_class_weighted_experiment/*/"]
DATA --> BASE_TRAIN
PRE --> BASE_TRAIN
FEAT --> BASE_TRAIN
LABEL --> BASE_TRAIN
RUN_CFG --> BASE_TRAIN
BASE_TRAIN --> OUT_BASE
PRE --> EXP_TRAIN
FEAT --> EXP_TRAIN
LABEL --> EXP_TRAIN
RUN_CFG --> EXP_TRAIN
DATA --> EXP_TRAIN
EXP_TRAIN --> OUT_EXP
```

**Diagram sources**
- [preprocessing.py:6-25](file://models/mqtt_rf_source/preprocessing.py#L6-L25)
- [train_rf.py:29-31](file://models/mqtt_rf_source/train_rf.py#L29-L31)
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:36-41](file://experiments/train_rf_class_weighted.py#L36-L41)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)

**Section sources**
- [preprocessing.py:6-25](file://models/mqtt_rf_source/preprocessing.py#L6-L25)
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:36-41](file://experiments/train_rf_class_weighted.py#L36-L41)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)

## Core Components
The core components are:

- Feature contract: 33 fixed columns derived from TCP and MQTT packet fields.
- Source contract: six CSV files mapped to classes.
- Label contract: deterministic integer mapping for the six classes.
- Frozen category encoder: transforms categorical or mixed-type features into numeric codes using a global vocabulary.
- Baseline training workflow: CSV ingestion, global category encoding, memory-mapped feature matrix, shuffle-and-split, Random Forest training, evaluation, and serialization.
- Class-weighted experiment workflow: strict preflight validation, chunked CSV reading into memory-mapped arrays, balanced class weighting, metric computation, and artifact comparison.

Key responsibilities:

- `preprocessing.py` defines the feature list, source-to-class mapping, class order, seed, and the `FrozenCategoryEncoder`.
- `train_rf.py` implements the unbalanced baseline training, including dataset manifest creation, category vocabulary construction, disk-backed encoding, train/test splitting, model fitting, confusion matrix generation, and pipeline serialization.
- `train_rf_class_weighted.py` enforces baseline compatibility, reads CSVs in batches, maps rows to pre-specified train/test positions, fits a Random Forest with `class_weight="balanced"`, and produces comparison reports.

**Section sources**
- [preprocessing.py:6-25](file://models/mqtt_rf_source/preprocessing.py#L6-L25)
- [preprocessing.py:28-78](file://models/mqtt_rf_source/preprocessing.py#L28-L78)
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)

## Architecture Overview
The overall architecture follows a reproducible, disk-aware pipeline:

1. **Input validation**: verify CSV headers, schema, hashes, row counts, and baseline metadata.
2. **Feature selection**: read only the 33 required columns.
3. **Missing value handling**: fill NaN values with zero before encoding.
4. **Category encoding**: apply a global vocabulary to convert categorical or mixed-type features into stable integer codes.
5. **Memory-mapped storage**: write encoded features to `.tmp` arrays on disk to avoid loading the full dataset into RAM.
6. **Train/test split**: use a deterministic shuffle and split configuration; the baseline uses a fresh seed-7 mix and 70/30 split, while the experiment reuses saved indices.
7. **Model training**: fit a Random Forest classifier, optionally with balanced class weights.
8. **Evaluation**: compute accuracy, macro F1, balanced accuracy, per-class precision/recall/F1, and confusion matrix.
9. **Serialization**: save the trained model, preprocessing encoder, and a frozen pipeline.

```mermaid
flowchart TD
Start(["Start"]) --> Validate["Validate CSV schema, hashes, and baseline metadata"]
Validate --> ReadCSV["Read selected CSV columns"]
ReadCSV --> FillNaN["Fill missing values with zero"]
FillNaN --> Encode["Apply frozen category encoder"]
Encode --> Memmap["Write encoded features to memory-mapped arrays"]
Memmap --> Split{"Split strategy"}
Split --> |Baseline| ShuffleSplit["Shuffle and split with seed 7"]
Split --> |Experiment| UseSavedIndices["Use saved train/test indices"]
ShuffleSplit --> TrainRF["Fit RandomForestClassifier"]
UseSavedIndices --> TrainRF
TrainRF --> Evaluate["Compute metrics and confusion matrix"]
Evaluate --> Serialize["Serialize model, encoder, and pipeline"]
Serialize --> End(["End"])
```

**Diagram sources**
- [train_rf.py:137-226](file://models/mqtt_rf_source/train_rf.py#L137-L226)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [train_rf_class_weighted.py:374-416](file://experiments/train_rf_class_weighted.py#L374-L416)

## Detailed Component Analysis

### Preprocessing Pipeline
The preprocessing pipeline is intentionally frozen for reproducibility:

- **Features**: 33 columns covering TCP flags, timing, length, and MQTT protocol fields such as message type, QoS, retain flag, version, and will topic attributes.
- **Sources**: six CSV files map to classes: legitimate, slowite, dos (malaria.csv), malformed, flood, bruteforce.
- **Classes**: deterministic label order and integer mapping ensure consistent evaluation across runs.
- **FrozenCategoryEncoder**: validates DataFrame input, checks required columns, fills NaN values, converts each column to a categorical with the saved vocabulary, and raises explicit errors for unseen categories.

```mermaid
classDiagram
class FrozenCategoryEncoder {
+categories
+fit(X, y)
+transform(X)
}
class PreprocessingContract {
+FEATURES
+SOURCES
+CLASSES
+SEED
}
class GlobalCategories {
+global_categories(frames)
}
FrozenCategoryEncoder --> PreprocessingContract : "uses FEATURES"
GlobalCategories --> PreprocessingContract : "uses FEATURES"
```

**Diagram sources**
- [preprocessing.py:6-25](file://models/mqtt_rf_source/preprocessing.py#L6-L25)
- [preprocessing.py:28-78](file://models/mqtt_rf_source/preprocessing.py#L28-L78)

**Section sources**
- [preprocessing.py:6-25](file://models/mqtt_rf_source/preprocessing.py#L6-L25)
- [preprocessing.py:28-78](file://models/mqtt_rf_source/preprocessing.py#L28-L78)

### Baseline Training Workflow
The baseline training script implements the unbalanced Random Forest pipeline:

- Validates CSV headers and ensures all required features are present.
- Reads retained columns only, fills NaN with zero, and promotes columns to categorical for compact storage.
- Builds a global category vocabulary across all raw records before splitting.
- Writes encoded features to a memory-mapped array to reduce peak RAM usage.
- Shuffles and splits data deterministically with seed 7 and a 70/30 split.
- Trains `RandomForestClassifier(random_state=SEED)` without class weighting.
- Computes metrics, confusion matrix, and per-class reports.
- Serializes the model, preprocessing encoder, and a frozen pipeline.

```mermaid
sequenceDiagram
participant CLI as "CLI"
participant Trainer as "train_rf.py"
participant CSV as "CSV Sources"
participant Encoder as "FrozenCategoryEncoder"
participant Disk as "Memory-Mapped Array"
participant RF as "RandomForestClassifier"
participant Metrics as "Metrics & Reports"
CLI->>Trainer : main()
Trainer->>CSV : validate headers and read selected columns
Trainer->>Trainer : fillna(0) and categorize
Trainer->>Encoder : build global categories
Trainer->>Disk : write encoded features
Trainer->>Trainer : shuffle and split with seed 7
Trainer->>RF : fit(X_train, y_train)
RF-->>Trainer : trained model
Trainer->>RF : predict(X_test)
Trainer->>Metrics : compute accuracy, macro F1, balanced accuracy, confusion matrix
Trainer->>Metrics : serialize model, encoder, pipeline
```

**Diagram sources**
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)

**Section sources**
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)

### Class-Weighted Experiment Workflow
The experiment script adds controlled class weighting and strict baseline validation:

- Preflight checks verify baseline preprocessing contract, feature list length, label mapping order, source concatenation order, absence of baseline class weighting, presence of saved split indices, dataset manifest identity, and preprocessing artifact consistency.
- Encodes CSV chunks directly into memory-mapped arrays using the saved split order and position lookup.
- Sets `class_weight="balanced"` while preserving other baseline RF parameters.
- Computes classification report, confusion matrix, accuracy, macro F1, and balanced accuracy.
- Saves model, preprocessing encoder, frozen pipeline, run metadata, and baseline comparison.

```mermaid
sequenceDiagram
participant CLI as "CLI"
participant Exp as "train_rf_class_weighted.py"
participant Baseline as "Baseline Artifacts"
participant CSV as "CSV Sources"
participant Encoder as "FrozenCategoryEncoder"
participant Disk as "Memory-Mapped Arrays"
participant RF as "RandomForestClassifier"
participant Compare as "Comparison Report"
CLI->>Exp : main()
Exp->>Baseline : load manifest, config, features, label mapping, split indices
Exp->>Exp : preflight validation
Exp->>CSV : read chunks with selected columns
Exp->>Encoder : transform(chunk)
Exp->>Disk : write train/test matrices and labels
Exp->>RF : fit(train_matrix, y_train) with class_weight="balanced"
RF-->>Exp : predictions
Exp->>Compare : compute metrics and compare with baseline
Exp->>Compare : serialize artifacts and comparison JSON
```

**Diagram sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [train_rf_class_weighted.py:303-416](file://experiments/train_rf_class_weighted.py#L303-L416)

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)

### Data Validation and Missing Value Handling
Data validation is central to reproducibility:

- CSV header validation ensures the expected number of columns and required features.
- SHA-256 hashing and byte-size checks verify dataset identity.
- Row count validation ensures manifest totals match configuration.
- Missing values are explicitly filled with zero before encoding.
- Category vocabulary validation ensures no unseen categories during transformation.

```mermaid
flowchart TD
Start(["Validation Entry"]) --> HeaderCheck["Check CSV header length and required features"]
HeaderCheck --> HashCheck["Verify file size and SHA-256 hash"]
HashCheck --> RowCheck["Verify manifest row totals and split index validity"]
RowCheck --> FillNA["Fill NaN with zero"]
FillNA --> CategoryCheck["Validate category codes and reject unseen values"]
CategoryCheck --> Pass["Validation passed"]
HeaderCheck --> Fail["Validation failed"]
HashCheck --> Fail
RowCheck --> Fail
FillNA --> Fail
CategoryCheck --> Fail
```

**Diagram sources**
- [train_rf.py:112-150](file://models/mqtt_rf_source/train_rf.py#L112-L150)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)

**Section sources**
- [train_rf.py:112-150](file://models/mqtt_rf_source/train_rf.py#L112-L150)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)

### Memory-Mapped Arrays and Chunked Ingestion
To handle large MQTT datasets, the pipeline avoids loading entire matrices into RAM:

- Baseline training writes encoded features to a single memory-mapped array after building the global vocabulary.
- Experiment training writes train and test matrices separately into temporary files, mapping each CSV row to its original position in the saved split.
- Both scripts flush arrays and clean up temporary files to prevent partial artifacts.

```mermaid
flowchart TD
Start(["Chunked Ingestion"]) --> OpenMemmap["Open memory-mapped arrays for train and test"]
OpenMemmap --> ReadChunk["Read CSV chunk with selected columns"]
ReadChunk --> Transform["Transform chunk with frozen encoder"]
Transform --> MapPositions["Map chunk rows to train/test positions"]
MapPositions --> WriteMatrix["Write encoded rows into memmap"]
WriteMatrix --> NextChunk{"More chunks?"}
NextChunk --> |Yes| ReadChunk
NextChunk --> |No| Flush["Flush and close arrays"]
Flush --> Cleanup["Delete temporary files if needed"]
```

**Diagram sources**
- [train_rf.py:165-183](file://models/mqtt_rf_source/train_rf.py#L165-L183)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)

**Section sources**
- [train_rf.py:165-183](file://models/mqtt_rf_source/train_rf.py#L165-L183)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)

### Model Serialization and Frozen Pipeline
Final artifacts include:

- `random_forest.joblib`: trained Random Forest model.
- `preprocessing.joblib`: frozen category encoder and preprocessing metadata.
- `frozen_pipeline.joblib`: scikit-learn `Pipeline` combining preprocessing and model for inference.
- `classification_report.json` and `confusion_matrix.csv`: evaluation outputs.
- `metrics.json`: summary metrics including accuracy, macro F1, balanced accuracy, and timing.

```mermaid
flowchart TD
Train(["Training Complete"]) --> SaveModel["Save random_forest.joblib"]
Train --> SaveEncoder["Save preprocessing.joblib"]
Train --> SavePipeline["Save frozen_pipeline.joblib"]
Train --> SaveReports["Save classification report and confusion matrix"]
Train --> SaveMetrics["Save metrics.json"]
```

**Diagram sources**
- [train_rf.py:244-257](file://models/mqtt_rf_source/train_rf.py#L244-L257)
- [train_rf_class_weighted.py:408-416](file://experiments/train_rf_class_weighted.py#L408-L416)

**Section sources**
- [train_rf.py:244-257](file://models/mqtt_rf_source/train_rf.py#L244-L257)
- [train_rf_class_weighted.py:408-416](file://experiments/train_rf_class_weighted.py#L408-L416)

## Dependency Analysis
The primary dependencies are:

- `numpy` and `pandas` for numerical operations and CSV handling.
- `scikit-learn` for Random Forest, metrics, pipeline, and utilities.
- `joblib` for model and preprocessing serialization.
- Optional `matplotlib` for baseline plots.

```mermaid
graph LR
Numpy["numpy"]
Pandas["pandas"]
Sklearn["scikit-learn"]
Joblib["joblib"]
Matplotlib["matplotlib"]
Preprocessing["preprocessing.py"] --> Numpy
Preprocessing --> Pandas
Preprocessing --> Sklearn
Baseline["train_rf.py"] --> Numpy
Baseline --> Pandas
Baseline --> Sklearn
Baseline --> Joblib
Baseline --> Matplotlib
Experiment["train_rf_class_weighted.py"] --> Numpy
Experiment --> Pandas
Experiment --> Sklearn
Experiment --> Joblib
```

**Diagram sources**
- [preprocessing.py:2-4](file://models/mqtt_rf_source/preprocessing.py#L2-L4)
- [train_rf.py:17-31](file://models/mqtt_rf_source/train_rf.py#L17-L31)
- [train_rf_class_weighted.py:23-33](file://experiments/train_rf_class_weighted.py#L23-L33)

**Section sources**
- [preprocessing.py:2-4](file://models/mqtt_rf_source/preprocessing.py#L2-L4)
- [train_rf.py:17-31](file://models/mqtt_rf_source/train_rf.py#L17-L31)
- [train_rf_class_weighted.py:23-33](file://experiments/train_rf_class_weighted.py#L23-L33)

## Performance Considerations
Key performance characteristics and optimization opportunities:

- **Memory pressure**: The dataset contains over 12 million rows. Using memory-mapped arrays reduces peak RAM during encoding, but Random Forest fitting still requires substantial RAM for the training subset and tree structures.
- **CPU utilization**: Random Forest training is CPU-bound. Increasing `n_jobs` can parallelize tree construction when hardware permits.
- **I/O efficiency**: Reading CSVs in chunks and writing encoded data to disk avoids repeated parsing overhead.
- **Feature representation**: Categorical encoding preserves protocol semantics without scaling; this avoids unnecessary transformations but may limit linear-model-style normalization benefits.
- **Class imbalance**: The baseline uses no class weighting, leading to high accuracy but lower macro F1 and balanced accuracy. Balanced class weighting improves minority-class sensitivity at the cost of potentially reducing majority-class scores.

Recommended tuning directions:

- Tune `n_estimators`, `max_depth`, `min_samples_split`, `min_samples_leaf`, and `max_features` via cross-validation.
- Explore `class_weight="balanced_subsample"` or custom weight dictionaries if specific attack classes require stronger emphasis.
- Consider stratified sampling or group-aware splits if future data includes session-level or device-level grouping.
- Monitor OOB score (`oob_score=True`) for internal generalization estimates without a separate validation set.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common failures and their causes:

- **Schema mismatch**: Raw CSV headers do not contain the expected 60 columns or missing required features.
- **Hash mismatch**: Dataset files differ from the baseline manifest due to corruption, replacement, or version drift.
- **Missing split indices**: Saved `split_indices.npz` is absent or does not contain both train and test arrays.
- **Index bounds error**: Saved train/test indices fall outside the total row range or do not form an exact partition.
- **Unseen category**: New or unexpected categorical values appear during encoding because the frozen vocabulary does not include them.
- **Out-of-memory failure**: Insufficient RAM to hold the training matrix and Random Forest trees during fitting.
- **Partial artifacts**: Temporary memory-mapped files remain after interrupted runs.

Mitigation steps:

- Verify CSV headers and feature names before training.
- Re-download or restore original CSVs to match baseline hashes.
- Ensure baseline artifacts exist and are intact.
- Replace unseen categories with known codes or update the preprocessing contract carefully.
- Increase available RAM or reduce model complexity.
- Clean temporary `.tmp` files and rerun with proper exception handling.

**Section sources**
- [train_rf.py:112-150](file://models/mqtt_rf_source/train_rf.py#L112-L150)
- [train_rf.py:173-183](file://models/mqtt_rf_source/train_rf.py#L173-L183)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:257-263](file://experiments/train_rf_class_weighted.py#L257-L263)
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)

## Conclusion
The MQTTGuard Random Forest classifier is built around a strict preprocessing contract, deterministic data provenance, and memory-efficient training. The baseline establishes an unweighted Random Forest trained on 33 MQTT/TCP features across six security categories. The class-weighted experiment demonstrates how balanced class weighting interacts with the same preprocessing and split contract, producing comparable artifacts and a structured comparison against the baseline. For production MQTT traffic analysis, prioritize balanced accuracy and macro F1 over raw accuracy, maintain frozen preprocessing for reproducibility, and monitor memory and CPU resources during training.

[No sources needed since this section summarizes without analyzing specific files]