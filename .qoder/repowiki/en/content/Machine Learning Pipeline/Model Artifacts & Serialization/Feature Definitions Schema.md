# Feature Definitions Schema

<cite>
**Referenced Files in This Document**   
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [feature_extractor.py](file://src/feature_extractor.py)
- [extract_pcap.py](file://src/extract_pcap.py)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [feature_validator.py](file://src/feature_validator.py)
- [feature_design.json](file://experiments/phase_3a_feature_design/feature_design.json)
- [FEATURE_EXTRACTION_README.md](file://FEATURE_EXTRACTION_README.md)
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
This document defines the 33-feature schema used by the MQTTGuard Random Forest model. The schema is declared in `features.json` and implemented as a fixed feature order in both the TShark-based extractor and the frozen preprocessing pipeline. It covers TCP-level features, MQTT protocol fields, connection options, message properties, and Will-related topic/message metadata.

The goal is to explain:
- What each feature represents.
- Its naming convention, data type, and expected value range.
- How it maps to PCAP parsing through TShark.
- Validation rules, missing-value handling, and preprocessing behavior.
- Typical values for legitimate, attack, and malformed traffic patterns.

## Project Structure
The feature schema is central to three parts of the system:
- **Schema declaration**: `models/rf_baseline_seed7/20261015_151127/features.json`.
- **Extraction engine**: `src/feature_extractor.py` and `src/extract_pcap.py`, which call TShark to extract the exact 33 fields.
- **Frozen preprocessing**: `models/rf_baseline_seed7/20261015_151127/preprocessing.py`, which expects the same column names and applies a frozen category encoder.
- **Validation tooling**: `src/feature_validator.py`, which checks extracted CSVs against the expected schema and saved categories.
- **Design contract**: `experiments/phase_3a_feature_design/feature_design.json`, which documents semantics, applicability, missingness states, and recommended future representations.

```mermaid
graph TB
PCAP["PCAP / PCAPNG"] --> Extractor["FeatureExtractor<br/>TShark field extraction"]
Extractor --> CSV["Extracted CSV<br/>33 columns"]
CSV --> Validator["FeatureValidator<br/>Schema and category validation"]
CSV --> Preprocessor["FrozenCategoryEncoder<br/>Preprocessing pipeline"]
Preprocessor --> Model["Random Forest model"]
Schema["features.json<br/>33-field list"] --> Extractor
Schema --> Preprocessor
```

**Diagram sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)
- [feature_validator.py:46-80](file://src/feature_validator.py#L46-L80)

**Section sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)
- [feature_validator.py:46-80](file://src/feature_validator.py#L46-L80)
- [feature_design.json:1-18](file://experiments/phase_3a_feature_design/feature_design.json#L1-L18)

## Core Components
The 33 features are grouped into five conceptual categories:

| Category | Features | Purpose |
|---|---|---|
| TCP-level features | `tcp.flags`, `tcp.time_delta`, `tcp.len` | Capture transport-layer control flags, inter-frame timing, and TCP payload length. |
| MQTT protocol features | `mqtt.msgtype`, `mqtt.qos`, `mqtt.retain`, `mqtt.dupflag`, `mqtt.hdrflags`, `mqtt.ver`, `mqtt.proto_len`, `mqtt.protoname`, `mqtt.conack.flags`, `mqtt.conack.flags.reserved`, `mqtt.conack.flags.sp`, `mqtt.conack.val` | Describe MQTT packet type, QoS, retain/dup flags, header mask, version, protocol name, and CONNACK-specific fields. |
| Connection features | `mqtt.conflag.cleansess`, `mqtt.conflag.passwd`, `mqtt.conflag.qos`, `mqtt.conflag.reserved`, `mqtt.conflag.retain`, `mqtt.conflag.uname`, `mqtt.conflag.willflag`, `mqtt.conflags`, `mqtt.kalive` | Represent CONNECT option flags, overall CONNECT flag mask, and Keep Alive duration. |
| Message features | `mqtt.msg`, `mqtt.msgid`, `mqtt.len` | Carry application payload content or summary, optional message identifier, and MQTT remaining length. |
| Topic-related features | `mqtt.willtopic`, `mqtt.willtopic_len`, `mqtt.willmsg`, `mqtt.willmsg_len` | Store Will topic and Will message content and their lengths when present in CONNECT. |

Key implementation facts:
- The extractor enforces exactly 33 features and preserves their order.
- The preprocessing pipeline uses the same feature list and applies a frozen categorical encoder that rejects unseen categories.
- The validator checks column presence, count, ordering, basic numeric ranges, missing values, and unseen categories.

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)
- [feature_validator.py:46-80](file://src/feature_validator.py#L46-L80)
- [feature_design.json:19-382](file://experiments/phase_3a_feature_design/feature_design.json#L19-L382)

## Architecture Overview
The end-to-end flow from PCAP to model-compatible features is:

```mermaid
sequenceDiagram
participant User as "User"
participant CLI as "extract_pcap.py"
participant FE as "FeatureExtractor"
participant TShark as "TShark"
participant CSV as "Output CSV"
participant Val as "FeatureValidator"
participant Prep as "FrozenCategoryEncoder"
User->>CLI : Run extraction command
CLI->>FE : Initialize with features.json or defaults
FE->>TShark : Execute field extraction for 33 features
TShark-->>FE : Tabular field output
FE->>CSV : Write DataFrame with 33 columns
User->>Val : Validate against model directory
Val->>CSV : Read extracted CSV
Val->>Prep : Load saved categories
Prep-->>Val : Frozen vocabulary
Val-->>User : Compatibility report
```

**Diagram sources**
- [extract_pcap.py:30-149](file://src/extract_pcap.py#L30-L149)
- [feature_extractor.py:166-295](file://src/feature_extractor.py#L166-L295)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

## Detailed Component Analysis

### TCP-Level Features

#### `tcp.flags`
- **Meaning**: TCP control-flag mask exported by TShark.
- **Naming convention**: Protocol prefix `tcp.` followed by field name; hexadecimal string representation.
- **Data type**: String/object in historical data; recommended normalized integer mask with derived Boolean bit indicators.
- **Expected value range**: Valid TCP flag bitmask; depends on dissector and protocol version.
- **Packet applicability**: TCP records where the TCP layer is available.
- **Missing value handling**: Missing means unavailable or not applicable; do not treat as an all-zero mask unless evidence supports it.
- **Preprocessing mapping**: The baseline treats this as a categorical value; new combinations may be rejected by the frozen encoder.
- **Typical values**:
  - Legitimate MQTT over TCP: common flags such as SYN, ACK, PSH/ACK depending on handshake and data transfer.
  - Attack traffic: unusual flag combinations, repeated SYN without completion, or malformed flag sets.
  - Malformed packets: invalid or unsupported flag masks.

**Section sources**
- [feature_design.json:21-30](file://experiments/phase_3a_feature_design/feature_design.json#L21-L30)
- [feature_extractor.py:43-44](file://src/feature_extractor.py#L43-L44)
- [preprocessing.py:6-7](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L7)

#### `tcp.time_delta`
- **Meaning**: Time difference between the current frame and the previous frame in the same TCP stream.
- **Naming convention**: `tcp.time_delta`; continuous time delta.
- **Data type**: Float64 in historical data; recommended continuous numeric seconds.
- **Expected value range**: Nonnegative or signed interval depending on capture/export; should be finite and non-null when computed.
- **Packet applicability**: Frames with prior-frame context in the same TCP stream.
- **Missing value handling**: Preserve distinct missing/unavailable state; do not convert absent delta to zero.
- **Preprocessing mapping**: The baseline stores many distinct values; raw deltas can exceed the frozen vocabulary.
- **Typical values**:
  - Legitimate traffic: small positive intervals during normal publish/subscribe flows.
  - Flood or DoS: very small or highly irregular intervals indicating bursts.
  - Malformed packets: missing delta when stream context cannot be established.

**Section sources**
- [feature_design.json:32-41](file://experiments/phase_3a_feature_design/feature_design.json#L32-L41)
- [feature_extractor.py:45](file://src/feature_extractor.py#L45)
- [preprocessing.py:7](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L7)

#### `tcp.len`
- **Meaning**: TCP payload length in bytes.
- **Naming convention**: `tcp.len`; numeric byte count.
- **Data type**: Int64 in historical data; recommended nonnegative numeric.
- **Expected value range**: Zero or positive integer; validator sanity-checks up to 65535.
- **Packet applicability**: TCP records.
- **Missing value handling**: Valid zero is distinct from missing or unavailable.
- **Preprocessing mapping**: Categorical encoding in the baseline; numeric generalization is safer for unseen lengths.
- **Typical values**:
  - Legitimate MQTT: small payloads for control messages, larger for PUBLISH with application data.
  - Flood/DoS: unusually large or repetitive payload sizes.
  - Malformed packets: zero-length segments carrying unexpected MQTT data or truncated TCP segments.

**Section sources**
- [feature_design.json:43-52](file://experiments/phase_3a_feature_design/feature_design.json#L43-L52)
- [feature_extractor.py:46](file://src/feature_extractor.py#L46)
- [feature_validator.py:279-285](file://src/feature_validator.py#L279-L285)
- [preprocessing.py:7](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L7)

### MQTT Protocol Features

#### `mqtt.msgtype`
- **Meaning**: MQTT control-packet type code.
- **Naming convention**: `mqtt.msgtype`; nominal categorical protocol code.
- **Data type**: Float64 in historical data; recommended nominal categorical.
- **Expected value range**: 1 through 15 per MQTT specification; validator sanity-checks this range.
- **Packet applicability**: Decoded MQTT control packets; absent when no MQTT type was extracted.
- **Missing value handling**: Distinguish non-MQTT/TCP-only, decode failure, and unknown status.
- **Preprocessing mapping**: Baseline treats it as a categorical code; missing values are filled before encoding.
- **Typical values**:
  - Legitimate: CONNECT (1), CONNACK (2), PUBLISH (3), SUBSCRIBE (8), SUBACK (9), PINGREQ (12), PINGRESP (13), DISCONNECT (14).
  - Attack: unusual sequences such as rapid CONNECT/PUBLISH without proper session setup.
  - Malformed: reserved or future codes outside the expected set.

**Section sources**
- [feature_design.json:252-261](file://experiments/phase_3a_feature_design/feature_design.json#L252-L261)
- [feature_extractor.py:65](file://src/feature_extractor.py#L65)
- [feature_validator.py:279-285](file://src/feature_validator.py#L279-L285)
- [preprocessing.py:12](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L12)

#### `mqtt.qos`
- **Meaning**: MQTT Quality of Service level.
- **Naming convention**: `mqtt.qos`; discrete protocol code.
- **Data type**: Float64 in historical data; recommended discrete categorical.
- **Expected value range**: 0, 1, or 2.
- **Packet applicability**: Primarily observed on PUBLISH; other packet types depend on protocol version and dissector behavior.
- **Missing value handling**: Packet-type-aware; missing does not mean QoS 0.
- **Preprocessing mapping**: Categorical encoding; unseen QoS values will fail the frozen encoder.
- **Typical values**:
  - Legitimate: QoS 0 for fire-and-forget telemetry, QoS 1 or 2 for reliable delivery.
  - Attack: abnormal QoS usage combined with high-frequency publishes.
  - Malformed: invalid QoS codes outside 0–2.

**Section sources**
- [feature_design.json:285-294](file://experiments/phase_3a_feature_design/feature_design.json#L285-L294)
- [feature_extractor.py:68](file://src/feature_extractor.py#L68)
- [feature_validator.py:279-285](file://src/feature_validator.py#L279-L285)
- [preprocessing.py:13](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L13)

#### `mqtt.retain`
- **Meaning**: Retain flag indicating whether the broker should store the last known good message.
- **Naming convention**: `mqtt.retain`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when applicable.
- **Packet applicability**: Observed on PUBLISH; confirm protocol/version-specific presence.
- **Missing value handling**: Missing does not mean false.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: retained for critical status topics.
  - Attack: retained malicious payloads intended to persist on brokers.
  - Malformed: inconsistent retain flag relative to message type.

**Section sources**
- [feature_design.json:296-305](file://experiments/phase_3a_feature_design/feature_design.json#L296-L305)
- [feature_extractor.py:69](file://src/feature_extractor.py#L69)
- [preprocessing.py:13](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L13)

#### `mqtt.dupflag`
- **Meaning**: DUP flag indicating a retransmitted message.
- **Naming convention**: `mqtt.dupflag`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when defined for the decoded packet.
- **Packet applicability**: Mostly observed on PUBLISH; source data includes rare exceptions.
- **Missing value handling**: Empty field is not false; use applicability and decode status.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: DUP true after timeout or unreliable delivery.
  - Attack: excessive DUP indicating retransmission floods.
  - Malformed: DUP set on packets where it is not defined.

**Section sources**
- [feature_design.json:186-195](file://experiments/phase_3a_feature_design/feature_design.json#L186-L195)
- [feature_extractor.py:59](file://src/feature_extractor.py#L59)
- [preprocessing.py:11](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L11)

#### `mqtt.hdrflags`
- **Meaning**: MQTT fixed-header flags byte.
- **Naming convention**: `mqtt.hdrflags`; validated integer mask plus packet-type-aware bits.
- **Data type**: String/object in historical data; recommended normalized mask.
- **Expected value range**: Valid MQTT header flag byte; some bits depend on message type.
- **Packet applicability**: Decoded MQTT control packets.
- **Missing value handling**: Only applicable for decoded MQTT; TCP-only rows are unknown, not zero header.
- **Preprocessing mapping**: Categorical encoding of hex-like strings.
- **Typical values**:
  - Legitimate: consistent header flags for CONNECT, PUBLISH, SUBSCRIBE, etc.
  - Attack: unusual header combinations indicating crafted packets.
  - Malformed: reserved or invalid flag combinations.

**Section sources**
- [feature_design.json:197-206](file://experiments/phase_3a_feature_design/feature_design.json#L197-L206)
- [feature_extractor.py:60](file://src/feature_extractor.py#L60)
- [preprocessing.py:11](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L11)

#### `mqtt.ver`
- **Meaning**: MQTT protocol version.
- **Naming convention**: `mqtt.ver`; nominal categorical.
- **Data type**: Float64 in historical data; recommended categorical.
- **Expected value range**: Typically 3 or 5; validator sanity-checks this range.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Not applicable outside CONNECT; preserve decode-failure state.
- **Preprocessing mapping**: Categorical encoding of version identifiers.
- **Typical values**:
  - Legitimate: MQTT 3.1.1 or 5.0.
  - Attack: unexpected versions or version mismatches.
  - Malformed: unsupported or reserved version codes.

**Section sources**
- [feature_design.json:329-338](file://experiments/phase_3a_feature_design/feature_design.json#L329-L338)
- [feature_extractor.py:72](file://src/feature_extractor.py#L72)
- [feature_validator.py:279-285](file://src/feature_validator.py#L279-L285)
- [preprocessing.py:15](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L15)

#### `mqtt.proto_len`
- **Meaning**: Length of the MQTT protocol name field.
- **Naming convention**: `mqtt.proto_len`; numeric length.
- **Data type**: Float64 in historical data; recommended numeric.
- **Expected value range**: Nonnegative integer matching the encoded protocol name length.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Not applicable outside CONNECT; distinguish unavailable from valid zero.
- **Preprocessing mapping**: Categorical encoding of numeric length values.
- **Typical values**:
  - Legitimate: length corresponding to "MQTT" or another documented protocol name.
  - Attack: mismatched protocol name length.
  - Malformed: zero or incorrect length for the actual protocol name.

**Section sources**
- [feature_design.json:263-272](file://experiments/phase_3a_feature_design/feature_design.json#L263-L272)
- [feature_extractor.py:66](file://src/feature_extractor.py#L66)
- [preprocessing.py:12](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L12)

#### `mqtt.protoname`
- **Meaning**: MQTT protocol name string.
- **Naming convention**: `mqtt.protoname`; nominal categorical.
- **Data type**: String/object in historical data; recommended categorical with explicit unknown policy.
- **Expected value range**: Documented MQTT protocol names; unseen names require explicit handling.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Not applicable outside CONNECT; distinguish empty/malformed from decode failure.
- **Preprocessing mapping**: Categorical encoding; unseen protocol names cause rejection.
- **Typical values**:
  - Legitimate: standard protocol name.
  - Attack: spoofed or unexpected protocol name.
  - Malformed: truncated or corrupted protocol name.

**Section sources**
- [feature_design.json:274-283](file://experiments/phase_3a_feature_design/feature_design.json#L274-L283)
- [feature_extractor.py:67](file://src/feature_extractor.py#L67)
- [preprocessing.py:12](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L12)

#### `mqtt.conack.flags`
- **Meaning**: CONNACK flags byte.
- **Naming convention**: `mqtt.conack.flags`; validated integer mask.
- **Data type**: String/object in historical data; recommended normalized mask.
- **Expected value range**: Valid CONNACK flag byte.
- **Packet applicability**: CONNACK (message type 2).
- **Missing value handling**: Applicable only to CONNACK; distinguish not applicable from undecoded.
- **Preprocessing mapping**: Categorical encoding of hex-like strings.
- **Typical values**:
  - Legitimate: flags consistent with successful or failed connection acknowledgment.
  - Attack: unusual flag combinations in CONNACK responses.
  - Malformed: invalid flag byte.

**Section sources**
- [feature_design.json:54-63](file://experiments/phase_3a_feature_design/feature_design.json#L54-L63)
- [feature_extractor.py:47](file://src/feature_extractor.py#L47)
- [preprocessing.py:8](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L8)

#### `mqtt.conack.flags.reserved`
- **Meaning**: Reserved bit within CONNACK flags.
- **Naming convention**: `mqtt.conack.flags.reserved`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when applicable.
- **Packet applicability**: CONNACK.
- **Missing value handling**: Not applicable outside CONNACK; preserve unavailable state.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: reserved bit unset.
  - Attack: reserved bit set unexpectedly.
  - Malformed: invalid reserved-bit state.

**Section sources**
- [feature_design.json:65-74](file://experiments/phase_3a_feature_design/feature_design.json#L65-L74)
- [feature_extractor.py:48](file://src/feature_extractor.py#L48)
- [preprocessing.py:8](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L8)

#### `mqtt.conack.flags.sp`
- **Meaning**: Session Present flag in CONNACK.
- **Naming convention**: `mqtt.conack.flags.sp`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when applicable.
- **Packet applicability**: CONNACK.
- **Missing value handling**: Not applicable outside CONNACK; do not encode absence as false.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: indicates whether server has existing session state.
  - Attack: misleading session state in CONNACK.
  - Malformed: inconsistent SP flag.

**Section sources**
- [feature_design.json:76-85](file://experiments/phase_3a_feature_design/feature_design.json#L76-L85)
- [feature_extractor.py:49](file://src/feature_extractor.py#L49)
- [preprocessing.py:8](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L8)

#### `mqtt.conack.val`
- **Meaning**: CONNACK return/result code.
- **Naming convention**: `mqtt.conack.val`; nominal categorical protocol result code.
- **Data type**: Float64 in historical data; recommended categorical.
- **Expected value range**: Valid CONNACK result codes; varies by protocol version.
- **Packet applicability**: CONNACK.
- **Missing value handling**: Applicable only to CONNACK; keep absence separate from valid code zero.
- **Preprocessing mapping**: Categorical encoding of result codes.
- **Typical values**:
  - Legitimate: success or documented failure codes.
  - Attack: unauthorized or suspicious result codes.
  - Malformed: undefined or reserved codes.

**Section sources**
- [feature_design.json:87-96](file://experiments/phase_3a_feature_design/feature_design.json#L87-L96)
- [feature_extractor.py:50](file://src/feature_extractor.py#L50)
- [preprocessing.py:8](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L8)

### Connection Features

#### `mqtt.conflag.cleansess`
- **Meaning**: CONNECT Clean Session indicator.
- **Naming convention**: `mqtt.conflag.cleansess`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when applicable.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Not applicable outside CONNECT; unknown decode state is not false.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: clean session for ephemeral clients, persistent session for long-lived clients.
  - Attack: aggressive session churn or misuse of clean session.
  - Malformed: inconsistent clean session flag.

**Section sources**
- [feature_design.json:98-107](file://experiments/phase_3a_feature_design/feature_design.json#L98-L107)
- [feature_extractor.py:51](file://src/feature_extractor.py#L51)
- [preprocessing.py:9](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L9)

#### `mqtt.conflag.passwd`
- **Meaning**: Password-present indicator in CONNECT.
- **Naming convention**: `mqtt.conflag.passwd`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when applicable.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Not applicable outside CONNECT; do not infer false from missing flag.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: password present for authenticated connections.
  - Attack: brute-force attempts with frequent password presence.
  - Malformed: password flag inconsistent with CONNECT structure.

**Section sources**
- [feature_design.json:109-118](file://experiments/phase_3a_feature_design/feature_design.json#L109-L118)
- [feature_extractor.py:52](file://src/feature_extractor.py#L52)
- [preprocessing.py:9](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L9)

#### `mqtt.conflag.qos`
- **Meaning**: Will QoS level in CONNECT.
- **Naming convention**: `mqtt.conflag.qos`; discrete protocol code.
- **Data type**: Float64 in historical data; recommended discrete categorical.
- **Expected value range**: Small bounded protocol code; validate allowed values.
- **Packet applicability**: CONNECT, associated with Will settings.
- **Missing value handling**: Applicable when CONNECT is decoded and Will settings are meaningful.
- **Preprocessing mapping**: Categorical encoding of Will QoS codes.
- **Typical values**:
  - Legitimate: Will QoS matching client reliability requirements.
  - Attack: unusual Will QoS combined with malicious Will topic/message.
  - Malformed: invalid Will QoS code.

**Section sources**
- [feature_design.json:120-129](file://experiments/phase_3a_feature_design/feature_design.json#L120-L129)
- [feature_extractor.py:53](file://src/feature_extractor.py#L53)
- [preprocessing.py:9](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L9)

#### `mqtt.conflag.reserved`
- **Meaning**: Reserved bit in CONNECT flags.
- **Naming convention**: `mqtt.conflag.reserved`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when applicable.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Not applicable outside CONNECT; preserve invalid/reserved states.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: reserved bit unset.
  - Attack: reserved bit set unexpectedly.
  - Malformed: invalid reserved-bit state.

**Section sources**
- [feature_design.json:131-140](file://experiments/phase_3a_feature_design/feature_design.json#L131-L140)
- [feature_extractor.py:54](file://src/feature_extractor.py#L54)
- [preprocessing.py:9](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L9)

#### `mqtt.conflag.retain`
- **Meaning**: Will Retain flag in CONNECT.
- **Naming convention**: `mqtt.conflag.retain`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when applicable.
- **Packet applicability**: CONNECT, associated with Will settings.
- **Missing value handling**: Not applicable outside CONNECT or when Will settings do not apply.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: Will retained for critical offline notifications.
  - Attack: malicious retained Will messages.
  - Malformed: retain flag inconsistent with Will presence.

**Section sources**
- [feature_design.json:142-151](file://experiments/phase_3a_feature_design/feature_design.json#L142-L151)
- [feature_extractor.py:55](file://src/feature_extractor.py#L55)
- [preprocessing.py:9](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L9)

#### `mqtt.conflag.uname`
- **Meaning**: Username-present indicator in CONNECT.
- **Naming convention**: `mqtt.conflag.uname`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when applicable.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Not applicable outside CONNECT; preserve unavailable decode state.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: username present for authentication.
  - Attack: brute-force usernames or credential stuffing patterns.
  - Malformed: username flag inconsistent with CONNECT structure.

**Section sources**
- [feature_design.json:153-162](file://experiments/phase_3a_feature_design/feature_design.json#L153-L162)
- [feature_extractor.py:56](file://src/feature_extractor.py#L56)
- [preprocessing.py:9](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L9)

#### `mqtt.conflag.willflag`
- **Meaning**: Will-present indicator in CONNECT.
- **Naming convention**: `mqtt.conflag.willflag`; Boolean indicator.
- **Data type**: Float64 in historical data; recommended Boolean.
- **Expected value range**: True or false when applicable.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Not applicable outside CONNECT; unknown if CONNECT could not be decoded.
- **Preprocessing mapping**: Categorical encoding of Boolean-like values.
- **Typical values**:
  - Legitimate: Will present for offline notification.
  - Attack: malicious Will topic/message.
  - Malformed: Will flag inconsistent with Will fields.

**Section sources**
- [feature_design.json:164-173](file://experiments/phase_3a_feature_design/feature_design.json#L164-L173)
- [feature_extractor.py:57](file://src/feature_extractor.py#L57)
- [preprocessing.py:9](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L9)

#### `mqtt.conflags`
- **Meaning**: Overall CONNECT flags byte.
- **Naming convention**: `mqtt.conflags`; validated integer mask.
- **Data type**: String/object in historical data; recommended normalized mask.
- **Expected value range**: Valid CONNECT flag byte.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Applicable only to decoded CONNECT; distinguish not applicable and undecoded.
- **Preprocessing mapping**: Categorical encoding of hex-like strings.
- **Typical values**:
  - Legitimate: CONNECT flags consistent with username/password/will options.
  - Attack: unusual CONNECT flag combinations.
  - Malformed: invalid CONNECT flag byte.

**Section sources**
- [feature_design.json:175-184](file://experiments/phase_3a_feature_design/feature_design.json#L175-L184)
- [feature_extractor.py:58](file://src/feature_extractor.py#L58)
- [preprocessing.py:10](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L10)

#### `mqtt.kalive`
- **Meaning**: MQTT Keep Alive duration.
- **Naming convention**: `mqtt.kalive`; numeric seconds.
- **Data type**: Float64 in historical data; recommended numeric.
- **Expected value range**: Nonnegative integer; validator sanity-checks up to 65535.
- **Packet applicability**: CONNECT.
- **Missing value handling**: Valid zero must differ from absent and undecoded.
- **Preprocessing mapping**: Categorical encoding of numeric Keep Alive values.
- **Typical values**:
  - Legitimate: reasonable keep-alive intervals.
  - Attack: extremely short keep-alive causing resource exhaustion.
  - Malformed: invalid or out-of-range keep-alive.

**Section sources**
- [feature_design.json:208-217](file://experiments/phase_3a_feature_design/feature_design.json#L208-L217)
- [feature_extractor.py:61](file://src/feature_extractor.py#L61)
- [feature_validator.py:279-285](file://src/feature_validator.py#L279-L285)
- [preprocessing.py:11](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L11)

### Message Features

#### `mqtt.msg`
- **Meaning**: MQTT application payload content.
- **Naming convention**: `mqtt.msg`; payload string or summary.
- **Data type**: Object/string in payload-bearing sources; float64 after fill in some sources; recommended payload summaries rather than exact strings.
- **Expected value range**: Variable-length payload; high cardinality across captures.
- **Packet applicability**: Primarily PUBLISH; source data includes rare exceptions.
- **Missing value handling**: Distinguish valid zero-byte payload, unavailable payload, non-applicable field, undecoded packet, and encrypted traffic.
- **Preprocessing mapping**: Exact categorical encoding; new payloads are likely unseen.
- **Typical values**:
  - Legitimate: JSON telemetry, sensor readings, or text commands.
  - Attack: malicious scripts, oversized payloads, or flooding payloads.
  - Malformed: truncated, binary, or otherwise invalid payload.

**Section sources**
- [feature_design.json:230-239](file://experiments/phase_3a_feature_design/feature_design.json#L230-L239)
- [feature_extractor.py:63](file://src/feature_extractor.py#L63)
- [preprocessing.py:13](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L13)

#### `mqtt.msgid`
- **Meaning**: MQTT message identifier used for correlation.
- **Naming convention**: `mqtt.msgid`; protocol identifier.
- **Data type**: Float64 in historical data; recommended bounded identifier or transaction-aware indicator.
- **Expected value range**: Session-local identifier; not a physical measurement.
- **Packet applicability**: PUBACK, PUBREC, SUBSCRIBE, SUBACK, and selected PUBLISH rows.
- **Missing value handling**: Separate not-applicable from expected-but-unavailable or decode failure.
- **Preprocessing mapping**: Categorical encoding of identifier values.
- **Typical values**:
  - Legitimate: sequential or session-scoped IDs.
  - Attack: repeated or predictable IDs indicating automation.
  - Malformed: missing ID where required or invalid ID format.

**Section sources**
- [feature_design.json:241-250](file://experiments/phase_3a_feature_design/feature_design.json#L241-L250)
- [feature_extractor.py:64](file://src/feature_extractor.py#L64)
- [preprocessing.py:13](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L13)

#### `mqtt.len`
- **Meaning**: MQTT Remaining Length.
- **Naming convention**: `mqtt.len`; numeric MQTT remaining length in bytes.
- **Data type**: Float64 in historical data; recommended nonnegative numeric.
- **Expected value range**: Nonnegative integer representing MQTT variable-length header length.
- **Packet applicability**: Decoded MQTT control packets.
- **Missing value handling**: Applicable to decoded MQTT; separate valid zero from missing or undecoded.
- **Preprocessing mapping**: Categorical encoding of numeric length values.
- **Typical values**:
  - Legitimate: remaining length matching packet body size.
  - Attack: inflated remaining length indicating buffer overflow attempts.
  - Malformed: remaining length inconsistent with actual packet.

**Section sources**
- [feature_design.json:219-228](file://experiments/phase_3a_feature_design/feature_design.json#L219-L228)
- [feature_extractor.py:62](file://src/feature_extractor.py#L62)
- [preprocessing.py:13](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L13)

### Topic-Related Features

#### `mqtt.willtopic`
- **Meaning**: Will topic specified in CONNECT.
- **Naming convention**: `mqtt.willtopic`; topic string.
- **Data type**: Float64 after fill in training sources; recommended topic property or summary rather than exact string.
- **Expected value range**: Variable-length topic name; high cardinality.
- **Packet applicability**: CONNECT when Will is present.
- **Missing value handling**: Not applicable when Will is absent; distinguish applicable but empty/unavailable from decoded empty topic.
- **Preprocessing mapping**: Categorical encoding; no non-null Will topic values were observed in the training sources.
- **Typical values**:
  - Legitimate: well-formed topic paths for offline notifications.
  - Attack: sensitive or malicious topic names.
  - Malformed: invalid or truncated topic names.

**Section sources**
- [feature_design.json:362-371](file://experiments/phase_3a_feature_design/feature_design.json#L362-L371)
- [feature_extractor.py:73](file://src/feature_extractor.py#L73)
- [preprocessing.py:15](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L15)

#### `mqtt.willtopic_len`
- **Meaning**: Length of the Will topic.
- **Naming convention**: `mqtt.willtopic_len`; numeric byte length.
- **Data type**: Float64 after fill in training sources; recommended numeric.
- **Expected value range**: Nonnegative integer.
- **Packet applicability**: CONNECT with Will present.
- **Missing value handling**: Not applicable when Will is absent; distinguish applicable-but-missing and decode failure.
- **Preprocessing mapping**: Categorical encoding of numeric length values.
- **Typical values**:
  - Legitimate: length matching Will topic.
  - Attack: unusually long Will topic length.
  - Malformed: length inconsistent with Will topic.

**Section sources**
- [feature_design.json:373-382](file://experiments/phase_3a_feature_design/feature_design.json#L373-L382)
- [feature_extractor.py:74](file://src/feature_extractor.py#L74)
- [preprocessing.py:15](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L15)

#### `mqtt.willmsg`
- **Meaning**: Will message content in CONNECT.
- **Naming convention**: `mqtt.willmsg`; payload string or summary.
- **Data type**: Float64 after fill in training sources; recommended byte-derived summaries.
- **Expected value range**: Variable-length payload; high cardinality.
- **Packet applicability**: CONNECT when Will is present.
- **Missing value handling**: If Will flag is false, classify as not applicable; if true and data is missing, record applicable-but-missing or decode failure.
- **Preprocessing mapping**: Categorical encoding; no non-null Will message values were observed in the training sources.
- **Typical values**:
  - Legitimate: informative offline notification payload.
  - Attack: malicious script or exploit payload.
  - Malformed: truncated or invalid Will message.

**Section sources**
- [feature_design.json:340-349](file://experiments/phase_3a_feature_design/feature_design.json#L340-L349)
- [feature_extractor.py:73](file://src/feature_extractor.py#L73)
- [preprocessing.py:15](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L15)

#### `mqtt.willmsg_len`
- **Meaning**: Length of the Will message.
- **Naming convention**: `mqtt.willmsg_len`; numeric byte length.
- **Data type**: Float64 after fill in training sources; recommended numeric.
- **Expected value range**: Nonnegative integer.
- **Packet applicability**: CONNECT with Will present.
- **Missing value handling**: Not applicable when Will is absent; distinguish applicable-but-missing and decode failure.
- **Preprocessing mapping**: Categorical encoding of numeric length values.
- **Typical values**:
  - Legitimate: length matching Will message.
  - Attack: unusually long Will message length.
  - Malformed: length inconsistent with Will message.

**Section sources**
- [feature_design.json:351-360](file://experiments/phase_3a_feature_design/feature_design.json#L351-L360)
- [feature_extractor.py:74](file://src/feature_extractor.py#L74)
- [preprocessing.py:15](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L15)

## Dependency Analysis
The feature schema connects extraction, validation, and modeling:

```mermaid
graph LR
FJSON["features.json"] --> EXTRACTOR["FeatureExtractor.DEFAULT_FEATURES"]
EXTRACTOR --> CSV["33-column CSV"]
CSV --> VALIDATOR["FeatureValidator.EXPECTED_FEATURES"]
CSV --> PREPROCESSING["preprocessing.FEATURES"]
PREPROCESSING --> ENCODER["FrozenCategoryEncoder"]
ENCODER --> MODEL["Random Forest"]
```

**Diagram sources**
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:46-80](file://src/feature_validator.py#L46-L80)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)

Key dependency observations:
- The extractor and validator both hard-code the same 33-feature order.
- The preprocessing pipeline uses the same feature list and frozen categories.
- Any change to `features.json` requires synchronized updates to extractor defaults, validator expectations, and preprocessing artifacts.

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:46-80](file://src/feature_validator.py#L46-L80)
- [preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)

## Performance Considerations
- **TShark extraction**: The extractor runs TShark once per PCAP file and parses tabular output into a pandas DataFrame. Large files have no execution timeout, so extraction time depends on capture size and TShark performance.
- **Column validation**: The extractor validates column count and names; the validator additionally checks missing values, basic numeric ranges, and unseen categories.
- **Categorical encoding**: The frozen encoder converts all values to float32 codes based on a precomputed vocabulary; unseen categories raise explicit errors.
- **Payload features**: `mqtt.msg` has very high cardinality; exact string categories are unlikely to generalize to new payloads.
- **Timing features**: `tcp.time_delta` has many distinct values; future designs recommend numeric transforms and causal window statistics rather than exact categories.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Extraction Issues
- **TShark not installed**: The extractor raises a runtime error when TShark is missing or unreachable.
- **No MQTT packets found**: The extractor warns when the display filter finds no MQTT frames.
- **Unexpected file extension**: The extractor logs a warning but still processes supported formats.
- **TShark failure**: Return code and stderr are captured and reported in the extraction result.

**Section sources**
- [feature_extractor.py:122-146](file://src/feature_extractor.py#L122-L146)
- [feature_extractor.py:190-232](file://src/feature_extractor.py#L190-L232)

### Common Validation Issues
- **Missing columns**: The validator reports missing expected features.
- **Wrong column count**: The validator reports expected versus actual column counts.
- **Empty rows**: Completely empty rows are counted as incompatible.
- **Unseen categories**: Values not present in the saved vocabulary cause encoding errors.
- **Out-of-range numeric values**: Basic sanity checks warn about values outside expected ranges for selected fields.

**Section sources**
- [feature_validator.py:228-258](file://src/feature_validator.py#L228-L258)
- [feature_validator.py:260-307](file://src/feature_validator.py#L260-L307)
- [feature_validator.py:308-348](file://src/feature_validator.py#L308-L348)

### Preprocessing Compatibility
- **DataFrame requirement**: The frozen encoder expects a pandas DataFrame with named MQTTset features.
- **Missing features**: Missing columns raise a value error.
- **Unknown categories**: Unseen categories raise a value error with example values.
- **Fillna behavior**: Training preprocessing fills nulls with zero before encoding; this is important for interpreting missingness.

**Section sources**
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

### Recommended Diagnostic Steps
1. Verify TShark installation and version.
2. Confirm the input PCAP contains MQTT traffic under the chosen display filter.
3. Inspect the extracted CSV column names and row counts.
4. Run validation with the model directory to check compatibility.
5. Review missing value statistics and unseen category warnings.
6. For payload-heavy issues, consider deriving numeric payload summaries instead of relying on exact `mqtt.msg` strings.

**Section sources**
- [FEATURE_EXTRACTION_README.md:21-35](file://FEATURE_EXTRACTION_README.md#L21-L35)
- [feature_validator.py:350-405](file://src/feature_validator.py#L350-L405)

## Conclusion
The 33-feature schema is a tightly constrained bridge between PCAP capture and the MQTTGuard Random Forest model. It combines TCP transport signals, MQTT protocol metadata, CONNECT options, message properties, and Will-related topic/message information. Correct operation depends on:
- Using the exact 33-field order from `features.json`.
- Preserving semantic meaning for flags, lengths, and protocol codes.
- Handling missing values distinctly from valid zeros and not-applicable fields.
- Avoiding exact-string reliance for high-cardinality features like `mqtt.msg`.
- Validating extracted CSVs against the frozen preprocessing pipeline before prediction.

For future work, the design contract recommends normalized masks, Boolean indicators, numeric lengths, and payload summaries while preserving explicit missingness and applicability states.

[No sources needed since this section summarizes without analyzing specific files]