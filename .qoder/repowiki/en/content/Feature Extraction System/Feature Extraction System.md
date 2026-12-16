# Feature Extraction System

<cite>
**Referenced Files in This Document**
- [extract_pcap.py](file://src/extract_pcap.py)
- [feature_extractor.py](file://src/feature_extractor.py)
- [feature_validator.py](file://src/feature_validator.py)
- [FEATURE_EXTRACTION_README.md](file://FEATURE_EXTRACTION_README.md)
- [feature_design.json](file://feature_design.json)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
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
MQTTGuard’s feature extraction system converts raw network captures into a standardized CSV containing exactly 33 TCP and MQTT features. The pipeline uses TShark to parse PCAP or PCAPNG files, extracts protocol fields through Wireshark dissector logic, validates the resulting DataFrame against the preprocessing contract used by the trained Random Forest model, and writes a machine-readable output suitable for downstream prediction.

The system is designed around three core ideas:
- **Deterministic field extraction**: The same 33 feature names are requested from TShark in a fixed order.
- **Strict schema compatibility**: Column names, count, and ordering must match the baseline model’s expectations.
- **Validation before modeling**: Missing values, out-of-range numeric values, and unseen categorical values are detected before the data reaches the model’s frozen category encoder.

This document explains the complete workflow, documents all 33 features, describes validation rules, provides examples, and addresses performance and integration concerns.

## Project Structure
The feature extraction code lives under `src`, with command-line entry points, an extraction engine, and a validator. Tests cover both extractor and validator behavior without requiring real TShark or PCAP files. Model artifacts define the baseline feature contract and preprocessing behavior.

```mermaid
graph TB
User["User or Automation"] --> CLI["extract_pcap.py<br/>Command-line interface"]
CLI --> Extractor["FeatureExtractor<br/>TShark integration"]
Extractor --> TShark["TShark / Wireshark"]
TShark --> DataFrame["pandas DataFrame<br/>33 feature columns"]
DataFrame --> Validator["FeatureValidator<br/>Schema and value checks"]
Validator --> CSV["Output CSV<br/>Standardized features"]
Validator --> Report["Validation report JSON"]
ModelContract["Baseline model contract<br/>features.json + preprocessing.py"] -.-> Extractor
ModelContract -.-> Validator
```

**Diagram sources**
- [extract_pcap.py:30-149](file://src/extract_pcap.py#L30-L149)
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [feature_validator.py:37-104](file://src/feature_validator.py#L37-L104)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)

**Section sources**
- [FEATURE_EXTRACTION_README.md:1-99](file://FEATURE_EXTRACTION_README.md#L1-L99)
- [extract_pcap.py:1-240](file://src/extract_pcap.py#L1-L240)
- [feature_extractor.py:1-380](file://src/feature_extractor.py#L1-L380)
- [feature_validator.py:1-436](file://src/feature_validator.py#L1-L436)

## Core Components
The pipeline has three main components:

| Component | Responsibility | Key Inputs | Key Outputs |
|---|---|---|---|
| Command-line interface | Parses arguments, initializes extractor and validator, runs extraction, optionally validates, and exits with appropriate status codes | Input PCAP path, output CSV path, optional model directory, display filter, decode-as mapping | CSV file, JSON extraction report, optional validation report and summary |
| Feature extractor | Verifies TShark, builds TShark commands, executes field extraction, parses tabular output into a DataFrame, validates column structure, and writes CSV | PCAP path, feature list, display filter, decode-as mapping | `ExtractionResult` and CSV with 33 columns |
| Feature validator | Checks column presence and order, counts missing values, flags out-of-range numerics, compares categorical values against saved vocabulary, and reports compatibility | DataFrame of extracted features, optional model directory or categories file | `ValidationReport` with compatibility decision and diagnostics |

**Section sources**
- [extract_pcap.py:30-235](file://src/extract_pcap.py#L30-L235)
- [feature_extractor.py:21-113](file://src/feature_extractor.py#L21-L113)
- [feature_validator.py:21-104](file://src/feature_validator.py#L21-L104)

## Architecture Overview
The end-to-end flow starts with a PCAP file and ends with a validated CSV ready for the model’s preprocessing stage.

```mermaid
sequenceDiagram
participant User as "User"
participant CLI as "extract_pcap.py"
participant Extractor as "FeatureExtractor"
participant TShark as "TShark"
participant Parser as "DataFrame parser"
participant Validator as "FeatureValidator"
participant Model as "FrozenCategoryEncoder"
User->>CLI : Run extraction with input PCAP and output CSV
CLI->>Extractor : Initialize with TShark path, features, decode-as
CLI->>Extractor : Verify TShark installation
CLI->>Extractor : extract_from_pcap(pcap_path, output_csv, display_filter)
Extractor->>TShark : Execute field extraction for 33 features
TShark-->>Extractor : Tabular stdout with header and rows
Extractor->>Parser : Parse CSV-like output into pandas DataFrame
Parser-->>Extractor : DataFrame with 33 columns
Extractor->>Extractor : Validate column count and names
Extractor->>CLI : Return ExtractionResult
CLI->>Validator : validate(DataFrame, input_file)
Validator->>Model : Load categories if available
Validator-->>CLI : ValidationReport with compatibility result
CLI-->>User : Exit code, CSV, extraction report, optional validation report
```

**Diagram sources**
- [extract_pcap.py:131-191](file://src/extract_pcap.py#L131-L191)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

## Detailed Component Analysis

### Command-Line Interface
The CLI is the user-facing entry point. It accepts:
- Input PCAP or PCAPNG path
- Output CSV path
- Optional TShark executable path
- Optional custom feature list JSON
- Optional model directory for validation
- Optional TShark display filter
- Optional decode-as mapping for nonstandard ports
- Optional validation report and summary paths
- Optional verbose logging

It constructs a `FeatureExtractor`, verifies TShark, runs extraction, logs errors and warnings, optionally validates against the model directory, generates a human-readable summary, saves JSON reports, and exits with a nonzero status when extraction errors occur or validation fails.

```mermaid
flowchart TD
Start(["CLI main"]) --> ParseArgs["Parse arguments"]
ParseArgs --> InitExtractor["Initialize FeatureExtractor"]
InitExtractor --> VerifyTShark["Verify TShark installed"]
VerifyTShark --> Extract["Run extract_from_pcap"]
Extract --> LogResults["Log record count, errors, warnings"]
LogResults --> HasModel{"Model directory provided?"}
HasModel --> |No| SaveReport["Save extraction report JSON"]
HasModel --> |Yes| Validate["Load CSV and run FeatureValidator"]
Validate --> PrintSummary["Print validation summary"]
PrintSummary --> SaveReports["Save validation report and summary if requested"]
SaveReports --> SaveReport
SaveReport --> ExitCode{"Errors or incompatible?"}
ExitCode --> |Yes| ExitFail["Exit with error code"]
ExitCode --> |No| ExitSuccess["Exit successfully"]
```

**Diagram sources**
- [extract_pcap.py:30-116](file://src/extract_pcap.py#L30-L116)
- [extract_pcap.py:131-235](file://src/extract_pcap.py#L131-L235)

**Section sources**
- [extract_pcap.py:30-235](file://src/extract_pcap.py#L30-L235)

### Feature Extractor
The extractor encapsulates TShark integration and DataFrame construction. Its responsibilities include:
- Loading the exact 33-feature list from defaults or a JSON file
- Caching TShark version detection
- Building TShark command lines with read mode, display filter, field export, CSV headers, separator, and quoting
- Executing TShark via subprocess
- Parsing TShark stdout into a pandas DataFrame
- Validating that the DataFrame has exactly 33 expected columns
- Writing the final CSV

The default feature list matches the baseline model’s `features.json`. If a custom JSON is provided, it must contain exactly 33 features; otherwise initialization raises a validation error.

```mermaid
classDiagram
class ExtractionResult {
+string input_file
+string output_csv
+int record_count
+string tshark_version
+float extraction_time_seconds
+string[] errors
+string[] warnings
}
class FeatureExtractor {
+string tshark_path
+string[] features
+string decode_as
-string _tshark_version
+verify_tshark_installed() bool
+extract_from_pcap(pcap_path, output_csv_path, display_filter) ExtractionResult
-_build_tshark_command(pcap_path, display_filter) string[]
-_parse_tshark_output(output) DataFrame
-_validate_columns(df, errors, warnings) void
-_load_features(features_json_path) string[]
+tshark_version string
}
ExtractionResult <.. FeatureExtractor : "returned by extraction"
```

**Diagram sources**
- [feature_extractor.py:21-31](file://src/feature_extractor.py#L21-L31)
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [feature_extractor.py:166-380](file://src/feature_extractor.py#L166-L380)

Key implementation details:
- TShark version detection is cached after the first call.
- The display filter defaults to `mqtt`, but can be customized.
- Decode-as mappings allow treating TCP traffic on nonstandard ports as MQTT.
- TShark execution has no timeout during extraction to support large files.
- Empty TShark output produces an empty DataFrame with the correct 33-column schema.
- Column validation distinguishes missing columns (error), extra columns (warning), and wrong ordering (warning).

**Section sources**
- [feature_extractor.py:42-113](file://src/feature_extractor.py#L42-L113)
- [feature_extractor.py:115-164](file://src/feature_extractor.py#L115-L164)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_extractor.py:273-380](file://src/feature_extractor.py#L273-L380)

### Feature Validator
The validator ensures that extracted features are compatible with the baseline preprocessing pipeline. It loads saved category vocabularies from either a separate categories file or the model directory’s `preprocessing.joblib`, then performs:
- Column presence and count checks
- Column ordering warnings
- Detection of completely empty rows
- Per-column missing-value statistics
- Numeric range sanity checks for selected fields
- Unseen-category detection using the frozen vocabulary
- Compatibility determination based on column errors, value errors, unseen categories, and whether category vocabularies were available

```mermaid
flowchart TD
Start(["Validate DataFrame"]) --> EmptyCheck{"DataFrame empty?"}
EmptyCheck --> |Yes| ColumnsEmpty["Validate columns only"]
EmptyCheck --> |No| Columns["Validate columns"]
ColumnsEmpty --> Values["Count missing values"]
Columns --> Values
Values --> RangeChecks["Check numeric ranges"]
RangeChecks --> CategoriesAvailable{"Categories loaded?"}
CategoriesAvailable --> |No| MarkUnavailable["Mark category validation unavailable"]
CategoriesAvailable --> |Yes| CheckCategories["Check unseen categories"]
CheckCategories --> ComputeCompatibility["Compute valid/incompatible records"]
MarkUnavailable --> ComputeCompatibility
ComputeCompatibility --> Report(["Return ValidationReport"])
```

**Diagram sources**
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)

Important validation behaviors:
- Missing columns produce hard errors; extra columns produce warnings.
- Completely empty rows increase the incompatible-record count.
- Numeric sanity checks are warnings, not fatal errors.
- Unseen categorical values cause value errors and mark affected rows incompatible.
- If category vocabularies cannot be loaded when a model directory is requested, compatibility is reported as false rather than silently implying success.

**Section sources**
- [feature_validator.py:45-104](file://src/feature_validator.py#L45-L104)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [feature_validator.py:350-436](file://src/feature_validator.py#L350-L436)

## Dependency Analysis
The components have clear boundaries:
- The CLI depends on both the extractor and validator.
- The extractor depends on TShark and pandas.
- The validator depends on pandas, numpy, and optionally joblib for loading model artifacts.
- Both extractor and validator depend on the same 33-feature contract defined in the baseline model.

```mermaid
graph LR
CLI["extract_pcap.py"] --> FE["feature_extractor.py"]
CLI --> FV["feature_validator.py"]
FE --> TShark["TShark process"]
FE --> Pandas["pandas"]
FV --> Pandas
FV --> Numpy["numpy"]
FV --> Joblib["joblib (optional)"]
FE -.-> Contract["Baseline feature contract"]
FV -.-> Contract
```

**Diagram sources**
- [extract_pcap.py:16-17](file://src/extract_pcap.py#L16-L17)
- [feature_extractor.py:8-17](file://src/feature_extractor.py#L8-L17)
- [feature_validator.py:8-17](file://src/feature_validator.py#L8-L17)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)

**Section sources**
- [extract_pcap.py:16-17](file://src/extract_pcap.py#L16-L17)
- [feature_extractor.py:8-17](file://src/feature_extractor.py#L8-L17)
- [feature_validator.py:8-17](file://src/feature_validator.py#L8-L17)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)

## Performance Considerations
- **TShark execution time**: Large PCAPs can take significant time because TShark scans packets and exports fields. The extractor does not impose a timeout during extraction, so long-running jobs should be monitored externally.
- **Memory usage**: The entire TShark stdout is parsed into a pandas DataFrame. Very large captures may require sufficient RAM.
- **Column validation cost**: Column checks are linear in the number of columns and fast compared to TShark parsing.
- **Category validation cost**: Checking unseen categories requires constructing categorical codes per column; this scales with row count and number of categorical columns.
- **Filtering efficiency**: Using a display filter such as `mqtt` reduces the number of packets processed by TShark.
- **Decode-as overhead**: Nonstandard port decoding adds dissector work but avoids missing MQTT fields caused by incorrect protocol identification.
- **Batch processing**: For many PCAP files, reuse a single extractor instance where possible and avoid repeated TShark version calls by relying on its internal caching.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Extraction Issues
| Symptom | Likely Cause | Resolution |
|---|---|---|
| TShark not found | TShark executable is missing or PATH is incorrect | Install Wireshark/TShark or pass `--tshark` with the absolute path |
| No MQTT packets found | Display filter excludes all packets or capture contains no MQTT traffic | Adjust `--display-filter`; inspect raw PCAP with Wireshark |
| Wrong column count | TShark version or dissector changed exported fields | Compare TShark version with baseline environment; verify feature list |
| Unexpected columns | Extra fields were added by TShark or custom configuration | Remove extra fields or adjust extraction configuration |
| Column order mismatch | TShark reordered fields | Ensure `-e` arguments follow the expected feature order |
| Extraction failed with TShark error | Invalid PCAP, unsupported format, or TShark stderr message | Inspect stderr, test with Wireshark GUI, confirm file integrity |
| Validation says categories could not be loaded | Missing `preprocessing.joblib` or invalid artifact layout | Provide a valid model directory or explicit categories file |
| Unseen categories reported | New categorical values not present in training vocabulary | Investigate packet source; update model or preprocessing if justified |

### Diagnostic Steps
1. Run extraction with verbose logging enabled.
2. Confirm TShark version with `tshark -v`.
3. Test the display filter manually in Wireshark.
4. If MQTT is on a nonstandard port, use `--decode-as tcp.port==PORT,mqtt`.
5. If validation fails, inspect the generated validation report JSON and summary.
6. Compare the extracted CSV column names and order with `models/rf_baseline_seed7/20261015_151127/features.json`.

**Section sources**
- [feature_extractor.py:122-164](file://src/feature_extractor.py#L122-L164)
- [feature_extractor.py:206-271](file://src/feature_extractor.py#L206-L271)
- [feature_validator.py:106-143](file://src/feature_validator.py#L106-L143)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)

## Conclusion
MQTTGuard’s feature extraction system provides a deterministic bridge between raw PCAP captures and the baseline Random Forest model. By enforcing a fixed 33-feature schema, validating column structure and values, and checking categorical compatibility against the frozen preprocessing vocabulary, it reduces the risk of silent data drift. The design prioritizes traceability: every step from TShark invocation to CSV output and validation report is logged and testable. Future improvements should focus on robust missingness semantics, payload-derived representations, and capture-aware evaluation, while preserving the current baseline contract.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Complete 33 Features
The following table documents each feature, its semantic meaning, expected data type, calculation method, applicability, and validation notes. These definitions combine the baseline feature list, the design analysis, and the validator’s assumptions.

| # | Feature Name | Semantic Meaning | Data Type | Calculation Method | Applicability | Validation Notes |
|---|---|---|---|---|---|---|
| 1 | `tcp.flags` | TCP control-flag mask exported as hexadecimal text | Object string | Exported by TShark as a hex-encoded flag mask | TCP records | Exact-string categories in baseline; normalization recommended for future models |
| 2 | `tcp.time_delta` | Time difference from previous frame in the same TCP stream | Float64 | Computed by TShark across frames in one TCP stream | TCP stream frames | Many distinct values; preserve missing/unavailable state separately |
| 3 | `tcp.len` | TCP payload length in bytes | Integer or float64 in CSV | Exported by TShark as byte count | TCP records | Must be nonnegative; zero is valid and distinct from missing |
| 4 | `mqtt.conack.flags` | CONNACK flags byte | Object string | Hex representation of CONNACK flags | CONNACK messages | Equivalent integer masks observed; distinguish applicable vs undecoded |
| 5 | `mqtt.conack.flags.reserved` | Reserved bit within CONNACK flags | Float64 in CSV | Boolean indicator derived from CONNACK flags | CONNACK messages | Should be Boolean; absent outside CONNACK |
| 6 | `mqtt.conack.flags.sp` | Session Present flag in CONNACK | Float64 in CSV | Boolean indicator derived from CONNACK flags | CONNACK messages | Not applicable outside CONNACK |
| 7 | `mqtt.conack.val` | CONNACK return/result code | Float64 in CSV | Protocol-defined discrete code | CONNACK messages | Nominal category; do not treat as continuous |
| 8 | `mqtt.conflag.cleansess` | CONNECT Clean Session flag | Float64 in CSV | Boolean indicator from CONNECT flags | CONNECT messages | Not applicable outside CONNECT |
| 9 | `mqtt.conflag.passwd` | Password-present indicator in CONNECT | Float64 in CSV | Boolean indicator from CONNECT flags | CONNECT messages | Presence only; does not prove authentication outcome |
| 10 | `mqtt.conflag.qos` | Will QoS level in CONNECT | Float64 in CSV | Small discrete protocol code | CONNECT with Will settings | Validate allowed values and relationship to willflag |
| 11 | `mqtt.conflag.reserved` | Reserved bit in CONNECT flags | Float64 in CSV | Boolean indicator from CONNECT flags | CONNECT messages | Single observed category in baseline; preserve invalid states |
| 12 | `mqtt.conflag.retain` | Will Retain flag in CONNECT | Float64 in CSV | Boolean indicator from CONNECT flags | CONNECT with Will settings | Validate consistency with willflag |
| 13 | `mqtt.conflag.uname` | Username-present indicator in CONNECT | Float64 in CSV | Boolean indicator from CONNECT flags | CONNECT messages | Does not expose username contents |
| 14 | `mqtt.conflag.willflag` | Will-present indicator in CONNECT | Float64 in CSV | Boolean indicator from CONNECT flags | CONNECT messages | Governs applicability of Will fields |
| 15 | `mqtt.conflags` | CONNECT flags byte | Object string | Hex representation of CONNECT flags | CONNECT messages | Redundant with component flags; normalize for future models |
| 16 | `mqtt.dupflag` | DUP flag indicator | Float64 in CSV | Boolean indicator when defined for decoded packet | Packet-dependent; mainly PUBLISH | Absence is not false |
| 17 | `mqtt.hdrflags` | MQTT fixed-header flags byte | Object string | Hex representation of MQTT header flags | Decoded MQTT control packets | Bit meanings depend on message type |
| 18 | `mqtt.kalive` | MQTT Keep Alive duration | Float64 in CSV | Protocol field in CONNECT | CONNECT messages | Numeric seconds; valid zero distinct from missing |
| 19 | `mqtt.len` | MQTT Remaining Length | Float64 in CSV | Exported by TShark for decoded MQTT packets | Decoded MQTT control packets | Not equal to `tcp.len` or payload length |
| 20 | `mqtt.msg` | MQTT application payload | Object string or float64 after fill | Payload content exported by TShark | Primarily PUBLISH; small exceptions observed | High-cardinality; baseline uses exact categories |
| 21 | `mqtt.msgid` | MQTT message identifier | Float64 in CSV | Protocol correlation ID | PUBACK, SUBSCRIBE, SUBACK, some PUBLISH | Bounded identifier; not continuous magnitude |
| 22 | `mqtt.msgtype` | MQTT control-packet type | Float64 in CSV | Discrete protocol code | All decoded MQTT control packets | Missing values common; blank is not a valid type |
| 23 | `mqtt.proto_len` | Protocol-name length | Float64 in CSV | Length of CONNECT protocol name | CONNECT messages | Correlated with `mqtt.protoname` |
| 24 | `mqtt.protoname` | MQTT protocol name | Object string | Protocol identifier in CONNECT | CONNECT messages | Nominal category; unseen names need policy |
| 25 | `mqtt.qos` | MQTT Quality of Service level | Float64 in CSV | Discrete protocol code | Mainly PUBLISH; validate other types | Small category set in source |
| 26 | `mqtt.retain` | Retain flag | Float64 in CSV | Boolean indicator from MQTT header | Mainly PUBLISH | Absence is not false |
| 27 | `mqtt.sub.qos` | Requested QoS in subscription data | Float64 in CSV | Discrete protocol code | SUBSCRIBE messages | Source shows limited non-null values |
| 28 | `mqtt.suback.qos` | Granted QoS or result in SUBACK | Float64 in CSV | Discrete protocol code | SUBACK messages | Treat as nominal category |
| 29 | `mqtt.ver` | MQTT protocol version | Float64 in CSV | Protocol version identifier | CONNECT messages | Nominal category; future versions may be unseen |
| 30 | `mqtt.willmsg` | Will message payload | Float64 after fill in source | Will payload from CONNECT | CONNECT with Will present | All observed training values null; investigate reliability |
| 31 | `mqtt.willmsg_len` | Will message length | Float64 after fill in source | Byte length of Will message | CONNECT with Will present | No non-null training evidence |
| 32 | `mqtt.willtopic` | Will topic name | Float64 after fill in source | Topic string from CONNECT | CONNECT with Will present | High-cardinality; no non-null training evidence |
| 33 | `mqtt.willtopic_len` | Will topic length | Float64 after fill in source | Byte length of Will topic | CONNECT with Will present | No non-null training evidence |

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [feature_design.json:19-382](file://feature_design.json#L19-L382)

### Intermediate Data Formats
- **TShark stdout**: CSV-like text with a header row and one row per matched packet. Fields are separated by commas, quoted when necessary, and ordered according to the `-e` arguments.
- **pandas DataFrame**: All columns are initially read as strings to preserve exact TShark output. Missing values are preserved as NaN where TShark emits blanks.
- **CSV output**: Written with `index=False`. Column order matches the 33-feature contract.
- **Extraction report JSON**: Contains input/output paths, UTC timestamp, TShark version, record count, extraction time, errors, warnings, and optional validation results.
- **Validation report JSON**: Contains input file, validation timestamp, total/valid/incompatible record counts, missing-value statistics, unseen-category statistics, column errors, value errors, warnings, and compatibility flag.

**Section sources**
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [extract_pcap.py:193-214](file://src/extract_pcap.py#L193-L214)
- [feature_validator.py:407-436](file://src/feature_validator.py#L407-L436)

### Example Workflows

#### Basic PCAP Processing
1. Install TShark and Python dependencies.
2. Run extraction: `python src/extract_pcap.py input.pcap output.csv`.
3. Inspect `output.csv` and the generated `output.json` extraction report.
4. If validation is required, add `--model-dir ../models/rf_baseline_seed7/20261015_151127`.

#### MQTT on a Nonstandard Port
Use decode-as to tell TShark to treat TCP traffic on a custom port as MQTT:
`python src/extract_pcap.py input.pcap output.csv --decode-as tcp.port==1884,mqtt`.

#### Custom Display Filter
If the capture contains mixed protocols, narrow extraction:
`python src/extract_pcap.py input.pcap output.csv --display-filter "mqtt and tcp.port == 1883"`.

**Section sources**
- [FEATURE_EXTRACTION_README.md:21-35](file://FEATURE_EXTRACTION_README.md#L21-L35)
- [extract_pcap.py:32-51](file://src/extract_pcap.py#L32-L51)
- [extract_pcap.py:66-96](file://src/extract_pcap.py#L66-L96)

### Integration Patterns with Downstream Components
- **FastAPI or batch API**: Accept uploaded PCAPs, invoke `FeatureExtractor.extract_from_pcap`, then optionally run `FeatureValidator.validate` before passing the CSV to the model’s preprocessing stage.
- **Model preprocessing**: Use the baseline `FrozenCategoryEncoder` with the saved categories. The encoder expects a DataFrame with the 33 named features, fills missing values with zero, and rejects unseen categories.
- **Monitoring**: Persist extraction and validation reports alongside predictions to track data quality over time.
- **Backward compatibility**: Do not change the 33-feature order unless the model and preprocessing artifacts are retrained and versioned separately.

**Section sources**
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [feature_validator.py:106-143](file://src/feature_validator.py#L106-L143)

### Unit Test Coverage Highlights
- Extractor tests verify default features, decode-as handling, TShark command building, TShark output parsing, column validation, file-not-found behavior, unexpected extensions, TShark execution failures, and `ExtractionResult` structure.
- Validator tests verify initialization, category loading from `preprocessing.joblib`, missing categories behavior, column validation, empty rows, missing-value statistics, out-of-range numeric warnings, unseen categories, full validation workflow, summary generation, report saving, and `ValidationReport` structure.

**Section sources**
- [test_feature_extractor.py:23-413](file://tests/test_feature_extractor.py#L23-L413)
- [test_feature_validator.py:24-476](file://tests/test_feature_validator.py#L24-L476)