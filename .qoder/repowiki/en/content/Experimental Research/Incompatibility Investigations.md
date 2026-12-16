# Incompatibility Investigations

<cite>
**Referenced Files in This Document**   
- [PHASE_2D_INVESTIGATION_REPORT.md](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md)
- [phase_2d_investigation.py](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py)
- [phase_2d_summary.json](file://experiments/phase_2d_incompatibility_investigation/phase_2d_summary.json)
- [test_phase_2d_investigation.py](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py)
- [FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md](file://FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md)
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md)
- [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py)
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
This document explains the incompatibility investigations conducted in phase 2d of MQTTGuard’s research. The investigation is a read-only diagnostic that compares three data sources and processing contexts:

- The original six MQTTset CSV training files, totaling over twelve million rows.
- Two extracted test CSVs produced by different TShark filters: one restricted to MQTT-dissected packets and one including all TCP port 1884 frames.
- The frozen model preprocessing pipeline and its saved category vocabularies.

The goal was not to retrain or modify the model, but to identify why feature vectors from current extraction do not match the exact categories expected by the production feature extraction and inference pipeline. The report documents the methodology, root causes, evidence limits, and recommendations for making future extraction robust against capture-to-capture differences.

## Project Structure
Phase 2d centers on a dedicated experiment directory containing the investigation script, its tests, a machine-readable summary, and a narrative report. It depends on prior compatibility diagnostics and the frozen model artifacts under `models/rf_baseline_seed7/20261015_151127`.

```mermaid
graph TB
subgraph "Phase 2D Investigation"
P2D_SCRIPT["phase_2d_investigation.py"]
P2D_TESTS["test_phase_2d_investigation.py"]
P2D_SUMMARY["phase_2d_summary.json"]
P2D_REPORT["PHASE_2D_INVESTIGATION_REPORT.md"]
end
subgraph "Prior Diagnostics"
PH2C_DIAG["PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md"]
ROOT_CAUSE["FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md"]
REP_PROBE["representation_probe.py"]
end
subgraph "Model Artifacts"
FEATURES["features.json"]
MANIFEST["dataset_manifest.json"]
PREPROC["preprocessing.joblib"]
end
subgraph "Data Sources"
ORIG_CSVS["Original MQTTset CSVs<br/>six label files"]
TEST_A["Test A CSV<br/>mqtt filter"]
TEST_B["Test B CSV<br/>tcp.port==1884"]
end
P2D_SCRIPT --> ORIG_CSVS
P2D_SCRIPT --> TEST_A
P2D_SCRIPT --> TEST_B
P2D_SCRIPT --> FEATURES
P2D_SCRIPT --> MANIFEST
P2D_SCRIPT --> PREPROC
P2D_TESTS --> P2D_SCRIPT
P2D_SUMMARY --> P2D_SCRIPT
P2D_REPORT --> P2D_SCRIPT
PH2C_DIAG --> P2D_REPORT
ROOT_CAUSE --> P2D_REPORT
REP_PROBE --> PH2C_DIAG
```

**Diagram sources**
- [phase_2d_investigation.py:19-25](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L19-L25)
- [phase_2d_investigation.py:543-563](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L563)
- [PHASE_2D_INVESTIGATION_REPORT.md:11-15](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L11-L15)

**Section sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:11-15](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L11-L15)
- [phase_2d_summary.json:1-62](file://experiments/phase_2d_incompatibility_investigation/phase_2d_summary.json#L1-L62)

## Core Components
The phase 2d investigation is implemented as a single Python module with focused responsibilities:

| Component | Responsibility | Key behavior |
|---|---|---|
| Investigation script | Orchestrates read-only analysis across original CSVs, test CSVs, model manifest, features, and preprocessing vocabulary | Loads paths, scans source data in chunks, computes timing distributions, payload summaries, packet-type presence, and writes a JSON summary |
| Test suite | Validates core helper functions without touching datasets or models | Verifies decimal precision handling, timing distribution output, hex payload decoding, packet key normalization, and CSV scanning grouping |
| Summary JSON | Machine-readable record of inputs, dataset statistics, per-feature observations, and validation metadata | Captures row counts, dtype records, missing-field counts, payload examples, and captured payload interpretations |
| Narrative report | Human-readable explanation of findings, limitations, and recommendations | Distinguishes confirmed facts from reasonable explanations and identifies required additional evidence |

The investigation explicitly avoids prediction, normalization, model modification, and value substitution. Its outputs are evidence artifacts, not a new production pipeline.

**Section sources**
- [phase_2d_investigation.py:1-17](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L1-L17)
- [phase_2d_investigation.py:543-563](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L563)
- [test_phase_2d_investigation.py:1-10](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L1-L10)
- [PHASE_2D_INVESTIGATION_REPORT.md:5-15](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L5-L15)

## Architecture Overview
At a high level, the investigation reads frozen model contracts and two independent extractions, then compares them against the full original training corpus.

```mermaid
sequenceDiagram
participant User as "Investigator"
participant Script as "phase_2d_investigation.py"
participant Manifest as "dataset_manifest.json"
participant Features as "features.json"
participant Preproc as "preprocessing.joblib"
participant OrigCSVs as "Original MQTTset CSVs"
participant TestA as "Test A CSV"
participant TestB as "Test B CSV"
participant Summary as "phase_2d_summary.json"
User->>Script : Run investigation
Script->>Manifest : Load source file list and dtypes
Script->>Features : Load expected feature order
Script->>Preproc : Load frozen categories
Script->>OrigCSVs : Scan tcp.time_delta, mqtt fields, payloads
Script->>TestA : Load extracted CSV and compute presence/timing/payload stats
Script->>TestB : Load extracted CSV and compute presence/timing/payload stats
Script->>Summary : Write combined statistics and metadata
Script-->>User : Read-only report and JSON summary
```

**Diagram sources**
- [phase_2d_investigation.py:543-563](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L563)
- [phase_2d_investigation.py:576-605](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L576-L605)
- [phase_2d_investigation.py:607-670](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L607-L670)
- [phase_2d_investigation.py:672-718](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L672-L718)

## Detailed Component Analysis

### Investigation Methodology
The investigation follows a staged approach:

1. **Load model contracts.** It reads the expected 33 features, the dataset manifest listing original CSVs and their post-fill dtypes, and the preprocessing joblib artifact containing frozen categories.
2. **Scan original CSVs.** It iterates through each labeled source CSV, tracking:
   - Row count
   - Missing and null cells per feature
   - Packet type distribution
   - Field presence by packet type
   - Payload non-null rows and distinct values
   - Timing column raw spellings, numeric conversion, and magnitude buckets
3. **Load test CSVs.** It reads both extracted CSVs as strings, validates that columns match the saved feature list, and computes packet presence, timing distribution, and payload examples.
4. **Aggregate and summarize.** It combines per-source statistics, reconstructs combined timing statistics, inspects captured payload examples, and records whether numeric zero exists in the saved payload vocabulary.
5. **Produce evidence.** It writes a structured JSON summary and supports a narrative report distinguishing confirmed facts from unproven explanations.

```mermaid
flowchart TD
Start(["Start investigation"]) --> LoadContracts["Load features.json,<br/>dataset_manifest.json,<br/>preprocessing.joblib"]
LoadContracts --> ScanSources["Scan original CSVs<br/>in chunks"]
ScanSources --> AggregateSourceStats["Aggregate per-source<br/>timing, missingness,<br/>payload, packet presence"]
AggregateSourceStats --> LoadTests["Load Test A and Test B CSVs"]
LoadTests --> ValidateColumns["Validate column order<br/>against features.json"]
ValidateColumns --> ComputeTestStats["Compute packet presence,<br/>timing distribution,<br/>payload examples"]
ComputeTestStats --> CombineTiming["Recompute combined timing<br/>with bounded second scan"]
CombineTiming --> SummarizePayloads["Summarize payload vocabulary<br/>and captured examples"]
SummarizePayloads --> WriteSummary["Write phase_2d_summary.json"]
WriteSummary --> End(["Read-only investigation complete"])
```

**Diagram sources**
- [phase_2d_investigation.py:543-563](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L563)
- [phase_2d_investigation.py:576-605](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L576-L605)
- [phase_2d_investigation.py:607-670](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L607-L670)
- [phase_2d_investigation.py:672-718](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L672-L718)
- [phase_2d_investigation.py:733-764](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L733-L764)

**Section sources**
- [phase_2d_investigation.py:543-563](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L563)
- [phase_2d_investigation.py:576-605](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L576-L605)
- [phase_2d_investigation.py:607-670](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L607-L670)
- [phase_2d_investigation.py:672-718](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L672-L718)
- [phase_2d_investigation.py:733-764](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L733-L764)

### Feature Extraction Inconsistencies
The investigation identifies several systematic inconsistencies between the original training data, the current extractor output, and the frozen model input requirements.

#### Timing field inconsistency
- The original training data treats `tcp.time_delta` as `float64` after `fillna(0)` across all six sources.
- The installed TShark registry describes it as stream-relative time delta, not display-filter-relative time.
- The full source contains 23,393 distinct numeric values, while Test A has 21 unique values and Test B has 64 unique values.
- Exact category matching fails because independent captures have different timestamps, stream context, ordering, and possibly different exporter precision.

#### Missing field representation inconsistency
- Original CSV blank cells parse as pandas nulls; training applies `fillna(0)` before categorical encoding.
- Current extraction preserves absent fields as empty strings and does not apply the same null conversion.
- Many MQTT-specific fields are naturally absent for certain packet types, so empty cells must be interpreted carefully rather than treated as protocol zeros.

#### Payload vocabulary mismatch
- `mqtt.msg` is a bytes field exported as hexadecimal text.
- The saved vocabulary contains 49,962 categories, including numeric zero.
- Both test captures contain nonempty payload values that are not exact matches in the saved vocabulary.
- This is a generalization risk: arbitrary new payloads will likely be rejected by exact category membership.

**Section sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:17-51](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L17-L51)
- [PHASE_2D_INVESTIGATION_REPORT.md:53-109](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L53-L109)
- [PHASE_2D_INVESTIGATION_REPORT.md:110-140](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L110-L140)
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md:13-34](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md#L13-L34)
- [FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md:20-43](file://FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md#L20-L43)

### Validation Failures and Data Format Discrepancies
The validation failures are best understood as layered mismatches rather than a single bug.

| Layer | Observation | Implication |
|---|---|---|
| Raw string layer | Extracted CSV values are strings; empty fields remain `""` | Exact category lookup rejects strings even when the semantic value may exist |
| Type layer | Training uses numeric dtypes for many fields after `fillna(0)` | Boolean text and decimal strings require explicit parsing to match saved numeric categories |
| Hex formatting layer | Some flag values use shorter hex spelling instead of zero-padded form | Integer equivalence can exist despite textual mismatch |
| Capture semantics layer | Independent captures differ in timing, payload content, and packet population | Exact reproduction of training categories is fragile without original PCAPs and exporter settings |
| Vocabulary layer | High-cardinality payload categories reject unseen message content | Production pipeline cannot accept arbitrary new payloads without redesign |

**Section sources**
- [FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md:12-43](file://FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md#L12-L43)
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md:93-126](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md#L93-L126)
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md:215-224](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md#L215-L224)

### Preprocessing Differences
The investigation confirms that preprocessing is a major source of incompatibility:

- Training preprocessing fills pandas nulls with numeric zero before converting to categories.
- The extractor intentionally preserves empty fields as empty strings.
- Saved categories include numeric zero for many fields where the original source had blanks.
- Empty strings are not automatically converted to pandas nulls under the extractor’s strict string parser.
- Therefore, an empty cell in the extracted CSV is not equivalent to the training’s filled zero unless the absence semantics are explicitly defined.

```mermaid
flowchart TD
SourceBlank["Original CSV blank cell"] --> PandasNull["Pandas parses as null"]
PandasNull --> FillZero["Training fillna(0)"]
FillZero --> NumericZero["Numeric zero category"]
ExtractEmpty["Extractor CSV empty cell"] --> EmptyString["Preserved as empty string"]
EmptyString --> NoFill["No automatic null conversion"]
NoFill --> CategoryReject["Exact category lookup rejects empty string"]
```

**Diagram sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:55-57](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L55-L57)
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md:95-100](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md#L95-L100)
- [FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md:22-28](file://FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md#L22-L28)

**Section sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:55-57](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L55-L57)
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md:95-100](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md#L95-L100)
- [FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md:22-28](file://FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md#L22-L28)

### Feature Calculation Variations
The investigation distinguishes between calculation differences and capture differences:

- `tcp.time_delta` is stream-relative time delta in the installed TShark registry.
- Display filters change emitted rows but do not redefine what “previous frame in this TCP stream” means.
- Different captures can produce different deltas due to timestamps, packet order, stream boundaries, dropped packets, and capture points.
- The investigation does not claim that the current TShark version computed the wrong value; it claims that exact category reproducibility across independent captures is unlikely.

**Section sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:43-51](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L43-L51)
- [PHASE_2D_INVESTIGATION_REPORT.md:142-153](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L142-L153)

### Model Input Requirements
The frozen model expects:

- Exactly 33 features in the saved order.
- Values compatible with the saved category vocabularies.
- Missing fields represented according to the preprocessing contract, which includes `fillna(0)` for pandas nulls.
- Exact category membership for categorical features, including high-cardinality payload categories.

The investigation confirms that the current extracted CSVs violate these requirements at multiple layers: raw string representation, missing-field representation, hex formatting, timing values, and payload vocabulary.

**Section sources**
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md:95-100](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md#L95-L100)
- [FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md:45-64](file://FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md#L45-L64)

### Investigation Script Implementation
Key implementation patterns include:

| Function / Section | Purpose | Design choice |
|---|---|---|
| `_packet_key` | Normalizes packet type values for grouping | Converts NaN, integer-like floats, empty strings, and NaN text to `<missing>` |
| `decimal_places` | Preserves written decimal precision | Uses `Decimal` to avoid rounding and support scientific notation |
| `_finish_timing_distribution` | Computes timing statistics and magnitude buckets | Produces quantiles, absolute magnitude buckets, raw spelling counts, and representative values |
| `timing_distribution` | Summarizes timing values without altering observations | Separates null, invalid, finite numeric, raw spelling, and precision counts |
| `decode_hex_payload` | Inspects payload bytes without mutating input | Reports validity, byte length, UTF-8 decodability, and decoded text |
| `_scan_csv` | Scans original CSVs in chunks | Tracks timing, packet presence, payload counts, and null/empty metrics |
| `_packet_presence` | Computes presence by packet type for extracted CSVs | Treats empty and null as missing for extracted data |
| `run_investigation` | Main orchestration function | Loads model artifacts, scans sources, loads tests, aggregates results, and writes summary |

```mermaid
classDiagram
class Phase2DInvestigation {
+run_investigation(root, output_dir, chunksize) dict
+timing_distribution(values) dict
+decode_hex_payload(value) dict
+decimal_places(value) int
+_packet_key(value) str
+_scan_csv(path, label, chunksize) tuple
+_packet_presence(frame) dict
+_summarize_payloads(...) dict
}
class DataInputs {
+features list
+manifest list
+categories dict
+original_csvs list
+test_a_csv Path
+test_b_csv Path
}
class OutputSummary {
+phase string
+read_only bool
+inputs dict
+original_dataset dict
+payload_summary dict
+validation_metadata dict
}
Phase2DInvestigation --> DataInputs : "reads"
Phase2DInvestigation --> OutputSummary : "writes"
```

**Diagram sources**
- [phase_2d_investigation.py:118-141](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L118-L141)
- [phase_2d_investigation.py:144-252](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L144-L252)
- [phase_2d_investigation.py:255-272](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L255-L272)
- [phase_2d_investigation.py:290-395](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L290-L395)
- [phase_2d_investigation.py:411-428](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L411-L428)
- [phase_2d_investigation.py:482-540](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L482-L540)
- [phase_2d_investigation.py:543-563](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L563)

**Section sources**
- [phase_2d_investigation.py:118-141](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L118-L141)
- [phase_2d_investigation.py:144-252](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L144-L252)
- [phase_2d_investigation.py:255-272](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L255-L272)
- [phase_2d_investigation.py:290-395](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L290-L395)
- [phase_2d_investigation.py:411-428](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L411-L428)
- [phase_2d_investigation.py:482-540](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L482-L540)
- [phase_2d_investigation.py:543-563](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L563)

### Summary Analysis Results
The phase 2d summary captures:

- Inputs used for the investigation, including prior reports, model artifacts, and CSV paths.
- Total rows scanned across the original dataset.
- Per-source row counts, labels, timing distributions, missing-field counts, packet type counts, payload statistics, and training dtypes.
- Test A and Test B packet presence, timing distributions, payload examples, and empty-field-by-packet-type tables.
- Validation metadata indicating that no predictions were made and no model was modified.

These results provide a machine-readable foundation for later decisions about preprocessing, feature design, and model compatibility.

**Section sources**
- [phase_2d_summary.json:1-62](file://experiments/phase_2d_incompatibility_investigation/phase_2d_summary.json#L1-L62)
- [phase_2d_summary.json:63-309](file://experiments/phase_2d_incompatibility_investigation/phase_2d_summary.json#L63-L309)
- [phase_2d_summary.json:310-717](file://experiments/phase_2d_incompatibility_investigation/phase_2d_summary.json#L310-L717)

### Recommendations for Resolving Compatibility Issues
The investigation recommends resolving issues by feature area:

| Feature Area | Reproducible Safely? | Original PCAP/Config Needed? | Future Preprocessing Redesign Risk |
|---|---:|---:|---|
| `tcp.time_delta` | Can extract the field, but exact training categories cannot be reliably reproduced across independent captures | Yes, to establish historical precision and same-frame semantics | Likely needed if exact float categories are retained; continuous numeric handling may generalize better |
| Missing MQTT fields | Can preserve absent fields, but safe matching requires defining whether blank means field-inapplicable, undecoded, malformed, or export omission | Needed to reproduce original packet population and missing conventions | Possibly: explicit missingness/applicability semantics may be preferable to treating all absence as zero |
| `mqtt.msg` | Can export payload bytes, but cannot ensure new payload text is an existing exact category | Original paired PCAPs/config help distinguish representation from content | Likely required if arbitrary payloads must be accepted; entails payload-derived features or principled unknown handling |

The highest-value controlled experiment is to obtain one original MQTTset PCAP and its corresponding CSV rows, run the historical exporter if available, run current TShark on the same PCAP, align by frame identity, and compare raw values, inferred scalar types, missing-field representation, timing deltas, and payload bytes.

**Section sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:172-187](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L172-L187)
- [FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md:210-234](file://FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md#L210-L234)

## Dependency Analysis
The phase 2d investigation depends on prior diagnostics and frozen model artifacts.

```mermaid
graph LR
P2D["phase_2d_investigation.py"] --> FEAT["features.json"]
P2D --> MAN["dataset_manifest.json"]
P2D --> PRE["preprocessing.joblib"]
P2D --> SRC["Original CSVs"]
P2D --> TA["Test A CSV"]
P2D --> TB["Test B CSV"]
P2D --> OUT["phase_2d_summary.json"]
REPORT["PHASE_2D_INVESTIGATION_REPORT.md"] --> P2D
TESTS["test_phase_2d_investigation.py"] --> P2D
DIAG["PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md"] --> REPORT
ROOT["FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md"] --> REPORT
PROBE["representation_probe.py"] --> DIAG
```

**Diagram sources**
- [phase_2d_investigation.py:19-25](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L19-L25)
- [phase_2d_investigation.py:543-563](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L563)
- [PHASE_2D_INVESTIGATION_REPORT.md:11-15](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L11-L15)
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md:42-69](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md#L42-L69)

**Section sources**
- [phase_2d_investigation.py:19-25](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L19-L25)
- [phase_2d_investigation.py:543-563](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L563)
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md:42-69](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md#L42-L69)

## Performance Considerations
The investigation is designed for large-scale, memory-conscious scanning:

- Original CSVs are processed in chunks of 150,000 rows.
- Timing values are accumulated in NumPy arrays and concatenated only after chunk iteration.
- Combined timing statistics are recomputed using a bounded second scan limited to the timing column.
- Payload counting uses counters and distinct sets to avoid loading entire payload vocabularies into memory unnecessarily.
- The investigation avoids heavy operations such as model prediction, normalization, or retraining.

These choices make it feasible to analyze over twelve million rows while preserving exact raw spellings and avoiding unintended rounding.

**Section sources**
- [phase_2d_investigation.py:290-395](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L290-L395)
- [phase_2d_investigation.py:672-718](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L672-L718)
- [phase_2d_investigation.py:733-764](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L733-L764)

## Troubleshooting Guide
When diagnosing future incompatibilities, follow these steps derived from the investigation:

1. **Confirm feature contract.** Verify that the extracted DataFrame has exactly the expected 33 features in the correct order.
2. **Inspect raw representation.** Check whether values are strings, empty strings, nulls, booleans, decimals, or hex text.
3. **Check missing-field semantics.** Determine whether an empty cell means field-inapplicable, undecoded, malformed, or export omission.
4. **Compare against frozen categories.** Use the saved preprocessing categories to determine whether a value is truly unseen or only representationally mismatched.
5. **Separate capture novelty from exporter mismatch.** If possible, run both historical and current exporters on the same PCAP.
6. **Avoid unsafe conversions.** Do not round timing values, substitute payload categories, or map all empties to zero without documented semantics.
7. **Record evidence.** Produce machine-readable summaries alongside human-readable reports.

Common symptoms and likely causes:

| Symptom | Likely cause | Safe next step |
|---|---|---|
| All rows rejected by validator | Raw string vs saved category mismatch | Add field-aware parsing and exact encoder checks |
| Many timing values unseen | Independent capture timing differs from training vocabulary | Compare same PCAP; consider continuous numeric handling |
| Payload values rejected | New payload content not in vocabulary | Evaluate payload-derived features or unknown-category policy |
| Empty fields fail validation | Empty string vs training null-to-zero path | Define applicability semantics and test against frozen encoder |
| Flag values mismatch | Shorter hex spelling vs zero-padded vocabulary | Canonicalize valid hex safely and verify integer equivalence |

**Section sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:155-171](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L155-L171)
- [FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md:130-178](file://FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md#L130-L178)
- [PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md:215-224](file://PHASE_2C_DETAILED_FEATURE_DIAGNOSTIC.md#L215-L224)

## Conclusion
Phase 2d establishes that MQTTGuard’s production feature extraction pipeline is incompatible with current extracted CSVs for multiple reasons:

- Raw string representation prevents exact category matching.
- Missing-field representation differs between training preprocessing and current extraction.
- Hex formatting differences affect low-cardinality flag fields.
- Timing values are sensitive to capture context and are unlikely to reproduce exact training categories across independent traces.
- Payload vocabulary is high-cardinality and rejects ordinary novel messages.

The investigation does not propose a production fix. Instead, it provides evidence that any robust solution must define explicit preprocessing semantics, validate against frozen model contracts, and prefer controlled same-PCAP comparisons over assumptions about exporter behavior. These findings inform the long-term robustness of the production pipeline by highlighting where exact categorical contracts are fragile and where feature design should anticipate unseen live traffic.

## Appendices

### Unit Tests for Investigation Helpers
The test suite verifies core helpers without accessing datasets or models:

- Decimal precision preservation for written numeric spellings.
- Timing distribution reporting for nulls, invalid values, unique counts, and written precision.
- Hex payload decoding without mutating the original string.
- Packet key normalization for integers, floats, empty strings, and NaN.
- CSV scanning grouping by packet type and field presence.

```mermaid
flowchart TD
TestStart["Run unit tests"] --> Precision["Test decimal precision"]
Precision --> Timing["Test timing distribution"]
Timing --> Payload["Test hex payload decoder"]
Payload --> PacketKey["Test packet key normalization"]
PacketKey --> CSVScan["Test CSV scan grouping"]
CSVScan --> TestEnd["All helper assertions pass"]
```

**Diagram sources**
- [test_phase_2d_investigation.py:13-16](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L13-L16)
- [test_phase_2d_investigation.py:19-32](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L19-L32)
- [test_phase_2d_investigation.py:35-44](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L35-L44)
- [test_phase_2d_investigation.py:47-51](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L47-L51)
- [test_phase_2d_investigation.py:54-91](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L54-L91)

**Section sources**
- [test_phase_2d_investigation.py:13-16](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L13-L16)
- [test_phase_2d_investigation.py:19-32](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L19-L32)
- [test_phase_2d_investigation.py:35-44](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L35-L44)
- [test_phase_2d_investigation.py:47-51](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L47-L51)
- [test_phase_2d_investigation.py:54-91](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L54-L91)