# FIX-03 Generation and Validation Report

## Final status: PASS

Only `FIX-03_multiple_pdus_one_segment` was generated and validated. FIX-01 and FIX-02 were not modified. No other fixture, contract, model, dataset, feature extractor, validator, FastAPI component, or React component was modified. FIX-04 was not generated.

---

## 1. Environment verification

| Component | Verification result |
| --- | --- |
| Python | Python 3.13.7 (standard library only) |
| TShark | `C:\Program Files\Wireshark\tshark.exe`, TShark (Wireshark) 4.6.9 (`v4.6.9-0-g2d548b197c75`) |
| Fixture design | Read-only: `GOLDEN_PCAP_FIXTURE_DESIGN.md` |
| FIX-01 / FIX-02 | Read-only references; PCAP SHA-256 unchanged |

### Empirically verified TShark preferences

| Preference | Present? | Notes |
| --- | --- | --- |
| `tcp.desegment_tcp_streams` | Yes | Default `TRUE` |
| `mqtt.desegment` | **No** | Absent in TShark 4.6.9 |
| `mqtt.default_version` / `mqtt.show_msg_as_text` | Yes | Only `mqtt.*` prefs present |

Validation applies `-o tcp.desegment_tcp_streams:TRUE`, `-o tcp.relative_sequence_numbers:FALSE`, `-o tcp.check_checksum:TRUE`.

---

## 2. Generation method

Deterministic classic libpcap synthesis with Python 3 standard library only. IPv4 and TCP checksums computed directly.

- Timestamp base: `2024-01-01T00:00:00Z`
- Initiator: `192.0.2.10:54321`
- Responder: `192.0.2.20:1883`
- Stream ID: `flow-192.0.2.10:54321-192.0.2.20:1883`

### MQTT PDUs (on-wire; raw strings not retained in JSON metadata)

| PDU | Topic (len) | Payload (len) | Remaining Length | Wire length |
| --- | --- | --- | ---: | ---: |
| A | fixture/alpha (13) | message_alpha (13) | 28 | 30 |
| B | fixture/beta (12) | message_beta (12) | 26 | 28 |
| Combined TCP payload | — | — | — | **58** |

Both: PUBLISH type 3, QoS 0, DUP false, RETAIN false. Fixed header byte `0x30`.

### Frame map

| Frame | Flags | Seq | Ack | Len | Content |
| ---: | --- | ---: | ---: | ---: | --- |
| 1 | SYN | 1000 | 0 | 0 | Handshake |
| 2 | SYN,ACK | 5000 | 1001 | 0 | Handshake |
| 3 | ACK | 1001 | 5001 | 0 | Handshake |
| 4 | PSH,ACK | 1001 | 5001 | 58 | PDU A (offset 0..29) + PDU B (offset 30..57) |
| 5 | ACK | 5001 | 1059 | 0 | Broker ACK of combined payload |

---

## 3. Counts (explicitly distinguished)

| Category | Count | Notes |
| --- | ---: | --- |
| Total TCP packets captured | **5** | Frames 1–5 |
| TCP handshake frames | **3** | SYN, SYN-ACK, ACK |
| TCP data segments | **1** | Frame 4 only |
| MQTT PDUs in the combined segment | **2** | Both complete in frame 4 |
| `-Y mqtt` matching frames | **1** | Frame 4 — **not** a PDU count |
| MQTT PDUs via field `-E occurrence=a` (`mqtt.msgtype`) | **2** | `3,3` |
| MQTT PDUs via PDML (`<proto name="mqtt">`) | **2** | Authoritative multi-PDU evidence |
| MQTT objects in JSON layer tree | **1** | This TShark version nests repeated PDUs; not used alone for PDU count |
| Diagnostic error records expected | **0** | — |

Frame carrying both PDUs: **frame 4**.

---

## 4. Structural validation results

`validate_fix_03.py` status: **PASS**

- Classic libpcap 2.4, Ethernet link type
- Monotonic timestamps; packet count 5
- All IPv4 and TCP checksums valid
- TCP seq/ack/flags/lengths match the deterministic map
- Exactly one TCP data segment (Len 58)
- Combined payload = PDU A (30) + PDU B (28) with no extra bytes
- Both Remaining Length fields and PDU boundaries valid
- Synthetic topic/payload constants match (match flags only retained)

---

## 5. TShark validation results

`validate_with_tshark.py` status: **PASS**  
`tshark_independently_verified_two_separate_pdus`: **true**

### Multi-PDU evidence (not inferred from `-Y mqtt` alone)

| Check | Result |
| --- | --- |
| `mqtt.msgtype` occurrences on frame 4 | `3,3` |
| `mqtt.len` occurrences | `28,26` |
| `mqtt.topic_len` occurrences | `13,12` |
| `mqtt.qos` / DUP / RETAIN | both 0 / False / False |
| Topic match order (A then B) | true, true |
| Payload match order (A then B) | true, true (`mqtt.msg` exported as hex; normalized for comparison) |
| PDML mqtt proto blocks | 2 |
| Expert warnings/errors | none |
| TCP seq/ack/len map | exact match for all 5 frames |

---

## 6. SHA-256

`traffic.pcap` SHA-256:

`6f2be83bd5af938be2004913dc02141260542324e0b901a25c101b0297ba41cd`

Re-running `generate_fix_03.py` produced the identical hash (determinism confirmed). PCAP size: 432 bytes.

FIX-01 hash unchanged: `a8f4922e5d72e184c8fb24a034a8854449ab01b863bcb22101c5d5232096bdc5`  
FIX-02 hash unchanged: `67208fedb4b12f1463be6db2033b0ff2aa964e00d7c18743258665306892128c`

---

## 7. Design reconciliation / deviations

1. **Task vs design layout**: Approved design names `FIX-03_tcp_coalesced_pdus` with four PDUs (2 PUBLISH + PINGREQ + DISCONNECT). This fixture follows the FIX-03 **task** specification: folder/id `FIX-03_multiple_pdus_one_segment` with exactly two QoS 0 PUBLISH PDUs and the mandated synthetic topics/payloads.
2. **Broker ACK**: Design’s four-frame map omitted a broker ACK. This fixture includes frame 5 ACK=1059 for correct acknowledgement of the 58-byte payload.
3. **JSON multi-PDU nesting**: TShark 4.6.9 `-T json` exposed one MQTT layer object for the coalesced frame, while `-T fields -E occurrence=a` and `-T pdml` each showed two distinct PDUs. Independent verification uses field occurrence + PDML, not JSON object count alone.
4. **`mqtt.msg` encoding**: Field export returns hex byte strings; validators normalize to UTF-8 for comparison and do not retain raw topic/payload text in result JSON.

---

## 8. Unverified / out of scope

- MQTTGuard feature-extractor behavior on coalesced PDUs is not exercised.
- Aggregation of TCP transport features across multiple PDUs in one segment remains TBD per the design document.
- FIX-04 and later fixtures were not generated.

---

## 9. Generated files

All under `experiments/phase_3b_golden_fixtures/fixtures/FIX-03_multiple_pdus_one_segment/`:

- `traffic.pcap`
- `fixture_manifest.json`
- `expected_output.json`
- `README.md`
- `generate_fix_03.py`
- `validate_fix_03.py` / `structural_validation.json`
- `validate_with_tshark.py` / `tshark_validation.json`
- `GENERATION_AND_VALIDATION_REPORT.md`

---

## 10. Conclusion

FIX-03 **PASS**: one TCP data segment carries exactly two complete MQTT PUBLISH PDUs; structural checks and independent TShark multi-occurrence/PDML dissection confirm two separate PDUs with expected topics, payloads, QoS 0, DUP false, and RETAIN false.
