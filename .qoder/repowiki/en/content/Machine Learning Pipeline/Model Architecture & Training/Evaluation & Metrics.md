# Evaluation & Metrics

<cite>
**Referenced Files in This Document**   
- [evaluate_api.py](file://evaluate_api.py)
- [train_rf_class_weighted.py](file://experiments/train_rf_class_weighted.py)
- [classification_report.json](file://models/rf_baseline_seed7/20261015_151127/classification_report.json)
- [metrics.json](file://models/rf_baseline_seed7/20261015_151127/metrics.json)
- [confusion_matrix.csv](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv)
- [label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [RESULTS.md](file://models/rf_baseline_seed7/20261015_151127/RESULTS.md)
- [train_rf.py](file://models/rf_baseline_seed7/20261015_151127/train_rf.py)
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
This document explains how MQTTGuard evaluates its six-class MQTT traffic classifier and how to interpret the resulting metrics. The six categories are:

| Label | Security meaning |
|---|---|
| `legitimate` | Normal, expected MQTT client or broker behavior |
| `dos` | Denial-of-service style MQTT abuse |
| `flood` | High-volume flooding patterns |
| `malformed` | Malformed or unexpected MQTT protocol structures |
| `slowite` | Slow or resource-exhausting interactions |
| `bruteforce` | Brute-force authentication or enumeration attempts |

The repository contains two complementary evaluation approaches:

- A **baseline Random Forest model** trained on the full dataset with no class weighting, producing per-class precision, recall, F1, macro averages, weighted averages, accuracy, balanced accuracy, confusion matrices, and plots.
- A **controlled class-weighted experiment** that reuses the exact baseline data split and preprocessing artifacts while changing only the Random Forest `class_weight` parameter, then compares results against the baseline.
- An **API-based sample evaluation** that samples a small number of rows from each CSV, sends them to a running prediction API, and computes accuracy, macro F1, balanced accuracy, per-class metrics, and a confusion matrix including an error category for API failures.

## Project Structure
The evaluation-related code and outputs are organized around three main areas:

```mermaid
graph TB
subgraph "Baseline Model"
B1["models/rf_baseline_seed7/20261015_151127"]
B2["classification_report.json"]
B3["metrics.json"]
B4["confusion_matrix.csv"]
B5["label_mapping.json"]
B6["RESULTS.md"]
end
subgraph "Class-Weighted Experiment"
E1["experiments/train_rf_class_weighted.py"]
E2["baseline_comparison.json"]
end
subgraph "API Sample Evaluation"
A1["evaluate_api.py"]
A2["results/api_evaluation/run_*"]
A3["predictions.csv"]
A4["confusion_matrix.csv"]
A5["classification_report.json"]
A6["evaluation_summary.json"]
end
B1 --> B2
B1 --> B3
B1 --> B4
B1 --> B5
B1 --> B6
E1 --> B1
E1 --> E2
A1 --> A2
A2 --> A3
A2 --> A4
A2 --> A5
A2 --> A6
```

**Diagram sources**
- [train_rf_class_weighted.py:36-39](file://experiments/train_rf_class_weighted.py#L36-L39)
- [evaluate_api.py:19-31](file://evaluate_api.py#L19-L31)
- [classify report JSON](file://models/rf_baseline_seed7/20261015_151127/classification_report.json)
- [metrics JSON](file://models/rf_baseline_seed7/20261015_151127/metrics.json)
- [confusion matrix CSV](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv)
- [label mapping JSON](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [RESULTS.md](file://models/rf_baseline_seed7/20261015_151127/RESULTS.md)

**Section sources**
- [evaluate_api.py:19-31](file://evaluate_api.py#L19-L31)
- [train_rf_class_weighted.py:36-39](file://experiments/train_rf_class_weighted.py#L36-L39)
- [RESULTS.md:1-35](file://models/rf_baseline_seed7/20261015_151127/RESULTS.md#L1-L35)

## Core Components
The evaluation system has four core responsibilities:

1. **Baseline metric computation:** Compute accuracy, macro F1, weighted F1, balanced accuracy, per-class precision/recall/F1, and confusion matrices for the unweighted Random Forest.
2. **Controlled class-weighted comparison:** Reuse the same data split and preprocessing, train a Random Forest with `class_weight="balanced"`, and compare it to the baseline.
3. **API sample evaluation:** Sample rows from the six CSV datasets, call the running `/predict` endpoint, and compute metrics over sampled predictions.
4. **Visualization and reporting:** Produce CSV summaries, JSON reports, text classification reports, and normalized confusion matrix plots.

**Section sources**
- [train_rf_class_weighted.py:26-33](file://experiments/train_rf_class_weighted.py#L26-L33)
- [train_rf_class_weighted.py:379-407](file://experiments/train_rf_class_weighted.py#L379-L407)
- [evaluate_api.py:79-103](file://evaluate_api.py#L79-L103)
- [evaluate_api.py:194-239](file://evaluate_api.py#L194-L239)
- [train_rf.py:63-86](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L63-L86)

## Architecture Overview
At a high level, evaluation flows through three paths:

```mermaid
flowchart TD
Start(["Evaluation Entry"]) --> Baseline["Baseline Random Forest Results<br/>No class weighting"]
Start --> ClassWeighted["Class-Weighted Experiment<br/>Random Forest with balanced weights"]
Start --> APISample["API Sample Evaluation<br/>Running /predict endpoint"]
Baseline --> BaselineMetrics["Per-class precision, recall, F1<br/>Accuracy, macro F1, weighted F1,<br/>Balanced accuracy"]
Baseline --> Confusion["Confusion Matrix<br/>Counts and normalized plots"]
Baseline --> Reports["CSV and JSON Reports"]
ClassWeighted --> Compare["Baseline Comparison<br/>Per-class changes<br/>Macro F1 change<br/>Accuracy change<br/>Balanced accuracy change"]
APISample --> Predictions["Predictions CSV"]
APISample --> APIClassReport["Classification Report JSON"]
APISample --> APICM["Confusion Matrix CSV"]
APISample --> Summary["Evaluation Summary JSON"]
Compare --> Decision["Model Deployment Decision"]
BaselineMetrics --> Decision
APISample --> Decision
```

**Diagram sources**
- [train_rf_class_weighted.py:379-455](file://experiments/train_rf_class_weighted.py#L379-L455)
- [evaluate_api.py:187-295](file://evaluate_api.py#L187-L295)
- [train_rf.py:63-86](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L63-L86)

## Detailed Component Analysis

### Metric Definitions and Calculation Logic

#### Accuracy
Accuracy is the fraction of correctly predicted records among all evaluated records.

- In the baseline evaluation, accuracy comes from scikit-learn’s `accuracy_score`.
- In the API sample evaluation, accuracy is computed as correct predictions divided by total sampled rows.

Interpretation:
- With a heavily imbalanced dataset where `legitimate` dominates, accuracy can remain very high even if minority attack classes are poorly detected.
- Therefore, accuracy should not be used alone for deployment decisions.

**Section sources**
- [train_rf_class_weighted.py:390-393](file://experiments/train_rf_class_weighted.py#L390-L393)
- [evaluate_api.py:219-220](file://evaluate_api.py#L219-L220)

#### Balanced Accuracy
Balanced accuracy is the mean recall across all classes. It treats every class equally regardless of support size.

- Baseline uses `balanced_accuracy_score`.
- API evaluation computes the average of per-class recalls.

Interpretation:
- A large gap between accuracy and balanced accuracy indicates class imbalance effects.
- For MQTT security, balanced accuracy helps reveal whether rare attacks such as `flood` or `malformed` are being missed.

**Section sources**
- [train_rf_class_weighted.py:393](file://experiments/train_rf_class_weighted.py#L393)
- [evaluate_api.py:221-224](file://evaluate_api.py#L221-L224)

#### Macro F1 Score
Macro F1 is the unweighted mean of per-class F1 scores. Each class contributes equally.

- Baseline uses `f1_score(..., average="macro")`.
- API evaluation averages the per-class F1 values.

Interpretation:
- Macro F1 is sensitive to minority-class performance.
- A lower macro F1 than weighted F1 signals that minority classes are dragging down overall quality.

**Section sources**
- [train_rf_class_weighted.py:391-392](file://experiments/train_rf_class_weighted.py#L391-L392)
- [evaluate_api.py:219](file://evaluate_api.py#L219)

#### Per-Class Precision, Recall, and F1
For each label:

| Metric | Meaning | Formula |
|---|---|---|
| Precision | Among records predicted as this class, how many were actually this class? | True Positives / (True Positives + False Positives) |
| Recall | Among actual records of this class, how many were correctly predicted? | True Positives / (True Positives + False Negatives) |
| F1 | Harmonic mean of precision and recall | 2 × Precision × Recall / (Precision + Recall) |
| Support | Number of true instances of the class | Sum of actual occurrences |

In the API evaluation script:
- True positives come from the diagonal of the confusion matrix.
- Support is the row sum for the actual class.
- Predicted count is the column sum for the predicted class.
- Precision and recall use zero-division-safe defaults.

**Section sources**
- [evaluate_api.py:199-217](file://evaluate_api.py#L199-L217)
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)

#### Six MQTT Traffic Categories
The label order and mapping are defined explicitly:

| Index | Label |
|---|---|
| 0 | bruteforce |
| 1 | dos |
| 2 | flood |
| 3 | legitimate |
| 4 | malformed |
| 5 | slowite |

This mapping is used when computing metrics and generating confusion matrices.

**Section sources**
- [label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)
- [train_rf_class_weighted.py:379-388](file://experiments/train_rf_class_weighted.py#L379-L388)

### Confusion Matrix Analysis

The baseline confusion matrix shows both raw counts and normalized versions. The plotting function generates:

- A **count matrix**, showing absolute misclassification numbers.
- A **row-normalized matrix**, where each row sums to one and represents recall-like fractions.

```mermaid
flowchart TD
CMStart["Confusion Matrix Computation"] --> Counts["Raw Counts"]
CMStart --> Normalize["Row-Normalize"]
Counts --> PlotCounts["Plot Count Matrix"]
Normalize --> PlotNormalized["Plot Normalized Matrix"]
PlotCounts --> Interpret["Interpret Misclassifications"]
PlotNormalized --> Interpret
```

**Diagram sources**
- [train_rf.py:63-86](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L63-L86)

Key interpretation guidance:

| Observation | Likely meaning |
|---|---|
| Large off-diagonal entries for `dos` → `legitimate` | Many denial-of-service packets are classified as normal traffic |
| Low diagonal for `flood` | Flood detection recall is weak |
| High diagonal for `legitimate` | Most normal traffic is correctly identified |
| Off-diagonal entries for `malformed` → `dos` or `bruteforce` | Protocol anomalies may resemble attack signatures |
| Off-diagonal entries for `slowite` → `bruteforce` | Slow interactions may share behavioral features with brute-force attempts |

The baseline confusion matrix CSV includes rows for `bruteforce`, `dos`, `flood`, `legitimate`, `malformed`, and `slowite`.

**Section sources**
- [confusion_matrix.csv:1-7](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L7)
- [train_rf.py:63-86](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L63-L86)

### Baseline Comparison Framework

The class-weighted experiment is designed as a controlled comparison:

1. Load the saved baseline preprocessing pipeline, feature list, label mapping, source manifest, and split indices.
2. Verify that source CSVs match the baseline manifest exactly.
3. Use the exact same train/test split.
4. Change only the Random Forest `class_weight` parameter from `null` to `"balanced"`.
5. Train the model, predict on the test set, and compute metrics.
6. Compare per-class precision, recall, F1, macro F1, accuracy, and balanced accuracy against the baseline.

```mermaid
sequenceDiagram
participant User as "Evaluator"
participant Script as "train_rf_class_weighted.py"
participant Baseline as "Baseline Artifacts"
participant Data as "Source CSVs"
participant Model as "Random Forest"
participant Output as "Comparison Outputs"
User->>Script : Run class-weighted experiment
Script->>Baseline : Load preprocessing, features, labels, split
Script->>Data : Verify manifest hashes and row counts
Script->>Model : Fit with class_weight="balanced"
Model-->>Script : Predictions
Script->>Output : Write classification_report.csv/json
Script->>Output : Write confusion_matrix.csv
Script->>Output : Write metrics.json
Script->>Output : Write baseline_comparison.json
```

**Diagram sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:304-407](file://experiments/train_rf_class_weighted.py#L304-L407)
- [train_rf_class_weighted.py:418-455](file://experiments/train_rf_class_weighted.py#L418-L455)

Important design properties:

- The script refuses to run unless the baseline preprocessing contract matches.
- It refuses to run unless the baseline split indices exist and form a valid partition.
- It refuses to overwrite an existing experiment run directory.
- It records dependency versions, Python version, platform, memory/disk estimates, and training status.

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:304-308](file://experiments/train_rf_class_weighted.py#L304-L308)
- [train_rf_class_weighted.py:466-468](file://experiments/train_rf_class_weighted.py#L466-L468)

### Statistical Significance of Improvements from Class Weighting

The current implementation provides **pointwise comparisons**:

- Per-class precision, recall, and F1 differences.
- Differences in macro F1, accuracy, and balanced accuracy.

It does **not** perform formal statistical significance tests such as paired bootstrap tests, McNemar’s test, or confidence interval estimation.

Therefore:

- A positive change in macro F1 or balanced accuracy suggests improved minority-class handling.
- A negative change in accuracy may occur because the model trades some majority-class correctness for better minority-class recall.
- Without statistical testing, these differences should be treated as empirical observations rather than proven statistically significant improvements.

Recommended additional analysis:

- Repeat evaluation with multiple random seeds or cross-validation folds.
- Compute confidence intervals for macro F1 and balanced accuracy.
- Apply McNemar’s test for pairwise class comparisons when appropriate.
- Track calibration and false-positive rates at operational thresholds.

**Section sources**
- [train_rf_class_weighted.py:418-455](file://experiments/train_rf_class_weighted.py#L418-L455)

### Evaluation Pipeline Output Formats

#### Baseline Outputs

| File | Purpose |
|---|---|
| `classification_report.json` | Per-class precision, recall, F1, support; macro and weighted averages; accuracy |
| `classification_report.csv` | Tabular version of the classification report |
| `metrics.json` | Accuracy, weighted F1, macro F1, balanced accuracy, timing, and replication metadata |
| `confusion_matrix.csv` | Raw confusion matrix with actual classes as rows |
| `confusion_matrix_counts.png` | Visual confusion matrix with record counts |
| `confusion_matrix_normalized.png` | Row-normalized confusion matrix showing recall-like fractions |
| `RESULTS.md` | Human-readable summary and replication notes |

**Section sources**
- [classification_report.json:1-51](file://models/rf_baseline_seed7/20261015_151127/classification_report.json#L1-L51)
- [metrics.json:1-23](file://models/rf_baseline_seed7/20261015_151127/metrics.json#L1-L23)
- [confusion_matrix.csv:1-7](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L7)
- [train_rf.py:63-86](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L63-L86)
- [RESULTS.md:1-35](file://models/rf_baseline_seed7/20261015_151127/RESULTS.md#L1-L35)

#### API Sample Evaluation Outputs

| File | Purpose |
|---|---|
| `predictions.csv` | One row per sampled input with dataset, row number, expected label, prediction, status, and error |
| `confusion_matrix.csv` | Confusion matrix including an `__api_error__` column for failed API calls |
| `classification_report.json` | Per-class metrics, macro averages, accuracy, balanced accuracy, and scope note |
| `classification_report.txt` | Human-readable classification report |
| `evaluation_summary.json` | High-level summary including warning, sampled counts, success/error counts, and result directory |

```mermaid
flowchart TD
Input["Sampled CSV Rows"] --> API["POST /predict"]
API --> OK{"Prediction Valid?"}
OK --> |Yes| RecordOK["Record Prediction"]
OK --> |No| RecordError["Record API Error"]
RecordOK --> BuildCM["Build Confusion Matrix"]
RecordError --> BuildCM
BuildCM --> Metrics["Compute Per-Class Metrics"]
Metrics --> Reports["Write JSON, CSV, TXT Reports"]
```

**Diagram sources**
- [evaluate_api.py:79-103](file://evaluate_api.py#L79-L103)
- [evaluate_api.py:187-295](file://evaluate_api.py#L187-L295)

**Section sources**
- [evaluate_api.py:106-110](file://evaluate_api.py#L106-L110)
- [evaluate_api.py:187-295](file://evaluate_api.py#L187-L295)

### Interpreting Results in the Context of MQTT Security Threats

#### Legitimate Traffic
- High precision and recall are desirable because most traffic should be allowed.
- False negatives here mean normal MQTT operations are blocked, causing service disruption.
- False positives here are less operationally harmful but reduce trust in the detector.

#### DoS and Flood
- These are high-volume threats. Missing them (`low recall`) can overwhelm brokers.
- However, aggressive detection can cause false alarms against legitimate bursty clients.
- Balanced accuracy and per-class recall are more informative than accuracy alone.

#### Malformed and Slowite
- These often represent protocol abuse, fuzzing, or resource exhaustion.
- They may share low-level TCP/MQTT features with other classes, making confusion likely.
- Operational policy should decide whether missing these is worse than blocking legitimate edge cases.

#### Bruteforce
- Detection matters for credential protection.
- False positives can lock out legitimate clients or trigger unnecessary alerts.
- Threshold tuning may be needed if probability scores are available.

#### False Positive vs False Negative Trade-offs
| Scenario | Preferred Bias | Reason |
|---|---|---|
| Protecting broker availability | Lower false negatives for `dos`, `flood` | Preventing overload is critical |
| Protecting broker stability | Lower false positives for `legitimate` | Avoid disrupting normal MQTT operations |
| Detecting protocol abuse | Higher recall for `malformed`, `slowite` | Early detection prevents resource exhaustion |
| Reducing alert fatigue | Higher precision for `bruteforce` | Avoid overwhelming operators with false alarms |

### Model Deployment Threshold Guidance

The current evaluation scripts primarily return hard predictions. Deployment threshold decisions should consider:

1. **Operational cost matrix:** Assign costs to false positives and false negatives per class.
2. **Recall targets:** Set minimum recall for critical classes like `dos`, `flood`, and `malformed`.
3. **Precision targets:** Set maximum acceptable false-positive rate for `legitimate`.
4. **Threshold tuning:** If probability scores become available, tune thresholds per class or globally.
5. **Monitoring:** Track drift in per-class precision/recall over time.
6. **Rollout strategy:** Deploy behind logging-only mode first, then gradually enable enforcement.

If future models expose prediction probabilities, recommended steps include:

- Calibrate probabilities using validation data.
- Optimize thresholds using ROC or precision-recall curves per class.
- Validate thresholds against historical attack samples.
- Monitor false-positive rates in production.

[No sources needed since this section provides general guidance]

## Dependency Analysis

```mermaid
graph LR
EvalAPI["evaluate_api.py"] --> API["Running FastAPI /predict"]
EvalAPI --> Labels["LABELS Tuple"]
EvalAPI --> Metrics["Per-class Metrics"]
EvalAPI --> Reports["JSON/CSV/TXT Reports"]
ClassWeighted["experiments/train_rf_class_weighted.py"] --> BaselineDir["Baseline Model Directory"]
ClassWeighted --> Preprocessing["Saved Preprocessing Artifacts"]
ClassWeighted --> Split["split_indices.npz"]
ClassWeighted --> MetricsCalc["scikit-learn Metrics"]
ClassWeighted --> Comparison["baseline_comparison.json"]
Baseline["rf_baseline_seed7"] --> ReportJSON["classification_report.json"]
Baseline --> MetricsJSON["metrics.json"]
Baseline --> ConfusionCSV["confusion_matrix.csv"]
Baseline --> Plots["Confusion Matrix Plots"]
```

**Diagram sources**
- [evaluate_api.py:19-31](file://evaluate_api.py#L19-L31)
- [evaluate_api.py:187-295](file://evaluate_api.py#L187-L295)
- [train_rf_class_weighted.py:36-39](file://experiments/train_rf_class_weighted.py#L36-L39)
- [train_rf_class_weighted.py:379-455](file://experiments/train_rf_class_weighted.py#L379-L455)
- [train_rf.py:63-86](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L63-L86)

**Section sources**
- [evaluate_api.py:19-31](file://evaluate_api.py#L19-L31)
- [train_rf_class_weighted.py:36-39](file://experiments/train_rf_class_weighted.py#L36-L39)
- [train_rf_class_weighted.py:379-455](file://experiments/train_rf_class_weighted.py#L379-L455)

## Performance Considerations

- The baseline `metrics.json` includes training and inference timing, noting that hardware differs from the referenced paper.
- The class-weighted experiment records dependency versions, platform information, and memory/disk estimates for encoded data.
- The API evaluation script validates feature contracts, handles missing columns, fills missing values with zeros according to the saved preprocessing behavior, and distinguishes invalid records from API errors.

Practical implications:

- Timing results are environment-dependent and should not be treated as universal latency guarantees.
- Feature compatibility matters: missing or changed features can cause invalid records or incorrect predictions.
- API evaluation is a small-sample sanity check and must not be confused with the held-out test-set evaluation.

**Section sources**
- [metrics.json:1-23](file://models/rf_baseline_seed7/20261015_151127/metrics.json#L1-L23)
- [train_rf_class_weighted.py:335-369](file://experiments/train_rf_class_weighted.py#L335-L369)
- [evaluate_api.py:139-185](file://evaluate_api.py#L139-L185)
- [evaluate_api.py:274-280](file://evaluate_api.py#L274-L280)

## Troubleshooting Guide

| Symptom | Likely Cause | Resolution |
|---|---|---|
| API evaluation returns `invalid_record` | CSV is missing required features | Ensure the CSV contains the 33 expected features in the saved preprocessing contract |
| API evaluation returns `api_error` | HTTP error, timeout, or invalid JSON response | Check server URL, network connectivity, and API health |
| Invalid prediction returned | API returned a label outside the expected set | Inspect the running model’s label mapping and preprocessing |
| Baseline comparison fails preflight | Source CSV hash mismatch or missing file | Restore original CSVs matching the baseline manifest |
| Baseline comparison fails split validation | Missing or invalid `split_indices.npz` | Restore the exact baseline split artifact |
| Macro F1 improves but accuracy drops | Class weighting favors minority classes | Review per-class trade-offs and operational priorities |
| Balanced accuracy remains low despite high accuracy | Severe class imbalance | Investigate minority-class recall and consider threshold tuning |

**Section sources**
- [evaluate_api.py:139-185](file://evaluate_api.py#L139-L185)
- [evaluate_api.py:194-239](file://evaluate_api.py#L194-L239)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)

## Conclusion
MQTTGuard’s evaluation framework provides:

- Clear per-class precision, recall, and F1 metrics for the six MQTT traffic categories.
- Overall accuracy, macro F1, weighted F1, and balanced accuracy.
- Confusion matrices in both CSV and visual forms.
- A controlled class-weighted experiment that isolates the effect of `class_weight="balanced"` against the exact baseline split.
- An API-based sample evaluation that exercises the running prediction service and produces structured reports.

For deployment decisions:

- Prefer balanced accuracy and macro F1 alongside accuracy when evaluating class imbalance.
- Use confusion matrices to identify specific misclassification risks.
- Treat class-weighted improvements as empirical evidence, not automatically proven statistical significance.
- Tune deployment thresholds based on operational costs for false positives and false negatives per MQTT threat class.
- Monitor production performance continuously and validate feature compatibility before deploying new preprocessing or models.