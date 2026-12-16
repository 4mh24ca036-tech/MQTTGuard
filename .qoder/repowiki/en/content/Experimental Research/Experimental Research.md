# Experimental Research

<cite>
**Referenced Files in This Document**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md)
- [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py)
- [test_representation_probe.py](file://experiments/phase_2c_representation_probe/test_representation_probe.py)
- [PHASE_2D_INVESTIGATION_REPORT.md](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md)
- [phase_2d_investigation.py](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py)
- [test_phase_2d_investigation.py](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py)
- [PHASE_3A_DECISION_SUMMARY.md](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md)
- [feature_design.json](file://experiments/phase_3a_feature_design/feature_design.json)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md)
- [FIX-01_VALIDATION_REPORT.md](file://experiments/phase_3b_golden_fixtures/FIX-01_VALIDATION_REPORT.md)
- [fixtures/FIX-01_normal_connect_publish/README.md](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/README.md)
- [fixtures/FIX-01_normal_connect_publish/fixture_manifest.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json)
- [fixtures/FIX-01_normal_connect_publish/expected_output.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json)
- [fixtures/FIX-01_normal_connect_publish/generate_and_verify.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_and_verify.py)
- [fixtures/FIX-01_normal_connect_publish/generate_fix01.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix01.py)
- [fixtures/FIX-01_normal_connect_publish/generate_fix_01.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py)
- [fixtures/FIX-01_normal_connect_publish/validate_fix_01.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py)
- [fixtures/FIX-01_normal_connect_publish/validate_with_tshark.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_with_tshark.py)
- [fixtures/FIX-02_tcp_fragmented_pdu/GENERATION_AND_VALIDATION_REPORT.md](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/GENERATION_AND_VALIDATION_REPORT.md)
- [fixtures/FIX-02_tcp_fragmented_pdu/README.md](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/README.md)
- [fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json)
- [fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json)
- [fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py)
- [fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py)
- [fixtures/FIX-02_tcp_fragmented_pdu/validate_with_tshark.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_with_tshark.py)
- [fixtures/FIX-03_multiple_pdus_one_segment/GENERATION_AND_VALIDATION_REPORT.md](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/GENERATION_AND_VALIDATION_REPORT.md)
- [fixtures/FIX-03_multiple_pdus_one_segment/README.md](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/README.md)
- [fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json)
- [fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json)
- [fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py)
- [fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py)
- [fixtures/FIX-03_multiple_pdus_one_segment/validate_with_tshark.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_with_tshark.py)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md)
- [PHASE_3B_READINESS_ASSESSMENT.md](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md)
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
This document synthesizes MQTTGuard's experimental research phases from Phase 2C through Phase 3B. It explains the systematic investigation approach, including:

- Representation probe studies that test whether evidence-supported conversions make captured records compatible with a frozen baseline encoder.
- An incompatibility investigation that scans the full original dataset and current captures to explain why exact categorical encoding rejects new traffic.
- A feature representation design phase that proposes safer numeric, Boolean, nominal, and payload-derived representations.
- A golden fixture design for deterministic PCAP-based testing of TCP reassembly, MQTT framing, malformed packets, and missingness semantics.
- Provenance tracking of dataset sources, including recovered MQTTset files, CSV-to-PCAP alignment issues, and flood-class independent-group limitations.
- Readiness assessment conclusions that guide production system design and future development directions.

The goal is to connect experimental findings to architectural decisions while keeping claims grounded in the repository's reports, scripts, fixtures, and manifests.

## Project Structure
The experimental research spans several directories under `experiments/`, plus supporting model, source, and result artifacts:

```mermaid
graph TB
subgraph "Experimental Phases"
P2C["Phase 2C<br/>Representation Probe"]
P2D["Phase 2D<br/>Incompatibility Investigation"]
P3A["Phase 3A<br/>Feature Design"]
P3B_Cap["Phase 3B<br/>Capture Identity"]
P3B_Golden["Phase 3B<br/>Golden Fixtures"]
P3B_Prov["Phase 3B<br/>Dataset Provenance"]
P3B_Pcap["Phase 3B<br/>PCAP Investigation"]
P3B_Read["Phase 3B<br/>Readiness Assessment"]
end
subgraph "Baseline Artifacts"
Features["features.json"]
Manifest["dataset_manifest.json"]
Preproc["preprocessing.py / preprocessing.joblib"]
TrainScript["train_rf.py"]
end
subgraph "Current Extractor"
Extractor["src/feature_extractor.py"]
Validator["src/feature_validator.py"]
end
P2C --> P2D
P2D --> P3A
P3A --> P3B_Golden
P3A --> P3B_Cap
P3B_Prov --> P3B_Pcap
P3B_Pcap --> P3B_Read
P3B_Cap --> P3B_Read
P3B_Golden --> P3B_Read
P2C -.-> Features
P2C -.-> Manifest
P2C -.-> Preproc
P2D -.-> Extractor
P2D -.-> Validator
```

**Diagram sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Core Components
The experimental program has six core components:

| Component | Purpose | Key Outputs |
|---|---|---|
| Phase 2C representation probe | Test whether supported hexadecimal, numeric, and Boolean conversions improve compatibility with the frozen baseline encoder without calling prediction or mutating the model. | Transformed CSVs, summary JSON, report, passing tests. |
| Phase 2D incompatibility investigation | Scan all original CSV rows and current captures to explain remaining incompatibilities in timing, missing fields, payloads, and extraction provenance. | Investigation report, summary JSON, read-only diagnostics. |
| Phase 3A feature design | Propose safer representations for all 33 original features and candidate derived features without changing the baseline. | Decision summary, structured feature contract JSON. |
| Phase 3B capture identity assessment | Evaluate available frame, stream, endpoint, client-ID, and temporal identity columns for leakage-safe evaluation grouping. | Grouping analysis, leakage risks, final verdict. |
| Phase 3B golden fixtures | Define deterministic PCAP fixtures covering normal flow, fragmentation, coalescing, out-of-order segments, retransmissions, malformed packets, and Will-enabled CONNECT. | Fixture design, manifests, expected outputs, generation/validation scripts. |
| Phase 3B provenance and readiness | Track recovered MQTTset dataset provenance, resolve CSV-to-PCAP discrepancies, and assess implementation readiness. | Provenance report, PCAP investigation report, readiness assessment. |

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Architecture Overview
The experimental architecture connects data provenance, representation diagnostics, feature design, fixture validation, and readiness gating.

```mermaid
flowchart TD
Start(["Research Entry"]) --> Provenance["Provenance Recovery<br/>CSV, PCAP, README, Scripts"]
Provenance --> ExtractionContext["Extraction Context<br/>TShark version, filters, field export"]
ExtractionContext --> BaselineEncoder["Frozen Baseline Encoder<br/>Exact category membership"]
BaselineEncoder --> Probe["Phase 2C Representation Probe"]
Probe --> Incompatibility["Phase 2D Incompatibility Investigation"]
Incompatibility --> FeatureDesign["Phase 3A Feature Design"]
FeatureDesign --> GoldenFixtures["Phase 3B Golden Fixtures"]
Provenance --> CaptureIdentity["Phase 3B Capture Identity Assessment"]
CaptureIdentity --> Readiness["Phase 3B Readiness Assessment"]
GoldenFixtures --> Readiness
Readiness --> ProductionDecisions["Production System Decisions<br/>Missingness, Unknown Values, Payload Policy, Evaluation Split"]
```

**Diagram sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Detailed Component Analysis

### Phase 2C: Isolated Representation Probe
Phase 2C performs a narrow, evidence-supported compatibility check against the saved baseline encoder. It does not call the prediction API, mutate the model, alter the production pipeline, map unknown values to fallback categories, or round `tcp.time_delta`.

Key behaviors:
- Inputs include two extracted CSVs, the saved feature list, dataset manifest, preprocessing categories, and frozen pipeline.
- Conversion families tested are hexadecimal, numeric, and Boolean; each stage applies only its family before combining all supported conversions.
- Compatibility requires all 33 feature values to be exact members of their corresponding frozen category lists.
- Empty cells and MQTT payload text are preserved; unmatched values remain unchanged.
- The probe writes transformed CSVs and a JSON summary but does not write to model/data/source/report locations, the extractor, or the API.

```mermaid
sequenceDiagram
participant Reader as "Probe Runner"
participant CSV as "Test A / Test B CSVs"
participant Schema as "features.json / dataset_manifest.json"
participant Encoder as "Frozen Category Encoder"
participant Summary as "Summary JSON"
Reader->>CSV : Load original extracted rows
Reader->>Schema : Load feature names, dtypes, categories
Reader->>Reader : Apply hex conversion where supported
Reader->>Reader : Apply numeric parse without rounding
Reader->>Reader : Apply Boolean parsing where supported
Reader->>Encoder : Check exact category membership
Encoder-->>Reader : Compatible or incompatible per feature
Reader->>Summary : Write incompatible indices and unmatched values
Reader-->>Reader : Do not call prediction API or modify model
```

**Diagram sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [representation_probe.py:1-200](file://experiments/phase_2c_representation_probe/representation_probe.py#L1-L200)
- [test_representation_probe.py:1-200](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L1-L200)

Findings:
- Zero records in Test A and Test B became fully compatible after all supported conversions.
- Many `tcp.time_delta` values remained outside the exact vocabulary because no justified rounding rule was established.
- Many MQTT-specific fields were empty for packet types that do not define them.
- Two nonempty payload examples were unseen by the saved payload vocabulary.

Conclusion:
- The probe establishes encoder compatibility, not prediction quality.
- Prediction testing is not justified until at least one record becomes fully compatible.
- Any experimental conversion rules must be reviewed before model prediction.

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [representation_probe.py:1-200](file://experiments/phase_2c_representation_probe/representation_probe.py#L1-L200)
- [test_representation_probe.py:1-200](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L1-L200)

### Phase 2D: Remaining Feature Incompatibility Investigation
Phase 2D is a read-only diagnostic that scans all 12,081,179 original MQTTset rows and examines the Phase 2C test captures. It does not normalize values, run predictions, or modify existing model or pipeline files.

Major investigations:

| Investigation | Focus | Key Finding |
|---|---|---|
| A | `tcp.time_delta` | TShark defines it as relative time within a TCP stream; training fills nulls with zero and stores float64; independent captures have many distinct values outside the exact vocabulary. |
| B | Missing MQTT fields | Blank CSV cells become pandas nulls then numeric zero during training; current extraction preserves empty strings; many fields are packet-type dependent. |
| C | `mqtt.msg` payload | High-cardinality exact categories create a generalization barrier; new payloads will likely be rejected. |
| D | Original extraction pipeline | Historical TShark command, filters, decode-as settings, and exact export options are not recorded; current extractor behavior cannot be assumed to reproduce historical behavior. |

```mermaid
flowchart TD
Start(["Phase 2D Entry"]) --> Timing["Investigation A<br/>tcp.time_delta"]
Start --> Missing["Investigation B<br/>Missing MQTT Fields"]
Start --> Payload["Investigation C<br/>mqtt.msg Payload"]
Start --> Pipeline["Investigation D<br/>Original Extraction Pipeline"]
Timing --> Evidence["Confirmed Facts vs Reasonable Explanations"]
Missing --> Evidence
Payload --> Evidence
Pipeline --> Evidence
Evidence --> Recommendations["Recommendations by Unresolved Feature"]
```

**Diagram sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [phase_2d_investigation.py:1-200](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L1-L200)
- [test_phase_2d_investigation.py:1-200](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L1-L200)

Implications:
- Exact categorical encoding is brittle for timing, missing fields, and payloads.
- Reproducing historical extraction requires original PCAPs and exporter configuration.
- New live traffic is likely to contain unseen timing values, absent fields, and novel payloads.

**Section sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [phase_2d_investigation.py:1-200](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L1-L200)
- [test_phase_2d_investigation.py:1-200](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L1-L200)

### Phase 3A: Feature Representation Decision Summary
Phase 3A is an analysis-only design for a future feature representation. It does not implement preprocessing, run predictions, retrain the model, or alter the saved baseline.

Design principles:
- Treat all 33 original columns as exact categorical values in the baseline, but propose safer types for a future model.
- Preserve six missing/applicability states: present, valid zero, not applicable, applicable but missing, could not decode, unknown.
- Avoid treating blank fields as zero, false, empty payload, or a new category.
- Prefer numeric types for measured lengths and timing, strict Boolean parsers for flags, and nominal categories for protocol identifiers.
- Keep raw payload separate from derived payload summaries.
- Require group-aware splits, ablations, and explicit unknown-value policies.

```mermaid
classDiagram
class FeatureContract {
+string name
+string original_type
+string recommended_representation
+string applicability
+string missing_decision
+string rationale
+string risk
}
class DerivedTiming {
+string tcp_timing_raw_seconds
+string tcp_timing_signed_transform
+string tcp_timing_causal_window_statistics
}
class DerivedPayload {
+string mqtt_payload_length_bytes
+string mqtt_payload_printable_ratio
+string mqtt_payload_byte_diversity
+string mqtt_payload_byte_entropy
+string mqtt_payload_text_binary_indicators
}
FeatureContract <.. DerivedTiming : "future candidates"
FeatureContract <.. DerivedPayload : "future candidates"
```

**Diagram sources**
- [PHASE_3A_DECISION_SUMMARY.md:53-187](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L53-L187)
- [feature_design.json:1-200](file://experiments/phase_3a_feature_design/feature_design.json#L1-L200)

Key decisions:
- `tcp.time_delta` should remain unrounded numeric seconds; a monotonic signed transform may be compared as an ablation.
- TCP and MQTT flag masks should be strictly parsed and validated rather than treated as free-form hex categories.
- MQTT payload content should not rely on exact high-cardinality categories; byte-derived summaries are preferred for generalization.
- Future preprocessing must fit transforms and vocabularies only on training groups and preserve explicit missingness states.

**Section sources**
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [feature_design.json:1-200](file://experiments/phase_3a_feature_design/feature_design.json#L1-L200)

### Phase 3B: Capture Identity Assessment
Phase 3B evaluates whether available identity columns support leakage-safe evaluation across all six classes.

Findings:
- All six training CSVs contain ten requested identity-related columns, but frame numbers are file-local and TCP stream IDs overlap across files.
- Endpoint conversations and non-empty MQTT client IDs do not overlap across files in this scan, but that does not prove independent captures.
- The strongest proxy is bidirectional endpoint conversation, which matches TCP stream counts in these CSVs.
- Flood has only one stream/conversation/client-ID/hour-day bucket, so any group holdout cannot place flood examples in both training and testing.
- Source-file grouping confounds class and capture identity.
- Time-based grouping can correlate with label acquisition periods.

```mermaid
flowchart TD
Start(["Identity Columns"]) --> FileGroup["Source-File Grouping"]
Start --> StreamGroup["TCP Stream Grouping"]
Start --> EndpointGroup["Endpoint Conversation Grouping"]
Start --> ClientGroup["MQTT Client ID Grouping"]
Start --> TimeGroup["Time-Based Grouping"]
FileGroup --> Leakage["Leakage Risks"]
StreamGroup --> Leakage
EndpointGroup --> Leakage
ClientGroup --> Leakage
TimeGroup --> Leakage
Leakage --> Verdict["NOT CURRENTLY POSSIBLE TO ESTABLISH LEAKAGE-SAFE SIX-CLASS EVALUATION"]
```

**Diagram sources**
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)

Verdict:
- Defer leakage-safe six-class evaluation until independent capture/session evidence and additional flood groups are available.
- Use stream/conversation grouping as the best observed proxy, but not as proof of independent-capture generalization.

**Section sources**
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)

### Phase 3B: Golden PCAP Fixture Design
The golden fixture design defines deterministic ground-truth network captures for testing TCP reassembly, MQTT framing, error handling, and missingness semantics.

Fixture coverage includes:
- Normal CONNECT, CONNACK, PUBLISH, DISCONNECT flow.
- One PDU fragmented across multiple TCP segments.
- Multiple PDUs contained in one TCP segment.
- Out-of-order TCP segments.
- TCP retransmission with deduplication.
- Malformed MQTT fixed-header packet type.
- Malformed MQTT remaining length exceeding four bytes.
- CONNECT with Will enabled.
- CONNECT with Will disabled.

```mermaid
flowchart TD
Design["Golden Fixture Design"] --> Normal["FIX-01 Normal Flow"]
Design --> Fragment["FIX-02 Fragmented PDU"]
Design --> Coalesce["FIX-03 Multiple PDUs in One Segment"]
Design --> OOO["FIX-04 Out-of-Order Segments"]
Design --> Retx["FIX-05 Retransmission"]
Design --> MalType["FIX-06A Malformed Packet Type"]
Design --> MalLen["FIX-06B Malformed Remaining Length"]
Design --> WillOn["FIX-07 CONNECT With Will"]
Design --> WillOff["FIX-08 CONNECT Without Will"]
Normal --> Verification["Independent Verification"]
Fragment --> Verification
Coalesce --> Verification
OOO --> Verification
Retx --> Verification
MalType --> Verification
MalLen --> Verification
WillOn --> Verification
WillOff --> Verification
```

**Diagram sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:60-75](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L60-L75)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:89-633](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L89-L633)

Verification strategy:
- Multi-PDU verification must not rely on simple line counts of filtered TShark output.
- Independent verification uses detailed field export, structured JSON/PDML export, and wire-level byte inspection.
- Each fixture specifies expected TCP segments, reconstructed PDUs, diagnostic records, and feature missingness states.

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)

### Phase 3B: Golden Fixture Implementation Status
The repository contains three implemented fixtures under `experiments/phase_3b_golden_fixtures/fixtures/`:

| Fixture | Scope | Generated/Validated Assets |
|---|---|---|
| FIX-01 normal connect publish | Standard 1:1 segment-to-PDU flow | README, manifest, expected output, generation scripts, validation scripts, structural validation, TShark validation. |
| FIX-02 TCP fragmented PDU | One large PDU split across two TCP segments | Generation/validation report, README, manifest, expected output, generation script, validation scripts, structural/TShark validation. |
| FIX-03 multiple PDUs one segment | Four PDUs packed into one TCP segment | Generation/validation report, README, manifest, expected output, generation script, validation scripts, structural/TShark validation. |

```mermaid
graph TB
FIX01["FIX-01_normal_connect_publish"]
FIX02["FIX-02_tcp_fragmented_pdu"]
FIX03["FIX-03_multiple_pdus_one_segment"]
FIX01 --> Manifest01["fixture_manifest.json"]
FIX01 --> Expected01["expected_output.json"]
FIX01 --> Gen01["generate_fix_*.py"]
FIX01 --> Validate01["validate_fix_*.py"]
FIX01 --> Tshark01["validate_with_tshark.py"]
FIX02 --> Manifest02["fixture_manifest.json"]
FIX02 --> Expected02["expected_output.json"]
FIX02 --> Gen02["generate_fix_02.py"]
FIX02 --> Validate02["validate_fix_02.py"]
FIX02 --> Tshark02["validate_with_tshark.py"]
FIX03 --> Manifest03["fixture_manifest.json"]
FIX03 --> Expected03["expected_output.json"]
FIX03 --> Gen03["generate_fix_03.py"]
FIX03 --> Validate03["validate_fix_03.py"]
FIX03 --> Tshark03["validate_with_tshark.py"]
```

**Diagram sources**
- [fixtures/FIX-01_normal_connect_publish/fixture_manifest.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/expected_output.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/generate_fix01.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix01.py#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/generate_fix_01.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/validate_fix_01.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/validate_with_tshark.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_with_tshark.py#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/validate_with_tshark.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_with_tshark.py#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/validate_with_tshark.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_with_tshark.py#L1-L200)

Validation status:
- FIX-01 has a dedicated validation report and multiple generation/validation scripts.
- FIX-02 and FIX-03 have generation/validation reports, manifests, expected outputs, and TShark-based validation scripts.
- These fixtures provide reproducible scenarios for TCP reassembly, multi-PDU packing, and malformed/error handling once executed in a pinned environment.

**Section sources**
- [FIX-01_VALIDATION_REPORT.md:1-200](file://experiments/phase_3b_golden_fixtures/FIX-01_VALIDATION_REPORT.md#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/README.md:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/README.md#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/fixture_manifest.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/expected_output.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/generate_and_verify.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_and_verify.py#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/generate_fix01.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix01.py#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/generate_fix_01.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/validate_fix_01.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L1-L200)
- [fixtures/FIX-01_normal_connect_publish/validate_with_tshark.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_with_tshark.py#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/GENERATION_AND_VALIDATION_REPORT.md:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/GENERATION_AND_VALIDATION_REPORT.md#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/README.md:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/README.md#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L1-L200)
- [fixtures/FIX-02_tcp_fragmented_pdu/validate_with_tshark.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_with_tshark.py#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/GENERATION_AND_VALIDATION_REPORT.md:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/GENERATION_AND_VALIDATION_REPORT.md#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/README.md:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/README.md#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L1-L200)
- [fixtures/FIX-03_multiple_pdus_one_segment/validate_with_tshark.py:1-200](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_with_tshark.py#L1-L200)

### Phase 3B: Dataset Provenance and PCAP Investigation
The recovered MQTTset package provides source PCAP and CSV files, a dataset README, Python preprocessing/augmentation scripts, and requirements. However, it does not contain the exact PCAP-to-CSV extraction command, TShark version/configuration, display filter, field-export configuration, or capture/session manifest.

Key provenance findings:
- The README identifies TShark as the feature extraction tool and IoT-Flock/MQTTSA as related tools.
- No PCAP-to-CSV script was found; the recovered scripts consume pre-existing CSVs.
- `legitimate_1w.csv` has 11,915,716 rows, while the previously reported streaming frame count for `capture_1w.pcap` was 9,889,928 frames. The difference is unresolved.
- Only one flood-named raw capture and one flood-named CSV exist; augmentation repeats rows but does not create independent flood sessions.
- Five smaller PCAPs match CSV row and stream counts; the legitimate capture mismatch remains material.
- The flood PCAP has one TCP stream, confirming only one observed stream, not independent flood sessions.

```mermaid
flowchart TD
Recovered["Recovered MQTTset Package"] --> Docs["README and Scripts"]
Recovered --> PCAPs["Six Raw PCAP/PCAPNG Files"]
Recovered --> CSVs["Six Source CSV Files"]
Docs --> Limitation["No Historical Export Command"]
PCAPs --> Counts["Frame and Stream Counts"]
CSVs --> Alignment["CSV-to-PCAP Alignment"]
Counts --> Discrepancy["Legitimate Row Mismatch"]
Alignment --> Discrepancy
Discrepancy --> FloodLimitation["Flood Has One Observed Stream"]
FloodLimitation --> Recommendation["Defer Leakage-Safe Six-Class Evaluation"]
```

**Diagram sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)

**Section sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)

### Phase 3B: Readiness Assessment
The readiness assessment concludes **NOT READY** for Phase 3B implementation.

Blocking conditions:
- Historical MQTTset PCAP/export provenance is unavailable.
- Derived feature definitions and packet/missingness rules are not yet deterministic.
- Available data does not establish independent capture/session groups.
- Unknown-value and raw-payload policies are not approved.
- No explicit authorization to begin Phase 3B implementation was found.

```mermaid
flowchart TD
Start(["Phase 3B Readiness"]) --> Data["Data and Capture Evidence"]
Start --> Contract["Feature Contract"]
Start --> Extraction["Deterministic Feature Extraction"]
Start --> Split["Leakage-Safe Data Splitting"]
Start --> Eval["Preprocessing and Evaluation"]
Start --> Auth["Authorization and Baseline Protection"]
Data --> NotReady["NOT READY"]
Contract --> NotReady
Extraction --> NotReady
Split --> NotReady
Eval --> NotReady
Auth --> NotReady
```

**Diagram sources**
- [PHASE_3B_READINESS_ASSESSMENT.md:32-41](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L32-L41)

**Section sources**
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Dependency Analysis
The experimental phases depend on prior evidence and constrain later implementation:

```mermaid
graph LR
Provenance["Dataset Provenance"] --> ExtractionContext["Extraction Context"]
ExtractionContext --> Baseline["Frozen Baseline Encoder"]
Baseline --> Probe["Phase 2C Probe"]
Probe --> Incompatibility["Phase 2D Investigation"]
Incompatibility --> Design["Phase 3A Feature Design"]
Design --> Fixtures["Phase 3B Golden Fixtures"]
Provenance --> Identity["Phase 3B Capture Identity"]
Identity --> Readiness["Phase 3B Readiness"]
Fixtures --> Readiness
```

**Diagram sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

Coupling and cohesion observations:
- Phase 2C and Phase 2D are tightly coupled to the saved baseline encoder and current extractor behavior.
- Phase 3A decouples design from implementation, preserving the baseline while proposing a future contract.
- Phase 3B golden fixtures are designed to validate future extraction logic independently of the baseline.
- Provenance and capture identity assessments gate evaluation validity rather than feature computation.

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Performance Considerations
The experimental documentation emphasizes correctness and reproducibility over raw throughput:

- Exact categorical encoding is computationally cheap but fails on unseen values, making it unsuitable as the sole generalization mechanism for payloads and timing.
- Numeric timing and payload summaries generalize better but require careful unit definition, causal windowing, and leakage controls.
- Golden fixtures exercise edge cases such as fragmentation, coalescing, reordering, retransmission, and malformed packets; these are important for robustness even if they are not frequent in normal traffic.
- Provenance recovery and group-aware splitting add upfront cost but prevent misleading evaluation results.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common experimental issues and how the repository documents them:

| Issue | Symptom | Recommended Action |
|---|---|---|
| Frozen encoder rejects new records | Exact category lookup fails for `tcp.time_delta`, `mqtt.msg`, or other features. | Use Phase 3A proposed numeric/Boolean/nominal representations and explicit unknown-value policy. |
| Missing MQTT fields cause ambiguity | Blank cells differ between training preprocessing and current extraction. | Preserve six missingness states; do not treat blanks as zero or false. |
| Payload novelty blocks prediction | New MQTT payloads are unseen in the 49,962-category vocabulary. | Derive payload summaries instead of relying on exact payload categories. |
| Fixture PDU count mismatches | Simple filtered TShark line counts do not match expected PDU counts. | Use multi-occurrence field export or structured JSON/PDML export for verification. |
| Flood evaluation leaks or lacks support | Only one stream/conversation exists for flood. | Defer leakage-safe six-class evaluation until independent flood groups are available. |
| CSV-to-PCAP counts disagree | Legitimate CSV has more rows than reported PCAP frames. | Seek upstream metadata, checksums, or row/frame mappings without rescanning the large PCAP. |

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:100-124](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L100-L124)
- [PHASE_2D_INVESTIGATION_REPORT.md:155-187](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L155-L187)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:636-710](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L710)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:165-211](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L165-L211)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:99-142](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L99-L142)

## Conclusion
MQTTGuard's experimental research demonstrates a disciplined progression from representation diagnostics to feature design, fixture-based validation, provenance recovery, and readiness gating.

Key takeaways:
- Phase 2C showed that supported representation conversions alone do not make independent captures compatible with the frozen baseline encoder.
- Phase 2D explained why exact categorical encoding is brittle for timing, missing fields, and payloads, and identified missing historical extraction provenance.
- Phase 3A proposed safer feature representations, explicit missingness states, and evaluation practices without altering the baseline.
- Phase 3B golden fixtures define deterministic ground truth for TCP reassembly, MQTT framing, malformed packets, and conditional field applicability.
- Phase 3B provenance and PCAP investigations confirmed strong alignment for five smaller captures but left the legitimate CSV-to-PCAP discrepancy and flood independent-group limitation unresolved.
- Phase 3B readiness assessment concluded NOT READY, requiring user decisions on evidence recovery, feature contracts, missingness/unknown policies, evaluation splits, and implementation authorization.

These findings inform production system design by favoring:
- Numeric and Boolean representations over brittle exact hex/string categories.
- Explicit missingness and unknown-value handling over silent coercion.
- Byte-derived payload summaries over exact payload categories.
- Deterministic golden fixtures for transport and protocol edge cases.
- Group-aware evaluation splits backed by verified capture/session provenance.

Future development should prioritize resolving provenance, approving the feature contract, implementing deterministic extraction, establishing leakage-safe splits, and authorizing a separate Phase 3B experiment location while keeping the saved baseline intact.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Appendix A: Research Phase Timeline Summary

| Phase | Objective | Outcome |
|---|---|---|
| 2C | Test evidence-supported representation conversions against the frozen encoder. | No records became fully compatible; prediction testing not justified. |
| 2D | Investigate remaining incompatibilities across the full dataset. | Identified timing, missing-field, payload, and provenance barriers. |
| 3A | Propose safer feature representations and evaluation practices. | Produced decision summary and structured feature contract. |
| 3B Capture Identity | Assess available identity columns for leakage-safe evaluation. | Deferred evaluation until independent groups are established. |
| 3B Golden Fixtures | Define deterministic PCAP fixtures for reassembly and framing. | Designed nine fixtures; three implemented with manifests and validation assets. |
| 3B Provenance | Track recovered dataset sources and CSV-to-PCAP alignment. | Confirmed partial alignment; unresolved legitimate mismatch and flood limitation. |
| 3B Readiness | Gate implementation until blocking conditions are resolved. | Final verdict: NOT READY. |

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:1-776](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L1-L776)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)