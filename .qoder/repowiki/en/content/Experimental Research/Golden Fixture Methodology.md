# Golden Fixture Methodology

<cite>
**Referenced Files in This Document**   
- [GOLDEN_PCAP_FIXTURE_DESIGN.md](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md)
- [generate_fix_01.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py)
- [validate_fix_01.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py)
- [fixture_manifest.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json)
- [expected_output.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json)
- [tshark_validation.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/tshark_validation.json)
- [generate_fix_02.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py)
- [validate_fix_02.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py)
- [tshark_validation.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/tshark_validation.json)
- [generate_fix_03.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py)
- [validate_fix_03.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py)
- [tshark_validation.json](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/tshark_validation.json)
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
This document explains the golden fixture design and implementation methodology used for phase 3b of MQTTGuard. The goal is to provide deterministic, reproducible PCAP fixtures that exercise critical MQTT traffic scenarios: normal one-to-one segment-to-PDU flows, TCP fragmentation across multiple segments, and multiple MQTT PDUs packed into a single TCP segment. Each fixture includes:
- A deterministic generator script using only Python standard library primitives.
- A structural validation script that independently verifies libpcap framing, Ethernet/IPv4/TCP integrity, checksums, sequence behavior, and MQTT framing without emitting raw application payloads.
- A TShark-based independent verification output capturing field exports, expert warnings/errors, reassembly evidence, and multi-PDU occurrence handling.
- A fixture manifest describing network topology, packet order, capture metadata, privacy guarantees, and documented deviations from earlier design prose.
- An expected output specification defining the canonical reconstructed MQTT PDU records, including prediction unit, contributing frames, reassembly status, decoder status, wire lengths, remaining lengths, and protocol-specific fields.

The fixture design explicitly avoids live brokers or kernel-dependent traffic because loopback or physical interfaces cannot deterministically control TCP segmentation, reordering, retransmission timing, or wire-format corruption. Instead, fixtures are synthesized at the byte level with computed IPv4 and TCP checksums, fixed timestamps, and pinned MQTT 3.1.1 control packets.

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:13-33](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L13-L33)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:36-56](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L36-L56)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:60-75](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L60-L75)

## Project Structure
The golden fixture workspace is organized per fixture under `experiments/phase_3b_golden_fixtures/fixtures`. Each fixture directory contains:
- A deterministic generator script producing `traffic.pcap`, `fixture_manifest.json`, `expected_output.json`, and a README.
- A read-only structural validator producing `structural_validation.json`.
- A TShark-based independent verification result stored as `tshark_validation.json`.

```mermaid
graph TB
Design["Golden Fixture Design<br/>GOLDEN_PCAP_FIXTURE_DESIGN.md"]
FIX01["FIX-01_normal_connect_publish"]
FIX02["FIX-02_tcp_fragmented_pdu"]
FIX03["FIX-03_multiple_pdus_one_segment"]
Generator01["generate_fix_01.py"]
Validator01["validate_fix_01.py"]
Manifest01["fixture_manifest.json"]
Expected01["expected_output.json"]
TShark01["tshark_validation.json"]
Generator02["generate_fix_02.py"]
Validator02["validate_fix_02.py"]
TShark02["tshark_validation.json"]
Generator03["generate_fix_03.py"]
Validator03["validate_fix_03.py"]
TShark03["tshark_validation.json"]
Design --> FIX01
Design --> FIX02
Design --> FIX03
FIX01 --> Generator01
FIX01 --> Validator01
FIX01 --> Manifest01
FIX01 --> Expected01
FIX01 --> TShark01
FIX02 --> Generator02
FIX02 --> Validator02
FIX02 --> TShark02
FIX03 --> Generator03
FIX03 --> Validator03
FIX03 --> TShark03
```

**Diagram sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:714-761](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L714-L761)
- [generate_fix_01.py:20-24](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L20-L24)
- [validate_fix_01.py:17-19](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L17-L19)
- [generate_fix_02.py:21-25](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py#L21-L25)
- [validate_fix_02.py:17-19](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L17-L19)
- [generate_fix_03.py:20-24](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py#L20-L24)
- [validate_fix_03.py:17-19](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L17-L19)

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:714-761](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L714-L761)

## Core Components
Each fixture follows a consistent lifecycle:
1. **Generation**: A deterministic Python script constructs Ethernet II / IPv4 / TCP frames and MQTT 3.1.1 payloads, computes checksums, writes a classic libpcap file, and emits JSON metadata.
2. **Structural Validation**: A separate read-only checker parses the generated PCAP, validates global headers, frame boundaries, IP/TCP header sizing, checksums, TCP sequence/acknowledgement progression, and MQTT Remaining Length encoding. It does not retain raw application payload content.
3. **TShark Verification**: Independent CLI dissection captures field exports, expert info, reassembly evidence, and multi-PDU occurrences. Commands pin relative sequence numbers, TCP desegmentation, and checksum analysis where relevant.
4. **Manifest and Expected Output**: The manifest documents environment provenance, network endpoints, packet order, capture format, SHA-256 hash, privacy guarantees, and any design reconciliation notes. The expected output defines the canonical reconstructed PDU records and missingness semantics.

Key responsibilities:
- `generate_fix_*.py`: Deterministic PCAP synthesis, MQTT varint encoding, checksum computation, manifest and expected output generation.
- `validate_fix_*.py`: Structural validation of libpcap, Ethernet/IPv4/TCP, MQTT framing, and fixture-specific assertions (fragmentation, coalescing).
- `tshark_validation.json`: Captures actual TShark outputs, commands, preferences, expert warnings/errors, and pass/fail status.
- `fixture_manifest.json`: Canonical fixture metadata including packet order, network identity, capture properties, and privacy declarations.
- `expected_output.json`: Canonical expected reconstructed MQTT PDU records with prediction unit, contributing frames, reassembly status, decoder status, wire lengths, and protocol fields.

**Section sources**
- [generate_fix_01.py:1-6](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L1-L6)
- [validate_fix_01.py:1-7](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L1-L7)
- [fixture_manifest.json:1-121](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L1-L121)
- [expected_output.json:1-86](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json#L1-L86)

## Architecture Overview
The golden fixture architecture separates concerns between deterministic generation, structural validation, and independent protocol dissection. This separation ensures that fixture correctness does not depend on a single toolchain.

```mermaid
sequenceDiagram
participant Dev as "Developer"
participant Gen as "Generator Script"
participant PCAP as "traffic.pcap"
participant StructVal as "Structural Validator"
participant TShark as "TShark CLI"
participant Results as "Validation JSON"
Dev->>Gen : Run generate_fix_XX.py
Gen->>PCAP : Write deterministic libpcap bytes
Gen->>Results : Write fixture_manifest.json
Gen->>Results : Write expected_output.json
Dev->>StructVal : Run validate_fix_XX.py
StructVal->>PCAP : Parse libpcap, Ethernet, IPv4, TCP
StructVal->>Results : Write structural_validation.json
Dev->>TShark : Run tshark field export / JSON / PDML
TShark->>Results : Write tshark_validation.json
```

**Diagram sources**
- [generate_fix_01.py:147-289](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L147-L289)
- [validate_fix_01.py:57-189](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L57-L189)
- [tshark_validation.json:19-79](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/tshark_validation.json#L19-L79)

## Detailed Component Analysis

### FIX-01: Normal CONNECT and PUBLISH
FIX-01 exercises baseline MQTT 3.1.1 framing with a strict one-to-one mapping between data-bearing TCP segments and MQTT PDUs. The fixture contains:
- A TCP three-way handshake.
- One CONNECT PDU.
- One CONNACK response.
- One QoS 0 PUBLISH.
- One DISCONNECT.

The generator builds valid MQTT variable headers and payloads, asserts exact wire lengths, constructs Ethernet/IPv4/TCP frames with computed checksums, and writes a classic libpcap file with microsecond timestamps anchored to a fixed epoch. The manifest records the deterministic packet order, TCP stream identity, capture format, SHA-256 hash, and documented design reconciliation regarding CONNECT length and teardown expectations. The expected output defines four reconstructed MQTT PDUs with prediction unit `reconstructed_mqtt_pdu`, contributing frame IDs, reassembly status `complete`, decoder status `decoded`, wire lengths, remaining lengths, and protocol-specific fields such as clean session, will flag, return code, QoS, topic length, and payload length.

```mermaid
flowchart TD
Start(["Generate FIX-01"]) --> BuildPDUs["Build CONNECT, CONNACK, PUBLISH, DISCONNECT"]
BuildPDUs --> AssertLengths["Assert MQTT wire lengths"]
AssertLengths --> BuildFrames["Build Ethernet/IPv4/TCP frames"]
BuildFrames --> ComputeChecksums["Compute IPv4/TCP checksums"]
ComputeChecksums --> WritePCAP["Write traffic.pcap"]
WritePCAP --> WriteManifest["Write fixture_manifest.json"]
WriteManifest --> WriteExpected["Write expected_output.json"]
WriteExpected --> ValidateStruct["Run validate_fix_01.py"]
ValidateStruct --> CheckFraming["Validate libpcap, IP/TCP, MQTT framing"]
CheckFraming --> TSharkVerify["Run TShark field export"]
TSharkVerify --> RecordResult["Record tshark_validation.json"]
```

**Diagram sources**
- [generate_fix_01.py:147-289](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L147-L289)
- [validate_fix_01.py:57-189](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L57-L189)
- [tshark_validation.json:19-79](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/tshark_validation.json#L19-L79)

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:89-159](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L89-L159)
- [generate_fix_01.py:147-289](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L147-L289)
- [validate_fix_01.py:57-189](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L57-L189)
- [fixture_manifest.json:1-121](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/fixture_manifest.json#L1-L121)
- [expected_output.json:1-86](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/expected_output.json#L1-L86)

### FIX-02: TCP Fragmented PUBLISH
FIX-02 tests TCP stream reassembly by splitting one large MQTT PUBLISH PDU across two TCP data segments. The total PDU size is 2,400 bytes; segment 1 carries 1,400 bytes and segment 2 carries 1,000 bytes. Neither segment alone forms a complete MQTT PDU. The generator:
- Encodes MQTT Remaining Length correctly as a Variable Byte Integer.
- Builds a synthetic bulk payload pattern without retaining it in metadata.
- Splits the PDU into two contiguous TCP segments with correct sequence ranges.
- Writes a six-frame capture containing handshake, two data segments, and a broker ACK.

The structural validator checks:
- Exactly six packets.
- Contiguous TCP sequence progression from segment 1 to segment 2.
- That neither segment alone is a complete MQTT PDU.
- That concatenating both segments yields exactly one PUBLISH with the expected Remaining Length, topic length, payload length, and QoS/DUP/Retain flags.

TShark verification confirms:
- Reassembled TCP stream length equals the full PDU size.
- Segment count and contributing frames.
- Exactly one MQTT PDU object in JSON output.
- Frame-level display filter matching versus PDU counting caveats.

```mermaid
flowchart TD
Start(["Generate FIX-02"]) --> BuildPDU["Build 2400-byte PUBLISH PDU"]
BuildPDU --> EncodeRL["Encode Remaining Length varint"]
EncodeRL --> SplitSegments["Split into 1400 + 1000 bytes"]
SplitSegments --> BuildTCP["Build two TCP segments with contiguous seq"]
BuildTCP --> WritePCAP["Write traffic.pcap"]
WritePCAP --> ValidateStruct["Run validate_fix_02.py"]
ValidateStruct --> CheckContiguity["Check seq contiguity and PDU completeness"]
CheckContiguity --> TSharkVerify["Run TShark with tcp.desegment_tcp_streams:TRUE"]
TSharkVerify --> RecordReassembly["Record reassembly evidence"]
```

**Diagram sources**
- [generate_fix_02.py:191-237](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py#L191-L237)
- [validate_fix_02.py:170-244](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L170-L244)
- [tshark_validation.json:48-112](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/tshark_validation.json#L48-L112)

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:161-214](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L161-L214)
- [generate_fix_02.py:191-488](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/generate_fix_02.py#L191-L488)
- [validate_fix_02.py:57-270](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/validate_fix_02.py#L57-L270)
- [tshark_validation.json:1-175](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/tshark_validation.json#L1-L175)

### FIX-03: Multiple PDUs in One TCP Segment
FIX-03 tests TCP packet coalescing by packing two complete MQTT PUBLISH PDUs into a single TCP data segment. The combined payload is 58 bytes: PDU A is 30 bytes and PDU B is 28 bytes. The generator:
- Builds two QoS 0 PUBLISH PDUs with synthetic topics and payloads.
- Concatenates them back-to-back.
- Wraps the concatenated payload in one TCP segment.
- Includes handshake and a broker ACK.

The structural validator:
- Verifies exactly five packets and one TCP data segment.
- Parses the first PDU boundary using Remaining Length.
- Parses the second PDU boundary after advancing the cursor.
- Confirms no extra bytes remain after both PDUs.
- Compares synthetic topic and payload constants in-process without persisting them in result JSON.

TShark verification uses:
- Field export with `-E occurrence=a` to show two MQTT message type occurrences on frame 4.
- JSON and PDML exports to confirm two separate MQTT protocol blocks.
- Notes clarifying that frame match counts are not PDU counts and that JSON object nesting may vary by TShark version.

```mermaid
flowchart TD
Start(["Generate FIX-03"]) --> BuildPDU_A["Build PUBLISH A (30 bytes)"]
BuildPDU_A --> BuildPDU_B["Build PUBLISH B (28 bytes)"]
BuildPDU_B --> Concatenate["Concatenate PDUs"]
Concatenate --> WrapTCP["Wrap in one TCP segment"]
WrapTCP --> WritePCAP["Write traffic.pcap"]
WritePCAP --> ValidateStruct["Run validate_fix_03.py"]
ValidateStruct --> ParseFirstPDU["Parse PDU A via Remaining Length"]
ParseFirstPDU --> ParseSecondPDU["Parse PDU B via Remaining Length"]
ParseSecondPDU --> NoTrailingBytes["Assert no trailing bytes"]
NoTrailingBytes --> TSharkVerify["Run TShark occurrence and PDML"]
TSharkVerify --> ConfirmTwoPDUs["Confirm two PUBLISH PDUs in one frame"]
```

**Diagram sources**
- [generate_fix_03.py:186-241](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py#L186-L241)
- [validate_fix_03.py:200-256](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L200-L256)
- [tshark_validation.json:61-138](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/tshark_validation.json#L61-L138)

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:217-270](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L217-L270)
- [generate_fix_03.py:186-471](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/generate_fix_03.py#L186-L471)
- [validate_fix_03.py:86-282](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/validate_fix_03.py#L86-L282)
- [tshark_validation.json:1-208](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/tshark_validation.json#L1-L208)

### Conceptual Overview
The fixture methodology enforces a clear separation between transport-layer behavior and application-layer MQTT semantics:
- Transport behaviors include segmentation, coalescing, out-of-order arrival, and retransmission.
- Application behaviors include MQTT control packet types, Remaining Length Varint encoding, conditional Connect Flags, and privacy-preserving feature extraction.
- Missingness states are designed to distinguish TCP features that remain valid even when MQTT decoding fails, from MQTT fields whose required decoding failed.

```mermaid
graph TB
Transport["Transport Layer<br/>Ethernet II / IPv4 / TCP"]
MQTT["Application Layer<br/>MQTT 3.1.1"]
Fixtures["Golden Fixtures<br/>Deterministic PCAPs"]
Validators["Validators<br/>Structural + TShark"]
Outputs["Outputs<br/>Manifest + Expected + Validation"]
Fixtures --> Transport
Fixtures --> MQTT
Transport --> Validators
MQTT --> Validators
Validators --> Outputs
```

[No sources needed since this diagram shows conceptual workflow, not actual code structure]

## Dependency Analysis
The fixture system has low coupling and high cohesion:
- Generators depend only on Python standard library modules (`struct`, `hashlib`, `json`, `pathlib`, `subprocess`, `platform`, `sys`).
- Structural validators depend only on Python standard library modules and read-only access to `traffic.pcap`.
- TShark verification depends on an external CLI but is captured as JSON artifacts rather than runtime execution during fixture generation.
- Manifests and expected outputs are pure JSON files consumed by downstream test harnesses.

```mermaid
graph LR
Generator["generate_fix_XX.py"] --> PCAP["traffic.pcap"]
Generator --> Manifest["fixture_manifest.json"]
Generator --> Expected["expected_output.json"]
Validator["validate_fix_XX.py"] --> PCAP
Validator --> StructResult["structural_validation.json"]
TShark["tshark CLI"] --> PCAP
TShark --> TSharkResult["tshark_validation.json"]
```

**Diagram sources**
- [generate_fix_01.py:10-17](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L10-L17)
- [validate_fix_01.py:11-14](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L11-L14)
- [tshark_validation.json:19-79](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/tshark_validation.json#L19-L79)

**Section sources**
- [generate_fix_01.py:10-17](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix_01.py#L10-L17)
- [validate_fix_01.py:11-14](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L11-L14)
- [tshark_validation.json:19-79](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/tshark_validation.json#L19-L79)

## Performance Considerations
The golden fixtures are small, deterministic, and intended for repeatable testing rather than high-throughput benchmarking:
- FIX-01 generates seven frames with four small MQTT PDUs.
- FIX-02 generates six frames with one large fragmented PDU.
- FIX-03 generates five frames with two PDUs in one segment.

Because generators use only standard library operations and write binary files directly, performance overhead is minimal. The primary cost is checksum computation and JSON serialization, which are negligible for these fixture sizes. TShark invocation is external and should be considered separately in CI environments where CLI availability and version differences matter.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their resolution strategies:
- **Unexpected MQTT PDU count**: Remember that `tshark -Y mqtt | wc -l` counts matching frames, not individual PDUs. For coalesced traffic like FIX-03, use detailed field export with `-E occurrence=a` or parse JSON/PDML layer trees.
- **Fragmentation not reassembled**: Ensure TShark runs with `tcp.desegment_tcp_streams:TRUE`. In FIX-02, verify that the reassembled length matches the full PDU size and that segment contributions are recorded.
- **Malformed MQTT assumptions**: Do not assume TShark’s exact malformed-packet behavior without empirical verification. The design explicitly marks malformed cases as requiring pinned TShark behavior checks.
- **Checksum failures**: Structural validators compute and verify IPv4 and TCP checksums. If validation fails, regenerate fixtures and compare SHA-256 hashes.
- **Privacy violations**: Generators and validators do not retain raw application payloads, credentials, or topic strings in JSON results. If sensitive data appears, inspect the generator and validator scripts for unintended persistence.

**Section sources**
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:636-687](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L636-L687)
- [GOLDEN_PCAP_FIXTURE_DESIGN.md:691-711](file://experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md#L691-L711)
- [tshark_validation.json:132-137](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/tshark_validation.json#L132-L137)
- [tshark_validation.json:159-168](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/tshark_validation.json#L159-L168)

## Conclusion
The golden fixture methodology for phase 3b provides a rigorous, reproducible foundation for validating MQTTGuard’s TCP stream reassembly and MQTT PDU parsing. By combining deterministic Python generators, independent structural validators, and TShark-based dissection artifacts, the fixtures ensure consistent testing across environments and development iterations. The three implemented fixtures cover:
- Normal one-to-one MQTT framing.
- TCP fragmentation requiring reassembly.
- Multiple MQTT PDUs within a single TCP segment.

The fixture manifest system, expected output specifications, and verification protocols together form a robust contract for future extractor implementations, ensuring that transport anomalies and application-layer semantics are tested against authoritative ground truth.

[No sources needed since this section summarizes without analyzing specific files]