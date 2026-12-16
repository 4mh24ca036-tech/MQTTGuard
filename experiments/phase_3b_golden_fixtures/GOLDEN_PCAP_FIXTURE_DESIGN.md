# MQTTGuard Phase 3B – Step 1: Golden PCAP Fixture Design Plan

## Document Metadata
- **Project**: MQTTGuard (IoT-Oriented Intelligent Intrusion Detection System)
- **Phase**: Phase 3B – Step 1 (Golden PCAP Fixture Design)
- **Status**: Design Complete – Awaiting Review
- **Canonical Feature Contract**: `experiments/experimental_v1/feature_contract.json` (Schema Version: `1.0.0-draft`)
- **Contract Design Reference**: `experiments/experimental_v1/FEATURE_CONTRACT_DESIGN.md`
- **Output Document Path**: `experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md`

---

## 1. Executive Summary & Objective

This document establishes the comprehensive engineering design plan for the **MQTTGuard Golden PCAP Test Fixtures**. The primary purpose of these golden fixtures is to provide deterministic, ground-truth network captures with rigorously defined expected outputs. These fixtures will be used to develop, test, and independently verify:
1. Robust TCP stream reassembly under fragmentation, packet coalescing, reordering, and retransmission.
2. Protocol-compliant MQTT control packet framing across all standard message boundaries.
3. Strict adherence to the approved experimental feature contract (`mqttguard.experimental_feature_contract`), including:
   - Treating **one complete reconstructed MQTT PDU** (`reconstructed_mqtt_pdu`) as the atomic prediction unit.
   - Enforcing all six standard missingness states (`present`, `valid_zero`, `not_applicable`, `applicable_but_missing`, `could_not_decode`, `unknown`).
   - Enforcing feature-specific dependency rules for missingness propagation: independently decoded TCP/IP transport features remain valid (`present` or `valid_zero`) when MQTT application decoding fails, and `could_not_decode` applies only to fields whose required decoding failed.
   - Enforcing strict payload and credential privacy (no retention of raw application payloads, Will payloads, usernames, passwords, or raw topic strings).
   - Rejecting silent data coercion (e.g., never coercing missing values or protocol non-applicability to numeric zero or boolean false).

### Strict Boundary Enforcement
This document represents **Step 1: Design Only**. In compliance with project governance:
- No implementation code, extractor code, or validator code is modified or executed.
- No PCAP files are generated, and no packet synthesis or verification scripts have been executed.
- No model training or evaluation is performed.
- No datasets or baseline artifacts are modified.
- The 1 GB legitimate PCAP is not scanned or altered.
- All unresolved protocol semantics and statistical transformations remain explicitly designated **TBD**.

---

## 2. Environment and Tool Availability Analysis

To ensure that golden fixtures can be deterministically generated, verified, and re-executed across diverse developer and CI environments, this section evaluates tool availability.

### 2.1 Tool Classification: Verified vs. Referenced / Expected

To avoid ungrounded assumptions, tools are strictly classified based on their empirical verification status in the current environment:

| Tool / Technology | Verification Status in Current Environment | Documented Role in Fixture Workflow | Capabilities, Constraints & Caveats |
| :--- | :--- | :--- | :--- |
| **Python Standard Library (`struct`, `socket`, `pathlib`, `json`, `dataclasses`)** | **Verified Executable** | Primary deterministic packet synthesis engine. | Can synthesize standard Libpcap format files (`.pcap`) with exact byte-level control of Ethernet, IPv4, TCP headers, checksums, and application payloads. Zero external dependencies. |
| **Scapy (`scapy.layers.inet`, `scapy.all.wrpcap`)** | **Referenced / Expected (Unverified)** | Candidate packet crafting and PCAP synthesis tool. | Industry-standard packet crafting library. However, its installation and execution in the host Python environment **have not been verified** in this session (direct shell execution is blocked by the environment shell configuration). Must be empirically checked before use. |
| **TShark / Wireshark CLI** | **Referenced (Unverified)** | Independent dissector for automated verification. | Referenced in `src/feature_extractor.py`. However, its local executable path, version, and runtime execution in this environment **have not been verified**. Exact CLI behavior on malformed packets and multi-PDU frames must be empirically tested. |
| **Wireshark GUI** | **Referenced (Unverified)** | Manual visual verification of protocol trees. | Desktop visual tool for interactive packet inspection. Unverified in headless or automated CI execution. |
| **Live MQTT Brokers (e.g., Mosquitto, Eclipse Paho)** | **Disqualified for Fixtures** | Client-broker traffic exchange over network sockets. | **Disqualified for golden fixtures**: Kernel TCP stack on loopback or physical interfaces prevents deterministic control of TCP segmentation, sequence reordering, retransmission timing, and wire-format corruption. |

### 2.2 Explicit Confirmation of Non-Execution
- **No packet synthesis has been performed.**
- **No PCAP files have been generated.**
- **No TShark or Python verification commands have been executed.**
All fixture specifications, byte layouts, expected records, and verification outputs documented below are design-level ground-truth specifications awaiting empirical execution in subsequent phases.

---

## 3. Fixture Design Summary Matrix

The following table summarizes the nine golden PCAP fixtures designed to exercise all critical TCP reassembly, framing, protocol compliance, error handling, and missingness requirements.

| Fixture ID | Fixture Name | Network / Transport Behavior | Generation Technique | TCP Segments (Data) | Expected Reconstructed MQTT PDUs | Expected Diagnostic Records | Reassembly Status | Decoder Status | Independent Verification Method |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **FIX-01** | `normal_connect_publish` | Standard 1:1 segment-to-PDU flow: CONNECT, CONNACK, QoS 0 PUBLISH, DISCONNECT. | Programmatic packet synthesis | 4 data (+ 3 handshake) | **4 PDUs** (1 CONNECT, 1 CONNACK, 1 PUBLISH, 1 DISCONNECT) | 0 | `complete` for all 4 | `decoded` for all 4 | Detailed multi-PDU TShark extraction (`-E occurrence=a`); field export comparison. |
| **FIX-02** | `tcp_fragmented_pdu` | 1 large MQTT PUBLISH PDU (2,400 bytes) fragmented across 2 TCP data segments. | Programmatic packet synthesis with split payload | 2 data (+ handshake) | **1 PDU** (PUBLISH) | 0 | `complete` (spans frames 4, 5) | `decoded` | Wireshark reassembly tree (`[Reassembled TCP]`); byte offset verification. |
| **FIX-03** | `tcp_coalesced_pdus` | 4 complete MQTT PDUs packed into a single 78-byte TCP segment (2 PUBLISH, 1 PINGREQ, 1 DISCONNECT). | Programmatic packet synthesis with concatenated PDUs | 1 data (+ handshake) | **4 PDUs** (2 PUBLISH, 1 PINGREQ, 1 DISCONNECT) | 0 | `complete` for all 4 | `decoded` for all 4 | Detailed multi-occurrence field export (`-E occurrence=a`) or `-T json` layer array. |
| **FIX-04** | `tcp_out_of_order` | 2-segment PUBLISH arriving out of order (Segment 2 captured before Segment 1). | Programmatic synthesis with inverted capture order | 2 data (+ handshake) | **1 PDU** (PUBLISH) | 0 | `complete` (after sequence reordering) | `decoded` | Wireshark expert info (`[TCP Out-of-Order]`); contiguous stream reassembly verification. |
| **FIX-05** | `tcp_retransmission` | Retransmission of Segment A carrying PDU A, followed by Segment B carrying PDU B. | Programmatic synthesis with duplicate TCP sequence window | 3 data (Seg A, Seg B, Retrans A) | **2 PDUs** (PDU A and PDU B; deduplication prevents 3rd PDU) | 0 | `complete` for both | `decoded` | Wireshark `[TCP Retransmission]`; exact PDU count assertion = 2. |
| **FIX-06A** | `malformed_mqtt_packet_type` | Corrupted Fixed Header byte 0: invalid/reserved MQTT control packet type (`0x00`). | Programmatic synthesis with illegal packet type byte | 1 data (+ handshake) | **0 valid PDUs** | **1 error record** | `malformed` (framing) | `failed` | Wireshark `[Malformed Packet: MQTT]`; TCP features preserved, MQTT features `could_not_decode`. |
| **FIX-06B** | `malformed_mqtt_remaining_length` | Corrupted Remaining Length Varint: 5 consecutive bytes with continuation bit set (>4-byte limit). | Programmatic synthesis with illegal 5-byte Varint | 1 data (+ handshake) | **0 valid PDUs** | **1 error record** | `malformed` (framing) | `failed` | Wireshark `[Malformed Packet: MQTT]`; TCP features preserved, length/payload `could_not_decode`. |
| **FIX-07** | `connect_with_will` | CONNECT with Will Flag = 1, Will QoS = 1, Will Retain = 1, Will Topic & Message present. | Programmatic synthesis with valid Will flags and payload | 1 data (+ handshake) | **1 PDU** (CONNECT) | 0 | `complete` | `decoded` | TShark Will fields export; Will lengths present; raw content withheld. |
| **FIX-08** | `connect_without_will` | CONNECT with Will Flag = 0. Will QoS, Will Retain, and Will Topic/Message absent. | Programmatic synthesis with Will Flag = 0 | 1 data (+ handshake) | **1 PDU** (CONNECT) | 0 | `complete` | `decoded` | TShark Will fields export; `willflag` is `valid_zero`; Will QoS/Retain are `not_applicable`. |

---

## 4. Detailed Specification for All Nine Fixtures

Every fixture specification explicitly distinguishes:
1. **Expected TCP segments** (segment count, sequence ranges, ACK numbers, capture order).
2. **Expected reconstructed MQTT PDUs** (reconstructed message count, types, prediction units).
3. **Expected diagnostic records** (diagnostic/error records emitted, status flags).
4. **Expected feature missingness** (transport vs application missingness states under dependency-specific propagation).
5. **What remains unverified until execution** (dissector quirks, command output formats, timeouts).

---

### Fixture FIX-01: Normal MQTT CONNECT and PUBLISH

#### 1. Fixture Identity & Scope
- **Fixture ID**: `FIX-01_normal_connect_publish`
- **Category**: Baseline Protocol Compliance & 1:1 Framing
- **Target MQTT Version**: 3.1.1 (Protocol Level `4`, Protocol Name `"MQTT"`)
- **Transport**: Clean TCP stream over IPv4.

#### 2. Network Behavior Represented
A standard, unencumbered client-server interaction:
1. TCP 3-way handshake (`SYN`, `SYN-ACK`, `ACK`).
2. Client sends a standard MQTT `CONNECT` packet (Clean Session = 1, Keep Alive = 60s, Client ID = `"sensor_node_01"`, Will Flag = 0, Credentials = 0).
3. Broker responds with MQTT `CONNACK` (Session Present = 0, Return Code = 0 / Connection Accepted).
4. Client sends an MQTT `PUBLISH` packet with QoS 0, Retain 0, Topic = `"telemetry/temp"`, Payload = `"24.8"`.
5. Client sends an MQTT `DISCONNECT` packet (Length = 0).
6. TCP teardown.

#### 3. Traffic Generation Details
- **Frame Sequence (Capture Order)**:
  - `Frame 1` (t = 0.000s): TCP SYN (`Client:54321` -> `Broker:1883`, `Seq = 1000`, `Ack = 0`, `Len = 0`)
  - `Frame 2` (t = 0.005s): TCP SYN-ACK (`Broker:1883` -> `Client:54321`, `Seq = 5000`, `Ack = 1001`, `Len = 0`)
  - `Frame 3` (t = 0.006s): TCP ACK (`Client:54321` -> `Broker:1883`, `Seq = 1001`, `Ack = 5001`, `Len = 0`)
  - `Frame 4` (t = 0.010s): TCP PSH-ACK (`Client` -> `Broker`, `Seq = 1001..1030`, `Ack = 5001`, `Len = 30`). Payload: MQTT CONNECT.
  - `Frame 5` (t = 0.015s): TCP PSH-ACK (`Broker` -> `Client`, `Seq = 5001..5004`, `Ack = 1031`, `Len = 4`). Payload: MQTT CONNACK.
  - `Frame 6` (t = 0.025s): TCP PSH-ACK (`Client` -> `Broker`, `Seq = 1031..1052`, `Ack = 5005`, `Len = 22`). Payload: MQTT PUBLISH.
  - `Frame 7` (t = 0.035s): TCP PSH-ACK (`Client` -> `Broker`, `Seq = 1053..1054`, `Ack = 5005`, `Len = 2`). Payload: MQTT DISCONNECT.

#### 4. Explicit Expected Outcomes

- **Expected TCP Segments**:
  - Total frames captured: **7**.
  - TCP handshake frames: 3 (Frames 1, 2, 3).
  - TCP data segments: 4 (Frames 4, 5, 6, 7).
  - Strict 1:1 mapping between data segments and MQTT PDUs.

- **Expected Reconstructed MQTT PDUs**:
  - Total reconstructed PDUs: Exactly **4**.
  - PDU 0: `CONNECT` (Frame 4, direction: `initiator_to_responder`, `reassembly_status: complete`, `decoder_status: decoded`).
  - PDU 1: `CONNACK` (Frame 5, direction: `responder_to_initiator`, `reassembly_status: complete`, `decoder_status: decoded`).
  - PDU 2: `PUBLISH` (Frame 6, direction: `initiator_to_responder`, `reassembly_status: complete`, `decoder_status: decoded`).
  - PDU 3: `DISCONNECT` (Frame 7, direction: `initiator_to_responder`, `reassembly_status: complete`, `decoder_status: decoded`).

- **Expected Diagnostic Records**:
  - Exactly **0** diagnostic error records.

- **Expected Feature Missingness**:
  - *TCP Transport Features*: All 4 PDUs have `tcp_segment_payload_length_bytes`, `tcp_time_delta_seconds`, and `tcp_flag_mask` with status `present` or `valid_zero`. `tcp_time_delta_transform_candidate` has status `unknown` (unresolved formula).
  - *CONNECT (PDU 0)*:
    - `mqtt.conflag.cleansess`: `value = 1, status = "present"`
    - `mqtt.conflag.willflag`: `value = 0, status = "valid_zero"`
    - `mqtt.conflag.qos`, `mqtt.conflag.retain`: `value = null, status = "not_applicable"` (conditional on willflag == 1)
    - `mqtt_will_topic_length_bytes`, `mqtt_will_payload_length_bytes`: `value = null, status = "not_applicable"`
    - Non-CONNECT protocol fields: `value = null, status = "not_applicable"`
  - *CONNACK (PDU 1)*:
    - `mqtt_conack_flag_bits.sp`: `value = 0, status = "valid_zero"`
    - `mqtt_conack_result_code`: `value = 0, status = "valid_zero"`
    - Non-CONNACK fields: `value = null, status = "not_applicable"`
  - *PUBLISH (PDU 2)*:
    - `mqtt_qos_code`: `value = 0, status = "valid_zero"`
    - `mqtt.dupflag`, `mqtt_retain_flag`: `value = 0, status = "valid_zero"`
    - `mqtt_packet_identifier` (`mqtt.msgid`): `value = null, status = "not_applicable"` (conditional on QoS > 0)
    - `mqtt_payload_length_bytes`: `value = 4, status = "present"` (raw payload excluded)
  - *DISCONNECT (PDU 3)*:
    - `mqtt_remaining_length_bytes`: `value = 0, status = "valid_zero"`
    - All packet-specific fields: `value = null, status = "not_applicable"`

- **What Remains Unverified Until Execution**:
  - Pinned TShark CLI field export formatting and command syntax in the local runtime.
  - Sub-millisecond timestamp precision attribution from frame timestamps to reconstructed PDUs.

---

### Fixture FIX-02: One MQTT PDU Fragmented Across Multiple TCP Segments

#### 1. Fixture Identity & Scope
- **Fixture ID**: `FIX-02_tcp_fragmented_pdu`
- **Category**: TCP Stream Reassembly & Fragmentation
- **Target MQTT Version**: 3.1.1
- **Transport**: Multi-segment TCP stream.

#### 2. Network Behavior Represented
A single large MQTT PUBLISH message whose wire size exceeds the Maximum Segment Size (MSS) or is split by sender socket buffering across 2 TCP segments:
- Total MQTT PUBLISH PDU size: **2,400 bytes**.
- Segment 1 carries bytes `0..1399` (1,400 bytes, containing Fixed Header, Topic Name, and first portion of payload).
- Segment 2 carries bytes `1400..2399` (1,000 bytes, containing the remaining payload).

#### 3. Traffic Generation Details
- **Frame Sequence (Capture Order)**:
  - `Frame 1..3`: TCP 3-way handshake (`ISN = 1000`, `Ack = 5000`).
  - `Frame 4` (t = 0.010s): TCP segment 1 (`Seq = 1001..2400`, `Ack = 5001`, `Len = 1400`, `Flags = ACK`).
    - Bytes `0..2`: `0x30, 0xDF, 0x12` (PUBLISH QoS 0, Remaining Length = 2,397 bytes encoded via 2-byte Varint).
    - Bytes `3..18`: Topic Length (`14`) and Topic Name (`"bulk/telemetry"`).
    - Bytes `19..1399`: First 1,381 bytes of application payload.
  - `Frame 5` (t = 0.012s): TCP segment 2 (`Seq = 2401..3400`, `Ack = 5001`, `Len = 1000`, `Flags = PSH, ACK`).
    - Bytes `0..999`: Remaining 1,000 bytes of application payload.
  - `Frame 6` (t = 0.015s): TCP ACK from broker (`Seq = 5001`, `Ack = 3401`, `Len = 0`).

#### 4. Explicit Expected Outcomes

- **Expected TCP Segments**:
  - Total frames captured: **6**.
  - TCP handshake frames: 3 (Frames 1, 2, 3).
  - TCP data segments: 2 (Frames 4 and 5). Contiguous sequence progression (`1001..2400` followed by `2401..3400`).
  - Neither data segment alone contains a complete MQTT PDU.

- **Expected Reconstructed MQTT PDUs**:
  - Total reconstructed PDUs: Exactly **1** (PUBLISH).
  - Emitting 2 records (one per TCP segment) or 0 records violates the contract prediction unit.
  - Provenance: `contributing_frame_ids: [4, 5]`, `first_contributing_frame: 4`, `last_contributing_frame: 5`, `reassembly_status: "complete"`, `decoder_status: "decoded"`.

- **Expected Diagnostic Records**:
  - Exactly **0** diagnostic error records.

- **Expected Feature Missingness**:
  - *TCP Transport Features*: `tcp_segment_payload_length_bytes` provenance records multi-frame contributions `[1400, 1000]`. Primary value reflects approved aggregation policy (or primary frame length 1400, status `present`).
  - *MQTT Protocol Features*:
    - `mqtt_packet_type`: `value = 3, status = "present"`
    - `mqtt_remaining_length_bytes`: `value = 2397, status = "present"`
    - `mqtt_payload_length_bytes`: `value = 2381, status = "present"` (total reassembled payload length)
    - `mqtt_qos_code`: `value = 0, status = "valid_zero"`
    - Non-PUBLISH features: `value = null, status = "not_applicable"`

- **What Remains Unverified Until Execution**:
  - Whether TShark CLI execution with `-o tcp.desegment_tcp_streams:TRUE` attributes the reassembled PDU strictly to Frame 5 or reports Frame 4 as a reassembled fragment.
  - The final aggregation formula for TCP transport features across multi-segment reassembly.

---

### Fixture FIX-03: Multiple MQTT PDUs Contained in One TCP Segment

#### 1. Fixture Identity & Scope
- **Fixture ID**: `FIX-03_tcp_coalesced_pdus`
- **Category**: TCP Packet Coalescing / Packing
- **Target MQTT Version**: 3.1.1
- **Transport**: Single TCP data segment containing concatenated application PDUs.

#### 2. Network Behavior Represented
Coalescing of multiple small MQTT control packets into a single TCP segment due to TCP Nagle's algorithm, socket buffer packing, or rapid sender queuing:
- Total TCP payload: **78 bytes**.
- Contains 4 distinct MQTT PDUs concatenated contiguously:
  1. `PUBLISH #1` (32 bytes: Topic `"dev/1"`, Payload `"ping"`)
  2. `PUBLISH #2` (42 bytes: Topic `"dev/2"`, Payload `"status_ok"`)
  3. `PINGREQ` (2 bytes: `0xC0, 0x00`)
  4. `DISCONNECT` (2 bytes: `0xE0, 0x00`)

#### 3. Traffic Generation Details
- **Frame Sequence (Capture Order)**:
  - `Frame 1..3`: TCP 3-way handshake.
  - `Frame 4` (t = 0.010s): Single TCP PSH-ACK segment (`Seq = 1001..1078`, `Ack = 5001`, `Len = 78`).
    - Offset `0..31`: Bytes of PUBLISH #1.
    - Offset `32..73`: Bytes of PUBLISH #2.
    - Offset `74..75`: Bytes of PINGREQ (`0xC0, 0x00`).
    - Offset `76..77`: Bytes of DISCONNECT (`0xE0, 0x00`).

#### 4. Explicit Expected Outcomes

- **Expected TCP Segments**:
  - Total frames captured: **4**.
  - TCP handshake frames: 3 (Frames 1, 2, 3).
  - TCP data segments: **1** (Frame 4, `Len = 78`).

- **Expected Reconstructed MQTT PDUs**:
  - Total reconstructed PDUs: Exactly **4**.
  - PDU 0: `PUBLISH` (Offset 0..31, `contributing_frame_ids: [4]`, `reassembly_status: complete`).
  - PDU 1: `PUBLISH` (Offset 32..73, `contributing_frame_ids: [4]`, `reassembly_status: complete`).
  - PDU 2: `PINGREQ` (Offset 74..75, `contributing_frame_ids: [4]`, `reassembly_status: complete`).
  - PDU 3: `DISCONNECT` (Offset 76..77, `contributing_frame_ids: [4]`, `reassembly_status: complete`).
  - Emitting only 1 record (matching the 1 TCP segment) is a critical prediction-unit violation.

- **Expected Diagnostic Records**:
  - Exactly **0** diagnostic error records.

- **Expected Feature Missingness**:
  - *TCP Transport Features*: All 4 records cite `contributing_frame_ids = [4]` with `tcp_segment_payload_length_bytes = 78, status = "present"`.
  - *PDUs 0 & 1 (PUBLISH)*: `mqtt_payload_length_bytes` = 4 and 9 (`present`), `mqtt_qos_code = 0` (`valid_zero`), non-PUBLISH fields `not_applicable`.
  - *PDU 2 (PINGREQ)*: `mqtt_packet_type = 12` (`present`), `mqtt_remaining_length_bytes = 0` (`valid_zero`), all specific flags `not_applicable`.
  - *PDU 3 (DISCONNECT)*: `mqtt_packet_type = 14` (`present`), `mqtt_remaining_length_bytes = 0` (`valid_zero`), all specific flags `not_applicable`.

- **What Remains Unverified Until Execution**:
  - Exact TShark CLI behavior when multiple PDUs occur in one frame (e.g., `-E occurrence=a` vs `-T json` layer arrays).
  - Independent verification script handling of multi-value field strings.

---

### Fixture FIX-04: Out-of-Order TCP Segments

#### 1. Fixture Identity & Scope
- **Fixture ID**: `FIX-04_tcp_out_of_order`
- **Category**: TCP Transport Anomaly & Reordering
- **Target MQTT Version**: 3.1.1
- **Transport**: TCP stream with misordered packet arrival in capture file.

#### 2. Network Behavior Represented
A 2-segment MQTT PUBLISH message where network route jitter causes Segment 2 to arrive at the capture point BEFORE Segment 1:
- Segment 2 (`Seq = 2001..3000`, `Len = 1000`) is captured in Frame 4.
- Segment 1 (`Seq = 1001..2000`, `Len = 1000`, containing MQTT Fixed Header) is captured in Frame 5.

#### 3. Traffic Generation Details
- **Frame Sequence (Capture Order)**:
  - `Frame 1..3`: TCP 3-way handshake (`Client ISN = 1000`).
  - `Frame 4` (t = 0.010s): Data Segment 2 (`Seq = 2001..3000`, `Ack = 5001`, `Len = 1000`, `Flags = ACK`). Payload: Tail of PUBLISH.
  - `Frame 5` (t = 0.014s): Data Segment 1 (`Seq = 1001..2000`, `Ack = 5001`, `Len = 1000`, `Flags = PSH, ACK`). Payload: Head of PUBLISH (Fixed Header, Remaining Length = 1,997).
  - `Frame 6` (t = 0.020s): Broker TCP ACK (`Seq = 5001`, `Ack = 3001`, `Len = 0`).

#### 4. Explicit Expected Outcomes

- **Expected TCP Segments**:
  - Total frames captured: **6**.
  - TCP handshake frames: 3 (Frames 1, 2, 3).
  - TCP data segments: 2 (Frames 4 and 5, arriving out of sequence order).
  - Sequence gap exists until Frame 5 arrives.

- **Expected Reconstructed MQTT PDUs**:
  - Total reconstructed PDUs: Exactly **1** (PUBLISH).
  - The extractor must buffer Frame 4, receive Frame 5, reorder the stream by TCP sequence number, and decode exactly 1 PDU.
  - Extractor must NOT parse Frame 4 prematurely as an MQTT header.

- **Expected Diagnostic Records**:
  - Exactly **0** diagnostic error records.

- **Expected Feature Missingness**:
  - *TCP Transport Features*: `tcp_segment_payload_length_bytes` and timing features evaluated from contributing frames with status `present`.
  - *MQTT Protocol Features*: Complete PUBLISH features decoded accurately (`mqtt_packet_type = 3`, `mqtt_remaining_length_bytes = 1997`, `mqtt_payload_length_bytes = 1981`, status `present` or `valid_zero`).
  - Non-PUBLISH features: `value = null, status = "not_applicable"`.

- **What Remains Unverified Until Execution**:
  - Maximum reassembly queue timeout and memory limits in future extractor implementation.
  - Pinned TShark expert info tagging (`[TCP Out-of-Order]` vs `[TCP Previous segment not captured]`).

---

### Fixture FIX-05: TCP Retransmission

#### 1. Fixture Identity & Scope
- **Fixture ID**: `FIX-05_tcp_retransmission`
- **Category**: TCP Transport Anomaly & Deduplication
- **Target MQTT Version**: 3.1.1
- **Transport**: TCP stream containing duplicate data segments.

#### 2. Network Behavior Represented
Two distinct MQTT messages, PDU A and PDU B, are transmitted. Due to a simulated transport timeout or unacknowledged segment, PDU A is retransmitted:
- **PDU A**: QoS 0 PUBLISH on topic `"telemetry/alpha"`, Payload `"data_a"`.
  - **Explicit Byte Calculation**:
    - Fixed Header: `0x30` (1 byte) + Remaining Length `0x17` (23 decimal, 1 byte) = 2 bytes.
    - Variable Header: Topic Length `0x00, 0x0F` (15 decimal, 2 bytes) + Topic Name `"telemetry/alpha"` (15 bytes) = 17 bytes.
    - Application Payload: `"data_a"` = 6 bytes.
    - **Total Remaining Length**: 17 + 6 = **23 bytes** (`0x17`).
    - **Total MQTT PDU Wire Length**: 2 + 17 + 6 = **25 bytes**.
- **PDU B**: QoS 0 PUBLISH on topic `"telemetry/beta"`, Payload `"data_b_extended"`.
  - **Explicit Byte Calculation**:
    - Fixed Header: `0x30` (1 byte) + Remaining Length `0x1F` (31 decimal, 1 byte) = 2 bytes.
    - Variable Header: Topic Length `0x00, 0x0E` (14 decimal, 2 bytes) + Topic Name `"telemetry/beta"` (14 bytes) = 16 bytes.
    - Application Payload: `"data_b_extended"` = 15 bytes.
    - **Total Remaining Length**: 16 + 15 = **31 bytes** (`0x1F`).
    - **Total MQTT PDU Wire Length**: 2 + 16 + 15 = **33 bytes**.
- Data Segment 1 carrying PDU A is captured twice (original transmission followed by exact retransmission).

#### 3. Traffic Generation Details
- **Frame Sequence (Exact Capture Order & Sequence Ranges)**:
  - `Frame 1` (t = 0.000s): TCP SYN (`Client` -> `Broker`, `Seq = 1000`, `Ack = 0`, `Len = 0`). Consumes 1 sequence number.
  - `Frame 2` (t = 0.005s): TCP SYN-ACK (`Broker` -> `Client`, `Seq = 5000`, `Ack = 1001`, `Len = 0`).
  - `Frame 3` (t = 0.006s): TCP ACK (`Client` -> `Broker`, `Seq = 1001`, `Ack = 5001`, `Len = 0`).
  - `Frame 4` (t = 0.010s): Data Segment 1 carrying **PDU A** (`Len = 25`, `Flags = PSH, ACK`):
    - Starting sequence: `Seq = 1001`
    - TCP sequence range (inclusive): `1001 .. 1025` (25 bytes: `1025 - 1001 + 1 = 25`)
    - TCP sequence range (half-open): `[1001, 1026)`
    - Next expected sequence: `1026`
    - Payload: 25 wire bytes of PDU A.
  - `Frame 5` (t = 0.020s): Data Segment 2 carrying **PDU B** (`Len = 33`, `Flags = PSH, ACK`):
    - Starting sequence: `Seq = 1026`
    - TCP sequence range (inclusive): `1026 .. 1058` (33 bytes: `1058 - 1026 + 1 = 33`)
    - TCP sequence range (half-open): `[1026, 1059)`
    - Next expected sequence: `1059`
    - Payload: 33 wire bytes of PDU B.
  - `Frame 6` (t = 0.040s): **Retransmission of Data Segment 1 carrying PDU A** (`Len = 25`, `Flags = PSH, ACK`):
    - Starting sequence: `Seq = 1001`
    - TCP sequence range (inclusive): `1001 .. 1025` (identical duplicate sequence range of Frame 4)
    - TCP sequence range (half-open): `[1001, 1026)`
    - Payload: Identical 25 wire bytes of PDU A.
  - `Frame 7` (t = 0.045s): Cumulative TCP ACK from Broker (`Len = 0`):
    - `Seq = 5001`
    - Cumulative ACK number: `Ack = 1059` (acknowledges all contiguous bytes up through 1058; next expected sequence is 1059).

#### 4. Explicit Expected Outcomes

- **Expected TCP Segments**:
  - Total frames captured: **7**.
  - TCP handshake frames: 3 (Frames 1, 2, 3).
  - TCP data segments: **3** (Frame 4 = Segment A, Frame 5 = Segment B, Frame 6 = Retransmission of Segment A).
  - Sequence range of Frame 6 (inclusive `1001 .. 1025`, half-open `[1001, 1026)`) is an exact duplicate of Frame 4.

- **Expected Reconstructed MQTT PDUs**:
  - Total reconstructed PDUs: Exactly **2** (PDU A and PDU B).
  - **CRITICAL**: Exactly **2** records must be emitted, **NOT three**! The retransmission of Segment A in Frame 6 must be recognized as duplicate stream data and deduplicated at the transport reassembly layer.
  - Record 0: PDU A (`mqtt_message_index: 0`, `mqtt_message_type: "PUBLISH"`, `contributing_frame_ids: [4]`, `reassembly_status: "complete"`).
  - Record 1: PDU B (`mqtt_message_index: 1`, `mqtt_message_type: "PUBLISH"`, `contributing_frame_ids: [5]`, `reassembly_status: "complete"`).

- **Expected Diagnostic Records**:
  - Exactly **0** diagnostic error records (transport-level retransmission is logged in stream provenance diagnostics, not as a malformed PDU).

- **Expected Feature Missingness**:
  - Both PDU A and PDU B have clean, valid PUBLISH feature records:
    - `mqtt_packet_type`: `value = 3, status = "present"`
    - `mqtt_remaining_length_bytes`: PDU A = 23 (`status = "present"`), PDU B = 31 (`status = "present"`)
    - `mqtt_payload_length_bytes`: PDU A = 6 (`status = "present"`), PDU B = 15 (`status = "present"`)
    - `mqtt_qos_code`: `value = 0, status = "valid_zero"`
    - `mqtt_packet_identifier`: `value = null, status = "not_applicable"`
    - Non-PUBLISH features: `value = null, status = "not_applicable"`
    - TCP features: `tcp_segment_payload_length_bytes` = 25 (PDU A) and 33 (PDU B), `status = "present"`.

- **What Remains Unverified Until Execution**:
  - Whether TShark CLI with display filter `-Y "mqtt"` emits an entry for Frame 6, and how TShark's duplicate sequence detection interacts with field extraction.
  - The exact provenance metadata structure for recording retransmission events.

---

### Fixture FIX-06A: Malformed MQTT Fixed-Header Packet Type

#### 1. Fixture Identity & Scope
- **Fixture ID**: `FIX-06A_malformed_mqtt_packet_type`
- **Category**: Protocol Framing Robustness & Error Handling
- **Target MQTT Version**: 3.1.1
- **Transport**: Standard TCP stream carrying protocol-invalid MQTT fixed-header bytes.

#### 2. Network Behavior Represented
A client transmits a TCP segment whose application payload byte 0 contains a reserved / forbidden MQTT control packet type:
- In MQTT 3.1.1 and 5.0, Packet Type `0` is explicitly reserved and forbidden.
- The packet contains valid TCP transport headers, but the application byte sequence violates MQTT framing.

#### 3. Traffic Generation Details
- **Expected Raw Bytes**:
  - Byte 0: `0x00` (Packet Type `0`, reserved/forbidden; flags nibble `0x00`).
  - Byte 1: `0x04` (Remaining Length = 4).
  - Bytes 2..5: `0xDE, 0xAD, 0xBE, 0xEF` (arbitrary payload bytes).
  - Total segment payload: **6 bytes**.
- **Frame Sequence (Capture Order)**:
  - `Frame 1..3`: TCP 3-way handshake (`Client:54321` -> `Broker:1883`, `ISN = 1000`).
  - `Frame 4` (t = 0.010s): Single TCP PSH-ACK segment (`Seq = 1001..1006`, `Ack = 5001`, `Len = 6`). Payload: `0x00, 0x04, 0xDE, 0xAD, 0xBE, 0xEF`.
  - `Frame 5` (t = 0.015s): TCP RST/FIN.

#### 4. Explicit Expected Outcomes

- **Expected TCP Segments**:
  - Total frames captured: **5** (3 handshake, 1 data segment, 1 teardown).
  - TCP data segments: **1** (Frame 4, `Len = 6`).
  - TCP transport layer is structurally valid with correct checksums and sequence progression.

- **Expected Reconstructed MQTT PDUs**:
  - Total reconstructed valid PDUs: Exactly **0**.
  - The malformed bytes must NOT produce a valid PDU record.

- **Expected Diagnostic Records**:
  - Exactly **1 diagnostic error record** emitted:
    - `reassembly_status`: `"malformed"`
    - `decoder_status`: `"failed"`
    - `mqtt_message_index`: `0`
    - `mqtt_message_type`: `null`
    - `contributing_frame_ids`: `[4]`
    - `first_contributing_frame`: `4`

- **Expected Feature Missingness**:
  - **Preservation of Independently Decoded TCP Features**:
    - `tcp_segment_payload_length_bytes`: `value = 6, status = "present"` (TCP layer successfully received and decoded).
    - `tcp_flag_mask`: `value = 0x018` (PSH, ACK), `status = "present"`.
    - `tcp_time_delta_seconds`: `status = "present"` (or `valid_zero`).
    - `tcp_time_delta_transform_candidate`: `value = null, status = "unknown"`.
  - **Application-Layer MQTT Protocol Features**:
    - `mqtt_packet_type`: `value = null, status = "could_not_decode"`.
    - `mqtt_remaining_length_bytes`: `value = null, status = "could_not_decode"`.
    - All derived MQTT protocol features: `value = null, status = "could_not_decode"`.
    - Features requiring valid MQTT packet framing inherit `could_not_decode` in accordance with dependency-specific missingness rules.
    - Fields are strictly NOT coerced to numeric zero or boolean false.

- **What Remains Unverified Until Execution**:
  - **Do not assume TShark's exact malformed-packet behavior without testing it**: Whether TShark CLI marks Frame 4 as `[Malformed Packet: MQTT]`, reports `mqtt.msgtype = 0`, or suppresses MQTT dissection entirely must be empirically verified during Phase 3B Step 2.

---

### Fixture FIX-06B: Malformed Remaining Length Encoding (Exceeding 4-Byte Limit)

#### 1. Fixture Identity & Scope
- **Fixture ID**: `FIX-06B_malformed_mqtt_remaining_length`
- **Category**: Protocol Framing Robustness & Varint Overflow Handling
- **Target MQTT Version**: 3.1.1
- **Transport**: Standard TCP stream carrying an illegal Variable Byte Integer.

#### 2. Network Behavior Represented
A client transmits an MQTT Fixed Header where the Remaining Length field violates the MQTT specification rule (§2.2.3) that Variable Byte Integers MUST NOT exceed 4 bytes (maximum theoretical value: 268,435,455 bytes):
- Byte 0 specifies a valid packet type (PUBLISH QoS 0).
- Bytes 1..5 contain 5 consecutive bytes with the continuation bit set (`0x80`), attempting to encode a 5th byte.

#### 3. Traffic Generation Details
- **Expected Raw Bytes**:
  - Byte 0: `0x30` (PUBLISH QoS 0, Dup = 0, Retain = 0).
  - Bytes 1..4: `0xFF, 0xFF, 0xFF, 0xFF` (4 bytes with continuation bit set).
  - Byte 5: `0x7F` (Illegal 5th Varint byte).
  - Total segment payload: **6 bytes**.
- **Frame Sequence (Capture Order)**:
  - `Frame 1..3`: TCP 3-way handshake.
  - `Frame 4` (t = 0.010s): Single TCP PSH-ACK segment (`Seq = 1001..1006`, `Ack = 5001`, `Len = 6`). Payload: `0x30, 0xFF, 0xFF, 0xFF, 0xFF, 0x7F`.
  - `Frame 5` (t = 0.015s): TCP RST/FIN.

#### 4. Explicit Expected Outcomes

- **Expected TCP Segments**:
  - Total frames captured: **5** (3 handshake, 1 data segment, 1 teardown).
  - TCP data segments: **1** (Frame 4, `Len = 6`).
  - TCP transport layer is valid.

- **Expected Reconstructed MQTT PDUs**:
  - Total reconstructed valid PDUs: Exactly **0**.
  - Varint decoding aborts upon encountering the continuation bit on the 4th byte.

- **Expected Diagnostic Records**:
  - Exactly **1 diagnostic error record** emitted:
    - `reassembly_status`: `"malformed"`
    - `decoder_status`: `"failed"`
    - `mqtt_message_index`: `0`
    - `mqtt_message_type`: `"PUBLISH"` (or `null` if header is rejected atomically)
    - `contributing_frame_ids`: `[4]`

- **Expected Feature Missingness**:
  - **Preservation of Independently Decoded TCP Features**:
    - `tcp_segment_payload_length_bytes`: `value = 6, status = "present"`.
    - `tcp_flag_mask`: `status = "present"`.
    - `tcp_time_delta_seconds`: `status = "present"`.
  - **Application-Layer MQTT Protocol Features**:
    - `mqtt_packet_type`: `value = 3, status = "present"` (if byte 0 is parsed) OR `value = null, status = "could_not_decode"` (if header rejected atomically). Pinned policy TBD.
    - `mqtt_remaining_length_bytes`: `value = null, status = "could_not_decode"`.
    - `mqtt_payload_length_bytes`: `value = null, status = "could_not_decode"`.
    - All derived payload summary features: `value = null, status = "could_not_decode"`.
    - Non-PUBLISH features: `value = null, status = "not_applicable"`.

- **What Remains Unverified Until Execution**:
  - **Do not assume TShark's exact malformed-packet behavior without testing it**: Whether TShark aborts dissection at byte 4, displays expert warning `Remaining length is too long`, or outputs partial fields must be empirically verified during Phase 3B Step 2.

---

### Fixture FIX-07: CONNECT with Will Enabled

#### 1. Fixture Identity & Scope
- **Fixture ID**: `FIX-07_connect_with_will`
- **Category**: Protocol-Specific Conditional Feature Applicability (Will Active)
- **Target MQTT Version**: 3.1.1
- **Transport**: Standard TCP stream.

#### 2. Network Behavior Represented
A client connects to the broker with an active Last Will and Testament (LWT) configuration:
- Will Flag = 1 (`mqtt.conflag.willflag == 1`).
- Will QoS = 1 (`mqtt.conflag.qos == 1`).
- Will Retain = 1 (`mqtt.conflag.retain == 1`).
- Will Topic = `"safety/device_fault"`.
- Will Payload = `"emergency_shutdown_triggered"`.
- Clean Session = 1, Keep Alive = 120s.

#### 3. Traffic Generation Details
- **Frame Sequence (Capture Order)**:
  - `Frame 1..3`: TCP 3-way handshake.
  - `Frame 4` (t = 0.010s): Single TCP PSH-ACK segment carrying the complete CONNECT PDU (`Len = 76 bytes`).
    - Connect Flags byte = `0x2E` (`CleanSession = 1`, `Will = 1`, `Will QoS = 1`, `Will Retain = 1`, `Password = 0`, `Username = 0`, `Reserved = 0`).
    - Payload contains: Client ID, Will Topic (`"safety/device_fault"`), Will Payload (`"emergency_shutdown_triggered"`).

#### 4. Explicit Expected Outcomes

- **Expected TCP Segments**:
  - Total frames captured: **4** (3 handshake, 1 data segment).
  - TCP data segments: **1** (Frame 4, `Len = 76`).

- **Expected Reconstructed MQTT PDUs**:
  - Total reconstructed PDUs: Exactly **1** (CONNECT).

- **Expected Diagnostic Records**:
  - Exactly **0** diagnostic error records.

- **Expected Feature Missingness**:
  - *TCP Transport Features*: `tcp_segment_payload_length_bytes = 76, status = "present"`.
  - *CONNECT Features*:
    - `mqtt_packet_type`: `value = 1, status = "present"`
    - `mqtt.conflag.willflag`: `value = 1, status = "present"`
    - `mqtt.conflag.qos` (Will QoS): `value = 1, status = "present"`
    - `mqtt.conflag.retain` (Will Retain): `value = 1, status = "present"`
    - `mqtt_will_topic_length_bytes`: `value = 19, status = "present"` (byte length of `"safety/device_fault"`)
    - `mqtt_will_payload_length_bytes`: `value = 29, status = "present"` (byte length of `"emergency_shutdown_triggered"`)
    - **Privacy Enforcement**: Raw Will topic string and raw Will payload bytes are **EXCLUDED** from the experimental record.
    - Non-CONNECT fields (CONNACK, PUBLISH): `value = null, status = "not_applicable"`.

- **What Remains Unverified Until Execution**:
  - TShark CLI field export formatting for Will string lengths (`mqtt.willtopic_len`, `mqtt.willmsg_len`).

---

### Fixture FIX-08: CONNECT with Will Disabled

#### 1. Fixture Identity & Scope
- **Fixture ID**: `FIX-08_connect_without_will`
- **Category**: Protocol-Specific Conditional Feature Applicability (Will Inactive)
- **Target MQTT Version**: 3.1.1
- **Transport**: Standard TCP stream.

#### 2. Network Behavior Represented
A client connects to the broker with Last Will and Testament explicitly disabled:
- Will Flag = 0 (`mqtt.conflag.willflag == 0`).
- By MQTT specification, when Will Flag is 0:
  - Will QoS MUST be 0 in the Connect Flags byte.
  - Will Retain MUST be 0 in the Connect Flags byte.
  - Will Topic and Will Message MUST NOT be present in the packet payload.

#### 3. Traffic Generation Details
- **Frame Sequence (Capture Order)**:
  - `Frame 1..3`: TCP 3-way handshake.
  - `Frame 4` (t = 0.010s): Single TCP PSH-ACK segment carrying the CONNECT PDU (`Len = 32 bytes`).
    - Connect Flags byte = `0x02` (`CleanSession = 1`, `Will = 0`, `Will QoS = 0`, `Will Retain = 0`, `Password = 0`, `Username = 0`, `Reserved = 0`).
    - Payload contains: Client ID only (`"sensor_node_no_will"`).

#### 4. Explicit Expected Outcomes

- **Expected TCP Segments**:
  - Total frames captured: **4** (3 handshake, 1 data segment).
  - TCP data segments: **1** (Frame 4, `Len = 32`).

- **Expected Reconstructed MQTT PDUs**:
  - Total reconstructed PDUs: Exactly **1** (CONNECT).

- **Expected Diagnostic Records**:
  - Exactly **0** diagnostic error records.

- **Expected Feature Missingness**:
  - *TCP Transport Features*: `tcp_segment_payload_length_bytes = 32, status = "present"`.
  - *CONNECT Features*:
    - `mqtt_packet_type`: `value = 1, status = "present"`
    - `mqtt.conflag.willflag`: `value = 0, status = "valid_zero"`
    - **Strict Conditional Missingness Rule**:
      - `mqtt.conflag.qos` (Will QoS): `value = null, status = "not_applicable"`.
        - **CRITICAL**: Must NOT be recorded as `value = 0` or `status = "valid_zero"`. Because Will is disabled, Will QoS does not apply to this packet.
      - `mqtt.conflag.retain` (Will Retain): `value = null, status = "not_applicable"`.
        - **CRITICAL**: Must NOT be recorded as `value = 0` or `status = "valid_zero"`.
      - `mqtt_will_topic_length_bytes`: `value = null, status = "not_applicable"`.
      - `mqtt_will_payload_length_bytes`: `value = null, status = "not_applicable"`.
    - `mqtt.conflag.cleansess`: `value = 1, status = "present"`
    - `mqtt_keep_alive_seconds`: `value = 60, status = "present"`
    - Non-CONNECT fields: `value = null, status = "not_applicable"`.

- **What Remains Unverified Until Execution**:
  - TShark field extraction output for absent optional payload fields (e.g. empty string vs missing field indicator).

---

## 5. Independent Verification Strategy

To guarantee that golden fixtures serve as authoritative benchmarks, verification must not rely solely on the future MQTTGuard feature extractor.

### 5.1 Critical Clarification on TShark Frame Counting vs. PDU Counting

> [!WARNING]
> Running `tshark -r <pcap> -Y "mqtt" | wc -l` counts the number of **matching frames**, NOT the number of individual MQTT PDUs!
>
> In coalesced traffic (e.g. **FIX-03**, where 4 PDUs are packed into a single TCP frame), `tshark -Y "mqtt"` matches exactly **1 frame**. If an automated verification script asserted `PDU count == 4` using a simple line count of `tshark -Y "mqtt"`, the test would fail or miss coalesced PDUs entirely.

### 5.2 Multi-PDU Frame Verification Methods

To accurately identify and count multiple MQTT PDUs occurring in a single TCP frame, independent verification requires detailed-output extraction methods:

1. **Multi-Occurrence Field Extraction (`-E occurrence=a`)**:
   - Command: `tshark -r <pcap> -Y "mqtt" -T fields -e frame.number -e mqtt.msgtype -E occurrence=a -E separator=,`
   - By specifying `-E occurrence=a` (all occurrences), TShark outputs every decoded MQTT message type in that frame, separated by commas.
   - For FIX-03, Frame 4 emits: `4,3,3,12,14` (reflecting 4 distinct decoded MQTT PDUs).
   - *Status*: **Requires empirical verification** against the pinned TShark installation to confirm occurrence delimiter behavior.

2. **Structured JSON / PDML Export (`-T json` / `-T pdml`)**:
   - Command: `tshark -r <pcap> -Y "mqtt" -T json`
   - In JSON output, under `_source.layers`, frames with multiple MQTT PDUs contain an array of MQTT layer objects or multiple indexed keys (`mqtt`, `mqtt_1`, etc.).
   - An independent script parses the JSON tree to count distinct PDU objects and extract their fields.
   - *Status*: **Requires empirical verification** against the pinned TShark installation to confirm JSON layer naming conventions.

3. **Hexadecimal Wire-Level Dissection & Byte Verification**:
   - Direct verification using Python's standard `struct` module to parse Libpcap headers (`magic: 0xa1b2c3d4`, `linktype: 1`), IPv4 header lengths, TCP sequence ranges, and raw MQTT Fixed Headers.
   - Verifies Remaining Length Varint byte encoding without relying on external packet dissectors.

```
+---------------------------------------------------------------------------------------+
|                                INDEPENDENT VERIFICATION                               |
+---------------------------------------------------------------------------------------+
|  Layer 1: Wireshark GUI & Protocol Tree Inspection                                    |
|  - Visually verify TCP reassembly markers: [Reassembled TCP (x bytes)]                |
|  - Verify expert info: [TCP Out-of-Order], [TCP Retransmission], [Malformed Packet]  |
|  - Verify Connect Flags bit tree: Will Flag, Will QoS, Will Retain                   |
+---------------------------------------------------------------------------------------+
|  Layer 2: Detailed-Output Automated TShark CLI Dissection                             |
|  - Pinned preference commands: tshark -r <pcap> -o tcp.desegment_tcp_streams:TRUE     |
|  - Multi-PDU occurrence extraction: -T fields -e mqtt.msgtype -E occurrence=a         |
|  - Structured layer tree export: -T json                                              |
|  - Assert exported field values, missingness states, and boundaries                   |
+---------------------------------------------------------------------------------------+
|  Layer 3: Hexadecimal Wire-Level Dissection & Byte Verification                       |
|  - Inspect Libpcap headers (magic 0xa1b2c3d4, linktype 1)                             |
|  - Verify IP/TCP checksums and sequence numbers via Python struct                     |
|  - Confirm Remaining Length Varint byte encoding (0x00..0x7F, continuation bit 0x80) |
+---------------------------------------------------------------------------------------+
```

---

## 6. Known Limitations and Unresolved Questions

In accordance with project guidelines, all unsupported assumptions, environment constraints, and unresolved contract items are explicitly documented:

1. **Host Environment Execution Constraint**:
   - In the current Windows sandbox environment, direct terminal execution via `run_command` is blocked due to the shell PATH configuration (`powershell` not located). All packet generation and validation scripts must be authored to run in standard Python/TShark environments.
2. **Scapy Dependency**:
   - Scapy is the preferred packet synthesis tool, but its presence in the host environment must be verified prior to implementation. If Scapy is unavailable, the fallback strategy is a self-contained, pure-Python binary PCAP writer using `struct.pack`.
3. **Pinned TShark Dissector Behavior**:
   - Different TShark versions handle edge cases (such as malformed Varints, illegal packet types, or missing segment timeouts) with varying expert info labels. TShark version, executable path, and preferences must be pinned and recorded before running golden validation.
4. **Unsupported MQTT Packet Types (PUBACK, PUBREC, PUBREL, PUBCOMP, UNSUBSCRIBE, UNSUBACK)**:
   - These 6 control packet types remain designated as:
     - `status: "unsupported"`
     - `verification_status: "unverified_tbd"`
     - `implementation_status: "not_implemented"`
   - None of the 9 golden fixtures rely on unverified assumptions regarding these 6 packet types. Their test fixtures will be designed only after empirical baseline captures are acquired.
5. **TCP Feature Attribution to Reassembled PDUs**:
   - When multiple PDUs are coalesced in one TCP segment (FIX-03) or one PDU spans multiple segments (FIX-02), the aggregation formula for `tcp_segment_payload_length_bytes` and `tcp_time_delta_seconds` remains **TBD**. Provenance records all contributing frames, and simple per-frame attribution is retained until an aggregation formula is approved.
6. **TCP Time Delta Transform Formula**:
   - `tcp_time_delta_transform_candidate` remains unresolved (**TBD**). It is populated with `value = null, status = "unknown"` across all 9 fixtures.

---

## 7. Proposed Fixture Folder Structure

The following folder hierarchy is proposed for storing the golden test fixtures, manifests, and generation assets:

```
experiments/
└── phase_3b_golden_fixtures/
    ├── GOLDEN_PCAP_FIXTURE_DESIGN.md                  # This design document
    ├── fixtures/
    │   ├── FIX-01_normal_connect_publish/
    │   │   ├── fixture_manifest.json                  # Metadata, stream layout, frame map
    │   │   ├── traffic.pcap                           # Synthesized golden PCAP file
    │   │   └── expected_output.json                   # Golden PDU records with value & status
    │   ├── FIX-02_tcp_fragmented_pdu/
    │   │   ├── fixture_manifest.json
    │   │   ├── traffic.pcap
    │   │   └── expected_output.json
    │   ├── FIX-03_tcp_coalesced_pdus/
    │   │   ├── fixture_manifest.json
    │   │   ├── traffic.pcap
    │   │   └── expected_output.json
    │   ├── FIX-04_tcp_out_of_order/
    │   │   ├── fixture_manifest.json
    │   │   ├── traffic.pcap
    │   │   └── expected_output.json
    │   ├── FIX-05_tcp_retransmission/
    │   │   ├── fixture_manifest.json
    │   │   ├── traffic.pcap
    │   │   └── expected_output.json
    │   ├── FIX-06A_malformed_mqtt_packet_type/
    │   │   ├── fixture_manifest.json
    │   │   ├── traffic.pcap
    │   │   └── expected_output.json
    │   ├── FIX-06B_malformed_mqtt_remaining_length/
    │   │   ├── fixture_manifest.json
    │   │   ├── traffic.pcap
    │   │   └── expected_output.json
    │   ├── FIX-07_connect_with_will/
    │   │   ├── fixture_manifest.json
    │   │   ├── traffic.pcap
    │   │   └── expected_output.json
    │   └── FIX-08_connect_without_will/
    │       ├── fixture_manifest.json
    │       ├── traffic.pcap
    │       └── expected_output.json
    └── generators/                                    # (Future step: generator scripts)
        └── README.md
```

---

## 8. Confirmation of Strict Restrictions

In accordance with the Phase 3B governance rules, the following boundary confirmations are certified:
- **No Python implementation code** was created, edited, or executed.
- **No PCAP files** were synthesized or generated.
- **`src/feature_extractor.py`** and **`src/feature_validator.py`** remain completely untouched.
- **FastAPI backend** (`backend/`) and **React frontend** (`frontend/`) remain completely untouched.
- **Machine learning models and artifacts** (`models/`) remain completely untouched.
- **Approved Feature Contract** (`experiments/experimental_v1/feature_contract.json` and its design doc) remains unchanged and fully preserved.
- **Existing PCAP datasets** and the **1 GB legitimate PCAP** were not accessed, modified, or scanned.
- This revised design document represents the complete, updated deliverable for Phase 3B – Step 1.
