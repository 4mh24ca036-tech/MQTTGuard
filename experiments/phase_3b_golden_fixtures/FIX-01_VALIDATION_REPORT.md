# FIX-01 Validation Report

## Final status: PASS

Only `FIX-01_normal_connect_publish` was generated and validated. No other fixture, contract, model, dataset, feature extractor, validator, FastAPI component, or React component was modified.

## 1. Environment verification

| Component | Verification result |
| --- | --- |
| Python | `C:\Users\ACER\AppData\Local\Programs\Python\Python313\python.exe`, Python 3.13.7 |
| TShark | `C:\Program Files\Wireshark\tshark.exe`, TShark (Wireshark) 4.6.9 (`v4.6.9-0-g2d548b197c75`) |
| Scapy | Unavailable: importing `scapy` with the verified Python executable raised `ModuleNotFoundError` |
| Fixture design | Read: `experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md` |
| Approved feature contract | Read only: `experiments/experimental_v1/feature_contract.json` |

TShark is installed in the standard Wireshark program directory but is not present on the shell `PATH`; validation used the absolute executable path above.

## 2. Generation method

The fixture was constructed with Python 3.13.7 and the standard library only (`struct`, `hashlib`, `json`, and `pathlib`). The generator writes a deterministic classic libpcap (link type 1) containing Ethernet II, IPv4, and TCP headers. IPv4 and TCP checksums are calculated directly.

The capture is fixed at a 2024-01-01T00:00:00Z timestamp base with microsecond packet offsets. It uses `192.0.2.10:54321` as the initiator and `192.0.2.20:1883` as the responder, under stream identifier `flow-192.0.2.10:54321-192.0.2.20:1883`.

The metadata and validation artifacts retain lengths, flags, packet types, status, addresses, sequence values, and hashes only. They do not retain raw MQTT application content, topics, client identifiers, or credentials. The traffic PCAP necessarily contains the on-wire MQTT data.

## 3. Generated files

All generated work is isolated to `experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/`:

- `traffic.pcap` — deterministic 570-byte classic libpcap.
- `fixture_manifest.json` — fixture metadata, packet ordering, tool provenance, and PCAP hash.
- `expected_output.json` — expected reconstructed MQTT-PDU records without raw application data.
- `README.md` — fixture scope, reproducibility, privacy, and reconciliation notes.
- `generate_fix_01.py` — reproducible standard-library generator.
- `validate_fix_01.py` and `structural_validation.json` — independent-of-generator structural integrity check.
- `validate_with_tshark.py` and `tshark_validation.json` — TShark validation command record and results.

## 4. PCAP validation results

### Structural validation

The separate standard-library checker passed all of the following:

- libpcap global header: classic libpcap 2.4, Ethernet link type.
- packet-record lengths and monotonically increasing timestamps.
- IPv4 and TCP checksums for all seven packets.
- TCP ports, flags, sequence numbers, acknowledgement numbers, and payload lengths for all seven packets.
- MQTT Remaining Length framing and the four expected packet types.

### TShark independent dissection

TShark successfully read the capture with exit code 0 and produced no stderr. A full-capture field export returned seven frames. TShark decoded MQTT directly on the standard broker port and reported these packet types and remaining lengths:

| Frame | MQTT packet type | MQTT Remaining Length |
| ---: | --- | ---: |
| 4 | CONNECT (1) | 26 |
| 5 | CONNACK (2) | 2 |
| 6 | PUBLISH (3) | 20 |
| 7 | DISCONNECT (14) | 0 |

Field-level checks confirmed the expected CONNECT clean-session and no-Will settings, successful CONNACK values, and QoS 0 / DUP false / retain false PUBLISH flags. TShark raw TCP field export exactly matched the expected sequence, acknowledgement, and length values for frames 1 through 7. `expert,warn` and `expert,error` both returned no records.

## 5. Expected versus actual

| Check | Expected | Actual | Result |
| --- | ---: | ---: | --- |
| Captured packets | 7 | 7 | Match |
| TCP data segments | 4 | 4 | Match |
| Decoded MQTT PDUs | 4 | 4 | Match |
| MQTT packet sequence | CONNECT, CONNACK, PUBLISH, DISCONNECT | CONNECT, CONNACK, PUBLISH, DISCONNECT | Match |
| MQTT PDU framing | One complete PDU per data segment | Four valid framed PDUs | Match |
| TCP sequence / acknowledgement behavior | Deterministic fixture map | Exact TShark field match | Match |
| IPv4/TCP checksums | Valid | Valid | Match |
| TShark expert warnings/errors | None | None | Match |

No mismatch was found between the generated fixture expectation and the capture/dissection results.

## 6. SHA-256

`traffic.pcap` SHA-256:

`a8f4922e5d72e184c8fb24a034a8854449ab01b863bcb22101c5d5232096bdc5`

The same value appears in `fixture_manifest.json`, `structural_validation.json`, and was derived from the exact validated file.

## 7. Warnings and limitations

1. Scapy is unavailable, so it was not used. This is not a validation limitation because the design explicitly permits standard-library byte-level synthesis, and TShark independently dissected the result.
2. The design specifies a 14-byte client identifier but maps its CONNECT to 30 bytes. A compliant MQTT 3.1.1 CONNECT with the stated identifier is 28 bytes (Remaining Length 26). The fixture uses the valid 28-byte encoding; the related TCP values are therefore frame 5 ACK 1029, frame 6 sequence 1029, and frame 7 sequence 1051. This documented correction is required for valid MQTT framing and TCP progression.
3. The design prose mentions TCP teardown, but its explicit FIX-01 map and expected packet count specify only seven packets (handshake plus four MQTT data packets). To preserve the approved seven-packet expectation, no teardown frames were appended. The captured exchange is structurally valid, but the PCAP ends with the connection still established.

## 8. Conclusion

FIX-01 is a deterministic, valid MQTT 3.1.1 capture with the required four PDUs. It passed both a separate structural integrity checker and independent TShark dissection. Work stops here for review; no FIX-02 or later fixture was generated.
