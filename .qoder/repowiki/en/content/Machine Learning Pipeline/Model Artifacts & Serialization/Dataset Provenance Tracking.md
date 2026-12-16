# Dataset Provenance Tracking

<cite>
**Referenced Files in This Document**   
- [dataset_manifest.json](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json)
- [train_rf.py](file://models/rf_baseline_seed7/20261015_151127/train_rf.py)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [train_rf.py](file://models/mqtt_rf_source/train_rf.py)
- [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py)
- [phase_2d_investigation.py](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md)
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
This document explains the dataset provenance tracking system centered on `dataset_manifest.json`. The manifest records which raw CSV files were used to train a model, how many rows each source contributed, where each source begins in the concatenated training matrix, and cryptographic integrity information for each source file. It also captures per-source data types before categorical encoding, enabling later compatibility checks when new or external datasets are evaluated against an existing frozen model.

The repository implements a baseline MQTT traffic classification experiment using six labeled CSV sources derived from PCAP captures. The manifest is generated during training and consumed by downstream experiments that validate compatibility with the saved preprocessing pipeline and model artifacts.

## Project Structure
At a high level, the provenance system spans three layers:

- **Raw data layer**: Source CSVs under `data/Data/CSV`, originally extracted from PCAPs.
- **Model artifact layer**: A versioned run directory containing the trained model, preprocessing artifacts, feature contract, split indices, metrics, and the manifest.
- **Experiment layer**: Diagnostic and comparison scripts that read the manifest to verify dataset compatibility and traceability.

```mermaid
graph TB
RawPCAP["Raw PCAP files"] --> CSV["Preprocessed CSV features"]
CSV --> TrainingScript["Training script<br/>generates manifest"]
TrainingScript --> ModelRun["Versioned model run directory"]
ModelRun --> Manifest["dataset_manifest.json"]
ModelRun --> Preprocessing["Frozen preprocessing artifacts"]
ModelRun --> ModelArtifacts["Trained model and pipeline"]
Experiments["Downstream experiments"] --> Manifest
Experiments --> Preprocessing
Experiments --> ModelArtifacts
```

**Diagram sources**
- [train_rf.py:138-194](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L194)
- [train_rf.py:194-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L194-L215)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [phase_2d_investigation.py:543-604](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L604)

**Section sources**
- [train_rf.py:105-137](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L137)
- [train_rf.py:138-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L215)

## Core Components
The provenance system is built around these core elements:

| Component | Responsibility | Key fields or behavior |
|---|---|---|
| `dataset_manifest.json` | Immutable record of source CSVs used for a specific training run | Per-source file path, label, row count, concatenation offset, byte size, modification time, SHA-256 hash, and per-feature data types before category encoding |
| `preprocessing.py` | Defines the fixed feature contract, class order, source order, and frozen category encoder | 33 named features, six classes, deterministic category mapping, strict unseen-category rejection |
| `train_rf.py` | Generates the manifest, computes hashes, performs mixing and splitting, and writes all reproducibility artifacts | Manifest creation, integrity verification, seed-controlled shuffle and split, frozen pipeline serialization |
| Downstream experiments | Read the manifest to validate compatibility and traceability | Feature list validation, dtype consistency checks, vocabulary alignment, and diagnostic reporting |

**Section sources**
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)
- [preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)
- [preprocessing.py:28-78](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L78)
- [train_rf.py:138-194](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L194)

## Architecture Overview
The end-to-end provenance flow connects raw network captures to a reproducible ML experiment through explicit metadata.

```mermaid
sequenceDiagram
participant Data as "Raw PCAP"
participant Extractor as "External TShark-based extraction"
participant CSV as "Source CSV files"
participant Trainer as "train_rf.py"
participant Manifest as "dataset_manifest.json"
participant Artifacts as "Model artifacts"
participant Consumer as "Downstream experiments"
Data->>Extractor : Capture MQTT traffic
Extractor->>CSV : Export protocol features
CSV->>Trainer : Provide labeled feature rows
Trainer->>Trainer : Validate headers and features
Trainer->>Trainer : Compute SHA-256 and file metadata
Trainer->>Manifest : Write per-source provenance
Trainer->>Artifacts : Save preprocessing, split indices, model, metrics
Consumer->>Manifest : Read source identity and dtypes
Consumer->>Artifacts : Load frozen categories and pipeline
Consumer-->>Consumer : Validate compatibility and report
```

**Diagram sources**
- [train_rf.py:112-119](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L112-L119)
- [train_rf.py:138-194](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L194)
- [train_rf.py:194-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L194-L215)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [phase_2d_investigation.py:543-604](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L604)

## Detailed Component Analysis

### Dataset Manifest Schema
The manifest is a JSON array where each entry describes one source CSV included in the training concatenation.

| Field | Type | Meaning | Provenance role |
|---|---|---|---|
| `file` | String | Absolute or archive-relative path to the source CSV | Identifies the exact input artifact |
| `label` | String | Class label assigned to the source | Links raw data to model targets |
| `rows` | Integer | Number of rows in the source CSV | Enables total-row and per-class support checks |
| `source_row_offset` | Integer | Starting index of the source in the concatenated training vector | Maps global row indices back to source files |
| `bytes` | Integer | File size at read time | Supports change detection |
| `mtime_ns` | Integer | Nanosecond modification timestamp at read time | Supports change detection |
| `sha256` | String | SHA-256 digest of the entire file | Integrity verification |
| `dtypes_before_category_encoding` | Object | Mapping from feature name to pandas dtype string | Enables schema and representation compatibility checks |

The current baseline manifest contains six entries corresponding to the six MQTT traffic classes: legitimate, slowite, dos, malformed, flood, and bruteforce. Each entry includes the full set of 33 features recorded before categorical conversion.

**Section sources**
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)
- [train_rf.py:138-163](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L163)

### Manifest Generation Logic
The training script generates the manifest while iterating over the expected source files in a fixed order. For each source:

1. The script reads only the retained 33 features.
2. Missing values are filled with zero.
3. The per-feature dtype is captured before converting columns to pandas categorical type.
4. The file’s size, nanosecond modification time, and SHA-256 hash are recorded.
5. The row count and cumulative offset are appended to the manifest.
6. After all sources are processed, the script builds a global category vocabulary across all raw records before splitting.

```mermaid
flowchart TD
Start(["Start training"]) --> IterateSources["Iterate sources in fixed order"]
IterateSources --> ReadFeatures["Read 33 features with low_memory=False"]
ReadFeatures --> FillMissing["Fill missing values with zero"]
FillMissing --> CaptureDtypes["Capture dtype per feature before category encoding"]
CaptureDtypes --> ComputeHash["Compute SHA-256 and capture bytes/mtime"]
ComputeHash --> AppendManifest["Append manifest entry with rows and offset"]
AppendManifest --> MoreSources{"More sources?"}
MoreSources --> |Yes| IterateSources
MoreSources --> |No| BuildCategories["Build global category vocabulary"]
BuildCategories --> SplitData["Shuffle and split into train/test"]
SplitData --> WriteManifest["Write dataset_manifest.json"]
WriteManifest --> End(["Continue training and artifact saving"])
```

**Diagram sources**
- [train_rf.py:138-194](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L194)

**Section sources**
- [train_rf.py:138-194](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L194)
- [train_rf.py:194-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L194-L215)

### Versioning Strategy and Integrity Verification
The repository uses a combination of file-level hashing and run-time metadata to maintain dataset versioning:

- **SHA-256 hash**: Computed once per source CSV during training and stored in the manifest.
- **Byte size and modification time**: Stored alongside the hash to detect filesystem changes.
- **Fixed source order**: The manifest must match the expected concatenation order defined in preprocessing.
- **Row counts and offsets**: Enable reconstruction of the original source boundaries within the concatenated training matrix.
- **Per-feature dtypes**: Preserve the exact numeric, integer, boolean, or object representation observed before categorical encoding.

The baseline training script verifies that source files have not changed after writing the manifest by rechecking file size and modification time. Downstream experiments use the manifest’s hashes and row counts to block runs when inputs differ from the recorded baseline.

```mermaid
flowchart TD
CheckStart["Preflight check"] --> LoadManifest["Load dataset_manifest.json"]
LoadManifest --> MatchOrder["Verify source order matches preprocessing SOURCES"]
MatchOrder --> VerifyFiles["Check file existence, label, bytes, sha256"]
VerifyFiles --> HashMismatch{"Hash or size mismatch?"}
HashMismatch --> |Yes| BlockRun["Block run with identity error"]
HashMismatch --> |No| SumRows["Sum manifest rows"]
SumRows --> CompareConfig{"Total rows match config?"}
CompareConfig --> |No| BlockRun
CompareConfig --> |Yes| Proceed["Proceed with encoded training"]
```

**Diagram sources**
- [train_rf_class_weighted.py:57-133](file://experiments/train_rf_class_weighted.py#L57-L133)

**Section sources**
- [train_rf.py:46-51](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L46-L51)
- [train_rf.py:258-262](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L258-L262)
- [train_rf_class_weighted.py:57-133](file://experiments/train_rf_class_weighted.py#L57-L133)

### Relationship Between Manifest and Model Artifacts
The manifest is part of a broader artifact bundle that ensures reproducibility:

| Artifact | Purpose | Link to manifest |
|---|---|---|
| `features.json` | Fixed ordered list of 33 features | Used by consumers to validate incoming CSV schemas |
| `label_mapping.json` | Maps class names to integer labels | Ensures label ordering matches preprocessing |
| `preprocessing.joblib` | Frozen category vocabulary and preprocessing state | Consumers compare manifest dtypes and categories |
| `split_indices.npz` | Deterministic train/test row indices | Combined with manifest offsets to map predictions to source files |
| `run_config.json` | Records seeds, split parameters, source order, and environment | Cross-checked against manifest totals and source order |
| `random_forest.joblib` / `frozen_pipeline.joblib` | Trained model and preprocessing pipeline | Requires compatible feature schema and categories |

The manifest does not replace these artifacts; it complements them by anchoring the model to the exact source files and their pre-categorical representations.

**Section sources**
- [train_rf.py:194-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L194-L215)
- [train_rf.py:244-256](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L256)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)

### Traceability from PCAP to Model Training
The provenance chain is partially documented and partially inferred:

- The recovered dataset documentation states that CSV features were extracted from PCAPs using TShark and related tools.
- The current training code consumes CSVs directly; it does not invoke TShark or reconstruct PCAP-to-CSV conversion.
- The manifest records CSV-level provenance, not PCAP-level provenance.
- Candidate identity fields such as frame number, epoch timestamp, TCP stream, IP addresses, ports, and MQTT client ID exist in the source CSVs but are not retained in the 33-feature training schema.
- The investigation report highlights unresolved gaps between PCAP frame counts and CSV row counts, and notes that augmentation scripts replicate rows rather than create independent capture sessions.

```mermaid
flowchart TD
PCAP["PCAP capture"] --> TShark["TShark export"]
TShark --> CSV["Feature CSV"]
CSV --> Manifest["dataset_manifest.json"]
Manifest --> Encoder["Frozen category encoder"]
Encoder --> Model["Random Forest model"]
Note1["CSV provenance is recorded"] --> Manifest
Note2["PCAP provenance is not fully preserved"] --> CSV
Note3["Identity fields removed from training features"] --> Encoder
```

**Diagram sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-32](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L32)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:74-97](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L74-L97)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:99-142](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L99-L142)
- [train_rf.py:146-160](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L160)

**Section sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-32](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L32)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:74-97](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L74-L97)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:99-142](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L99-L142)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:193-248](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L193-L248)

### Data Split Ratios and Reproducibility
The baseline experiment uses a deterministic seed and a 70/30 train/test split:

- All six source CSVs are loaded and concatenated in a fixed order.
- Rows are shuffled with a fixed random seed.
- A 30% test split is applied without stratification.
- Train and test indices are saved so the same split can be reused by comparison experiments.
- The manifest’s `source_row_offset` values allow mapping global indices back to source files if needed.

The manifest itself does not contain split ratios; those are recorded in `run_config.json` and enforced by downstream scripts.

**Section sources**
- [train_rf.py:184-190](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L184-L190)
- [train_rf.py:200-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L200-L215)
- [train_rf_class_weighted.py:75-84](file://experiments/train_rf_class_weighted.py#L75-L84)

### Compatibility Validation Against Existing Models
Downstream experiments treat the manifest as a contract boundary:

- They load `features.json` and require exactly 33 features in the expected order.
- They load the manifest and validate its shape.
- They aggregate `dtypes_before_category_encoding` across sources and reject inconsistent training dtypes except for known flexible fields.
- They load the frozen preprocessing vocabulary and compare it with the frozen pipeline’s preprocessing step.
- They perform staged compatibility checks for hexadecimal, numeric, and Boolean representations without guessing unknown values.

```mermaid
classDiagram
class DatasetManifest {
+list entries
+string file
+string label
+int rows
+int source_row_offset
+int bytes
+int mtime_ns
+string sha256
+object dtypes_before_category_encoding
}
class PreprocessingContract {
+list FEATURES
+list CLASSES
+list SOURCES
+int SEED
+global_categories(frames)
+FrozenCategoryEncoder.transform(X)
}
class DownstreamProbe {
+load_inputs(model_dir, test_a, test_b)
+validate_features(features)
+validate_manifest(manifest)
+check_dtype_consistency(manifest)
+compare_vocabulary(categories, pipeline_categories)
}
DatasetManifest --> PreprocessingContract : "dtypes and labels validated against"
DownstreamProbe --> DatasetManifest : "reads and validates"
DownstreamProbe --> PreprocessingContract : "loads frozen categories"
```

**Diagram sources**
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)
- [preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)
- [preprocessing.py:28-78](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L78)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)

**Section sources**
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [phase_2d_investigation.py:543-604](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L604)

## Dependency Analysis
The manifest depends on several upstream contracts and is consumed by multiple components.

```mermaid
graph LR
Sources["SOURCES in preprocessing.py"] --> Trainer["train_rf.py"]
Features["FEATURES in preprocessing.py"] --> Trainer
Trainer --> Manifest["dataset_manifest.json"]
Trainer --> RunConfig["run_config.json"]
Trainer --> SplitIndices["split_indices.npz"]
Trainer --> PreprocessingJoblib["preprocessing.joblib"]
Trainer --> ModelArtifacts["random_forest.joblib / frozen_pipeline.joblib"]
Probe["representation_probe.py"] --> Manifest
Probe --> PreprocessingJoblib
Probe --> ModelArtifacts
Investigation["phase_2d_investigation.py"] --> Manifest
Investigation --> PreprocessingJoblib
WeightedExp["train_rf_class_weighted.py"] --> Manifest
WeightedExp --> RunConfig
```

**Diagram sources**
- [preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)
- [train_rf.py:138-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L215)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [phase_2d_investigation.py:543-604](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L604)
- [train_rf_class_weighted.py:57-133](file://experiments/train_rf_class_weighted.py#L57-L133)

**Section sources**
- [preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)
- [train_rf.py:138-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L215)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [phase_2d_investigation.py:543-604](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L604)
- [train_rf_class_weighted.py:57-133](file://experiments/train_rf_class_weighted.py#L57-L133)

## Performance Considerations
The manifest generation and consumption patterns emphasize memory efficiency and reproducibility:

- CSV reading uses `low_memory=False` and selects only the required features to make type inference deterministic and reduce unnecessary I/O.
- Missing values are filled before categorical conversion to avoid NaN propagation.
- Columns are converted to pandas categorical type for lossless storage compression before building the global vocabulary.
- A temporary memory-mapped matrix stores encoded features to reduce peak RAM usage during training.
- The manifest captures per-source dtypes before category encoding, avoiding expensive recomputation of historical type inference.

For large datasets, the most important performance constraint is the global category vocabulary, which sees all raw records before splitting. This improves representation stability but increases preprocessing cost compared to a strictly held-out vocabulary strategy.

**Section sources**
- [train_rf.py:146-183](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L183)
- [preprocessing.py:63-78](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L63-L78)
- [train_rf.py:200-213](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L200-L213)

## Troubleshooting Guide

### Common Manifest Validation Failures
| Symptom | Likely cause | Resolution |
|---|---|---|
| Saved feature list does not match baseline preprocessing contract | `features.json` has a different length or order | Regenerate artifacts with the same preprocessing module or update the contract explicitly |
| Label mapping order differs from baseline classes | `label_mapping.json` order does not match `CLASSES` | Restore the canonical class order |
| Source order differs from baseline preprocessing | `run_config.json` source order does not match `SOURCES` | Align configuration with the expected concatenation order |
| Dataset manifest does not contain sources in baseline concatenation order | Manifest entries are reordered or missing | Rebuild the manifest from the same source list |
| Dataset identity mismatch | SHA-256 or byte size differs from manifest | Replace the source file with the exact version recorded in the manifest |
| Missing source CSV(s) | Required file path is absent | Restore the expected CSV location or update the manifest and all dependent artifacts consistently |
| Total rows do not match config | Row counts in manifest differ from expected totals | Investigate whether rows were added, removed, or duplicated |

**Section sources**
- [train_rf_class_weighted.py:57-133](file://experiments/train_rf_class_weighted.py#L57-L133)

### Compatibility Diagnostics
When evaluating custom or external CSVs against the baseline model:

1. Confirm the CSV has exactly the 33 features in the expected order.
2. Compare the manifest’s `dtypes_before_category_encoding` with the incoming data.
3. Use the frozen preprocessing vocabulary to determine whether values are seen by the encoder.
4. Apply only evidence-supported conversions for hexadecimal, numeric, and Boolean fields.
5. Do not guess unknown categories; unknown values should remain incompatible until the vocabulary is intentionally extended.
6. Record conversion outcomes, unmatched values, and packet-type presence for audit purposes.

**Section sources**
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [representation_probe.py:314-354](file://experiments/phase_2c_representation_probe/representation_probe.py#L314-L354)
- [phase_2d_investigation.py:543-604](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L543-L604)

### PCAP-to-CSV Provenance Gaps
The repository’s investigation report identifies important gaps:

- No PCAP-to-CSV extraction command or configuration is present in the recovered package.
- Historical TShark version, display filter, field list, and row-selection policy are not fully documented.
- There is an unresolved discrepancy between CSV row counts and reported PCAP frame counts for the legitimate dataset.
- Flood augmentation replicates rows rather than creating independent capture sessions.
- Identity fields exist in CSVs but are not sufficient alone to prove independent capture/session grouping.

These gaps mean the manifest provides strong CSV-level provenance but cannot alone establish complete PCAP-level provenance.

**Section sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-32](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L32)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:74-97](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L74-L97)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:99-142](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L99-L142)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:144-178](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L144-L178)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:193-248](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L193-L248)

## Conclusion
The `dataset_manifest.json` system provides a focused and practical provenance record for CSV-level dataset inputs. It anchors each model run to exact source files, labels, row counts, concatenation positions, file integrity hashes, and pre-categorical data types. Together with the frozen preprocessing contract, split indices, and model artifacts, it supports reproducibility and compatibility validation.

However, the manifest does not replace missing PCAP-level provenance. To strengthen governance, future work should preserve capture/session identifiers, TShark export configuration, row-to-frame mappings, and independent group boundaries alongside the CSV manifest. Until then, the manifest should be treated as a necessary but incomplete link in the full data-to-model traceability chain.

## Appendices

### Creating New Manifests for Custom Datasets
To create a manifest compatible with the baseline workflow:

1. Ensure the custom CSVs use the same 33-feature schema as `features.json`.
2. Assign one label per source file from the supported class set.
3. Preserve the expected source concatenation order.
4. Record absolute or archive-relative paths matching the deployment layout.
5. Record row counts, byte sizes, nanosecond modification times, and SHA-256 hashes.
6. Record per-feature dtypes observed before categorical encoding.
7. Keep the manifest as a JSON array of entries with the documented fields.
8. Store the manifest alongside other reproducibility artifacts for the run.

If the schema evolves, introduce a new manifest version and keep old manifests immutable. Do not silently mutate existing entries; instead, add a new run directory and clearly document the schema change.

**Section sources**
- [dataset_manifest.json:1-266](file://models/rf_baseline_seed7/20261015_151127/dataset_manifest.json#L1-L266)
- [train_rf.py:138-163](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L138-L163)
- [preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)

### Validating Dataset Compatibility with Existing Models
Use this checklist before running a model evaluation:

- [ ] CSV column names and order match `features.json`.
- [ ] Number of features equals the expected count.
- [ ] Labels match the model’s class set.
- [ ] Per-feature dtypes are consistent with the manifest or intentionally documented as exceptions.
- [ ] Values are compatible with the frozen category vocabulary after supported conversions.
- [ ] Unknown categories are reviewed and not silently accepted.
- [ ] Audit logs record conversion decisions, unmatched values, and reasons.

**Section sources**
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [representation_probe.py:314-354](file://experiments/phase_2c_representation_probe/representation_probe.py#L314-L354)

### Maintaining Backward Compatibility When Dataset Schemas Evolve
Recommended practices:

- Treat the manifest as immutable per run.
- Pin feature contracts and class orders in preprocessing.
- Add new features as new runs rather than mutating existing manifests.
- Preserve old `dtypes_before_category_encoding` records for legacy compatibility checks.
- Document schema evolution in a separate changelog linked from the manifest or run directory.
- Require explicit migration logic when downstream consumers must handle multiple manifest versions.
- Avoid default coercion of unknown categories; fail fast and record diagnostics.

**Section sources**
- [preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)
- [preprocessing.py:28-78](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L78)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)

### Audit Trail and Governance Considerations
For ML model governance, the manifest should be supplemented by:

- A capture/session manifest linking frames or streams to devices, clients, attack runs, and timestamps.
- TShark export configuration, including version, display filters, field lists, and aggregation rules.
- Change logs for dataset versions, including reason codes for additions, removals, corrections, and augmentations.
- Hash chains or signed manifests for tamper-evident provenance.
- Retention policies for raw PCAPs, intermediate CSVs, manifests, and model artifacts.
- Review gates for schema changes, vocabulary extensions, and label remapping.
- Clear separation between descriptive provenance and causal claims about model behavior.

**Section sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:250-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L250-L280)
- [train_rf.py:200-215](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L200-L215)