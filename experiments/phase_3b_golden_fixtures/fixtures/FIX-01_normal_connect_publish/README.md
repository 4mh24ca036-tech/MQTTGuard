# FIX-01 normal CONNECT/PUBLISH

This isolated fixture is a deterministic seven-frame classic libpcap containing a TCP handshake followed by one MQTT 3.1.1 CONNECT, CONNACK, QoS 0 PUBLISH, and DISCONNECT PDU. It has exactly four MQTT PDUs, one per data-bearing TCP segment.

## Files

- `traffic.pcap` — Ethernet II / IPv4 / TCP fixture capture.
- `fixture_manifest.json` — reproducibility metadata, packet map, hashes, and documented design reconciliation.
- `expected_output.json` — expected reconstructed-PDU metadata and status, without raw application contents.
- `generate_fix_01.py` — standard-library deterministic generator.
- `validate_fix_01.py` — independent structural checker (not a substitute for TShark).
- `structural_validation.json` — result from the structural checker.

## Generation

Run `python generate_fix_01.py` from this directory. The PCAP timestamp base is 2024-01-01T00:00:00Z and frame offsets are fixed. The generator computes IPv4 and TCP checksums directly.

## Privacy

The PCAP necessarily carries protocol traffic. JSON metadata, validation output, and documentation retain only types, flags, lengths, status, addresses, sequence data, and hashes—never raw application payloads, topics, identifiers, or credentials.

## Design reconciliation

The approved design names a 14-byte client identifier while also declaring a 30-byte CONNECT. A valid MQTT 3.1.1 CONNECT with that identifier is 28 bytes, so this fixture uses 28 bytes and the resulting correct TCP ACK/sequence values. The design's explicit seven-frame map also contains no teardown frames despite its prose mentioning teardown; this fixture preserves the seven-frame expected packet count.
