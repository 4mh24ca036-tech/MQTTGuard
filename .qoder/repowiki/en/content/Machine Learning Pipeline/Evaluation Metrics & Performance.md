# Evaluation Metrics & Performance

<cite>
**Referenced Files in This Document**
- [train_rf.py](file://models/mqtt_rf_source/train_rf.py)
- [train_rf_class_weighted.py](file://experiments/train_rf_class_weighted.py)
- [classification_report.json](file://models/rf_baseline_seed7/20261015_151127/classification_report.json)
- [confusion_matrix.csv](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv)
- [metrics.json](file://models/rf_baseline_seed7/20261015_151127/metrics.json)
- [RESULTS.md](file://models/rf_baseline_seed7/20261015_151127/RESULTS.md)
- [run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [evaluate_api.py](file://evaluate_api.py)
- [evaluation_summary.json](file://results/api_evaluation/run_20261031_095835/evaluation_summary.json)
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
This document explains how MQTT traffic classification performance is measured, interpreted, and monitored in the project. It focuses on accuracy, balanced accuracy, macro F1 score, per-class precision and recall, and confusion matrix interpretation for classes such as legitimate, DoS, flood, malformed, slowite, and bruteforce traffic. It also documents the baseline comparison methodology used to evaluate class-weighted models against an unweighted Random Forest baseline, and provides guidance for interpreting classification reports, identifying model weaknesses, and monitoring performance degradation over time.

## Project Structure
The evaluation and training pipeline is centered around:
- An unweighted Random Forest baseline trained with a fixed seed and split.
- A controlled experiment that reuses the exact baseline data and split while changing only the Random Forest class weighting.
- API-level sample evaluation that exercises the running prediction service.
- Persisted metrics, classification reports, confusion matrices, and run configuration artifacts.

```mermaid
graph TB
Baseline["Unweighted RF Baseline<br/>Seed 7, 70/30 split"] --> Reports["Classification Report<br/>Per-class Precision/Recall/F1"]
Baseline --> Confusion["Confusion Matrix<br/>Actual vs Predicted Counts"]
Baseline --> Metrics["Aggregate Metrics<br/>Accuracy, Macro F1, Balanced Accuracy"]
WeightedExp["Class-Weighted Experiment<br/>balanced class weight"] --> Comparison["Baseline Comparison<br/>Delta per Metric"]
APISample["API Sample Evaluation<br/>Small CSV Samples"] --> APIMetrics["Sample Metrics<br/>Accuracy, Macro F1, Balanced Accuracy"]
Reports --> Dashboard["Monitoring and Interpretation"]
Confusion --> Dashboard
Metrics --> Dashboard
Comparison --> Dashboard
APIMetrics --> Dashboard
```

**Diagram sources**
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)

**Section sources**
- [train_rf.py:105-288](file://models/mqtt_rf_source/train_rf.py#L105-L288)
- [train_rf_class_weighted.py:266-486](file://experiments/train_rf_class_weighted.py#L266-L486)
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)

## Core Components
- Unweighted baseline training and evaluation produce aggregate metrics, per-class metrics, and a confusion matrix. The baseline uses a fixed random state, a 70/30 split, and no class balancing or scaling.
- The class-weighted experiment enforces strict preflight checks to ensure identical source files, feature contracts, label ordering, and split indices before training with `class_weight="balanced"`.
- API evaluation samples small subsets from each dataset, sends them to the running prediction endpoint, and computes per-class metrics, including macro F1 and balanced accuracy.

Key outputs:
- `classification_report.json` and `classification_report.csv`: per-class precision, recall, F1, and support.
- `confusion_matrix.csv`: actual-to-predicted counts across all classes.
- `metrics.json`: accuracy, weighted F1, macro F1, balanced accuracy, timing, and differences from published targets.
- `run_config.json`: training configuration, including RF parameters and dataset split metadata.
- `label_mapping.json`: mapping between class names and integer labels.

**Section sources**
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)
- [confusion_matrix.csv:1-8](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L8)
- [metrics.json:1-23](file://models/rf_baseline_seed7/20261015_151127/metrics.json#L1-L23)
- [run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

## Architecture Overview
The system evaluates MQTT traffic classification through three complementary paths:

1. Baseline evaluation path:
   - Loads raw CSVs, applies preprocessing, shuffles with a fixed seed, splits into train/test, trains an unweighted Random Forest, and computes metrics and confusion matrix.
2. Class-weighted comparison path:
   - Validates baseline inputs and split, encodes features using the saved preprocessing contract, trains a Random Forest with `class_weight="balanced"`, and compares per-class and aggregate metrics against the baseline.
3. API evaluation path:
   - Samples rows from each dataset, calls the running `/predict` endpoint, aggregates predictions, and computes sample-level metrics and a confusion matrix including an error category.

```mermaid
sequenceDiagram
participant Data as "CSV Datasets"
participant Baseline as "Baseline Training Script"
participant Model as "Random Forest Classifier"
participant Eval as "Metrics Evaluator"
participant Output as "Reports and Artifacts"
Data->>Baseline : Load features and labels
Baseline->>Model : Fit(train_features, train_labels)
Model-->>Baseline : Trained model
Baseline->>Eval : Predict(test_features)
Eval->>Output : Write classification report, confusion matrix, metrics
```

**Diagram sources**
- [train_rf.py:137-241](file://models/mqtt_rf_source/train_rf.py#L137-L241)

## Detailed Component Analysis

### Key Metrics and Their Meaning
- Accuracy: Fraction of correct predictions across all classes. In highly imbalanced MQTT datasets, accuracy can be misleading because the majority class dominates.
- Balanced Accuracy: Mean of recall per class; it treats each class equally regardless of support. It is more informative than accuracy when minority attack classes matter.
- Macro F1 Score: Average of per-class F1 scores; it emphasizes minority classes equally and penalizes poor detection of rare attacks.
- Per-Class Precision, Recall, and F1:
  - Precision measures correctness among predicted positives for a class.
  - Recall measures coverage of actual positives for a class.
  - F1 balances precision and recall.
- Support: Number of true instances per class; essential context for interpreting per-class metrics.

Relevance to MQTT security:
- Legitimate traffic has very high support; high accuracy alone does not guarantee good attack detection.
- Flood, malformed, slowite, and bruteforce are typically minority classes; their recall and F1 are critical for security operations.
- Balanced accuracy and macro F1 help detect whether the model is biased toward the legitimate class at the expense of attacks.

**Section sources**
- [metrics.json:1-23](file://models/rf_baseline_seed7/20261015_151127/metrics.json#L1-L23)
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)

### Confusion Matrix Interpretation for MQTT Traffic
The confusion matrix shows how often actual classes are misclassified as other classes. For example:
- High diagonal values indicate correct classification.
- Off-diagonal values reveal specific misclassification patterns, such as DoS being confused with legitimate traffic or malformed packets being mistaken for other attack types.
- Row-normalized views emphasize recall per class, helping identify which attacks are frequently missed.

Security implications:
- Misclassifying DoS or flood as legitimate can allow attacks to proceed undetected.
- Misclassifying malformed or slowite as legitimate may reduce visibility into probing or resource exhaustion attempts.
- Monitoring off-diagonal hotspots guides targeted feature engineering and threshold tuning.

```mermaid
flowchart TD
Start(["Open Confusion Matrix"]) --> Diagonal["Inspect Diagonal Values<br/>High values mean correct classification"]
Diagonal --> OffDiagonal["Inspect Off-Diagonal Values<br/>Identify frequent misclassifications"]
OffDiagonal --> SecurityImpact{"Are Attack Classes Misclassified<br/>as Legitimate?"}
SecurityImpact --> |Yes| Alert["Flag potential security risk<br/>Prioritize recall improvement"]
SecurityImpact --> |No| Continue["Monitor trends over time"]
Alert --> Action["Investigate features and thresholds"]
Continue --> Monitor["Track changes in confusion matrix"]
```

**Diagram sources**
- [confusion_matrix.csv:1-8](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L8)

**Section sources**
- [confusion_matrix.csv:1-8](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L8)

### Baseline Comparison Methodology
The baseline is an unweighted Random Forest trained with:
- Seed 7 mixing and splitting.
- 70/30 train/test split.
- No balancing, scaling, or feature selection.
- Fixed RF hyperparameters recorded in `run_config.json`.

The class-weighted experiment:
- Verifies baseline preprocessing contract, label order, source manifest, and exact split indices.
- Refuses to run if the baseline was already weighted or if inputs differ.
- Encodes features using the saved preprocessing artifacts and writes disk-backed arrays to manage memory.
- Trains with `class_weight="balanced"` and computes accuracy, macro F1, and balanced accuracy.
- Produces a baseline comparison JSON showing per-class precision/recall/F1 deltas and aggregate metric deltas.

```mermaid
flowchart TD
Preflight["Preflight Checks<br/>Manifest, Features, Split, Preprocessing"] --> Encode["Encode Features<br/>Using Saved Preprocessing"]
Encode --> Train["Train RF with class_weight='balanced'"]
Train --> Evaluate["Compute Metrics<br/>Accuracy, Macro F1, Balanced Accuracy"]
Evaluate --> Compare["Compare Against Baseline<br/>Per-class and Aggregate Deltas"]
Compare --> Output["Write Comparison Artifacts"]
```

**Diagram sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [train_rf_class_weighted.py:304-455](file://experiments/train_rf_class_weighted.py#L304-L455)

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [train_rf_class_weighted.py:304-455](file://experiments/train_rf_class_weighted.py#L304-L455)
- [run_config.json:40-60](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L40-L60)

### Interpreting Classification Reports
A classification report includes:
- Per-class precision, recall, F1, and support.
- Macro average and weighted average summaries.
- Overall accuracy.

Guidance:
- Use support to contextualize per-class metrics; low support means estimates are less stable.
- Prefer macro F1 and balanced accuracy when evaluating security-critical minority classes.
- Watch for high precision but low recall on attack classes; this indicates missed detections.
- Track changes over time to detect performance drift.

Example interpretation anchors:
- Legitimate class typically has near-perfect precision and recall due to high support.
- Flood, malformed, slowite, and bruteforce require focused attention on recall and F1.

**Section sources**
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)
- [RESULTS.md:1-35](file://models/rf_baseline_seed7/20261015_151127/RESULTS.md#L1-L35)

### Identifying Model Weaknesses
Common weaknesses in MQTT classification include:
- Low recall for flood or malformed traffic, indicating missed attacks.
- Moderate F1 for slowite or bruteforce, suggesting inconsistent detection.
- Confusion between DoS and legitimate traffic, risking false negatives under load.

Remediation strategies:
- Investigate feature representation for affected classes.
- Adjust thresholds or consider cost-sensitive learning beyond class weighting.
- Augment training data for minority classes if permissible by policy.
- Monitor confusion matrix shifts over time.

**Section sources**
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)
- [confusion_matrix.csv:1-8](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L8)

### Monitoring Performance Degradation Over Time
Recommended monitoring practices:
- Track accuracy, macro F1, and balanced accuracy across runs.
- Maintain per-class precision/recall/F1 and support to detect class-specific drift.
- Store confusion matrices to visualize shifting misclassification patterns.
- Compare new runs against the baseline using the same split and preprocessing contract.
- Alert when macro F1 or balanced accuracy drops below thresholds, especially for attack classes.

Operational checkpoints:
- Validate input schema and feature list before evaluation.
- Ensure API errors and invalid records are tracked separately from model performance.
- Preserve run metadata (versions, platform, RF parameters) for reproducibility.

**Section sources**
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)
- [evaluation_summary.json:1-25](file://results/api_evaluation/run_20261031_095835/evaluation_summary.json#L1-L25)

### Trade-offs Between Metrics and MQTT Security Use Cases
- Accuracy vs. Balanced Accuracy:
  - Accuracy favors the majority class; balanced accuracy is better for detecting minority attacks.
- Weighted F1 vs. Macro F1:
  - Weighted F1 reflects overall performance dominated by large classes; macro F1 highlights minority class performance.
- Precision vs. Recall:
  - High precision reduces false alarms but may miss attacks; high recall improves detection but increases false positives.
- Security priority:
  - For MQTT security, prioritize recall and F1 for attack classes, and monitor balanced accuracy and macro F1 to avoid hidden degradation.

**Section sources**
- [metrics.json:1-23](file://models/rf_baseline_seed7/20261015_151127/metrics.json#L1-L23)
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)

## Dependency Analysis
The evaluation components depend on:
- Scikit-learn metrics functions for accuracy, balanced accuracy, macro F1, classification report, and confusion matrix.
- Pandas and NumPy for data handling and array operations.
- Joblib for saving and loading models and preprocessing artifacts.
- Reproducible configuration via `run_config.json`, `label_mapping.json`, and dataset manifests.

```mermaid
graph LR
TrainRF["train_rf.py"] --> Sklearn["sklearn.metrics"]
TrainRF --> Pandas["pandas"]
TrainRF --> Numpy["numpy"]
TrainRF --> Joblib["joblib"]
WeightedExp["train_rf_class_weighted.py"] --> Sklearn
WeightedExp --> Pandas
WeightedExp --> Numpy
WeightedExp --> Joblib
APIEval["evaluate_api.py"] --> Pandas
APIEval --> HTTP["urllib.request"]
```

**Diagram sources**
- [train_rf.py:17-31](file://models/mqtt_rf_source/train_rf.py#L17-L31)
- [train_rf_class_weighted.py:23-33](file://experiments/train_rf_class_weighted.py#L23-L33)
- [evaluate_api.py:1-16](file://evaluate_api.py#L1-L16)

**Section sources**
- [train_rf.py:17-31](file://models/mqtt_rf_source/train_rf.py#L17-L31)
- [train_rf_class_weighted.py:23-33](file://experiments/train_rf_class_weighted.py#L23-L33)
- [evaluate_api.py:1-16](file://evaluate_api.py#L1-L16)

## Performance Considerations
- Memory management:
  - The class-weighted experiment uses disk-backed arrays to handle large encoded feature matrices.
  - Random Forest fitting requires additional RAM beyond the encoded matrix.
- Timing:
  - Training and inference times are recorded separately from data preparation and I/O.
- Hardware variability:
  - Timing comparisons should account for hardware differences; focus on relative changes and robust metrics like macro F1 and balanced accuracy.

**Section sources**
- [train_rf_class_weighted.py:281-291](file://experiments/train_rf_class_weighted.py#L281-L291)
- [train_rf.py:220-235](file://models/mqtt_rf_source/train_rf.py#L220-L235)

## Troubleshooting Guide
Common issues and resolutions:
- Missing or mismatched dataset files:
  - The class-weighted experiment validates file hashes and row counts; missing files block training.
- Feature contract mismatch:
  - The number and order of features must match the baseline preprocessing contract.
- Label mapping mismatch:
  - Class order must align with the baseline label mapping.
- Invalid API responses:
  - API evaluation treats invalid predictions and API errors distinctly; check status fields and error messages.
- Small sample limitations:
  - API evaluation uses small samples and explicitly warns that results do not prove real-world detection capability.

Operational tips:
- Verify `features.json` contains exactly 33 unique feature names.
- Ensure the running API returns valid predictions within the expected label set.
- Inspect `evaluation_summary.json` for sampled counts, success rates, and error breakdowns.

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [evaluate_api.py:54-103](file://evaluate_api.py#L54-L103)
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)
- [evaluation_summary.json:1-25](file://results/api_evaluation/run_20261031_095835/evaluation_summary.json#L1-L25)

## Conclusion
For MQTT traffic classification, rely on balanced accuracy and macro F1 alongside per-class precision and recall to avoid being misled by high accuracy on the dominant legitimate class. Use the confusion matrix to pinpoint misclassification patterns and guide remediation. The baseline comparison methodology ensures fair evaluation by reusing exact inputs and splits while varying only the class weighting. Continuous monitoring of these metrics, along with confusion matrix trends and API evaluation health, helps detect performance degradation and maintain strong security posture over time.