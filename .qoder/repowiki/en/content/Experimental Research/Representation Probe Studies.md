# Representation Probe Studies

<cite>
**Referenced Files in This Document**   
- [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py)
- [test_representation_probe.py](file://experiments/phase_2c_representation_probe/test_representation_probe.py)
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [dataset_manifest.json](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json)
- [FEATURE_REPRESENTATION_COMPARISON.md](file://FEATURE_REPRESENTATION_COMPARISON.md)
- [PHASE_2D_INVESTIGATION_REPORT.md](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md)
- [PHASE_3A_DECISION_SUMMARY.md](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md)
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
This document explains the representation probe studies conducted in phase 2c of MQTTGuard’s research. The goal was not to retrain or predict with the Random Forest classifier, but to understand how the frozen encoder and category vocabulary process incoming MQTT traffic representations. Specifically, the probe examined whether evidence-supported conversions for hexadecimal fields, numeric fields, and Boolean fields could make test records compatible with the saved model’s preprocessing pipeline.

The study used two transformed test datasets:
- `transformed_test_a.csv`, derived from the MQTT-only capture (`test_a_mqtt_only.csv`).
- `transformed_test_b.csv`, derived from the TCP-port capture (`test_b_tcp_port.csv`).

The probe measured feature membership against the exact category lists stored in the frozen preprocessing artifacts. It did not call the prediction API, did not modify the production pipeline, and did not infer attack labels or feature importance. Instead, it established a compatibility baseline that later phases used to guide feature engineering and incompatibility investigation.

## Project Structure
Phase 2c is an isolated experiment under `experiments/phase_2c_representation_probe`. Its main implementation is a single diagnostic module, accompanied by tests and a generated Markdown report. The experiment reads frozen model artifacts from `models/rf_baseline_seed7/20261015_151127` and reads test inputs from `results/filter_compatibility_20261108`.

```mermaid
graph TB
Probe["representation_probe.py"]
Tests["test_representation_probe.py"]
Report["PHASE_2C_REPRESENTATION_PROBE_REPORT.md"]
Features["features.json"]
Manifest["dataset_manifest.json"]
TestA["results/.../test_a_mqtt_only.csv"]
TestB["results/.../test_b_tcp_port.csv"]
Preprocessing["preprocessing.joblib"]
FrozenPipeline["frozen_pipeline.joblib"]
OutputA["experiments/.../transformed_test_a.csv"]
OutputB["experiments/.../transformed_test_b.csv"]
Summary["experiments/.../representation_probe_summary.json"]
Probe --> Features
Probe --> Manifest
Probe --> Preprocessing
Probe --> FrozenPipeline
Probe --> TestA
Probe --> TestB
Probe --> OutputA
Probe --> OutputB
Probe --> Summary
Probe --> Report
Tests --> Probe
```

**Diagram sources**
- [representation_probe.py:22-27](file://experiments/phase_2c_representation_probe/representation_probe.py#L22-L27)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [representation_probe.py:493-534](file://experiments/phase_2c_representation_probe/representation_probe.py#L493-L534)

**Section sources**
- [representation_probe.py:1-27](file://experiments/phase_2c_representation_probe/representation_probe.py#L1-L27)
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:7-16](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L7-L16)

## Core Components
The phase 2c probe centers on a small set of conversion functions and a staged compatibility evaluation:

| Component | Responsibility | Key behavior |
|---|---|---|
| Hexadecimal converter | Converts hex strings such as `0x00000018` into the exact saved category representation when the parsed integer matches a saved category. | Rejects malformed hex; marks unseen integers as unseen; preserves empty values. |
| Numeric converter | Parses numeric text according to the training manifest dtype (`int64` or `float64`). | Rejects non-integers for `int64`; rejects non-finite floats; preserves empty values. |
| Boolean converter | Maps explicit `True`/`False` text to `1.0`/`0.0`. | Rejects other text; does not force category membership after conversion. |
| Membership checker | Uses pandas categorical membership semantics to determine whether a value belongs to the saved category list. | Empty values are unmatched; unknown payloads remain unchanged. |
| Stage transformer | Applies one or more conversion families per stage and records conversion outcomes. | Stages include original, hexadecimal-only, numeric-only, Boolean-only, and all supported conversions. |
| Experiment runner | Evaluates both test captures across stages and writes transformed CSVs plus a JSON summary and Markdown report. | Does not call the prediction API or mutate the model. |

**Section sources**
- [representation_probe.py:28-62](file://experiments/phase_2c_representation_probe/representation_probe.py#L28-L62)
- [representation_probe.py:100-234](file://experiments/phase_2c_representation_probe/representation_probe.py#L100-L234)
- [representation_probe.py:314-354](file://experiments/phase_2c_representation_probe/representation_probe.py#L314-L354)
- [representation_probe.py:382-490](file://experiments/phase_2c_representation_probe/representation_probe.py#L382-L490)
- [representation_probe.py:493-534](file://experiments/phase_2c_representation_probe/representation_probe.py#L493-L534)

## Architecture Overview
The probe follows a read-only, deterministic pipeline:

1. Load the expected feature order from `features.json`.
2. Load the dataset manifest to validate training dtypes.
3. Load the saved preprocessing categories and frozen pipeline.
4. Read both test CSVs as string-typed columns.
5. Apply staged conversions.
6. Check each converted value against the exact saved category list.
7. Record compatible and incompatible records, unmatched values, missing field patterns, and conversion statistics.
8. Write transformed CSVs, a JSON summary, and a human-readable Markdown report.

```mermaid
sequenceDiagram
participant User as "Researcher"
participant Probe as "representation_probe.run_probe"
participant Loader as "load_inputs"
participant Runner as "_run_experiment"
participant Transformer as "_stage_transform"
participant Encoder as "Saved preprocessing categories"
participant Writer as "Output files"
User->>Probe : Execute probe
Probe->>Loader : Load features, manifest, categories, test frames
Loader-->>Probe : Feature list, dtypes, categories, frames A/B
Probe->>Runner : Run experiment for A
Runner->>Transformer : Apply conversion stages
Transformer->>Encoder : Check category membership
Encoder-->>Transformer : Match/unmatch results
Runner-->>Probe : Stage summaries and fully transformed frame
Probe->>Runner : Run experiment for B
Probe->>Writer : Write transformed CSVs, summary, report
```

**Diagram sources**
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [representation_probe.py:314-354](file://experiments/phase_2c_representation_probe/representation_probe.py#L314-L354)
- [representation_probe.py:382-490](file://experiments/phase_2c_representation_probe/representation_probe.py#L382-L490)
- [representation_probe.py:493-534](file://experiments/phase_2c_representation_probe/representation_probe.py#L493-L534)

## Detailed Component Analysis

### Experimental Setup and Test Datasets
The probe targets two transformed test datasets produced by earlier filter-compatibility work:
- `test_a_mqtt_only.csv`, which contains 21 rows focused on MQTT traffic.
- `test_b_tcp_port.csv`, which contains 70 rows including TCP-port data and many records without decoded MQTT message types.

Both datasets are loaded with string dtypes so that the probe can inspect raw textual representations before applying strict conversions. The expected feature schema has exactly 33 ordered features, matching `features.json`.

Key setup constraints:
- No prediction API calls.
- No model modification.
- No automatic fallback mapping for unseen values.
- Empty cells are preserved as empty strings.
- `tcp.time_delta` is parsed as `float64` without rounding.

**Section sources**
- [representation_probe.py:22-27](file://experiments/phase_2c_representation_probe/representation_probe.py#L22-L27)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:18-25](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L18-L25)

### Probing Methodology
The methodology evaluates representation compatibility rather than classification performance. For each test capture, the probe applies five stages:

| Stage | Conversions applied | Purpose |
|---|---|---|
| Original | None | Establish baseline compatibility using raw string values. |
| After hexadecimal conversion | Hexadecimal fields only | Determine whether hex normalization improves category membership. |
| After numeric conversion | Numeric fields only | Determine whether strict numeric parsing improves category membership. |
| After Boolean conversion | Boolean fields only | Determine whether explicit Boolean parsing improves category membership. |
| After all supported conversions | Hexadecimal, numeric, and Boolean | Measure combined effect while preserving unknown and empty values. |

For every stage, the probe computes:
- Number of compatible records where all 33 features match their saved categories.
- Per-feature matched and unmatched occurrences.
- Distinct unmatched values.
- Zero-based row indices and reasons for incompatibility.

```mermaid
flowchart TD
Start(["Start stage transformation"]) --> CopyFrame["Copy original frame"]
CopyFrame --> IterateFeatures["Iterate over 33 features"]
IterateFeatures --> SelectConversion{"Feature type<br/>and enabled conversions?"}
SelectConversion --> |Hex| ConvertHex["Apply hexadecimal conversion"]
SelectConversion --> |Numeric| ConvertNumeric["Apply numeric conversion"]
SelectConversion --> |Boolean| ConvertBoolean["Apply Boolean conversion"]
SelectConversion --> |None| Skip["Skip conversion"]
ConvertHex --> UpdateEvents["Record conversion status"]
ConvertNumeric --> UpdateEvents
ConvertBoolean --> UpdateEvents
Skip --> NextFeature["Next feature"]
UpdateEvents --> NextFeature
NextFeature --> AllProcessed{"All features processed?"}
AllProcessed --> |No| IterateFeatures
AllProcessed --> |Yes| CheckMembership["Check exact category membership"]
CheckMembership --> RecordCompatibility["Record compatible/incompatible records"]
RecordCompatibility --> End(["Return transformed frame and metadata"])
```

**Diagram sources**
- [representation_probe.py:314-354](file://experiments/phase_2c_representation_probe/representation_probe.py#L314-L354)
- [representation_probe.py:382-490](file://experiments/phase_2c_representation_probe/representation_probe.py#L382-L490)

**Section sources**
- [representation_probe.py:382-490](file://experiments/phase_2c_representation_probe/representation_probe.py#L382-L490)
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:18-25](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L18-L25)

### Conversion Logic and Error Handling
The probe uses conservative conversion rules:

- **Hexadecimal conversion**: Requires a valid `0x`-prefixed string. If the parsed integer matches a saved category, it returns the exact saved category representation. Otherwise, it marks the value as unseen or rejected.
- **Numeric conversion**: Uses the dtype recorded in the training manifest. Integer fields reject fractional text even if mathematically integral. Float fields reject non-finite values.
- **Boolean conversion**: Accepts only explicit `True` or `False` text and maps them to `1.0` or `0.0`. Invalid text is rejected.
- **Empty handling**: Empty strings are preserved and counted as unmatched because they do not belong to the saved category lists.
- **Unknown payload handling**: Unknown `mqtt.msg` values are never mapped to fallback categories.

These rules ensure that the probe reports real encoder incompatibilities rather than hiding them through guessing.

```mermaid
flowchart TD
Input["Input value"] --> EmptyCheck{"Is empty?"}
EmptyCheck --> |Yes| Preserve["Preserve empty<br/>status=preserved_empty"]
EmptyCheck --> |No| TypeRoute{"Target conversion type"}
TypeRoute --> |Hex| HexParse["Parse hex integer"]
TypeRoute --> |Numeric| NumParse["Parse int64 or float64"]
TypeRoute --> |Boolean| BoolParse["Parse True/False"]
HexParse --> HexMatch{"Matches saved category?"}
NumParse --> NumValid{"Valid for dtype?"}
BoolParse --> BoolValid{"Recognized boolean?"}
HexMatch --> |Yes| HexConverted["Return saved category"]
HexMatch --> |No| HexUnseen["Mark unseen or rejected"]
NumValid --> |Yes| NumConverted["Return numeric value"]
NumValid --> |No| NumRejected["Reject"]
BoolValid --> |Yes| BoolConverted["Return 1.0 or 0.0"]
BoolValid --> |No| BoolRejected["Reject"]
```

**Diagram sources**
- [representation_probe.py:116-234](file://experiments/phase_2c_representation_probe/representation_probe.py#L116-L234)

**Section sources**
- [representation_probe.py:100-234](file://experiments/phase_2c_representation_probe/representation_probe.py#L100-L234)
- [test_representation_probe.py:13-72](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L13-L72)

### Findings Regarding Representation Quality
The probe found that neither test capture contained any fully compatible records at any stage:

- Test A had 21 records and remained fully incompatible after all supported conversions.
- Test B had 70 records and also remained fully incompatible after all supported conversions.

The dominant incompatibility sources were:
- Missing MQTT fields, especially for packet types that do not carry those fields.
- Unmatched `tcp.time_delta` values after exact numeric parsing without rounding.
- Unseen `mqtt.msg` payload values that were not present in the training vocabulary.
- Empty strings being treated as unmatched because they are not members of the saved category lists.

The report explicitly states that this probe does not establish prediction quality or attack detection. Compatibility is a prerequisite for the frozen encoder to accept a record, but compatibility alone does not imply correct classification.

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:18-25](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L18-L25)
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:27-98](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L27-L98)
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:100-124](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L100-L124)

### Insights Into Model Decision Boundaries
Because the probe does not compute feature importance or run predictions, it cannot directly describe the Random Forest decision boundaries. However, it provides indirect insights into what the frozen encoder requires before any tree-based splitting can occur:

- The encoder expects exact category membership for all 33 features.
- Hexadecimal protocol flags must normalize to saved representations.
- Numeric timing and length fields must parse exactly to saved categories.
- Boolean flag fields must be explicitly parsed.
- Payload bytes-as-hex text must already exist in the training vocabulary.
- Missingness is structural: many MQTT fields are absent for certain packet types.

These constraints explain why representation compatibility is a hard gate: if any feature fails exact membership, the record cannot pass the frozen preprocessing step.

**Section sources**
- [representation_probe.py:28-62](file://experiments/phase_2c_representation_probe/representation_probe.py#L28-L62)
- [representation_probe.py:282-311](file://experiments/phase_2c_representation_probe/representation_probe.py#L282-L311)
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:116-124](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L116-L124)

### How Findings Informed Subsequent Feature Engineering
Phase 2c findings guided later decisions:

1. **Strict type discipline**: Later design guidance recommends numeric types for measured lengths and timing, strict Boolean parsers for flags, and nominal categories for protocol identifiers.
2. **Missingness policy**: Missing/applicability/decode statuses should be explicit, with a documented unknown-category/rejection policy.
3. **Payload feature candidates**: Phase 3a considered payload-derived features such as payload length, printable ratio, byte diversity, entropy, and text/binary indicators. These were proposed as engineered features rather than raw payload categories.
4. **Evaluation rigor**: Future experiments should compare class weighting and imbalance methods within training folds and report macro F1, balanced accuracy, per-class metrics, and rejection rates.

Thus, phase 2c did not claim that raw payload categories are useful; instead, it highlighted that exact vocabulary membership is a barrier and motivated structured, engineered representations.

**Section sources**
- [PHASE_3A_DECISION_SUMMARY.md:183-210](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L183-L210)
- [PHASE_2D_INVESTIGATION_REPORT.md:166-178](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L166-L178)

## Dependency Analysis
The phase 2c probe depends on several external artifacts:

| Dependency | Role | Relevance |
|---|---|---|
| `features.json` | Declares the exact 33-feature order used by the model. | Validates column order and count. |
| `dataset_manifest.json` | Records source files, labels, row counts, and dtypes before category encoding. | Validates training dtypes and confirms attack categories in the training corpus. |
| `preprocessing.joblib` | Contains saved category lists for each feature. | Used to check exact membership. |
| `frozen_pipeline.joblib` | Contains the frozen preprocessing pipeline. | Used to verify that saved categories agree with the pipeline. |
| `test_a_mqtt_only.csv` | MQTT-focused test capture. | First probe input. |
| `test_b_tcp_port.csv` | TCP-port test capture. | Second probe input. |
| `transformed_test_a.csv` | Probe output for test A. | Final converted representation. |
| `transformed_test_b.csv` | Probe output for test B. | Final converted representation. |
| `representation_probe_summary.json` | Machine-readable probe results. | Contains stage summaries, conversion evidence, and incompatibility details. |
| `PHASE_2C_REPRESENTATION_PROBE_REPORT.md` | Human-readable probe report. | Summarizes scope, compatibility, and conclusions. |

```mermaid
graph LR
Features["features.json"] --> Probe["representation_probe.py"]
Manifest["dataset_manifest.json"] --> Probe
Preprocessing["preprocessing.joblib"] --> Probe
FrozenPipeline["frozen_pipeline.joblib"] --> Probe
TestA["test_a_mqtt_only.csv"] --> Probe
TestB["test_b_tcp_port.csv"] --> Probe
Probe --> Summary["representation_probe_summary.json"]
Probe --> Report["PHASE_2C_REPRESENTATION_PROBE_REPORT.md"]
Probe --> OutputA["transformed_test_a.csv"]
Probe --> OutputB["transformed_test_b.csv"]
```

**Diagram sources**
- [representation_probe.py:22-27](file://experiments/phase_2c_representation_probe/representation_probe.py#L22-L27)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [representation_probe.py:493-534](file://experiments/phase_2c_representation_probe/representation_probe.py#L493-L534)

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)

## Performance Considerations
The probe is intentionally lightweight and deterministic:

- It reads CSVs as strings to preserve raw representations.
- It avoids expensive model inference.
- It performs one pass over features per stage.
- It uses pandas categorical membership checks and simple counters.
- It writes outputs only to its own experiment directory.

Potential performance considerations include:
- Large category lists can make exact membership checks costly if scaled beyond these small test captures.
- Iterating over every cell for conversion and membership checking is linear in the number of rows times the number of features.
- The current design prioritizes correctness and auditability over optimization.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their meanings in the context of phase 2c:

| Symptom | Likely meaning | Recommended action |
|---|---|---|
| All records are incompatible | At least one of the 33 features fails exact category membership. | Inspect `representation_probe_summary.json` for incompatible row indices and unmatched features. |
| Many empty fields are unmatched | Empty strings are preserved and do not belong to saved categories. | Treat missingness as structural; consider explicit missingness features rather than filling values. |
| `tcp.time_delta` values are unmatched | Exact float values do not match saved categories; no rounding is applied. | Investigate timestamp resolution, capture timing differences, and whether rounding or binning is justified. |
| `mqtt.msg` values are unseen | Raw payload bytes-as-hex text are not in the training vocabulary. | Avoid relying on raw payload categories; consider engineered payload features. |
| Hex values are rejected or unseen | Malformed hex or integer values not represented by saved categories. | Validate extraction output and confirm that hex normalization matches training conventions. |
| Boolean values are rejected | Text is not exactly `True` or `False`. | Normalize Boolean fields before conversion. |

Verification guarantees provided by the probe:
- SHA-256 hashes of source CSVs match the saved training dataset manifest.
- Only experiment-local outputs are written.
- No retraining or prediction API calls occurred.
- The test suite validates conversion logic and end-to-end report structure.

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:126-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L126-L143)
- [test_representation_probe.py:101-115](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L101-L115)

## Conclusion
Phase 2c representation probe studies established a strict compatibility baseline for MQTTGuard’s frozen Random Forest preprocessing pipeline. The key finding is that neither test capture produced fully compatible records after applying evidence-supported hexadecimal, numeric, and Boolean conversions. The primary barriers were structural missingness, exact category requirements for timing and payload fields, and unseen payload content.

The probe did not measure feature importance or attack detection performance. Instead, it clarified that the Random Forest classifier cannot process a record until the frozen encoder accepts all 33 features. This insight informed later phases by motivating:
- Strict type and category policies.
- Explicit missingness handling.
- Engineered payload features rather than raw payload categories.
- More rigorous evaluation metrics beyond accuracy.

Future work should treat representation compatibility as a necessary precondition and then evaluate feature discrimination and attack classification separately using proper splits, leakage controls, and interpretable metrics.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Appendix A: Training Attack Categories
The training manifest includes the following label categories:
- `legitimate`
- `slowite`
- `dos`
- `malformed`
- `flood`
- `bruteforce`

These labels define the classes the Random Forest was trained to distinguish, but phase 2c did not assign or evaluate these labels for the test captures.

**Section sources**
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)

### Appendix B: Code Example Paths
Representative implementation paths for further inspection:

| Topic | File path | Lines |
|---|---|---|
| Hexadecimal conversion | [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py) | [116-179:116-179](file://experiments/phase_2c_representation_probe/representation_probe.py#L116-L179) |
| Numeric conversion | [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py) | [182-212:182-212](file://experiments/phase_2c_representation_probe/representation_probe.py#L182-L212) |
| Boolean conversion | [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py) | [215-234:215-234](file://experiments/phase_2c_representation_probe/representation_probe.py#L215-L234) |
| Category membership check | [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py) | [108-113:108-113](file://experiments/phase_2c_representation_probe/representation_probe.py#L108-L113) |
| Stage transformation | [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py) | [314-354:314-354](file://experiments/phase_2c_representation_probe/representation_probe.py#L314-L354) |
| Experiment runner | [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py) | [382-490:382-490](file://experiments/phase_2c_representation_probe/representation_probe.py#L382-L490) |
| End-to-end probe entry point | [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py) | [493-534:493-534](file://experiments/phase_2c_representation_probe/representation_probe.py#L493-L534) |
| Unit tests for conversions | [test_representation_probe.py](file://experiments/phase_2c_representation_probe/test_representation_probe.py) | [13-72:13-72](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L13-L72) |
| End-to-end test assertions | [test_representation_probe.py](file://experiments/phase_2c_representation_probe/test_representation_probe.py) | [101-115:101-115](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L101-L115) |