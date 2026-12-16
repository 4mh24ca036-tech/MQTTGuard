# Machine Learning Pipeline

<cite>
**Referenced Files in This Document**
- [train_rf_class_weighted.py](file://experiments/train_rf_class_weighted.py)
- [train_rf.py](file://models/mqtt_rf_source/train_rf.py)
- [preprocessing.py](file://models/mqtt_rf_source/preprocessing.py)
- [feature_extractor.py](file://src/feature_extractor.py)
- [model.py](file://backend/model.py)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [metrics.json](file://models/rf_baseline_seed7/20261015_151127/metrics.json)
- [classification_report.json](file://models/rf_baseline_seed7/20261015_151127/classification_report.json)
- [run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [class_supports.json](file://models/rf_baseline_seed7/20261015_151127/class_supports.json)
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
10. [Appendices](#appendices)

## Introduction
This document explains MQTTGuard’s machine learning pipeline for classifying MQTT traffic into six security categories using a Random Forest classifier. It covers the baseline training process, the class-weighted experiment that addresses dataset imbalance, feature engineering, preprocessing transformations, model artifacts, evaluation metrics, and integration with the feature extraction system. It also provides guidance for retraining, monitoring performance, and diagnosing classification accuracy issues.

The pipeline is built around:
- A fixed set of 33 TCP/MQTT features extracted from packet captures.
- A frozen categorical encoder that maps raw feature values to stable integer codes.
- A scikit-learn Random Forest classifier trained on a large, highly imbalanced MQTT dataset.
- Serialized artifacts including a frozen pipeline, feature metadata, label mappings, and performance statistics.

## Project Structure
At a high level, the ML pipeline spans four areas:
- Feature extraction from PCAP files into CSVs with the required 33 columns.
- Training scripts that load CSVs, encode categories, split data, train Random Forest models, and persist artifacts.
- A production loader that loads the frozen pipeline and performs inference against validated feature rows.
- Experimentation code that retrains the same pipeline with balanced class weights while enforcing strict reproducibility checks.

```mermaid
graph TB
PCAP["PCAP / PCAPNG"] --> FE["Feature Extractor<br/>TShark-based CSV output"]
FE --> CSV["CSV with 33 MQTT/TCP features"]
CSV --> TRAIN["Training Scripts<br/>Baseline and Class-Weighted RF"]
TRAIN --> ARTIFACTS["Model Artifacts<br/>Pipeline, Metadata, Metrics"]
ARTIFACTS --> PROD["Backend Model Loader<br/>Inference API"]
```

**Diagram sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)
- [model.py:34-118](file://backend/model.py#L34-L118)

**Section sources**
- [feature_extractor.py:1-113](file://src/feature_extractor.py#L1-L113)
- [train_rf.py:1-288](file://models/mqtt_rf_source/train_rf.py#L1-L288)
- [train_rf_class_weighted.py:1-491](file://experiments/train_rf_class_weighted.py#L1-L491)
- [model.py:1-118](file://backend/model.py#L1-L118)

## Core Components
- **Feature extractor**: Converts PCAP/PCAPNG captures into CSVs containing exactly the 33 features expected by the model. It validates TShark availability, builds field extraction commands, parses tabular output, and enforces column presence and ordering.
- **Preprocessing module**: Defines the canonical feature list, source file order, class labels, and a frozen category encoder that converts DataFrame columns into numeric codes without refitting during prediction.
- **Baseline training script**: Loads CSVs, fills missing values, constructs global category vocabularies, materializes encoded features on disk, shuffles and splits data, trains an unweighted Random Forest, and persists a frozen pipeline plus detailed run metadata.
- **Class-weighted experiment script**: Reuses the baseline preprocessing contract, verifies exact input identity and split indices, encodes data in memory-mapped arrays, trains a Random Forest with balanced class weights, computes metrics, and compares results against the baseline.
- **Backend model loader**: Loads the serialized frozen pipeline, feature list, and label mapping; validates incoming feature objects; and returns human-readable class names with integer IDs.

**Section sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [preprocessing.py:6-79](file://models/mqtt_rf_source/preprocessing.py#L6-L79)
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [model.py:34-118](file://backend/model.py#L34-L118)

## Architecture Overview
The end-to-end architecture connects network capture, feature extraction, model training, artifact serialization, and runtime inference.

```mermaid
sequenceDiagram
participant Capture as "Network Capture"
participant Extractor as "FeatureExtractor"
participant CSV as "Feature CSV"
participant Trainer as "Training Script"
participant Encoder as "FrozenCategoryEncoder"
participant RF as "RandomForestClassifier"
participant Artifacts as "Serialized Artifacts"
participant Backend as "Backend Model Loader"
Capture->>Extractor : "extract_from_pcap(pcap_path)"
Extractor->>CSV : "Write 33-column CSV"
CSV->>Trainer : "Load retained features"
Trainer->>Encoder : "global_categories() + transform()"
Trainer->>RF : "fit(X_train, y_train)"
RF-->>Artifacts : "random_forest.joblib"
Encoder-->>Artifacts : "preprocessing.joblib"
Trainer->>Artifacts : "frozen_pipeline.joblib + metadata"
Backend->>Artifacts : "Load frozen_pipeline.joblib"
Backend->>RF : "predict(feature_row)"
RF-->>Backend : "Class ID"
Backend-->>Capture : "Class name + ID"
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [preprocessing.py:28-79](file://models/mqtt_rf_source/preprocessing.py#L28-L79)
- [train_rf.py:137-257](file://models/mqtt_rf_source/train_rf.py#L137-L257)
- [model.py:34-118](file://backend/model.py#L34-L118)

## Detailed Component Analysis

### Feature Extraction System
The feature extractor uses TShark to extract the exact 33 fields required by the model. It supports optional decode-as mappings, validates TShark installation, parses TShark output into a pandas DataFrame, and ensures the resulting CSV has the correct columns and ordering.

Key responsibilities:
- Load or validate the 33-feature schema.
- Verify TShark version and execution environment.
- Build TShark commands with display filters and field selectors.
- Parse and validate output columns.
- Write deterministic CSV outputs compatible with the preprocessing pipeline.

```mermaid
flowchart TD
Start(["Start extraction"]) --> ValidateInput["Validate PCAP path and extension"]
ValidateInput --> CheckTShark["Verify TShark installed"]
CheckTShark --> BuildCmd["Build TShark command with 33 fields"]
BuildCmd --> RunTShark["Run TShark and capture stdout"]
RunTShark --> ParseOutput["Parse CSV-like output into DataFrame"]
ParseOutput --> ValidateColumns["Validate column count and names"]
ValidateColumns --> WriteCSV["Write CSV to disk"]
WriteCSV --> End(["Return ExtractionResult"])
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_extractor.py:273-380](file://src/feature_extractor.py#L273-L380)

**Section sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_extractor.py:273-380](file://src/feature_extractor.py#L273-L380)

### Preprocessing and Frozen Category Encoding
The preprocessing module defines:
- The canonical 33-feature list.
- Source file order and labels.
- Stable class ordering.
- A frozen category encoder that transforms DataFrames into numeric feature matrices using precomputed category vocabularies.

Important behavior:
- Missing features raise explicit errors.
- Unknown categories fail explicitly because the baseline does not handle unseen values.
- No scaling or feature selection is applied; only categorical encoding.

```mermaid
classDiagram
class FrozenCategoryEncoder {
+categories dict
+fit(X, y=None) FrozenCategoryEncoder
+transform(X) ndarray[float32]
}
class PreprocessingContract {
+FEATURES list[str]
+SOURCES list[tuple[str,str]]
+CLASSES list[str]
+SEED int
}
FrozenCategoryEncoder --> PreprocessingContract : "uses FEATURES and CLASSES"
```

**Diagram sources**
- [preprocessing.py:6-79](file://models/mqtt_rf_source/preprocessing.py#L6-L79)

**Section sources**
- [preprocessing.py:6-79](file://models/mqtt_rf_source/preprocessing.py#L6-L79)

### Baseline Random Forest Training
The baseline training script:
- Validates CSV headers and feature counts.
- Reads only the retained 33 features.
- Fills missing values with zero.
- Builds global category vocabularies across all sources before splitting.
- Encodes features to disk-backed arrays to reduce peak RAM usage.
- Shuffles and splits data deterministically using seed 7.
- Trains an unweighted Random Forest.
- Persists the model, frozen pipeline, confusion matrix, classification report, metrics, and run configuration.

```mermaid
flowchart TD
Start(["Baseline training start"]) --> ValidateHeaders["Validate CSV headers and feature count"]
ValidateHeaders --> LoadCSV["Read retained 33 features"]
LoadCSV --> FillNA["Fill missing values with 0"]
FillNA --> Categories["Compute global category vocabulary"]
Categories --> Encode["Encode features to memmap array"]
Encode --> Split["Shuffle and split into train/test"]
Split --> Train["Fit RandomForestClassifier"]
Train --> Evaluate["Compute confusion matrix and classification report"]
Evaluate --> Persist["Save artifacts and plots"]
Persist --> End(["Baseline complete"])
```

**Diagram sources**
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)

**Section sources**
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)

### Class-Weighted Random Forest Experiment
The class-weighted experiment script enforces strict reproducibility:
- Verifies baseline preprocessing contracts, feature lists, label mappings, source concatenation order, and split indices.
- Checks dataset manifest row counts, byte sizes, and SHA-256 hashes.
- Encodes data in memory-mapped arrays in the exact baseline split order.
- Sets Random Forest `class_weight` to balanced while keeping other parameters unchanged.
- Computes per-class precision, recall, F1, macro F1, accuracy, and balanced accuracy.
- Compares results against the baseline and writes comparison artifacts.

```mermaid
flowchart TD
Start(["Class-weighted experiment"]) --> Preflight["Preflight: verify baseline contract and inputs"]
Preflight --> EncodeChunks["Encode CSV chunks into memmap arrays"]
EncodeChunks --> SetWeights["Set RF class_weight=balanced"]
SetWeights --> Fit["Fit Random Forest"]
Fit --> Metrics["Compute metrics and reports"]
Metrics --> Compare["Compare with baseline metrics"]
Compare --> Save["Save experiment artifacts"]
Save --> End(["Experiment complete"])
```

**Diagram sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)

### Production Inference Integration
The backend model loader:
- Loads the frozen pipeline, feature list, and label mapping from the baseline artifact directory.
- Validates that the pipeline exposes a predict method.
- Validates incoming feature dictionaries for required keys, finite numeric types, and allowed value types.
- Wraps a single-row dictionary into a pandas DataFrame and calls the pipeline.
- Maps returned integer class IDs back to class names using the label mapping.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Loader as "Backend Model Loader"
participant Pipeline as "Frozen Pipeline"
participant LabelMap as "Label Mapping"
Caller->>Loader : "load_artifacts()"
Loader-->>Caller : "ModelArtifacts(pipeline, features, label_mapping)"
Caller->>Loader : "predict_class(artifacts, feature_values)"
Loader->>Loader : "Validate feature keys and types"
Loader->>Pipeline : "predict(DataFrame[row])"
Pipeline-->>Loader : "Class ID"
Loader->>LabelMap : "Resolve class name"
LabelMap-->>Loader : "Class name"
Loader-->>Caller : "(class_name, class_id)"
```

**Diagram sources**
- [model.py:34-118](file://backend/model.py#L34-L118)

**Section sources**
- [model.py:34-118](file://backend/model.py#L34-L118)

## Dependency Analysis
The pipeline components have clear dependencies:
- The feature extractor depends on TShark and produces CSVs matching the preprocessing contract.
- The preprocessing module defines the canonical feature contract consumed by both training and inference.
- The baseline and class-weighted training scripts depend on the preprocessing module and scikit-learn.
- The backend model loader depends on the serialized frozen pipeline and metadata artifacts.

```mermaid
graph LR
FE["Feature Extractor"] --> CSV["33-Column CSV"]
CSV --> PP["Preprocessing Contract"]
PP --> TR["Baseline Training"]
PP --> CW["Class-Weighted Experiment"]
TR --> ART["Model Artifacts"]
CW --> ART
ART --> BL["Backend Model Loader"]
```

**Diagram sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [preprocessing.py:6-79](file://models/mqtt_rf_source/preprocessing.py#L6-L79)
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)
- [model.py:34-118](file://backend/model.py#L34-L118)

**Section sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [preprocessing.py:6-79](file://models/mqtt_rf_source/preprocessing.py#L6-L79)
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)
- [model.py:34-118](file://backend/model.py#L34-L118)

## Performance Considerations
- Memory usage: The baseline training materializes encoded features on disk using memory-mapped arrays to reduce peak RAM. Random Forest fitting still requires substantial RAM for tree construction and runtime workspaces.
- Dataset scale: The dataset contains millions of records, with one dominant legitimate class and several minority attack classes. This imbalance drives high overall accuracy but lower macro F1 and balanced accuracy.
- Training time: The baseline training script logs training and inference durations, showing long fit times due to dataset size.
- Class weighting: The class-weighted experiment sets `class_weight="balanced"` to improve minority-class sensitivity at the potential cost of majority-class metrics.
- Disk I/O: Chunked CSV reading and memmap-backed matrices are used to manage large datasets efficiently.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Classification Accuracy Issues
Symptoms and likely causes:
- High accuracy but low macro F1 or balanced accuracy: Indicates severe class imbalance where the majority class dominates overall accuracy.
- Poor recall for minority classes such as flood, malformed, slowite, or bruteforce: Suggests the model underweights rare patterns.
- Unexpected predictions for new traffic: May indicate unseen categorical values or feature schema drift.

Recommended actions:
- Review per-class metrics in the classification report and confusion matrix.
- Use the class-weighted experiment to compare balanced vs unweighted performance.
- Inspect the label mapping and ensure predicted IDs map to expected class names.
- Validate that incoming features match the saved feature list and ordering.

**Section sources**
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)
- [metrics.json:1-23](file://models/rf_baseline_seed7/20261015_151127/metrics.json#L1-L23)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [train_rf_class_weighted.py:374-455](file://experiments/train_rf_class_weighted.py#L374-L455)

### Feature Schema Mismatches
Symptoms:
- Errors about missing features or unexpected column counts.
- Warnings about column order differences.
- Validation failures when loading features JSON.

Recommended actions:
- Ensure the feature extractor outputs exactly the 33 features in the expected order.
- Confirm that the features JSON matches the preprocessing contract.
- Avoid adding extra columns unless they are ignored by the preprocessing step.

**Section sources**
- [feature_extractor.py:98-113](file://src/feature_extractor.py#L98-L113)
- [feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)

### Unseen Categories During Prediction
Symptoms:
- Explicit errors indicating unseen categories in specific features.
- Predictions failing after deploying new traffic with novel categorical values.

Recommended actions:
- Treat unseen categories as a preprocessing failure; the baseline encoder does not handle unknown values.
- Investigate whether the traffic generation or parsing changed categorical values.
- Consider expanding the category vocabulary during controlled retraining if new categories are expected.

**Section sources**
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)

### Reproducibility and Artifact Integrity
Symptoms:
- Preflight failures due to mismatched manifests, hashes, or split indices.
- Errors when loading the frozen pipeline or metadata.

Recommended actions:
- Verify dataset manifest entries, file sizes, and SHA-256 hashes.
- Ensure split indices exist and match recorded train/test sizes.
- Confirm that the baseline preprocessing contract (features, classes, source order) is preserved.

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [model.py:34-70](file://backend/model.py#L34-L70)

## Conclusion
MQTTGuard’s ML pipeline centers on a deterministic feature contract, a frozen categorical encoder, and a Random Forest classifier trained on a large, imbalanced MQTT dataset. The baseline model achieves high overall accuracy but reveals imbalance-sensitive performance through macro F1 and balanced accuracy. The class-weighted experiment demonstrates how balancing class weights can shift per-class performance while preserving the preprocessing and artifact contracts. For production use, the backend loader provides a safe interface for validating inputs and mapping model outputs to meaningful security categories. Retraining should preserve the feature schema, category vocabulary strategy, and split methodology, and performance monitoring should focus on per-class metrics rather than overall accuracy alone.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Six Classification Categories and Security Implications
- Bruteforce: Represents brute-force authentication attempts against MQTT brokers. Low precision/recall indicates difficulty distinguishing subtle authentication attack patterns.
- DoS: Denial-of-service traffic targeting broker resources. Higher precision suggests recognizable resource exhaustion patterns.
- Flood: Message flooding attacks. Lower recall indicates limited detection coverage for flood variants.
- Legitimate: Normal MQTT traffic. Very high precision and recall reflect the dominance of normal traffic in the dataset.
- Malformed: Malformed or non-compliant MQTT packets. Moderate precision/recall suggests partial detectability of protocol violations.
- Slowite: Slow or low-rate malicious activity designed to evade detection. Moderate precision/recall indicates challenges in identifying stealthy threats.

These categories inform operational priorities: improving minority-class detection, monitoring false negatives for critical attack types, and tracking metric drift over time.

**Section sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)

### Model Artifact Format
The baseline artifact directory includes:
- `frozen_pipeline.joblib`: Scikit-learn pipeline combining the frozen category encoder and Random Forest classifier.
- `random_forest.joblib`: Serialized Random Forest model.
- `preprocessing.joblib`: Serialized preprocessing state including category vocabulary and feature metadata.
- `features.json`: Canonical list of 33 feature names.
- `label_mapping.json`: Mapping from class names to integer IDs.
- `metrics.json`: Overall accuracy, weighted F1, macro F1, balanced accuracy, timing, and paper comparisons.
- `classification_report.json`: Per-class precision, recall, F1, and support.
- `run_config.json`: Training configuration, RF parameters, versions, and caveats.
- `class_supports.json`: Class distribution across all, train, and test splits.
- `split_indices.npz`: Deterministic train/test index arrays.

Operational guidance:
- Always load the frozen pipeline for inference to ensure preprocessing consistency.
- Validate incoming feature dictionaries against `features.json`.
- Map predicted integer IDs using `label_mapping.json`.
- Monitor `metrics.json` and `classification_report.json` for drift.

**Section sources**
- [model.py:34-70](file://backend/model.py#L34-L70)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [metrics.json:1-23](file://models/rf_baseline_seed7/20261015_151127/metrics.json#L1-L23)
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)

### Model Retraining Procedures
Guidelines for controlled retraining:
- Preserve the 33-feature schema and column order.
- Maintain the same source file order and label assignments unless intentionally changing the dataset contract.
- Decide whether to retain global category vocabulary scope across all sources or restrict it to training data.
- If addressing imbalance, consider `class_weight="balanced"` and compare against the baseline using the experiment script’s comparison artifacts.
- Record dependency versions, Python/platform information, and RF parameters in run metadata.
- Validate dataset integrity using manifest row counts, byte sizes, and SHA-256 hashes.
- Persist the frozen pipeline alongside standalone model and preprocessing artifacts.

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:335-416](file://experiments/train_rf_class_weighted.py#L335-L416)
- [train_rf.py:198-257](file://models/mqtt_rf_source/train_rf.py#L198-L257)