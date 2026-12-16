# FIX-03 Multiple MQTT PDUs in One TCP Segment

This isolated fixture is a deterministic five-frame classic libpcap containing a TCP three-way handshake, one TCP data segment that carries exactly two complete MQTT 3.1.1 QoS 0 PUBLISH PDUs concatenated back-to-back (58 bytes total), and a broker ACK.

## Files

- `traffic.pcap` — Ethernet II / IPv4 / TCP fixture capture.
- `fixture_manifest.json` — reproducibility metadata, packet map, hashes, and design reconciliation.
- `expected_output.json` — expected reconstructed-PDU metadata without raw application contents.
- `generate_fix_03.py` — standard-library deterministic generator.
- `validate_fix_03.py` — independent structural checker (not a substitute for TShark).
- `validate_with_tshark.py` — independent TShark multi-PDU validation.
- `GENERATION_AND_VALIDATION_REPORT.md` — generation and validation report.

## Generation

Run `python generate_fix_03.py` from this directory. The PCAP timestamp base is 2024-01-01T00:00:00Z and frame offsets are fixed. Re-running with the same inputs produces identical PCAP bytes and SHA-256.

## Coalescing

- Frame 4: TCP PSH,ACK, Seq 1001, Len 58 — PDU A (30 bytes) then PDU B (28 bytes).
- Frame 5: Broker ACK acknowledging sequence through 1058 (Ack 1059).
- Both PDUs are complete within the single segment; neither spans additional TCP segments.

## Privacy

JSON metadata and reports retain only types, flags, lengths, status, addresses, sequence data, hashes, and boolean match results — never raw application payloads, topic strings, or credentials. Validators compare against known synthetic constants in-process without persisting those strings in result JSON.

## Design reconciliation

The approved design describes `FIX-03_tcp_coalesced_pdus` with four PDUs. This fixture follows the FIX-03 task specification: folder/id `FIX-03_multiple_pdus_one_segment` with exactly two PUBLISH PDUs and a broker ACK frame.
