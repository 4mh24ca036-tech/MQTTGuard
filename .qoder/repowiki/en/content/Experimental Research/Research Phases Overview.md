# Research Phases Overview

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
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md)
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

## Introduction
This document explains MQTTGuard’s research trajectory from phase 2c through phase 3b and shows how each phase informed the next. The progression moves from a narrow representation probe to incompatibility diagnosis, then to feature design decisions, capture/session identity analysis, original PCAP investigation, dataset provenance tracking, and finally a readiness assessment for production-ready development.

The key message is that MQTTGuard did not jump directly into implementation. Instead, it first established what was known about the baseline model’s exact categorical preprocessing, where new captures failed compatibility, which features were problematic, and whether evaluation groups could be trusted. Only after these questions were documented did Phase 3A propose a future feature contract and Phase 3B assess whether the project was ready to implement and evaluate a new pipeline.

## Project Structure
The relevant research artifacts are organized by experiment phase under `experiments/`. Each phase contains a report documenting findings, and many phases also include scripts and tests used to generate evidence without modifying the production baseline.

```mermaid
graph TB
P2C["Phase 2C<br/>Representation Probe"] --> P2D["Phase 2D<br/>Incompatibility Investigation"]
P2D --> P3A["Phase 3A<br/>Feature Design Decisions"]
P3A --> P3B_Capture["Phase 3B Capture Identity"]
P3A --> P3B_PCAP["Phase 3B PCAP Investigation"]
P3B_PCAP --> P3B_Provenance["Phase 3B Dataset Provenance"]
P3B_Capture --> P3B_Readiness["Phase 3B Readiness Assessment"]
P3B_Provenance --> P3B_Readiness
```

**Diagram sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Core Components
MQTTGuard’s research across these phases can be understood as six linked components:

| Phase | Component | Purpose | Key outcome |
|---|---|---|---|
| 2c | Representation probe | Test whether supported hexadecimal, numeric, and Boolean conversions make two independent test CSVs compatible with the frozen baseline encoder. | No record became fully compatible; timing, missing fields, and payload categories remained incompatible. |
| 2d | Incompatibility investigation | Diagnose why `tcp.time_delta`, missing MQTT fields, and `mqtt.msg` do not match the saved baseline vocabulary. | Identified high-cardinality exact categories, stream-relative timing semantics, and unknown historical export settings. |
| 3a | Feature design | Propose a future representation contract for all 33 original features and candidate derived features. | Recommended numeric timing, strict flag masks, explicit missingness states, and byte-derived payload summaries instead of exact payload categories. |
| 3b capture identity | Session grouping analysis | Determine whether frame, stream, endpoint, client ID, or time metadata supports leakage-safe evaluation. | Concluded that a leakage-safe six-class split cannot currently be established. |
| 3b PCAP investigation | Original capture verification | Verify recovered PCAPs, frame counts, TCP streams, and MQTT-frame counts. | Confirmed one flood stream and a count discrepancy for the legitimate capture. |
| 3b provenance | Dataset lineage tracking | Trace what the recovered package documents versus what is missing. | Found TShark-based extraction context but no exact exporter command, row mapping, or flood-generation details. |
| 3b readiness | Implementation gate | Assess whether Phase 3B should proceed to deterministic extraction, splitting, preprocessing, and evaluation. | Final verdict: NOT READY until evidence, contracts, and authorization are settled. |

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Architecture Overview
The research architecture is intentionally staged so that later phases depend on earlier evidence rather than assumptions.

```mermaid
flowchart TD
Start(["Start: Baseline Model and Frozen Preprocessing"]) --> Probe["Phase 2C Representation Probe"]
Probe --> Diagnosis["Phase 2D Incompatibility Investigation"]
Diagnosis --> Design["Phase 3A Feature Design Contract"]
Design --> Identity["Phase 3B Capture and Session Identity"]
Design --> PCAP["Phase 3B PCAP Investigation"]
PCAP --> Provenance["Phase 3B Dataset Provenance Tracking"]
Identity --> Readiness["Phase 3B Readiness Assessment"]
Provenance --> Readiness
Readiness --> Decision{"Ready for Phase 3B Implementation?"}
Decision --> |No| Defer["Defer evaluation and implementation until evidence and contracts are approved"]
Decision --> |Yes| Implement["Proceed with deterministic extraction, group-aware splitting, and experimental model development"]
```

**Diagram sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Detailed Component Analysis

### Phase 2C: Isolated Representation Probe
Phase 2c tested only evidence-supported representation conversions against the frozen baseline encoder. It did not call the prediction API, mutate the model, or alter the production pipeline. Its inputs included two extracted CSVs, the saved feature list, dataset manifest, preprocessing categories, and frozen pipeline.

The probe applied hexadecimal, numeric, and Boolean conversions separately and together. For both Test A and Test B, zero records became fully compatible after all supported conversions. Many MQTT fields remained empty because they are packet-type-specific, while `tcp.time_delta` had many values outside the exact training vocabulary and `mqtt.msg` contained unseen payload text.

```mermaid
flowchart TD
Input["Test CSVs + Saved Baseline Artifacts"] --> Convert["Apply Supported Conversions<br/>Hexadecimal / Numeric / Boolean"]
Convert --> Check["Check Exact Category Membership"]
Check --> Compatible{"All 33 Features Matched?"}
Compatible --> |No| Report["Record Unmatched Features and Values"]
Compatible --> |Yes| PredictionGate["Only then consider experimental prediction review"]
Report --> Conclusion["No full compatibility found"]
```

**Diagram sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [representation_probe.py:1-200](file://experiments/phase_2c_representation_probe/representation_probe.py#L1-L200)
- [test_representation_probe.py:1-200](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L1-L200)

Key decisions and rationale:
- Keep the probe read-only and isolated from prediction and model files.
- Preserve empty cells and payload bytes-as-hex text.
- Do not map unknown values to fallback categories.
- Treat `tcp.time_delta` as float64 without rounding.
- Use exact category membership as the compatibility criterion.

Impact:
- Established that representation conversion alone does not solve the baseline’s generalization barrier.
- Justified deeper investigation into timing semantics, missing-field behavior, and payload representation.

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [representation_probe.py:1-200](file://experiments/phase_2c_representation_probe/representation_probe.py#L1-L200)
- [test_representation_probe.py:1-200](file://experiments/phase_2c_representation_probe/test_representation_probe.py#L1-L200)

### Phase 2D: Remaining Feature Incompatibility Investigation
Phase 2d expanded the scope from compatibility checking to a read-only diagnostic of the full training data and the two test CSVs. It examined three main areas: `tcp.time_delta`, missing MQTT fields, and `mqtt.msg`.

For `tcp.time_delta`, the investigation confirmed that TShark reports it as relative time within a TCP stream, that the training manifest records it as float64 after filling nulls with zero, and that the full source has 23,393 distinct values. Independent capture values often fell outside the exact vocabulary, and no justified rounding rule existed.

For missing MQTT fields, the investigation distinguished between blank CSV cells parsed as pandas nulls (filled with zero during training) and current extraction preserving empty strings. It also mapped which MQTT fields are expected for CONNECT, CONNACK, PUBLISH, SUBSCRIBE, SUBACK, PINGREQ/PINGRESP, DISCONNECT, and TCP frames without decoded MQTT.

For `mqtt.msg`, the investigation highlighted that the source contains nearly 50,000 distinct non-null payload values and that exact category encoding will reject ordinary novel payloads.

```mermaid
flowchart TD
Start2D["Read Full Training CSVs + Test CSVs"] --> TimeDelta["Investigate tcp.time_delta"]
Start2D --> MissingFields["Investigate Missing MQTT Fields"]
Start2D --> Payload["Investigate mqtt.msg"]
TimeDelta --> TimingFindings["Stream-relative delta<br/>High cardinality<br/>No safe rounding"]
MissingFields --> FieldFindings["Packet-type applicability<br/>Null vs empty mismatch"]
Payload --> PayloadFindings["High-cardinality exact categories<br/>New payloads rejected"]
TimingFindings --> Synthesis["Synthesize root causes"]
FieldFindings --> Synthesis
PayloadFindings --> Synthesis
Synthesis --> Recommendations["Recommend new numeric/timing handling,<br/>explicit missingness policy,<br/>payload summary features"]
```

**Diagram sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [phase_2d_investigation.py:1-200](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L1-L200)
- [test_phase_2d_investigation.py:1-200](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L1-L200)

Key decisions and rationale:
- Treat the investigation as read-only.
- Do not normalize values or modify the model/pipeline.
- Separate confirmed facts from reasonable explanations.
- Identify original PCAPs and exporter configuration as required evidence.
- Recommend numeric timing, packet-aware missingness, and payload summaries.

Impact:
- Provided the technical foundation for Phase 3A’s feature contract.
- Clarified that the baseline’s exact categorical approach is brittle for live traffic.

**Section sources**
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [phase_2d_investigation.py:1-200](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L1-L200)
- [test_phase_2d_investigation.py:1-200](file://experiments/phase_2d_incompatibility_investigation/test_phase_2d_investigation.py#L1-L200)

### Phase 3A: Feature Representation Decision Summary
Phase 3A produced an analysis-only design for a future MQTTGuard feature representation. It kept the baseline schema, model, vocabularies, API, extractor, datasets, and artifacts unchanged. Its machine-readable decisions are stored in `feature_design.json`, and its narrative decisions are summarized in the Markdown file.

The design recommended:
- Strict parsing for TCP and MQTT flag masks with documented Boolean bits.
- Unrounded numeric seconds for timing, with optional monotonic transforms fitted only on training folds.
- Causal per-stream window statistics only if carefully defined and leakage-tested.
- Explicit missing/applicability/decode status states instead of treating blanks as zero.
- Byte-derived payload summaries such as length, printable ratio, diversity, entropy, and text/binary indicators.
- Nominal categories for protocol identifiers and codes, with explicit unknown policies.
- Evaluation practices including macro F1, balanced accuracy, per-class metrics, fixed confusion matrix order, support, coverage/rejection reporting, and ablations.

```mermaid
classDiagram
class FeatureContract {
+string feature_name
+string recommended_type
+string missing_applicability_policy
+string rationale
+string risk
}
class DerivedFeature {
+string name
+string description
+string generalization_limitation
}
class MissingState {
+string state
+string meaning
}
class PacketApplicability {
+string packet_type
+string expected_fields
}
FeatureContract --> MissingState : "uses"
FeatureContract --> PacketApplicability : "applies to"
DerivedFeature --> MissingState : "respects"
```

**Diagram sources**
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [feature_design.json:1-200](file://experiments/phase_3a_feature_design/feature_design.json#L1-L200)

Key decisions and rationale:
- Do not round `tcp.time_delta` to the baseline vocabulary.
- Do not treat all blanks as zero, false, empty payload, or unknown category.
- Preserve raw payload bytes for research while deriving safer summaries.
- Fit transforms and vocabularies only on training groups.
- Require separate authorization before any Phase 3B implementation.

Impact:
- Turned Phase 2D findings into a structured future schema.
- Set entry conditions for Phase 3B, including provenance recovery, feature contract approval, deterministic derived-feature definitions, capture/session-aware splits, preprocessing policies, and artifact isolation.

**Section sources**
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [feature_design.json:1-200](file://experiments/phase_3a_feature_design/feature_design.json#L1-L200)

### Phase 3B: Capture and Session Identity Assessment
Phase 3B’s capture identity assessment analyzed available identity-related columns in the six training CSVs: frame number, epoch timestamp, TCP stream, IP endpoints, ports, MQTT client ID, protocol name, and version. It compared grouping methods: source-file grouping, TCP stream grouping, endpoint grouping, MQTT client grouping, time-based grouping, and deferring evaluation.

The strongest proxy was bidirectional endpoint conversation, which matched TCP stream counts in these CSVs. However, the flood class had only one stream, one endpoint conversation, one non-empty client ID, and one UTC hour/day bucket. Because each CSV corresponds to one class, source-file grouping confounds file identity with label identity. Stream grouping risks session leakage, and time grouping risks temporal confounding.

```mermaid
flowchart TD
Start3B["Available Identity Columns"] --> Methods["Compare Grouping Methods"]
Methods --> FileGroup["Source-file grouping"]
Methods --> StreamGroup["TCP stream grouping"]
Methods --> EndpointGroup["Endpoint conversation grouping"]
Methods --> ClientGroup["MQTT client grouping"]
Methods --> TimeGroup["Time-based grouping"]
FileGroup --> RiskFile["Confounds file with class"]
StreamGroup --> RiskStream["Session leakage possible"]
EndpointGroup --> RiskEndpoint["May merge/reuse identities over time"]
ClientGroup --> RiskClient["Sparse and incomplete"]
TimeGroup --> RiskTime["Temporal confounding"]
RiskFile --> Verdict["Leakage-safe six-class split not currently possible"]
RiskStream --> Verdict
RiskEndpoint --> Verdict
RiskClient --> Verdict
RiskTime --> Verdict
```

**Diagram sources**
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)

Key decisions and rationale:
- Do not claim leakage-safe evaluation from the current CSVs.
- Treat stream/conversation grouping as the best observed proxy, but insufficient for flood.
- Defer primary evaluation until capture/session provenance and additional flood groups are available.
- Use file identity as provenance metadata, not proof of capture independence.

Impact:
- Prevented premature validation claims.
- Directed later work toward provenance recovery and independent-group acquisition.

**Section sources**
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)

### Phase 3B: Original PCAP Investigation
Phase 3B investigated the recovered MQTTset PCAPs using TShark 4.6.9. Five smaller captures were verified successfully; their total frame counts and unique TCP stream counts matched previously investigated CSV row and stream counts. MQTT-frame counts were counted by the `mqtt` display filter and cross-checked against non-empty `mqtt.msgtype`; the two methods agreed for those files.

The large legitimate capture caused a memory allocation error in a full/non-streaming attempt. A previously reported streaming frame count was not rerun due to instructions. The recovered flood PCAP confirmed exactly one TCP stream, matching `flood.csv`. This confirmed one observed flood stream but did not resolve the independent-group limitation.

```mermaid
sequenceDiagram
participant Investigator as "Investigator"
participant TShark as "TShark 4.6.9"
participant PCAP as "Recovered PCAP"
participant CSV as "Corresponding CSV"
Investigator->>TShark : Count total frames
TShark-->>Investigator : Total frame count
Investigator->>TShark : Count MQTT frames
TShark-->>Investigator : MQTT frame count
Investigator->>CSV : Compare rows and tcp.stream
CSV-->>Investigator : Row and stream counts
Investigator->>Investigator : Compare PCAP and CSV evidence
Investigator-->>Investigator : Record verified results and unknowns
```

**Diagram sources**
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)

Key decisions and rationale:
- Use streaming mode for large captures when necessary.
- Distinguish total frames from MQTT-filtered frames.
- Avoid rescanning the large legitimate PCAP when instructed.
- Keep PCAP bytes unchanged.
- Do not claim independent capture/session validation from a single flood stream.

Impact:
- Strengthened confidence in five smaller captures’ row populations.
- Highlighted unresolved provenance for the legitimate capture.
- Reinforced the need for additional independently identified flood sessions.

**Section sources**
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)

### Phase 3B: Dataset Provenance Tracking
Phase 3B tracked the provenance of the recovered MQTTset package. The README says features were extracted from PCAPs with TShark and references IoT-Flock and MQTTSA. However, the package did not contain a script or command showing how a PCAP was converted to a CSV, nor did it document TShark version/configuration, packet filter, field-export configuration, capture/session manifest, or flood-generation command.

The investigation also traced the legitimate CSV-to-PCAP row discrepancy: the CSV had 11,915,716 rows while the previously reported streaming frame count for the corresponding PCAP was 9,889,928, a difference of 2,025,788. The recovered Python scripts consumed existing CSVs and did not create them from PCAPs. Flood augmentation repeated rows from the existing flood CSV, which does not create independent sessions.

```mermaid
flowchart TD
Package["Recovered MQTTset Package"] --> Docs["README and Scripts"]
Docs --> TSharkClaim["Claims TShark-based extraction"]
Docs --> CSVProcessing["CSV-processing scripts"]
Package --> PCAPs["Six PCAP/PCAPNG files"]
Package --> CSVs["Six source CSV files"]
TSharkClaim --> MissingConfig["Missing exact exporter command/settings"]
CSVProcessing --> RowAugmentation["Row augmentation, not new captures"]
PCAPs --> LegitimateMismatch["Legitimate CSV vs PCAP row discrepancy"]
CSVs --> FloodLimitation["One observed flood stream"]
MissingConfig --> Recommendation["Seek upstream metadata/logs/mappings"]
RowAugmentation --> Recommendation
LegitimateMismatch --> Recommendation
FloodLimitation --> Recommendation
```

**Diagram sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)

Key decisions and rationale:
- Do not infer exact provenance from filenames or README prose alone.
- Treat row augmentation as dataset preparation, not independent capture generation.
- Preserve the baseline and source data unchanged.
- Seek authoritative upstream metadata, checksums, logs, and row/frame mappings.

Impact:
- Clarified what is known about MQTTset’s lineage.
- Reinforced that provenance recovery must precede leakage-safe evaluation.

**Section sources**
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)

### Phase 3B: Readiness Assessment
Phase 3B’s readiness assessment evaluated whether MQTTGuard was ready to proceed to deterministic extraction, leakage-safe splitting, preprocessing, and evaluation. It reviewed Phase 3A design, Phase 2C/2D investigations, saved baseline inputs and behavior, and current extractor documentation.

The assessment concluded NOT READY. It identified six conditions: data and capture evidence, feature contract, deterministic feature extraction, leakage-safe data splitting, preprocessing and evaluation, and authorization/baseline protection. Several were partially ready or required user decisions.

```mermaid
flowchart TD
StartReadiness["Phase 3B Readiness Request"] --> Review["Review Design, Investigations, Baseline, Extractor"]
Review --> Conditions["Evaluate Six Readiness Conditions"]
Conditions --> DataEvidence["Data and capture evidence"]
Conditions --> Contract["Feature contract"]
Conditions --> Extraction["Deterministic extraction"]
Conditions --> Splitting["Leakage-safe splitting"]
Conditions --> Preprocessing["Preprocessing and evaluation"]
Conditions --> Authorization["Authorization and baseline protection"]
DataEvidence --> NotReady["NOT READY"]
Contract --> NotReady
Extraction --> NotReady
Splitting --> NotReady
Preprocessing --> NotReady
Authorization --> NotReady
NotReady --> NextSteps["Resolve blockers, approve decisions, obtain authorization"]
```

**Diagram sources**
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

Key decisions and rationale:
- Keep the baseline read-only.
- Approve explicit unknown-value, missingness, payload, and evaluation policies.
- Prefer capture/session/device/campaign group holdouts.
- Predeclare metrics, ablations, support thresholds, and acceptance criteria.
- Obtain separate Phase 3B implementation authorization.

Impact:
- Provided a clear gate before production-oriented implementation.
- Ensured that future work would be evidence-driven, leakage-safe, and explicitly bounded.

**Section sources**
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Dependency Analysis
The phases form a dependency chain where later work depends on earlier evidence.

```mermaid
graph LR
Baseline["Baseline Model and Frozen Preprocessing"] --> P2C["Phase 2C Probe"]
P2C --> P2D["Phase 2D Investigation"]
P2D --> P3A["Phase 3A Feature Design"]
P3A --> P3B_Capture["Phase 3B Capture Identity"]
P3A --> P3B_PCAP["Phase 3B PCAP Investigation"]
P3B_PCAP --> P3B_Provenance["Phase 3B Provenance"]
P3B_Capture --> P3B_Readiness["Phase 3B Readiness"]
P3B_Provenance --> P3B_Readiness
```

**Diagram sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

Coupling and cohesion observations:
- Each phase produces a focused artifact: probe output, diagnostic report, feature contract, identity analysis, PCAP verification, provenance report, and readiness gate.
- Later phases reuse earlier conclusions rather than re-proving them.
- The strongest coupling is between Phase 2D and Phase 3A, and between Phase 3A and Phase 3B readiness.
- External dependencies include TShark/Wireshark behavior, MQTT protocol semantics, and the unavailable historical MQTTset exporter configuration.

Potential circular dependencies:
- None were identified in the research artifacts. The flow is strictly forward from representation probing to readiness gating.

External integration points:
- TShark field registry and export behavior.
- MQTT control-packet semantics.
- Original dataset authors’ metadata, logs, and generation commands.

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Performance Considerations
From a research-performance perspective, the most important considerations are computational cost, reproducibility, and evaluation validity rather than inference latency.

- Phase 2C and 2D avoided heavy operations by staying read-only and focusing on diagnostics.
- Phase 3A deliberately deferred implementation to avoid accidental changes to the baseline.
- Phase 3B PCAP investigation used streaming TShark operations to handle large captures safely.
- The readiness assessment prioritized preventing costly mistakes: premature training, leakage-prone splits, and unapproved unknown-value policies.

For future production work, performance should be evaluated alongside:
- Deterministic extraction speed and memory usage.
- Per-stream state management for causal timing windows.
- Payload summarization cost for high-volume traffic.
- Group-aware splitting overhead.
- Model training and evaluation cost for multiple ablations.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their documented resolutions or mitigations include:

| Issue | Evidence | Resolution or Mitigation |
|---|---|---|
| New captures fail baseline encoder compatibility | Phase 2C found zero fully compatible records after supported conversions. | Adopt the Phase 3A feature contract and explicit unknown-category policy. |
| `tcp.time_delta` values are unseen | Phase 2D found 23,393 distinct training values and stream-relative semantics. | Use unrounded numeric seconds and train-fitted transforms; avoid rounding to baseline vocabulary. |
| Missing MQTT fields cause ambiguity | Phase 2D showed blank CSV nulls filled with zero in training, while current extraction preserves empty strings. | Encode explicit missing/applicable/undecoded states; do not collapse blanks to zero. |
| Payload categories reject new messages | Phase 2D found ~50,000 distinct payload values and exact category rejection. | Prefer byte-derived summaries and controlled ablation of raw payload. |
| Evaluation may leak session information | Phase 3B capture identity analysis showed stream overlap, sparse client IDs, and one flood group. | Defer leakage-safe six-class evaluation until provenance and independent groups are available. |
| PCAP-to-CSV alignment is uncertain | Phase 3B provenance and PCAP investigations found a legitimate CSV/PCAP row discrepancy and missing exporter config. | Seek upstream metadata/logs/mappings; preserve baseline and source data unchanged. |
| Premature implementation risk | Phase 3B readiness assessment marked the project NOT READY. | Resolve evidence, contracts, splitting, preprocessing, and authorization before implementation. |

**Section sources**
- [PHASE_2C_REPRESENTATION_PROBE_REPORT.md:1-143](file://experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md#L1-L143)
- [PHASE_2D_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3A_DECISION_SUMMARY.md:1-257](file://experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md#L1-L257)
- [PHASE_3B_CAPTURE_IDENTITY_REPORT.md:1-245](file://experiments/phase_3b_capture_identity/PHASE_3B_CAPTURE_IDENTITY_REPORT.md#L1-L245)
- [PHASE_3B_PCAP_INVESTIGATION_REPORT.md:1-193](file://experiments/phase_3b_pcap_investigation/PHASE_3B_PCAP_INVESTIGATION_REPORT.md#L1-L193)
- [PHASE_3B_DATASET_PROVENANCE_REPORT.md:1-280](file://experiments/phase_3b_provenance/PHASE_3B_DATASET_PROVENANCE_REPORT.md#L1-L280)
- [PHASE_3B_READINESS_ASSESSMENT.md:1-271](file://experiments/phase_3b_readiness/PHASE_3B_READINESS_ASSESSMENT.md#L1-L271)

## Conclusion
MQTTGuard’s research from phase 2c through phase 3b shows a deliberate evolution from observation to design to governance. Phase 2c proved that simple representation conversions were insufficient. Phase 2d diagnosed the root causes: exact categorical preprocessing, stream-relative timing, ambiguous missing fields, and high-cardinality payload categories. Phase 3a translated those diagnoses into a structured future feature contract. Phase 3b then validated whether the data and provenance supported safe evaluation, ultimately concluding that they did not yet.

The contribution to MQTTGuard’s production-ready state is foundational: it prevents unsafe assumptions, establishes a future feature contract, identifies required evidence, and sets clear gates for implementation. The next production-oriented steps should focus on recovering provenance, finalizing the feature contract, defining deterministic extraction fixtures, securing independent capture/session groups, approving preprocessing and unknown-value policies, and obtaining explicit Phase 3B authorization. Until those conditions are met, the safest path is to continue evidence collection and design refinement rather than implementing a new pipeline prematurely.

[No sources needed since this section summarizes without analyzing specific files]