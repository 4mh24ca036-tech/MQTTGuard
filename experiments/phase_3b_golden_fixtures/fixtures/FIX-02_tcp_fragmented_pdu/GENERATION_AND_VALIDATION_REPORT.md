# FIX-02 Generation and Validation Report

## Final status: PASS

Only `FIX-02_tcp_fragmented_pdu` was generated and validated. FIX-01 was not modified. No other fixture, contract, model, dataset, feature extractor, validator, FastAPI component, or React component was modified. FIX-03 was not generated.

---

## 1. Environment verification

| Component | Verification result |
| --- | --- |
| Python | `C:\Users\ACER\AppData\Local\Programs\Python\Python313\python.exe`, Python 3.13.7 |
| TShark | `C:\Program Files\Wireshark\tshark.exe`, TShark (Wireshark) 4.6.9 (`v4.6.9-0-g2d548b197c75`) |
| Fixture design | Read-only: `experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md` |
| FIX-01 reference | Read-only: `experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/` |

### Empirically verified TShark preferences (this install)

Queried via `tshark -G currentprefs` / `defaultprefs`:

| Preference | Present? | Default / notes |
| --- | --- | --- |
| `tcp.desegment_tcp_streams` | Yes | `TRUE` — required for MQTT PDUs spanning TCP segments |
| `tcp.reassemble_out_of_order` | Yes | `FALSE` (not needed for in-order FIX-02) |
| `tcp.relative_sequence_numbers` | Yes | Forced `FALSE` during validation for absolute seq checks |
| `tcp.check_checksum` | Yes | Forced `TRUE` during validation |
| `mqtt.desegment` | **No** | Absent in TShark 4.6.9 preference catalog |
| `mqtt.default_version` | Yes | `None` |
| `mqtt.show_msg_as_text` | Yes | `FALSE` |

Validation therefore enables TCP desegmentation explicitly with `-o tcp.desegment_tcp_streams:TRUE`. There is no separate MQTT desegment preference to set on this version.

---

## 2. Generation method

Deterministic classic libpcap synthesis with Python 3 standard library only (`struct`, `hashlib`, `json`, `pathlib`). IPv4 and TCP checksums are computed directly. No Scapy.

- Timestamp base: `2024-01-01T00:00:00Z`
- Initiator: `192.0.2.10:54321` / MAC `02:00:00:00:00:10`
- Responder: `192.0.2.20:1883` / MAC `02:00:00:00:00:20`
- Stream ID: `flow-192.0.2.10:54321-192.0.2.20:1883`

### MQTT PUBLISH construction

| Field | Value |
| --- | ---: |
| Packet type | PUBLISH (3), flags `0x30` (QoS 0, DUP 0, Retain 0) |
| Remaining Length | 2397 |
| Remaining Length varint | `0xDD 0x12` (correct encoding of 2397) |
| Topic length | 14 (`bulk/telemetry` on the wire only) |
| Payload length | 2381 |
| Total PDU wire length | 2400 |

### TCP fragmentation

| Segment | Frame | Seq range (inclusive) | Len | Flags | MQTT content |
| --- | ---: | --- | ---: | --- | --- |
| Handshake SYN | 1 | 1000 | 0 | SYN | — |
| Handshake SYN-ACK | 2 | 5000 | 0 | SYN,ACK | — |
| Handshake ACK | 3 | 1001 | 0 | ACK | — |
| Data segment 1 | 4 | 1001..2400 | 1400 | ACK | Bytes 0..1399 of PUBLISH (incomplete) |
| Data segment 2 | 5 | 2401..3400 | 1000 | PSH,ACK | Bytes 1400..2399 of PUBLISH (completing) |
| Broker ACK | 6 | 5001 | 0 | ACK | ACK=3401 |

Neither data segment alone contains a complete MQTT PDU. Together they form exactly one PUBLISH.

---

## 3. Generated files

All new files are under `experiments/phase_3b_golden_fixtures/fixtures/FIX-02_tcp_fragmented_pdu/`:

| File | Role |
| --- | --- |
| `traffic.pcap` | Deterministic 2844-byte classic libpcap |
| `fixture_manifest.json` | Metadata, packet map, hash, design reconciliation |
| `expected_output.json` | Expected reconstructed PDU record (no raw payload/topic text) |
| `README.md` | Fixture scope and reproducibility notes |
| `generate_fix_02.py` | Deterministic generator |
| `validate_fix_02.py` | Structural integrity checker |
| `structural_validation.json` | Structural checker result |
| `validate_with_tshark.py` | Independent TShark reassembly validator |
| `tshark_validation.json` | TShark validation result |
| `GENERATION_AND_VALIDATION_REPORT.md` | This report |

---

## 4. Counts (explicitly distinguished)

| Category | Count | Notes |
| --- | ---: | --- |
| TCP packets captured | **6** | Frames 1–6 |
| TCP handshake frames | **3** | SYN, SYN-ACK, ACK |
| TCP data segments | **2** | Frames 4 and 5 (Len 1400 and 1000) |
| Non-data TCP frames after handshake | **1** | Frame 6 broker ACK |
| MQTT PDUs reconstructed | **1** | Single QoS 0 PUBLISH |
| `-Y mqtt` matching frames | **1** | Frame 5 only — frame match, **not** a PDU count by itself |
| Diagnostic error records expected | **0** | — |

---

## 5. Structural validation results

`validate_fix_02.py` status: **PASS**

- Classic libpcap 2.4, Ethernet link type
- Monotonic timestamps
- All IPv4 and TCP checksums valid
- TCP seq/ack/flags/lengths match the deterministic map
- Contiguous sequence progression: `1001 + 1400 → 2401`
- Neither segment alone is a complete MQTT PDU
- Combined payloads = 2400 bytes = one PUBLISH (RL 2397, topic_len 14, payload_len 2381, QoS/DUP/Retain 0)

---

## 6. TShark observations

`validate_with_tshark.py` status: **PASS**  
`tshark_independently_verified_reassembly`: **true**

### Applied options

- `-o tcp.desegment_tcp_streams:TRUE`
- `-o tcp.relative_sequence_numbers:FALSE`
- `-o tcp.check_checksum:TRUE`

### Reassembly evidence (not inferred from `-Y mqtt` alone)

| Observation | Value |
| --- | --- |
| `tcp.reassembled.length` on frame 5 | **2400** |
| `tcp.segment.count` on frame 5 | **2** |
| `tcp.segment` on frame 5 | **4,5** |
| `mqtt.msgtype` occurrences | **1** (value 3 = PUBLISH) |
| JSON MQTT layer objects | **1** |
| `mqtt.len` | 2397 |
| `mqtt.qos` / `mqtt.dupflag` / `mqtt.retain` | 0 / False / False |
| `mqtt.topic_len` | 14 |
| Expert warnings | none |
| Expert errors | none |
| TCP seq/ack/len vs expected map | exact match for all 6 frames |

TShark attributes the reconstructed MQTT dissection to completing frame 5, with contributing segments 4 and 5 — consistent with the design’s unverified-until-execution note.

---

## 7. SHA-256

`traffic.pcap` SHA-256:

`67208fedb4b12f1463be6db2033b0ff2aa964e00d7c18743258665306892128c`

Re-running `generate_fix_02.py` produced the identical hash (determinism confirmed).

---

## 8. Design reconciliation / deviations

1. **Remaining Length varint**: Design text says Fixed Header `0x30, 0xDF, 0x12` for Remaining Length 2397. Encoding `0xDF, 0x12` yields 2399. Correct MQTT varint for 2397 is `0xDD, 0x12`. Fixture uses `0xDD, 0x12`.
2. **No CONNECT/CONNACK**: Approved FIX-02 frame map is handshake + fragmented PUBLISH + broker ACK only (exactly 1 reconstructed PDU). Fixture follows that map; “MQTT 3.1.1 connection” is represented as MQTT traffic on port 1883 after a TCP handshake, not a CONNECT exchange.
3. **No TCP teardown**: Design’s explicit six-frame map ends with broker ACK. No FIN/RST appended.
4. **JSON nested flag fields**: TShark JSON may nest `mqtt.msgtype` / QoS flags under header subtrees such that top-level keys are null in a naive flatten; field-export (`-T fields`) is authoritative for QoS/DUP/Retain/msgtype checks. Reassembly length/segment evidence remains clear in both paths.

---

## 9. Unverified / out of scope

- MQTTGuard feature-extractor behavior on this fixture is not exercised (extractor code must not be modified).
- Aggregation formula for `tcp_segment_payload_length_bytes` across multi-segment PDUs remains TBD per the design document.
- FIX-03 and later fixtures were not generated.

---

## 10. Conclusion

FIX-02 **PASS**: deterministic fragmented PUBLISH PCAP with 2 TCP data segments, 1 reconstructed MQTT PDU, structurally valid headers/checksums/sequences, and independent TShark verification of TCP reassembly (`tcp.reassembled.length=2400`, `tcp.segment.count=2`, segments `4,5`).
