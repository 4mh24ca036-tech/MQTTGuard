# Random Forest Configuration

<cite>
**Referenced Files in This Document**
- [model.py](file://backend/model.py)
- [train_rf.py](file://models/rf_baseline_seed7/20261015_151127/train_rf.py)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [class_supports.json](file://models/rf_baseline_seed7/20261015_151127/class_supports.json)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [train_rf_class_weighted.py](file://experiments/train_rf_class_weighted.py)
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
This document explains the Random Forest classifier configuration used for MQTT traffic classification and provides guidance for hyperparameter tuning, especially around class weighting to handle severe dataset imbalance. The project trains a baseline unweighted Random Forest on six MQTT traffic categories: Legitimate, Slowite, DoS, Malformed, Flood, and Bruteforce. It also includes a controlled experiment that compares this baseline with a model trained using the `balanced` class-weighting strategy.

The documentation covers:
- How the model is initialized and validated against saved baseline metadata.
- How the `balanced` class weight addresses class imbalance across the six categories.
- How weighted and unweighted models are compared under an identical data split and preprocessing contract.
- Memory-efficient encoding for large datasets.
- Security implications of each attack category and how model configuration affects detection behavior.

## Project Structure
The Random Forest workflow spans three main areas:
- Baseline training and artifact generation under `models/rf_baseline_seed7/20261015_151127`.
- Experimentation under `experiments/train_rf_class_weighted.py`.
- Runtime model loading and prediction under `backend/model.py`.

```mermaid
graph TB
Data["Raw CSV sources<br/>legitimate, slowite, dos, malformed, flood, bruteforce"] --> BaselineTrain["Baseline RF training<br/>models/rf_baseline_seed7/.../train_rf.py"]
BaselineTrain --> Artifacts["Saved artifacts<br/>pipeline, features, labels, config"]
Artifacts --> WeightedExp["Weighted RF experiment<br/>experiments/train_rf_class_weighted.py"]
Artifacts --> BackendLoad["Backend model loader<br/>backend/model.py"]
BackendLoad --> Prediction["Runtime prediction"]
```

**Diagram sources**
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [model.py:34-70](file://backend/model.py#L34-L70)

**Section sources**
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [model.py:34-70](file://backend/model.py#L34-L70)

## Core Components
- **Baseline Random Forest**: Trained without explicit class balancing, using default scikit-learn parameters except for a fixed random seed.
- **Frozen Preprocessing**: A deterministic encoder that maps 33 MQTT/TCP features into numeric codes using a global vocabulary.
- **Weighted Experiment**: Reuses the exact baseline split and feature contract, changing only the Random Forest’s `class_weight` parameter to `"balanced"`.
- **Backend Loader**: Loads the frozen pipeline and validates incoming feature rows before calling the model.

Key responsibilities:
- Baseline training produces serialized artifacts, metrics, confusion matrices, and run configuration.
- The weighted experiment verifies baseline integrity, encodes data efficiently, trains a weighted model, and computes per-class comparisons.
- The backend loader ensures schema compatibility and returns human-readable class names.

**Section sources**
- [train_rf.py:119-247](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L119-L247)
- [preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)
- [train_rf_class_weighted.py:303-316](file://experiments/train_rf_class_weighted.py#L303-L316)
- [model.py:34-118](file://backend/model.py#L34-L118)

## Architecture Overview
The system follows a reproducible training-and-comparison architecture:

```mermaid
sequenceDiagram
participant User as "User or CI"
participant Baseline as "Baseline Training<br/>train_rf.py"
participant Preprocess as "FrozenCategoryEncoder<br/>preprocessing.py"
participant Model as "RandomForestClassifier"
participant Experiment as "Weighted Experiment<br/>train_rf_class_weighted.py"
participant Backend as "Model Loader<br/>model.py"
User->>Baseline : Run baseline training
Baseline->>Preprocess : Build global category vocabulary
Baseline->>Model : Fit RandomForestClassifier(random_state=7)
Baseline-->>User : Save pipeline, features, label mapping, config
User->>Experiment : Validate baseline + train balanced model
Experiment->>Preprocess : Transform CSV chunks into memmap arrays
Experiment->>Model : Fit RandomForestClassifier(class_weight="balanced")
Experiment-->>User : Comparison report vs baseline
User->>Backend : Load frozen_pipeline.joblib
Backend->>Model : predict(feature DataFrame)
Backend-->>User : Class name and ID
```

**Diagram sources**
- [train_rf.py:119-247](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L119-L247)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [train_rf_class_weighted.py:303-416](file://experiments/train_rf_class_weighted.py#L303-L416)
- [model.py:34-118](file://backend/model.py#L34-L118)

## Detailed Component Analysis

### Baseline Random Forest Initialization and Validation
The baseline script initializes a Random Forest with a fixed seed and no explicit class weighting. It then:
- Validates input CSV headers against the expected 33-feature contract.
- Reads retained columns, fills missing values with zero, and converts features to categorical codes.
- Builds a global category vocabulary across all raw records before splitting.
- Shuffles and splits data into 70% training and 30% test sets.
- Trains the model, evaluates it, and saves both the standalone model and a frozen pipeline.

```mermaid
flowchart TD
Start(["Start baseline training"]) --> ParseArgs["Parse arguments and detect data root"]
ParseArgs --> ValidateHeaders["Validate CSV headers and feature count"]
ValidateHeaders --> InitModel["Initialize RandomForestClassifier(random_state=7)"]
InitModel --> ReadData["Read CSVs with usecols and low_memory=False"]
ReadData --> FillNA["Fill NaN with 0"]
FillNA --> CategoryEncode["Convert features to categorical codes"]
CategoryEncode --> GlobalVocab["Build global category vocabulary"]
GlobalVocab --> ShuffleSplit["Shuffle and split 70/30"]
ShuffleSplit --> TrainRF["Fit RandomForestClassifier"]
TrainRF --> Evaluate["Compute accuracy, F1, balanced accuracy, confusion matrix"]
Evaluate --> SaveArtifacts["Save pipeline, metrics, reports, config"]
SaveArtifacts --> End(["Baseline complete"])
```

**Diagram sources**
- [train_rf.py:105-247](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L247)

**Section sources**
- [train_rf.py:105-247](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L247)
- [run_config.json:40-59](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L59)

### Class Weighting Strategy Using `balanced`
The weighted experiment changes only one model parameter: `class_weight` is set to `"balanced"`. This tells scikit-learn to compute class weights inversely proportional to class frequencies, which helps mitigate bias toward the majority class (Legitimate).

Important constraints:
- The experiment refuses to run unless the baseline is confirmed unweighted (`class_weight` is null in the recorded configuration).
- It reuses the exact baseline split indices, ensuring a fair comparison.
- It reads source CSVs in chunked batches and writes encoded features to disk-backed memory-mapped arrays.

```mermaid
flowchart TD
Preflight["Preflight: verify baseline config, split, manifest, hashes"] --> CheckUnweighted{"Baseline class_weight is null?"}
CheckUnweighted --> |No| Abort["Abort: baseline must be unweighted"]
CheckUnweighted --> |Yes| EncodeChunks["Encode CSV chunks into memmap arrays"]
EncodeChunks --> SetBalanced["Set RandomForest class_weight='balanced'"]
SetBalanced --> TrainWeighted["Train weighted Random Forest"]
TrainWeighted --> Compare["Compare metrics vs baseline"]
Compare --> Output["Write comparison report and artifacts"]
```

**Diagram sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:303-316](file://experiments/train_rf_class_weighted.py#L303-L316)
- [train_rf_class_weighted.py:374-416](file://experiments/train_rf_class_weighted.py#L374-L416)

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:303-316](file://experiments/train_rf_class_weighted.py#L303-L316)
- [run_config.json:40-59](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L59)

### Dataset Imbalance Across Six Categories
The dataset is heavily dominated by legitimate traffic, with much smaller counts for attack categories. This imbalance is central to why class weighting matters.

| Category | Total Records | Training Records | Test Records |
|---|---:|---:|---:|
| Bruteforce | 14,501 | 10,159 | 4,342 |
| DoS | 130,223 | 91,239 | 38,984 |
| Flood | 613 | 432 | 181 |
| Legitimate | 11,915,716 | 8,340,808 | 3,574,908 |
| Malformed | 10,924 | 7,719 | 3,205 |
| Slowite | 9,202 | 6,468 | 2,734 |

These counts come from the baseline’s class support manifest and confirm that Legitimate is the overwhelming majority class.

**Section sources**
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)

### Model Initialization and Parameter Validation
The baseline initialization uses:
- `random_state=7`
- Default criterion (`gini`)
- Default tree depth and leaf settings
- `max_features="sqrt"`
- `n_estimators=100`
- No class weighting

The weighted experiment copies these parameters and overrides only `class_weight` to `"balanced"`. Before training, it validates:
- Feature list length and identity.
- Label mapping order matches baseline classes.
- Source concatenation order matches preprocessing.
- Baseline `rf_parameters.class_weight` is null.
- Exact split indices exist and partition the full dataset.
- Source CSV identities match the baseline manifest.

```mermaid
classDiagram
class BaselineConfig {
+seed : int
+test_size : float
+feature_count : int
+n_all : int
+n_train : int
+n_test : int
+rf_parameters : dict
}
class WeightedExperiment {
+preflight()
+encode_source_chunks()
+main()
}
class FrozenCategoryEncoder {
+categories : dict
+fit(X, y)
+transform(X)
}
class RandomForestClassifier {
+random_state : int
+criterion : str
+max_features : str
+n_estimators : int
+class_weight : any
+fit(X, y)
+predict(X)
}
WeightedExperiment --> BaselineConfig : "reads run_config.json"
WeightedExperiment --> FrozenCategoryEncoder : "uses preprocessing"
WeightedExperiment --> RandomForestClassifier : "sets class_weight='balanced'"
```

**Diagram sources**
- [run_config.json:40-59](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L59)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

**Section sources**
- [run_config.json:40-59](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L59)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)

### Comparison Methodology Between Weighted and Unweighted Models
The comparison is intentionally narrow and controlled:
- Same 33 features.
- Same class order and label mapping.
- Same source files and baseline split indices.
- Same preprocessing vocabulary and encoder.
- Only `class_weight` differs: null in baseline, `"balanced"` in the experiment.

The experiment computes:
- Per-class precision, recall, and F1-score differences.
- Macro F1 difference.
- Accuracy difference.
- Balanced accuracy difference.

```mermaid
flowchart TD
LoadBaseline["Load baseline classification report and metrics"] --> LoadWeighted["Load weighted classification report and metrics"]
LoadWeighted --> ComputeDelta["Compute per-class and aggregate deltas"]
ComputeDelta --> WriteComparison["Write baseline_comparison.json"]
```

**Diagram sources**
- [train_rf_class_weighted.py:418-455](file://experiments/train_rf_class_weighted.py#L418-L455)

**Section sources**
- [train_rf_class_weighted.py:418-455](file://experiments/train_rf_class_weighted.py#L418-L455)

### Security Implications of Each Attack Category
Each category represents a distinct threat vector against MQTT-based systems:

| Category | Security Meaning | Detection Priority |
|---|---|---|
| Legitimate | Normal MQTT client/server traffic | High volume; often dominates accuracy but should not mask minority-class misses |
| Slowite | Slowloris-style resource exhaustion targeting MQTT connections | Important for availability protection |
| DoS | Denial-of-service patterns in MQTT payloads or control frames | Critical for service stability |
| Malformed | Invalid or malformed MQTT packets that may probe parsers or trigger crashes | Important for robustness and fuzzing defense |
| Flood | High-rate flooding attacks | Critical for throughput and resource limits |
| Bruteforce | Credential-guessing or authentication abuse | Critical for access control and account security |

Because Legitimate traffic vastly outnumbers attack traffic, an unweighted model can achieve high overall accuracy while performing poorly on rare or subtle attack types. The `balanced` weighting encourages the model to pay more attention to minority classes, typically improving recall for attacks like Flood, Malformed, Slowite, and Bruteforce at the possible cost of some Legitimate precision.

**Section sources**
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)
- [preprocessing.py:19-24](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L19-L24)

### Hyperparameter Optimization Techniques
Recommended techniques for further tuning the Random Forest in this context:

- **Class weighting ablation**: Compare `None`, `"balanced"`, and manually specified `class_weight={class_id: weight}` tuned per class.
- **Tree complexity controls**: Tune `max_depth`, `min_samples_leaf`, `min_samples_split`, and `min_impurity_decrease` to reduce overfitting on Legitimate traffic.
- **Ensemble size**: Tune `n_estimators` with early stopping or out-of-bag scoring if enabled.
- **Feature sampling**: Tune `max_features` between `"sqrt"`, `"log2"`, or a fixed integer to balance variance and interpretability.
- **Regularization via CCP alpha**: Use `ccp_alpha` for cost-complexity pruning when supported by your scikit-learn version.
- **Cross-validation**: Use stratified cross-validation per class to stabilize estimates for minority classes.
- **Threshold tuning**: For deployment, consider adjusting decision thresholds per class based on operational risk (e.g., higher recall for DoS/Flood).
- **Reproducibility**: Fix seeds for data mixing, splitting, and model fitting; record dependency versions.

**Section sources**
- [run_config.json:40-59](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L59)
- [train_rf_class_weighted.py:303-316](file://experiments/train_rf_class_weighted.py#L303-L316)

### Memory Management for Large Datasets
The codebase uses several strategies to handle millions of records:

- **Column selection**: Only the 33 required features are read from CSVs.
- **Categorical encoding**: Features are converted to categorical codes to reduce memory footprint during intermediate processing.
- **Memory-mapped arrays**: Encoded training and test matrices are written to disk-backed `np.memmap` arrays.
- **Chunked reading**: The weighted experiment reads CSVs in batches of 100,000 rows.
- **Explicit garbage collection**: `gc.collect()` is called after releasing large objects.
- **Staging directory cleanup**: Temporary files are removed after successful completion.

```mermaid
flowchart TD
ReadCSV["Read CSV in chunks"] --> SelectCols["Select 33 features"]
SelectCols --> FillNA["Fill NaN with 0"]
FillNA --> Encode["Encode with FrozenCategoryEncoder"]
Encode --> MemmapTrain["Write to train_features.tmp memmap"]
Encode --> MemmapTest["Write to test_features.tmp memmap"]
MemmapTrain --> GC["Garbage collect intermediates"]
MemmapTest --> GC
GC --> TrainRF["Fit Random Forest on memmap arrays"]
```

**Diagram sources**
- [train_rf.py:146-183](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L183)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)

**Section sources**
- [train_rf.py:146-183](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L183)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)

### Performance Trade-offs
- **Accuracy vs fairness**: Unweighted models may show very high accuracy due to Legitimate dominance, but macro F1 and balanced accuracy reveal weaker minority-class performance.
- **Recall vs precision**: Increasing recall for attack classes through class weighting may reduce precision for Legitimate traffic.
- **Training time**: Larger ensembles, deeper trees, and more estimators increase training time.
- **Inference latency**: More trees and deeper structures increase prediction time and memory usage.
- **Memory pressure**: Even with memmaps, Random Forest fitting requires substantial RAM for tree construction and runtime workspaces.

**Section sources**
- [train_rf.py:217-238](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L217-L238)
- [train_rf_class_weighted.py:282-291](file://experiments/train_rf_class_weighted.py#L282-L291)

## Dependency Analysis
The Random Forest configuration depends on:
- scikit-learn for model training and evaluation.
- pandas for CSV handling and categorical encoding.
- numpy for numeric arrays and memory-mapped storage.
- joblib for serialization of models and pipelines.
- The frozen preprocessing module for deterministic feature encoding.

```mermaid
graph LR
sklearn["scikit-learn"] --> RF["RandomForestClassifier"]
pandas["pandas"] --> Encoder["FrozenCategoryEncoder"]
numpy["numpy"] --> Memmap["memmap arrays"]
joblib["joblib"] --> Pipeline["frozen_pipeline.joblib"]
Encoder --> RF
Memmap --> RF
```

**Diagram sources**
- [train_rf.py:17-31](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L17-L31)
- [train_rf_class_weighted.py:23-33](file://experiments/train_rf_class_weighted.py#L23-L33)
- [preprocessing.py:1-4](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L4)

**Section sources**
- [train_rf.py:17-31](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L17-L31)
- [train_rf_class_weighted.py:23-33](file://experiments/train_rf_class_weighted.py#L23-L33)
- [preprocessing.py:1-4](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L4)

## Performance Considerations
- Prefer stratified validation when tuning hyperparameters to preserve class distribution.
- Monitor macro F1 and balanced accuracy alongside accuracy to avoid misleading improvements driven by the majority class.
- Use class-specific thresholds in production if false negatives for critical attacks are more costly than false positives.
- Limit tree depth or increase minimum samples per leaf if Legitimate overfitting is observed.
- Profile memory usage during training; consider reducing `n_estimators` or enabling parallelism carefully depending on available CPU cores.
- Keep preprocessing deterministic; any change to feature order, vocabulary scope, or missing-value handling breaks compatibility with the saved pipeline.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

- **Missing or changed source CSVs**: The weighted experiment requires exact baseline file identities. If hashes or row counts differ, training is blocked.
- **Mismatched feature list**: The saved feature contract must have exactly 33 features in the expected order.
- **Label mapping mismatch**: The class order must match the baseline preprocessing contract.
- **Unseen categories**: The frozen encoder raises on unseen categorical values; ensure preprocessing matches training-time behavior.
- **Non-finite feature values**: The backend loader rejects non-finite floats and invalid types.
- **Missing required features**: The backend loader checks that all expected feature names are present in the input.

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)
- [model.py:81-118](file://backend/model.py#L81-L118)

## Conclusion
The baseline Random Forest provides a strong reference point for MQTT traffic classification but is sensitive to class imbalance because Legitimate traffic dominates the dataset. The controlled weighted experiment demonstrates how setting `class_weight="balanced"` changes model behavior under an identical data and preprocessing contract. For production MQTTGuard deployments, the recommended approach is to:
- Treat accuracy as insufficient.
- Optimize for macro F1 and balanced accuracy.
- Use class weighting or custom class costs to improve detection of minority attack categories.
- Validate every configuration change against the same baseline split and feature contract.
- Monitor per-class precision, recall, and confusion matrices to understand trade-offs between Legitimate traffic and attack detection.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Baseline Random Forest Parameters
The baseline Random Forest uses the following key parameters:

| Parameter | Baseline Value | Tuning Guidance |
|---|---|---|
| `random_state` | 7 | Keep fixed for reproducibility |
| `criterion` | gini | Can compare with entropy |
| `max_features` | sqrt | Tune for variance-control trade-off |
| `n_estimators` | 100 | Increase cautiously; monitor training time |
| `class_weight` | null | Change to balanced or custom weights |
| `max_depth` | null | Constrain to reduce overfitting |
| `min_samples_leaf` | 1 | Increase to smooth predictions |
| `min_samples_split` | 2 | Increase to reduce sensitivity to noise |

**Section sources**
- [run_config.json:40-59](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L59)

### MQTT Feature Contract
The model expects exactly 33 named features covering TCP and MQTT packet fields. These include flags, lengths, protocol identifiers, QoS values, message identifiers, and will-topic related fields. Any deviation breaks the frozen preprocessing contract.

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)