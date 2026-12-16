# FIX-02 TCP Fragmented MQTT PUBLISH PDU

This isolated fixture is a deterministic six-frame classic libpcap containing a TCP three-way handshake followed by one MQTT 3.1.1 QoS 0 PUBLISH PDU fragmented across exactly two TCP data segments (1400 + 1000 = 2400 wire bytes), then a broker ACK.

## Files

- `traffic.pcap` — Ethernet II / IPv4 / TCP fixture capture.
- `fixture_manifest.json` — reproducibility metadata, packet map, hashes, and design reconciliation.
- `expected_output.json` — expected reconstructed-PDU metadata without raw application contents.
- `generate_fix_02.py` — standard-library deterministic generator.
- `validate_fix_02.py` — independent structural checker (not a substitute for TShark).
- `validate_with_tshark.py` — independent TShark reassembly validation.
- `GENERATION_AND_VALIDATION_REPORT.md` — generation and validation report.

## Generation

Run `python generate_fix_02.py` from this directory. The PCAP timestamp base is 2024-01-01T00:00:00Z and frame offsets are fixed. Re-running with the same inputs produces identical PCAP bytes and SHA-256.

## Fragmentation

- Frame 4: TCP ACK, Seq 1001, Len 1400 — MQTT Fixed Header, topic, and first payload bytes.
- Frame 5: TCP PSH,ACK, Seq 2401, Len 1000 — remaining payload bytes.
- Neither segment alone is a complete MQTT PDU; together they form exactly one PUBLISH.

## Privacy

JSON metadata and reports retain only types, flags, lengths, status, addresses, sequence data, and hashes — never raw application payloads, topic strings, or credentials.

## Design reconciliation

The design lists Remaining Length encoding `0xDF, 0x12` for value 2397; the correct MQTT varint for 2397 is `0xDD, 0x12`. This fixture uses the correct encoding. The design's six-frame map has no CONNECT/CONNACK and no TCP teardown; this fixture matches that map.
