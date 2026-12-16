# Test Data Management

<cite>
**Referenced Files in This Document**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md)
- [README.md (FIX-01)](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/README.md)
- [README.md (FIX-02)](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/README.md)
- [README.md (FIX-03)](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/README.md)
- [fixture_manifest.json (FIX-01)](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json)
- [fixture_manifest.json (FIX-02)](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json)
- [fixture_manifest.json (FIX-03)](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json)
- [expected_output.json (FIX-01)](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json)
- [expected_output.json (FIX-02)](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json)
- [expected_output.json (FIX-03)](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json)
- [generate_fix_01.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py)
- [generate_fix_02.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py)
- [generate_fix_03.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py)
- [validate_fix_01.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py)
- [validate_fix_02.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py)
- [validate_fix_03.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py)
- [api-sample.json](file://dashboard/public/data/api-sample.json)
- [baseline.json](file://dashboard/public/data/baseline.json)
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
This document explains MQTTGuard’s test data management strategy with a focus on the golden fixture methodology for PCAP-based test data. It covers how deterministic fixtures are designed, generated, validated, and maintained; how manifest files and expected outputs define ground truth; and how sample dashboard data supports API testing and demonstrations. It also provides guidelines for creating new fixtures, maintaining consistency across experiments, validating fixture integrity, and handling data privacy for sensitive network traffic.

The golden fixture design emphasizes:
- Deterministic libpcap generation using only Python standard library primitives.
- Strict TCP/IP framing, checksums, sequence numbers, and MQTT 3.1.1 wire semantics.
- Clear separation between transport-level features and application-layer MQTT decoding.
- Explicit missingness states and dependency rules for feature values.
- Privacy-preserving metadata that never retains raw payloads, credentials, or topic strings outside the PCAP itself.

## Project Structure
MQTTGuard organizes golden fixtures under `experiments/phase_3b_golden_fixtures`. Each fixture folder contains:
- A deterministic generator script producing `traffic.pcap`, `fixture_manifest.json`, and `expected_output.json`.
- A read-only structural validator checking PCAP framing, IP/TCP integrity, and MQTT framing without emitting raw application content.
- A README describing the scenario, generation instructions, privacy notes, and any design reconciliations.

```mermaid
graph TB
Design["Golden Fixture Design<br/>GOLDEN_PCAP_FIXTURE_DESIGN.md"] --> Fixtures["Fixture Folders<br/>fixtures/FIX-*"]
Fixtures --> Generator["Generator Scripts<br/>generate_fix_*.py"]
Fixtures --> Manifest["Manifests<br/>fixture_manifest.json"]
Fixtures --> Expected["Expected Outputs<br/>expected_output.json"]
Fixtures --> Validator["Structural Validators<br/>validate_fix_*.py"]
DashboardData["Dashboard Sample Data<br/>api-sample.json, baseline.json"] --> Demo["API & Dashboard Demos"]
```

**Diagram sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:714-760](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L714-L760)
- [generate_fix_01.py:20-24](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L20-L24)
- [generate_fix_02.py:21-25](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py#L21-L25)
- [generate_fix_03.py:20-24](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py#L20-L24)

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:60-76](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L60-L76)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:714-760](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L714-L760)

## Core Components
The core components of the golden fixture system are:

- **Design Specification**: The canonical plan defining fixture scenarios, expected outcomes, verification methods, and unresolved items.
- **Deterministic Generators**: Standard-library scripts that synthesize Ethernet II / IPv4 / TCP frames and MQTT PDUs into libpcap files with correct checksums and timestamps.
- **Manifest Files**: JSON metadata capturing capture format, packet counts, SHA-256 hashes, network endpoints, packet order, TShark provenance, privacy declarations, and design reconciliations.
- **Expected Outputs**: Ground-truth records describing reconstructed MQTT PDUs, prediction units, contributing frame IDs, reassembly and decoder statuses, and privacy flags.
- **Structural Validators**: Read-only checkers verifying libpcap headers, IP/TCP checksums, sequence/acknowledgement behavior, and MQTT framing without persisting raw application payloads.
- **Dashboard Sample Data**: Static JSON samples used to demonstrate API responses and baseline evaluation metrics.

Key responsibilities:
- Generators ensure byte-level reproducibility and protocol correctness.
- Manifests provide traceability and environment context.
- Expected outputs define acceptance criteria for extractors and tests.
- Validators provide fast, dependency-light sanity checks.
- Dashboard samples support UI demos and API integration tests without requiring live data.

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:13-33](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L13-L33)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:636-711](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L711)
- [fixture_manifest.json (FIX-01):1-121](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L1-L121)
- [expected_output.json (FIX-01):1-86](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json#L1-L86)
- [validate_fix_01.py:1-7](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L1-L7)
- [api-sample.json:1-32](file://dashboard/public/data/api-sample.json#L1-L32)
- [baseline.json:1-27](file://dashboard/public/data/baseline.json#L1-L27)

## Architecture Overview
The golden fixture workflow is a closed loop from design to validation:

```mermaid
flowchart TD
Start(["Start Fixture Workflow"]) --> Plan["Read Design Plan<br/>GOLDEN_PCAP_FIXTURE_DESIGN.md"]
Plan --> Generate["Run Generator Script<br/>generate_fix_*.py"]
Generate --> OutputPCAP["Write traffic.pcap"]
Generate --> OutputManifest["Write fixture_manifest.json"]
Generate --> OutputExpected["Write expected_output.json"]
OutputPCAP --> ValidateStructural["Run Structural Validator<br/>validate_fix_*.py"]
OutputManifest --> ValidateStructural
OutputExpected --> ValidateStructural
ValidateStructural --> IndependentCheck{"Independent Verification Required?"}
IndependentCheck --> |Yes| Tshark["TShark CLI Checks<br/>Multi-PDU, Reassembly, Malformed"]
IndependentCheck --> |No| Accept["Accept Fixture"]
Tshark --> Accept
Accept --> Archive["Archive Fixture Folder"]
```

**Diagram sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:636-687](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L687)
- [generate_fix_01.py:147-265](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L147-L265)
- [validate_fix_01.py:57-182](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L57-L182)

## Detailed Component Analysis

### Golden Fixture Design and Scenario Matrix
The design document defines nine planned fixtures covering normal flows, fragmentation, coalescing, out-of-order segments, retransmissions, malformed packets, and CONNECT Will flag scenarios. It establishes:
- Prediction unit as one reconstructed MQTT PDU.
- Six missingness states and dependency propagation rules.
- Privacy enforcement excluding raw payloads, credentials, and topic strings from non-PCAP artifacts.
- Independent verification via TShark detailed output and hex-level dissection.

```mermaid
classDiagram
class FixtureDesign {
+fixture_id
+category
+target_mqtt_version
+transport_behavior
+expected_tcp_segments
+expected_reconstructed_pdus
+expected_diagnostic_records
+expected_feature_missingness
+verification_method
}
class MissingnessState {
+present
+valid_zero
+not_applicable
+applicable_but_missing
+could_not_decode
+unknown
}
class PrivacyRule {
+no_raw_payload_retention
+no_credential_retention
+no_topic_string_retention_in_metadata
}
FixtureDesign --> MissingnessState : "uses"
FixtureDesign --> PrivacyRule : "enforces"
```

**Diagram sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:13-33](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L13-L33)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:60-76](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L60-L76)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:636-711](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L711)

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:13-33](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L13-L33)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:60-76](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L60-L76)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:636-711](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L711)

### FIX-01: Normal CONNECT/PUBLISH Flow
FIX-01 exercises a standard MQTT 3.1.1 flow: TCP handshake, CONNECT, CONNACK, QoS 0 PUBLISH, and DISCONNECT. It validates:
- Exactly four MQTT PDUs, one per data-bearing TCP segment.
- Correct TCP sequence/acknowledgement progression.
- MQTT framing and packet types.
- Privacy: no raw payload retained in JSON metadata.

```mermaid
sequenceDiagram
participant Client as "Client (192.0.2.10 : 54321)"
participant Broker as "Broker (192.0.2.20 : 1883)"
participant PCAP as "traffic.pcap"
participant Manifest as "fixture_manifest.json"
participant Expected as "expected_output.json"
participant Validator as "validate_fix_01.py"
Client->>Broker : SYN/SYN-ACK/ACK
Client->>Broker : CONNECT
Broker->>Client : CONNACK
Client->>Broker : PUBLISH
Client->>Broker : DISCONNECT
PCAP-->>Validator : Read frames
Validator-->>Validator : Check IP/TCP checksums
Validator-->>Validator : Parse MQTT framing
Validator-->>Manifest : Compare packet_order
Validator-->>Expected : Compare PDU count/types/statuses
```

**Diagram sources**
- [fixture_manifest.json (FIX-01):33-104](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L33-L104)
- [expected_output.json (FIX-01):6-77](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json#L6-L77)
- [validate_fix_01.py:135-166](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L135-L166)

**Section sources**
- [README.md (FIX-01):1-25](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/README.md#L1-L25)
- [fixture_manifest.json (FIX-01):1-121](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L1-L121)
- [expected_output.json (FIX-01):1-86](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json#L1-L86)
- [generate_fix_01.py:147-265](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L147-L265)
- [validate_fix_01.py:57-182](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L57-L182)

### FIX-02: Fragmented PUBLISH Across Two TCP Segments
FIX-02 validates TCP stream reassembly where a single large PUBLISH spans two segments:
- Segment 1 carries header and partial payload.
- Segment 2 carries remaining payload.
- Neither segment alone forms a complete PDU.
- Combined bytes must decode to exactly one PUBLISH with correct Remaining Length and payload length.

```mermaid
flowchart TD
Start(["Fragmented PUBLISH Validation"]) --> ReadPCAP["Read traffic.pcap"]
ReadPCAP --> ExtractSeg1["Extract Segment 1 Payload"]
ReadPCAP --> ExtractSeg2["Extract Segment 2 Payload"]
ExtractSeg1 --> CheckContiguous["Verify Contiguous Sequence Numbers"]
ExtractSeg2 --> CheckContiguous
CheckContiguous --> Combine["Concatenate Segments"]
Combine --> DecodeRL["Decode Remaining Length Varint"]
DecodeRL --> ValidatePDU["Validate PUBLISH Header/Topic/Payload Lengths"]
ValidatePDU --> Result{"Exactly One Complete PUBLISH?"}
Result --> |Yes| Pass["PASS"]
Result --> |No| Fail["FAIL"]
```

**Diagram sources**
- [fixture_manifest.json (FIX-02):21-40](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json#L21-L40)
- [validate_fix_02.py:170-243](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L170-L243)
- [expected_output.json (FIX-02):8-32](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json#L8-L32)

**Section sources**
- [README.md (FIX-02):1-32](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/README.md#L1-L32)
- [fixture_manifest.json (FIX-02):1-144](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json#L1-L144)
- [expected_output.json (FIX-02):1-42](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json#L1-L42)
- [generate_fix_02.py:191-237](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py#L191-L237)
- [validate_fix_02.py:57-263](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L57-L263)

### FIX-03: Multiple PDUs Coalesced in One TCP Segment
FIX-03 validates that a single TCP segment can contain multiple complete MQTT PDUs:
- Two QoS 0 PUBLISH PDUs concatenated back-to-back.
- Validator checks exact boundaries, Remaining Length fields, and synthetic topic/payload constants without retaining them in result JSON.
- Expected output lists both PDUs with offsets within the TCP segment.

```mermaid
flowchart TD
Start(["Coalesced PDUs Validation"]) --> ReadPCAP["Read traffic.pcap"]
ReadPCAP --> ExtractData["Extract Single TCP Data Segment"]
ExtractData --> ParsePDU_A["Parse PDU A at Offset 0"]
ParsePDU_A --> ParsePDU_B["Parse PDU B at Offset 30"]
ParsePDU_B --> CheckLengths["Validate Remaining Lengths and Wire Lengths"]
CheckLengths --> CheckConstants["Compare Synthetic Topic/Payload Lengths"]
CheckConstants --> Result{"Two Complete PDUs?"}
Result --> |Yes| Pass["PASS"]
Result --> |No| Fail["FAIL"]
```

**Diagram sources**
- [fixture_manifest.json (FIX-03):13-27](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json#L13-L27)
- [validate_fix_03.py:200-255](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L200-L255)
- [expected_output.json (FIX-03):8-52](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json#L8-L52)

**Section sources**
- [README.md (FIX-03):1-32](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/README.md#L1-L32)
- [fixture_manifest.json (FIX-03):1-138](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json#L1-L138)
- [expected_output.json (FIX-03):1-62](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json#L1-L62)
- [generate_fix_03.py:186-236](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py#L186-L236)
- [validate_fix_03.py:86-275](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L86-L275)

### Fixture Generation Process
Each generator script:
- Builds valid MQTT PDUs using standard library struct packing.
- Constructs Ethernet II / IPv4 / TCP frames with computed checksums.
- Writes a classic libpcap file with fixed epoch timestamps and microsecond precision.
- Emits `fixture_manifest.json` including capture metadata, network endpoints, packet order, TShark provenance, privacy declarations, and design reconciliation notes.
- Emits `expected_output.json` defining the ground-truth reconstructed PDU records and privacy flags.

```mermaid
flowchart TD
Start(["Generate Fixture"]) --> BuildPDUs["Build MQTT PDUs"]
BuildPDUs --> BuildFrames["Build Ethernet/IPv4/TCP Frames"]
BuildFrames --> WritePCAP["Write traffic.pcap"]
WritePCAP --> ComputeHash["Compute SHA-256"]
ComputeHash --> WriteManifest["Write fixture_manifest.json"]
WriteManifest --> WriteExpected["Write expected_output.json"]
WriteExpected --> Done(["Done"])
```

**Diagram sources**
- [generate_fix_01.py:147-265](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L147-L265)
- [generate_fix_02.py:191-408](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py#L191-L408)
- [generate_fix_03.py:186-371](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py#L186-L371)

**Section sources**
- [generate_fix_01.py:1-289](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L1-L289)
- [generate_fix_02.py:1-488](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py#L1-L488)
- [generate_fix_03.py:1-471](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py#L1-L471)

### Fixture Validation Process
Validators perform read-only checks:
- Libpcap global header and record integrity.
- Ethernet EtherType, IPv4 version/header length/total length, and checksum validation.
- TCP header length, source/destination ports, sequence/acknowledgement numbers, flags, and payload lengths.
- MQTT framing: control packet type, Reserved Length varint parsing, and PDU completeness.
- No raw application payload retention in result JSON.

```mermaid
flowchart TD
Start(["Validate Fixture"]) --> ReadPCAP["Read traffic.pcap"]
ReadPCAP --> ParseLibpcap["Parse Global Header and Records"]
ParseLibpcap --> ParseIP["Validate IPv4 Header and Checksum"]
ParseIP --> ParseTCP["Validate TCP Header, Seq/Ack, Flags"]
ParseTCP --> ParseMQTT["Parse MQTT Fixed Header and Remaining Length"]
ParseMQTT --> AssertExpected["Assert Expected Packet Count and Types"]
AssertExpected --> Report["Write structural_validation.json"]
```

**Diagram sources**
- [validate_fix_01.py:57-182](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L57-L182)
- [validate_fix_02.py:57-263](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L57-L263)
- [validate_fix_03.py:86-275](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L86-L275)

**Section sources**
- [validate_fix_01.py:1-189](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L1-L189)
- [validate_fix_02.py:1-270](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L1-L270)
- [validate_fix_03.py:1-282](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L1-L282)

### Manifest File Structure
Manifests consistently include:
- Capture metadata: format, linktype, packet count, timestamp base, SHA-256 hash.
- Network topology: initiator/responder IPs, MACs, ports, and TCP stream ID.
- Packet order: direction, frame number, TCP flags, sequence/acknowledgement numbers, payload lengths, and MQTT message indices/types.
- TShark provenance: availability, executable path, version.
- Privacy declarations: no raw payload/credential/topic retention outside PCAP.
- Design reconciliation: documented deviations from earlier design prose to ensure protocol validity.

```mermaid
erDiagram
MANIFEST {
string fixture_id
string fixture_version
object capture
object network
array packet_order
object tshark
object privacy
object design_reconciliation
}
CAPTURE {
string format
string linktype
int packet_count
string sha256
string timestamp_epoch_utc
string timestamp_precision
}
NETWORK {
object initiator
object responder
string tcp_stream_id
}
PACKET_ORDER {
int frame
string direction
string tcp_flags
int tcp_sequence_number
int tcp_acknowledgement_number
int tcp_payload_length_bytes
string mqtt_packet_type
int mqtt_message_index
}
MANIFEST ||--|| CAPTURE : "has"
MANIFEST ||--|| NETWORK : "has"
MANIFEST ||--o{ PACKET_ORDER : "contains"
```

**Diagram sources**
- [fixture_manifest.json (FIX-01):1-121](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L1-L121)
- [fixture_manifest.json (FIX-02):1-144](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json#L1-L144)
- [fixture_manifest.json (FIX-03):1-138](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json#L1-L138)

**Section sources**
- [fixture_manifest.json (FIX-01):1-121](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L1-L121)
- [fixture_manifest.json (FIX-02):1-144](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json#L1-L144)
- [fixture_manifest.json (FIX-03):1-138](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json#L1-L138)

### Expected Output Structure
Expected outputs define:
- Prediction unit: reconstructed MQTT PDU.
- Counts: expected packet count, expected MQTT PDU count, expected diagnostic error count.
- PDU records: packet type, direction, contributing frame IDs, reassembly status, decoder status, wire length, remaining length, and protocol-specific fields.
- Privacy flags: no raw payload/credential/topic retention.

```mermaid
erDiagram
EXPECTED_OUTPUT {
string fixture_id
string tcp_stream_id
string prediction_unit
int expected_packet_count
int expected_mqtt_pdu_count
int expected_diagnostic_error_count
array mqtt_pdus
object privacy
}
MQTT_PDU {
int mqtt_message_index
string packet_type
int packet_type_code
string direction
array contributing_frame_ids
string reassembly_status
string decoder_status
int wire_length_bytes
int remaining_length_bytes
object publish_or_connect_or_connack
}
EXPECTED_OUTPUT ||--o{ MQTT_PDU : "contains"
```

**Diagram sources**
- [expected_output.json (FIX-01):1-86](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json#L1-L86)
- [expected_output.json (FIX-02):1-42](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json#L1-L42)
- [expected_output.json (FIX-03):1-62](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json#L1-L62)

**Section sources**
- [expected_output.json (FIX-01):1-86](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json#L1-L86)
- [expected_output.json (FIX-02):1-42](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/expected_output.json#L1-L42)
- [expected_output.json (FIX-03):1-62](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/expected_output.json#L1-L62)

### Dashboard Sample Data for API Testing and Demonstrations
Dashboard sample data provides static evaluation summaries for UI demos and API integration tests:
- `api-sample.json`: Small attack-only evaluation sample with accuracy, macro F1, balanced accuracy, class metrics, and confusion matrix.
- `baseline.json`: Original saved held-out test evaluation with class support and confusion matrix.

These files do not contain raw network traffic; they summarize model performance metrics suitable for demonstration purposes.

**Section sources**
- [api-sample.json:1-32](file://dashboard/public/data/api-sample.json#L1-L32)
- [baseline.json:1-27](file://dashboard/public/data/baseline.json#L1-L27)

## Dependency Analysis
Dependencies among fixture components:
- Generators depend on Python standard library (`struct`, `hashlib`, `json`, `platform`, `subprocess`, `pathlib`).
- Validators depend on Python standard library and operate independently of TShark.
- TShark is referenced for independent verification but is not required by generators or validators.
- Manifests and expected outputs are consumed by tests and evaluators to assert correctness.

```mermaid
graph TB
Generator["generate_fix_*.py"] --> PCAP["traffic.pcap"]
Generator --> Manifest["fixture_manifest.json"]
Generator --> Expected["expected_output.json"]
Validator["validate_fix_*.py"] --> PCAP
Validator --> Manifest
Validator --> Expected
Tshark["TShark CLI"] --> Verification["Independent Verification"]
```

**Diagram sources**
- [generate_fix_01.py:1-289](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L1-L289)
- [validate_fix_01.py:1-189](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L1-L189)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:636-711](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L711)

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:36-56](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L36-L56)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:636-711](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L711)

## Performance Considerations
- Generators and validators use minimal dependencies and avoid heavy libraries, ensuring fast execution in CI environments.
- PCAP files are small and deterministic, enabling quick checksum comparisons and repeated runs.
- Structural validators perform lightweight parsing and assertions, avoiding expensive dissection unless TShark is explicitly invoked.
- For large-scale experiments, prefer manifest-driven assertions over full PCAP parsing when possible.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- **Checksum failures**: Ensure generators compute IPv4 and TCP checksums correctly; validators will report invalid checksums if mismatches occur.
- **Sequence/acknowledgement mismatches**: Verify TCP sequence ranges and ACK numbers match the fixture map; validators compare against expected tuples.
- **MQTT framing errors**: Confirm Remaining Length varint encoding and PDU completeness; validators parse varints and assert PDU boundaries.
- **TShark discrepancies**: Use detailed-output extraction (`-E occurrence=a`) and JSON export (`-T json`) to count multi-PDU frames accurately; simple line counts of `tshark -Y "mqtt"` are insufficient.
- **Privacy violations**: Ensure JSON metadata does not retain raw payloads, credentials, or topic strings; manifests and expected outputs declare privacy flags.

**Section sources**
- [validate_fix_01.py:108-166](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L108-L166)
- [validate_fix_02.py:109-243](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L109-L243)
- [validate_fix_03.py:138-255](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L138-L255)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:640-666](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L640-L666)

## Conclusion
MQTTGuard’s golden fixture methodology provides deterministic, privacy-preserving test data for validating TCP reassembly, MQTT framing, and feature extraction. Generators produce reproducible PCAPs; manifests capture environment and packet maps; expected outputs define ground truth; and structural validators ensure integrity without relying on external tools. Dashboard sample data supports API and UI demonstrations. Following the guidelines here ensures consistent, verifiable, and privacy-safe test data across experiments.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Guidelines for Creating New Test Fixtures
- Define the scenario clearly: transport behavior, MQTT message types, and expected reconstruction outcomes.
- Use standard-library generators to build Ethernet II / IPv4 / TCP frames and MQTT PDUs with correct checksums and timestamps.
- Record all assumptions and deviations in `design_reconciliation` within the manifest.
- Provide an `expected_output.json` with prediction unit, counts, PDU records, and privacy flags.
- Implement a structural validator that checks libpcap, IP/TCP, and MQTT framing without retaining raw application content.
- Include a README explaining generation, privacy, and design reconciliation.
- If multi-PDU or malformed cases are involved, add TShark-based independent verification steps.

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:714-760](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L714-L760)
- [README.md (FIX-01):14-25](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/README.md#L14-L25)
- [README.md (FIX-02):15-32](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/README.md#L15-L32)
- [README.md (FIX-03):15-32](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/README.md#L15-L32)

### Maintaining Data Consistency Across Experiments
- Pin TShark version and preferences; record provenance in manifests.
- Keep fixture folders self-contained with generator, manifest, expected output, README, and validator.
- Avoid modifying existing fixtures; create new IDs for new scenarios.
- Use SHA-256 hashes to detect unintended changes in PCAP files.
- Align fixture expectations with the approved experimental feature contract, especially missingness states and dependency rules.

**Section sources**
- [fixture_manifest.json (FIX-01):111-119](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L111-L119)
- [fixture_manifest.json (FIX-02):125-142](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json#L125-L142)
- [fixture_manifest.json (FIX-03):119-136](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json#L119-L136)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:691-711](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L691-L711)

### Validating Fixture Integrity
- Run structural validators after generation to confirm PCAP, IP/TCP, and MQTT integrity.
- Compare manifest `packet_order` and `capture.sha256` against observed values.
- Validate expected outputs against extractor results, asserting PDU counts, contributing frame IDs, and statuses.
- For multi-PDU or malformed cases, run TShark detailed-output checks and document discrepancies.

**Section sources**
- [validate_fix_01.py:57-182](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L57-L182)
- [validate_fix_02.py:57-263](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L57-L263)
- [validate_fix_03.py:86-275](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L86-L275)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:636-687](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L687)

### Data Privacy and Anonymization Techniques
- Do not retain raw application payloads, credentials, or topic strings in JSON metadata or reports.
- Retain only types, flags, lengths, statuses, addresses, sequence data, and hashes outside the PCAP.
- Use synthetic topics and payloads in generators; compare lengths and structure without persisting content.
- Declare privacy flags in manifests and expected outputs to enforce compliance.

**Section sources**
- [README.md (FIX-01):18-25](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/README.md#L18-L25)
- [README.md (FIX-02):25-32](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/README.md#L25-L32)
- [README.md (FIX-03):25-32](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/README.md#L25-L32)
- [fixture_manifest.json (FIX-01):106-110](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L106-L110)
- [fixture_manifest.json (FIX-02):119-124](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/fixture_manifest.json#L119-L124)
- [fixture_manifest.json (FIX-03):113-118](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/fixture_manifest.json#L113-L118)