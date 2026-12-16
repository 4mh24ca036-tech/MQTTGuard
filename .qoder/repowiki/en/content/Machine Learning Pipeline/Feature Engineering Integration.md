# Feature Engineering Integration

<cite>
**Referenced Files in This Document**   
- [feature_extractor.py](file://src/feature_extractor.py)
- [extract_pcap.py](file://src/extract_pcap.py)
- [feature_validator.py](file://src/feature_validator.py)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [train_rf.py](file://models/rf_baseline_seed7/20261015_151127/train_rf.py)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [feature_design.json](file://experiments/phase_3a_feature_design/feature_design.json)
- [feature_contract.json](file://experiments/experimental_v1/feature_contract.json)
- [test_feature_extractor.py](file://tests/test_feature_extractor.py)
- [test_feature_validator.py](file://tests/test_feature_validator.py)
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
This document explains how MQTTGuard extracts 33 TCP/MQTT features from PCAP files and transforms them into the exact input format required by the frozen Random Forest model. It covers the extraction pipeline, preprocessing contract, category encoding, missing value handling, schema validation, and guidance for adding new features while preserving backward compatibility with the baseline model.

The current production path is intentionally conservative: TShark exports raw feature values as strings, the model’s frozen encoder fills missing values with zero and maps categorical values through a saved vocabulary, and no scaling or additional normalization is applied. Experimental design documents describe future normalized representations, but they are not part of the deployed baseline.

## Project Structure
The feature engineering integration spans three layers:

- Extraction layer: `FeatureExtractor` builds TShark commands, parses CSV output, and enforces the 33-column schema.
- Validation layer: `FeatureValidator` checks column names, ordering, missingness, numeric ranges, and unseen categories against the model’s saved preprocessing artifacts.
- Model layer: `FrozenCategoryEncoder` and training code define the exact contract consumed by the Random Forest.

```mermaid
graph TB
PCAP["PCAP/PCAPNG Input"] --> CLI["extract_pcap.py CLI"]
CLI --> Extractor["FeatureExtractor<br/>TShark field extraction"]
Extractor --> CSV["33-column CSV DataFrame"]
CSV --> Validator["FeatureValidator<br/>Schema and category checks"]
Validator --> ModelPreprocess["FrozenCategoryEncoder<br/>Saved category vocabularies"]
ModelPreprocess --> RF["Random Forest Classifier"]
```

**Diagram sources**
- [extract_pcap.py:30-225](file://src/extract_pcap.py#L30-L225)
- [feature_extractor.py:33-380](file://src/feature_extractor.py#L33-L380)
- [feature_validator.py:37-436](file://src/feature_validator.py#L37-L436)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [train_rf.py:140-199](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L140-L199)

**Section sources**
- [feature_extractor.py:1-380](file://src/feature_extractor.py#L1-L380)
- [extract_pcap.py:1-240](file://src/extract_pcap.py#L1-L240)
- [feature_validator.py:1-436](file://src/feature_validator.py#L1-L436)
- [preprocessing.py:1-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L79)
- [train_rf.py:1-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L1-L288)

## Core Components
The integration has four primary responsibilities:

1. **Extract exactly 33 fields** from PCAP using TShark, preserving the order expected by the model.
2. **Validate schema**: column count, presence, extra columns, and column order.
3. **Validate values**: empty rows, missing counts, basic numeric range sanity checks, and unseen categories.
4. **Encode for the model**: fill missing values with zero and map categorical values to integer codes using the saved vocabulary.

| Component | Responsibility | Key Contract Rule |
|---|---|---|
| `FeatureExtractor` | TShark-based extraction and CSV parsing | Output must have exactly 33 columns in the documented order. |
| `FeatureValidator` | Pre-model compatibility checks | Missing columns, wrong count, completely empty rows, and unseen categories make data incompatible. |
| `FrozenCategoryEncoder` | Frozen categorical encoding | Missing values become zero; unknown categories raise an error. |
| `train_rf.py` | Training and artifact persistence | Reads only the 33 features, fills NaN with zero, converts to category, then encodes. |

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)
- [train_rf.py:146-179](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L179)

## Architecture Overview
The end-to-end flow starts at the command line and ends with a fixed-size float matrix ready for the Random Forest.

```mermaid
sequenceDiagram
participant User as "User"
participant CLI as "extract_pcap.py"
participant Extractor as "FeatureExtractor"
participant TShark as "TShark"
participant Validator as "FeatureValidator"
participant Encoder as "FrozenCategoryEncoder"
participant Model as "Random Forest"
User->>CLI : Run extraction with optional model directory
CLI->>Extractor : Initialize extractor
CLI->>Extractor : extract_from_pcap()
Extractor->>TShark : Execute field extraction
TShark-->>Extractor : Tabular CSV output
Extractor->>Extractor : Parse and validate 33 columns
Extractor-->>CLI : Write CSV and report
CLI->>Validator : Validate DataFrame against preprocessing
Validator->>Encoder : Load saved categories (optional)
Validator-->>CLI : Compatibility report
CLI-->>User : Exit code based on errors and compatibility
```

**Diagram sources**
- [extract_pcap.py:131-225](file://src/extract_pcap.py#L131-L225)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

## Detailed Component Analysis

### Feature Extraction Pipeline
`FeatureExtractor` is responsible for turning raw packet captures into a deterministic 33-column DataFrame.

Key behaviors:
- Uses a built-in list of 33 feature names when no custom JSON is provided.
- Enforces that any custom features JSON contains exactly 33 entries.
- Verifies TShark installation and caches its version string.
- Builds a TShark command with `-r`, display filter, field export flags, header row, comma separator, and quoted fields.
- Parses TShark output as a string-backed CSV DataFrame.
- Renames columns to the expected feature names based on argument order.
- Validates column count, missing columns, extra columns, and column order.

```mermaid
flowchart TD
Start(["Start extract_from_pcap"]) --> CheckInput["Check PCAP file exists"]
CheckInput --> VerifyTshark["Verify TShark installed"]
VerifyTshark --> BuildCmd["Build TShark command"]
BuildCmd --> RunTshark["Run TShark subprocess"]
RunTshark --> Success{"Return code zero?"}
Success --> |No| Error["Record error and raise RuntimeError"]
Success --> |Yes| Parse["Parse CSV output"]
Parse --> ColumnsOK{"Column count equals 33?"}
ColumnsOK --> |No| ParseError["Raise ValueError"]
ColumnsOK --> Rename["Rename columns to expected names"]
Rename --> ValidateCols["Validate columns and ordering"]
ValidateCols --> WriteCSV["Write CSV"]
WriteCSV --> Result(["Return ExtractionResult"])
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_extractor.py:273-337](file://src/feature_extractor.py#L273-L337)
- [feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)

#### Data Types and Column Ordering
- The extractor reads all fields as strings initially to avoid premature type coercion.
- The model expects a DataFrame with named columns matching the 33-feature list.
- Column order matters because the encoder writes results into a NumPy array indexed by position.

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)

### Feature Validation Pipeline
`FeatureValidator` ensures that extracted features can be processed by the frozen preprocessing pipeline without failing.

Validation stages:
1. **Column validation**: missing columns, wrong column count, unexpected columns, and incorrect column order.
2. **Value validation**: completely empty rows, per-column missing counts, and basic numeric range warnings.
3. **Category validation**: compares observed values against the saved global category vocabulary when available.
4. **Compatibility decision**: marks records as incompatible if they are completely empty or contain unseen categories.

```mermaid
flowchart TD
VStart(["validate(df)"]) --> Empty{"DataFrame empty?"}
Empty --> |Yes| EmptyReport["Validate columns and report category load failure"]
EmptyReport --> VEnd(["Return report"])
Empty --> |No| ColCheck["_validate_columns()"]
ColCheck --> ColErrors{"Column errors?"}
ColErrors --> |Yes| Incompatible["Mark incompatible and return"]
ColErrors --> |No| ValCheck["_validate_values()"]
ValCheck --> CatLoad{"Categories available?"}
CatLoad --> |No| ReportCatFailure["Report unavailable vocabularies"]
ReportCatFailure --> Compat["Compute compatibility"]
CatLoad --> |Yes| CatCheck["_validate_categories()"]
CatCheck --> Compat
Compat --> VEnd
```

**Diagram sources**
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)

#### Missing Value Handling
- Completely empty rows are counted as incompatible.
- Missing values are counted per column.
- Basic numeric range checks are warnings, not hard failures.
- If model category vocabularies cannot be loaded, the validator reports this explicitly and does not claim full compatibility.

**Section sources**
- [feature_validator.py:260-307](file://src/feature_validator.py#L260-L307)
- [feature_validator.py:308-348](file://src/feature_validator.py#L308-L348)
- [feature_validator.py:213-227](file://src/feature_validator.py#L213-L227)

### Model Preprocessing Contract
The Random Forest consumes a NumPy matrix of shape `(n_samples, 33)` with dtype `float32`. The preprocessing contract is defined by `FrozenCategoryEncoder` and the training script.

Contract rules:
- Input must be a pandas DataFrame with the 33 named features.
- Missing values are filled with zero before encoding.
- Each column is mapped through a saved categorical vocabulary.
- Unknown categories cause an explicit error during prediction.
- No scaling, normalization, or feature selection is performed.

```mermaid
classDiagram
class FrozenCategoryEncoder {
+categories dict
+fit(X, y) FrozenCategoryEncoder
+transform(X) ndarray
}
class RandomForestClassifier {
+predict(X) ndarray
}
class TrainScript {
+FEATURES list
+CLASSES list
+SEED int
+main() void
}
FrozenCategoryEncoder --> RandomForestClassifier : "feeds encoded features"
TrainScript --> FrozenCategoryEncoder : "uses categories and FEATURES"
```

**Diagram sources**
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [train_rf.py:140-199](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L140-L199)

#### Category Encoding Details
- The encoder iterates over the 33 features in order.
- Categorical columns are converted to object arrays before filling missing values.
- Missing values become zero.
- Codes are assigned using the saved vocabulary.
- Any negative code indicates an unseen category and raises an error.

**Section sources**
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)
- [train_rf.py:165-179](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L165-L179)

### Relationship Between Raw Network Features and Engineered Representations
The current baseline does not perform deep feature engineering beyond what TShark exports. The engineered representation is primarily a categorical encoding step applied to raw network fields.

| Raw Network Concept | Baseline Representation | ML Representation |
|---|---|---|
| TCP control flags | Hexadecimal or numeric flag mask exported by TShark | Integer code from saved vocabulary |
| Inter-frame timing | Numeric seconds from previous frame in same TCP stream | Integer code from saved vocabulary |
| TCP payload length | Integer byte count | Integer code from saved vocabulary |
| MQTT message type | Protocol code | Integer code from saved vocabulary |
| MQTT payload content | String or exporter-rendered text | Exact category code; new payloads may be unseen |
| Boolean-like flags | Zero/one or boolean-like values | Integer code from saved vocabulary |

The experimental design documents propose richer representations such as normalized TCP flag bits, payload-derived statistics, and explicit missingness states, but these are not implemented in the current baseline pipeline.

**Section sources**
- [feature_design.json:19-382](file://experiments/phase_3a_feature_design/feature_design.json#L19-L382)
- [feature_contract.json:96-139](file://experiments/experimental_v1/feature_contract.json#L96-L139)

### Command-Line Integration
The CLI orchestrates extraction and optional validation.

Key behaviors:
- Initializes `FeatureExtractor` with TShark path, optional features JSON, and decode-as mapping.
- Verifies TShark installation.
- Extracts features and writes CSV.
- Optionally loads the extracted CSV and validates it against the model directory.
- Prints a human-readable validation summary.
- Saves JSON extraction report and optional validation report.
- Exits with nonzero status on extraction errors or incompatibility.

```mermaid
sequenceDiagram
participant CLI as "extract_pcap.py"
participant FE as "FeatureExtractor"
participant FV as "FeatureValidator"
CLI->>FE : Initialize with tshark, features_json, decode_as
CLI->>FE : verify_tshark_installed()
CLI->>FE : extract_from_pcap(input, output, display_filter)
alt Model directory provided
CLI->>FV : Initialize with model_dir
CLI->>FV : validate(DataFrame)
FV-->>CLI : ValidationReport
CLI->>CLI : Generate and save summary/report
end
CLI-->>CLI : Set exit code
```

**Diagram sources**
- [extract_pcap.py:30-225](file://src/extract_pcap.py#L30-L225)

**Section sources**
- [extract_pcap.py:30-225](file://src/extract_pcap.py#L30-L225)

## Dependency Analysis
The main dependencies are:

- `FeatureExtractor` depends on TShark and pandas.
- `FeatureValidator` depends on pandas, numpy, and optionally joblib to load model artifacts.
- The model preprocessing depends on scikit-learn transformers and pandas categoricals.
- Training code persists the feature list, label mapping, and preprocessing artifacts.

```mermaid
graph LR
Extractor["feature_extractor.py"] --> TShark["External TShark"]
Extractor --> Pandas["pandas"]
Validator["feature_validator.py"] --> Pandas
Validator --> Numpy["numpy"]
Validator --> Joblib["joblib (optional)"]
Preprocess["models preprocessing.py"] --> Scikit["scikit-learn"]
Preprocess --> Pandas
Train["models train_rf.py"] --> Preprocess
Train --> Joblib
```

**Diagram sources**
- [feature_extractor.py:8-18](file://src/feature_extractor.py#L8-L18)
- [feature_validator.py:8-18](file://src/feature_validator.py#L8-L18)
- [preprocessing.py:1-4](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L4)
- [train_rf.py:17-31](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L17-L31)

**Section sources**
- [feature_extractor.py:1-380](file://src/feature_extractor.py#L1-L380)
- [feature_validator.py:1-436](file://src/feature_validator.py#L1-L436)
- [preprocessing.py:1-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L79)
- [train_rf.py:1-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L1-L288)

## Performance Considerations
- TShark execution has no timeout in the extraction path, which can make large PCAP processing long-running.
- The extractor keeps all parsed values as strings until writing CSV, which avoids early type conversion but increases memory usage for large outputs.
- The training script uses memory-mapped arrays for encoded features to reduce peak RAM during category encoding.
- The frozen encoder produces a dense `float32` matrix, which is efficient for Random Forest inference.

Recommendations:
- Pin and record TShark version and build for reproducibility.
- Monitor extraction time and record warnings about empty MQTT traffic.
- Use validation reports to detect unseen categories before model deployment.
- Avoid changing the 33-feature order unless retraining the model.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Extraction Issues
| Symptom | Likely Cause | Resolution |
|---|---|---|
| TShark not found | Wrong executable path or missing Wireshark/TShark installation | Provide correct `--tshark` path or install TShark. |
| TShark returns nonzero code | Invalid PCAP, unsupported filter, or dissector issue | Inspect stderr, adjust display filter or decode-as mapping. |
| No MQTT packets found | Display filter excludes traffic or capture lacks MQTT | Adjust `--display-filter` or verify capture contents. |
| Unexpected file extension warning | Nonstandard PCAP suffix | Use `.pcap`, `.pcapng`, or `.cap`; the extractor still processes the file. |

**Section sources**
- [feature_extractor.py:122-164](file://src/feature_extractor.py#L122-L164)
- [feature_extractor.py:190-248](file://src/feature_extractor.py#L190-L248)

### Common Validation Issues
| Symptom | Likely Cause | Resolution |
|---|---|---|
| Missing columns | TShark field export changed or custom features JSON is wrong | Restore the exact 33-feature list and order. |
| Wrong column count | Extra or missing columns in output | Ensure only the 33 expected columns are present. |
| Column order warning | Columns exist but are reordered | Reorder columns to match the expected sequence. |
| Unseen categories | New protocol name, payload, or flag representation | Update model vocabularies by retraining or reject unknown values explicitly. |
| Completely empty rows | Parser emitted blank rows | Investigate TShark output and filtering logic. |

**Section sources**
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)

### Adding New Features While Maintaining Backward Compatibility
Guidance derived from the baseline contract and experimental design:

1. **Do not modify the existing 33-feature list or order** if you want to keep the current Random Forest compatible.
2. **Keep the baseline schema immutable** and place new features in a separate experimental schema.
3. **Define clear applicability rules**: some fields apply only to CONNECT, CONNACK, PUBLISH, SUBSCRIBE, SUBACK, or TCP-only records.
4. **Preserve missingness semantics**: distinguish valid zero, not applicable, applicable but missing, could not decode, and unknown.
5. **Avoid silent unknown-category mapping**: unknown values should fail explicitly or be handled by a separately approved policy.
6. **Pin environment details**: TShark version, decode-as rules, display filters, and field export options must be recorded.
7. **Use golden fixtures**: small PCAP inputs should assert exact reconstructed PDU count, field values/statuses, contributing frames, and deterministic repeatability.

**Section sources**
- [feature_contract.json:974-981](file://experiments/experimental_v1/feature_contract.json#L974-L981)
- [feature_contract.json:962-972](file://experiments/experimental_v1/feature_contract.json#L962-L972)
- [feature_design.json:510-541](file://experiments/phase_3a_feature_design/feature_design.json#L510-L541)

### Debugging Feature Transformation Issues
Recommended debugging workflow:

1. Run extraction with verbose logging and inspect the generated CSV.
2. Confirm the CSV has exactly 33 columns in the expected order.
3. Run validation with `--model-dir` pointing to the baseline model directory.
4. Inspect the validation report for missing columns, unseen categories, and empty rows.
5. Compare observed values with the baseline’s expected domain:
   - TCP flags and header masks are categorical strings in the baseline.
   - Timing and lengths are numeric but encoded as categories.
   - MQTT payload content is high-cardinality and sensitive.
6. If unseen categories appear, determine whether they come from:
   - A different TShark/Wireshark version.
   - A different decode-as mapping.
   - New MQTT protocol behavior.
   - Malformed or encrypted traffic.
7. Do not silently coerce unknown categories to known values or zero.

**Section sources**
- [extract_pcap.py:164-225](file://src/extract_pcap.py#L164-L225)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

## Conclusion
MQTTGuard’s current feature engineering integration is deliberately minimal and strict: TShark extracts 33 raw TCP/MQTT fields, the validator checks schema and category compatibility, and the frozen encoder maps categorical values to integer codes after filling missing values with zero. This preserves compatibility with the trained Random Forest while making unknown categories and schema mismatches explicit failures rather than silent misinterpretations.

Future improvements described in the experimental design focus on normalized flag representations, payload-derived summaries, explicit missingness states, and privacy-conscious feature contracts. Until those changes are approved and implemented, the safest path is to preserve the baseline 33-feature schema, pin TShark behavior, and use validation reports to catch transformation issues early.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Appendix A: Baseline Feature List and Order
The baseline feature list is preserved in multiple places: the extractor defaults, the validator expectations, the model preprocessing module, and the persisted `features.json`. All implementations must agree on the same 33 names and order.

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

### Appendix B: Unit Test Coverage Summary
Tests cover initialization, TShark version detection, command building, output parsing, column validation, extraction errors, category loading, unseen categories, and report generation. They help ensure that schema and contract assumptions remain stable.

**Section sources**
- [test_feature_extractor.py:23-413](file://tests/test_feature_extractor.py#L23-L413)
- [test_feature_validator.py:24-476](file://tests/test_feature_validator.py#L24-L476)