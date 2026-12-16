"""Generate the deterministic FIX-02 fragmented MQTT PUBLISH PCAP and metadata.

One MQTT 3.1.1 QoS 0 PUBLISH PDU (2400 wire bytes) is split across exactly two
TCP data segments (1400 + 1000). Uses only the Python standard library.
Metadata records lengths, flags, types, and hashes — never raw application
payload bytes.
"""

from __future__ import annotations

import hashlib
import json
import platform
import shutil
import struct
import subprocess
import sys
from pathlib import Path


FIXTURE_DIR = Path(__file__).resolve().parent
PCAP_PATH = FIXTURE_DIR / "traffic.pcap"
MANIFEST_PATH = FIXTURE_DIR / "fixture_manifest.json"
EXPECTED_PATH = FIXTURE_DIR / "expected_output.json"
README_PATH = FIXTURE_DIR / "README.md"

FIXTURE_ID = "FIX-02_tcp_fragmented_pdu"
CLIENT_IP = "192.0.2.10"
BROKER_IP = "192.0.2.20"
CLIENT_PORT = 54321
BROKER_PORT = 1883
CLIENT_MAC = bytes.fromhex("020000000010")
BROKER_MAC = bytes.fromhex("020000000020")
CLIENT_ISN = 1000
BROKER_ISN = 5000
PCAP_EPOCH_SECONDS = 1704067200  # 2024-01-01T00:00:00Z
TCP_STREAM_ID = "flow-192.0.2.10:54321-192.0.2.20:1883"

SEGMENT1_LEN = 1400
SEGMENT2_LEN = 1000
TOTAL_PDU_LEN = SEGMENT1_LEN + SEGMENT2_LEN  # 2400
TOPIC = b"bulk/telemetry"
TOPIC_LEN = len(TOPIC)  # 14
# Fixed header: 1 type byte + 2 Remaining Length varint bytes = 3
# Variable header: 2 topic-length + 14 topic = 16
# Remaining Length = 2400 - 3 = 2397; payload = 2397 - 16 = 2381
REMAINING_LENGTH = TOTAL_PDU_LEN - 3
PAYLOAD_LEN = REMAINING_LENGTH - 2 - TOPIC_LEN
assert REMAINING_LENGTH == 2397
assert PAYLOAD_LEN == 2381
assert TOPIC_LEN == 14


def checksum(data: bytes) -> int:
    """Return the Internet checksum of an even or odd length byte string."""
    if len(data) % 2:
        data += b"\x00"
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    total = (total & 0xFFFF) + (total >> 16)
    total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def encode_remaining_length(value: int) -> bytes:
    """Encode an MQTT Remaining Length Variable Byte Integer."""
    if not 0 <= value <= 268_435_455:
        raise ValueError("Remaining Length out of range")
    encoded = bytearray()
    while True:
        digit = value % 128
        value //= 128
        if value > 0:
            digit |= 0x80
        encoded.append(digit)
        if value == 0:
            break
    return bytes(encoded)


def ipv4_bytes(address: str) -> bytes:
    return bytes(int(part) for part in address.split("."))


def ethernet_ipv4_tcp(
    *,
    src_mac: bytes,
    dst_mac: bytes,
    src_ip: str,
    dst_ip: str,
    src_port: int,
    dst_port: int,
    sequence: int,
    acknowledgement: int,
    flags: int,
    payload: bytes,
    identification: int,
) -> bytes:
    """Construct one checksummed Ethernet II / IPv4 / TCP frame."""
    source_ip = ipv4_bytes(src_ip)
    destination_ip = ipv4_bytes(dst_ip)
    tcp_offset_flags = (5 << 12) | flags
    tcp_without_checksum = struct.pack(
        "!HHIIHHHH",
        src_port,
        dst_port,
        sequence,
        acknowledgement,
        tcp_offset_flags,
        64240,
        0,
        0,
    )
    pseudo_header = struct.pack(
        "!4s4sBBH",
        source_ip,
        destination_ip,
        0,
        6,
        len(tcp_without_checksum) + len(payload),
    )
    tcp_checksum = checksum(pseudo_header + tcp_without_checksum + payload)
    tcp_header = struct.pack(
        "!HHIIHHHH",
        src_port,
        dst_port,
        sequence,
        acknowledgement,
        tcp_offset_flags,
        64240,
        tcp_checksum,
        0,
    )
    ipv4_without_checksum = struct.pack(
        "!BBHHHBBH4s4s",
        0x45,
        0,
        20 + len(tcp_header) + len(payload),
        identification,
        0x4000,
        64,
        6,
        0,
        source_ip,
        destination_ip,
    )
    ipv4_checksum = checksum(ipv4_without_checksum)
    ipv4_header = struct.pack(
        "!BBHHHBBH4s4s",
        0x45,
        0,
        20 + len(tcp_header) + len(payload),
        identification,
        0x4000,
        64,
        6,
        ipv4_checksum,
        source_ip,
        destination_ip,
    )
    return dst_mac + src_mac + b"\x08\x00" + ipv4_header + tcp_header + payload


def pcap_record(timestamp_offset_us: int, packet: bytes) -> bytes:
    seconds, microseconds = divmod(PCAP_EPOCH_SECONDS * 1_000_000 + timestamp_offset_us, 1_000_000)
    return struct.pack("<IIII", seconds, microseconds, len(packet), len(packet)) + packet


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def tshark_provenance() -> dict[str, object]:
    candidates = [shutil.which("tshark"), r"C:\Program Files\Wireshark\tshark.exe"]
    executable = next((candidate for candidate in candidates if candidate and Path(candidate).is_file()), None)
    if executable is None:
        return {"availability": "unavailable", "executable": None, "version": None}
    result = subprocess.run(
        [executable, "--version"],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    first_line = next((line.strip() for line in result.stdout.splitlines() if line.strip()), None)
    if result.returncode != 0 or first_line is None:
        return {"availability": "unavailable", "executable": executable, "version": None}
    return {"availability": "available", "executable": executable, "version": first_line}


def build_publish_pdu() -> bytes:
    """Build the complete 2400-byte QoS 0 PUBLISH PDU (synthetic payload only)."""
    remaining_length_bytes = encode_remaining_length(REMAINING_LENGTH)
    assert remaining_length_bytes == b"\xdd\x12", (
        f"expected Remaining Length encoding 0xDD 0x12 for 2397, got {remaining_length_bytes.hex()}"
    )
    # Deterministic synthetic payload; pattern is not retained in metadata.
    pattern = b"FIX02_SYNTHETIC_BULK_PAYLOAD_"
    payload = (pattern * ((PAYLOAD_LEN // len(pattern)) + 1))[:PAYLOAD_LEN]
    assert len(payload) == PAYLOAD_LEN
    pdu = (
        b"\x30"
        + remaining_length_bytes
        + struct.pack("!H", TOPIC_LEN)
        + TOPIC
        + payload
    )
    assert len(pdu) == TOTAL_PDU_LEN
    return pdu


def main() -> None:
    publish = build_publish_pdu()
    segment1 = publish[:SEGMENT1_LEN]
    segment2 = publish[SEGMENT1_LEN:]
    assert len(segment1) == SEGMENT1_LEN
    assert len(segment2) == SEGMENT2_LEN
    assert segment1 + segment2 == publish
    # Segment 1 alone is incomplete (Remaining Length claims 2397 more bytes after header).
    assert len(segment1) < 3 + REMAINING_LENGTH
    assert len(segment2) < 3 + REMAINING_LENGTH

    seq_seg1 = CLIENT_ISN + 1  # 1001
    seq_seg2 = seq_seg1 + SEGMENT1_LEN  # 2401
    next_client_seq = seq_seg2 + SEGMENT2_LEN  # 3401
    broker_seq = BROKER_ISN + 1  # 5001

    # Design frame map: handshake, two data segments, broker ACK. No teardown.
    frames = [
        # offset_us, source, destination, sequence, acknowledgement, flags, payload
        (0, "client", "broker", CLIENT_ISN, 0, 0x002, b""),
        (5_000, "broker", "client", BROKER_ISN, CLIENT_ISN + 1, 0x012, b""),
        (6_000, "client", "broker", CLIENT_ISN + 1, BROKER_ISN + 1, 0x010, b""),
        (10_000, "client", "broker", seq_seg1, broker_seq, 0x010, segment1),  # ACK only
        (12_000, "client", "broker", seq_seg2, broker_seq, 0x018, segment2),  # PSH,ACK
        (15_000, "broker", "client", broker_seq, next_client_seq, 0x010, b""),  # ACK
    ]

    packets: list[bytes] = []
    for index, (offset, source, destination, sequence, acknowledgement, flags, payload) in enumerate(frames, start=1):
        del offset, destination  # used only in frame tuple for clarity / timestamps
        if source == "client":
            src_mac, dst_mac = CLIENT_MAC, BROKER_MAC
            src_ip, dst_ip = CLIENT_IP, BROKER_IP
            src_port, dst_port = CLIENT_PORT, BROKER_PORT
        else:
            src_mac, dst_mac = BROKER_MAC, CLIENT_MAC
            src_ip, dst_ip = BROKER_IP, CLIENT_IP
            src_port, dst_port = BROKER_PORT, CLIENT_PORT
        packets.append(
            ethernet_ipv4_tcp(
                src_mac=src_mac,
                dst_mac=dst_mac,
                src_ip=src_ip,
                dst_ip=dst_ip,
                src_port=src_port,
                dst_port=dst_port,
                sequence=sequence,
                acknowledgement=acknowledgement,
                flags=flags,
                payload=payload,
                identification=0x2000 + index,
            )
        )

    pcap = struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    pcap += b"".join(pcap_record(frames[index][0], packet) for index, packet in enumerate(packets))
    PCAP_PATH.write_bytes(pcap)
    pcap_sha256 = hashlib.sha256(pcap).hexdigest()

    packet_order = [
        {
            "frame": 1,
            "timestamp_offset_us": 0,
            "direction": "initiator_to_responder",
            "tcp_flags": "SYN",
            "tcp_sequence_number": 1000,
            "tcp_acknowledgement_number": 0,
            "tcp_payload_length_bytes": 0,
        },
        {
            "frame": 2,
            "timestamp_offset_us": 5000,
            "direction": "responder_to_initiator",
            "tcp_flags": "SYN,ACK",
            "tcp_sequence_number": 5000,
            "tcp_acknowledgement_number": 1001,
            "tcp_payload_length_bytes": 0,
        },
        {
            "frame": 3,
            "timestamp_offset_us": 6000,
            "direction": "initiator_to_responder",
            "tcp_flags": "ACK",
            "tcp_sequence_number": 1001,
            "tcp_acknowledgement_number": 5001,
            "tcp_payload_length_bytes": 0,
        },
        {
            "frame": 4,
            "timestamp_offset_us": 10000,
            "direction": "initiator_to_responder",
            "tcp_flags": "ACK",
            "tcp_sequence_number": 1001,
            "tcp_acknowledgement_number": 5001,
            "tcp_payload_length_bytes": 1400,
            "mqtt_fragment": "publish_bytes_0_1399",
            "mqtt_message_index": 0,
            "mqtt_packet_type": "PUBLISH",
            "note": "Incomplete MQTT PDU fragment; Fixed Header and topic present.",
        },
        {
            "frame": 5,
            "timestamp_offset_us": 12000,
            "direction": "initiator_to_responder",
            "tcp_flags": "PSH,ACK",
            "tcp_sequence_number": 2401,
            "tcp_acknowledgement_number": 5001,
            "tcp_payload_length_bytes": 1000,
            "mqtt_fragment": "publish_bytes_1400_2399",
            "mqtt_message_index": 0,
            "mqtt_packet_type": "PUBLISH",
            "note": "Completing fragment; reassembly yields one PUBLISH PDU.",
        },
        {
            "frame": 6,
            "timestamp_offset_us": 15000,
            "direction": "responder_to_initiator",
            "tcp_flags": "ACK",
            "tcp_sequence_number": 5001,
            "tcp_acknowledgement_number": 3401,
            "tcp_payload_length_bytes": 0,
        },
    ]

    manifest = {
        "fixture_id": FIXTURE_ID,
        "fixture_version": "1.0",
        "generation_method": (
            "Python 3 standard library handcrafted classic libpcap; Ethernet II, IPv4, TCP, "
            "and MQTT 3.1.1 bytes with computed IPv4/TCP checksums; one PUBLISH PDU split "
            "across two TCP segments"
        ),
        "python": {"executable": sys.executable, "version": platform.python_version()},
        "tshark": tshark_provenance(),
        "network": {
            "initiator": {"ip_address": CLIENT_IP, "port": CLIENT_PORT, "mac_address": "02:00:00:00:00:10"},
            "responder": {"ip_address": BROKER_IP, "port": BROKER_PORT, "mac_address": "02:00:00:00:00:20"},
            "tcp_stream_id": TCP_STREAM_ID,
        },
        "capture": {
            "format": "libpcap 2.4",
            "linktype": "Ethernet (1)",
            "timestamp_precision": "microseconds",
            "timestamp_epoch_utc": "2024-01-01T00:00:00Z",
            "packet_count": len(packet_order),
            "tcp_handshake_frames": 3,
            "tcp_data_segment_count": 2,
            "expected_mqtt_pdu_count": 1,
            "sha256": pcap_sha256,
        },
        "fragmentation": {
            "mqtt_pdu_wire_length_bytes": TOTAL_PDU_LEN,
            "remaining_length_bytes": REMAINING_LENGTH,
            "remaining_length_varint_hex": "dd12",
            "segment_1_tcp_payload_length_bytes": SEGMENT1_LEN,
            "segment_2_tcp_payload_length_bytes": SEGMENT2_LEN,
            "segment_1_sequence_range_inclusive": [1001, 2400],
            "segment_2_sequence_range_inclusive": [2401, 3400],
            "topic_length_bytes": TOPIC_LEN,
            "payload_length_bytes": PAYLOAD_LEN,
            "qos": 0,
            "dup": 0,
            "retain": 0,
        },
        "packet_order": packet_order,
        "privacy": {
            "raw_application_payload_retained_outside_traffic_pcap": False,
            "raw_credentials_retained": False,
            "raw_topic_string_retained_in_metadata": False,
            "note": "Metadata records only protocol fields, flags, lengths, and hashes.",
        },
        "design_reconciliation": {
            "status": "documented_deviation_required_for_valid_mqtt_encoding",
            "remaining_length_varint": (
                "The design states Fixed Header bytes 0x30, 0xDF, 0x12 for Remaining Length "
                "2397. The correct MQTT Variable Byte Integer encoding of 2397 is 0xDD, 0x12 "
                "(93 + 18*128). 0xDF, 0x12 encodes 2399. This fixture uses 0xDD, 0x12 so the "
                "Remaining Length matches the 2400-byte PDU (3 header bytes + 2397)."
            ),
            "connection_semantics": (
                "The task prose mentions one MQTT 3.1.1 connection; the approved FIX-02 frame "
                "map contains handshake + fragmented PUBLISH only (no CONNECT/CONNACK). This "
                "fixture follows the design: exactly one reconstructed PUBLISH PDU on port 1883."
            ),
            "teardown": (
                "The design's explicit six-frame map ends with a broker ACK and has no FIN/RST. "
                "Consistent with that map, this fixture includes no TCP teardown frames."
            ),
        },
        "tshark_preferences_verified": {
            "tcp.desegment_tcp_streams": "TRUE (default; required for MQTT spanning segments)",
            "tcp.relative_sequence_numbers": "forced FALSE during validation for absolute seq checks",
            "mqtt.desegment": "not present in TShark 4.6.9 preference catalog",
            "mqtt_preferences_present": ["mqtt.default_version", "mqtt.show_msg_as_text"],
        },
    }
    write_json(MANIFEST_PATH, manifest)

    expected_output = {
        "fixture_id": FIXTURE_ID,
        "tcp_stream_id": TCP_STREAM_ID,
        "prediction_unit": "reconstructed_mqtt_pdu",
        "expected_packet_count": 6,
        "expected_tcp_handshake_frames": 3,
        "expected_tcp_data_segment_count": 2,
        "expected_mqtt_pdu_count": 1,
        "expected_diagnostic_error_count": 0,
        "privacy": {
            "raw_application_payload_retained": False,
            "raw_credentials_retained": False,
            "raw_topic_string_retained": False,
        },
        "mqtt_pdus": [
            {
                "mqtt_message_index": 0,
                "packet_type": "PUBLISH",
                "packet_type_code": 3,
                "direction": "initiator_to_responder",
                "contributing_frame_ids": [4, 5],
                "first_contributing_frame": 4,
                "last_contributing_frame": 5,
                "reassembly_status": "complete",
                "decoder_status": "decoded",
                "wire_length_bytes": 2400,
                "remaining_length_bytes": 2397,
                "publish": {
                    "qos": 0,
                    "dup": 0,
                    "retain": 0,
                    "topic_length_bytes": 14,
                    "payload_length_bytes": 2381,
                    "packet_identifier": None,
                },
            }
        ],
    }
    write_json(EXPECTED_PATH, expected_output)

    README_PATH.write_text(
        "# FIX-02 TCP Fragmented MQTT PUBLISH PDU\n\n"
        "This isolated fixture is a deterministic six-frame classic libpcap containing a TCP "
        "three-way handshake followed by one MQTT 3.1.1 QoS 0 PUBLISH PDU fragmented across "
        "exactly two TCP data segments (1400 + 1000 = 2400 wire bytes), then a broker ACK.\n\n"
        "## Files\n\n"
        "- `traffic.pcap` — Ethernet II / IPv4 / TCP fixture capture.\n"
        "- `fixture_manifest.json` — reproducibility metadata, packet map, hashes, and design reconciliation.\n"
        "- `expected_output.json` — expected reconstructed-PDU metadata without raw application contents.\n"
        "- `generate_fix_02.py` — standard-library deterministic generator.\n"
        "- `validate_fix_02.py` — independent structural checker (not a substitute for TShark).\n"
        "- `validate_with_tshark.py` — independent TShark reassembly validation.\n"
        "- `GENERATION_AND_VALIDATION_REPORT.md` — generation and validation report.\n\n"
        "## Generation\n\n"
        "Run `python generate_fix_02.py` from this directory. The PCAP timestamp base is "
        "2024-01-01T00:00:00Z and frame offsets are fixed. Re-running with the same inputs "
        "produces identical PCAP bytes and SHA-256.\n\n"
        "## Fragmentation\n\n"
        "- Frame 4: TCP ACK, Seq 1001, Len 1400 — MQTT Fixed Header, topic, and first payload bytes.\n"
        "- Frame 5: TCP PSH,ACK, Seq 2401, Len 1000 — remaining payload bytes.\n"
        "- Neither segment alone is a complete MQTT PDU; together they form exactly one PUBLISH.\n\n"
        "## Privacy\n\n"
        "JSON metadata and reports retain only types, flags, lengths, status, addresses, "
        "sequence data, and hashes — never raw application payloads, topic strings, or credentials.\n\n"
        "## Design reconciliation\n\n"
        "The design lists Remaining Length encoding `0xDF, 0x12` for value 2397; the correct "
        "MQTT varint for 2397 is `0xDD, 0x12`. This fixture uses the correct encoding. The "
        "design's six-frame map has no CONNECT/CONNACK and no TCP teardown; this fixture "
        "matches that map.\n",
        encoding="utf-8",
    )

    print(f"Wrote {PCAP_PATH.name} sha256={pcap_sha256}")
    print(f"PDU={TOTAL_PDU_LEN} seg1={SEGMENT1_LEN} seg2={SEGMENT2_LEN} rl={REMAINING_LENGTH}")


if __name__ == "__main__":
    main()
