"""Generate the deterministic FIX-03 coalesced MQTT PUBLISH PCAP and metadata.

Exactly two complete MQTT 3.1.1 QoS 0 PUBLISH PDUs are concatenated inside one
TCP data segment. Uses only the Python standard library. Metadata records
lengths, flags, types, and hashes — never raw application payload or topic text.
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

FIXTURE_ID = "FIX-03_multiple_pdus_one_segment"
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

# On-wire only; not retained in JSON metadata.
TOPIC_A = b"fixture/alpha"
PAYLOAD_A = b"message_alpha"
TOPIC_B = b"fixture/beta"
PAYLOAD_B = b"message_beta"


def checksum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\x00"
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    total = (total & 0xFFFF) + (total >> 16)
    total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def encode_remaining_length(value: int) -> bytes:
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


def build_qos0_publish(topic: bytes, payload: bytes) -> tuple[bytes, int, int]:
    """Return (pdu_bytes, remaining_length, wire_length)."""
    remaining = 2 + len(topic) + len(payload)
    pdu = b"\x30" + encode_remaining_length(remaining) + struct.pack("!H", len(topic)) + topic + payload
    return pdu, remaining, len(pdu)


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


def main() -> None:
    pdu_a, rl_a, wire_a = build_qos0_publish(TOPIC_A, PAYLOAD_A)
    pdu_b, rl_b, wire_b = build_qos0_publish(TOPIC_B, PAYLOAD_B)
    assert wire_a == 30 and rl_a == 28
    assert wire_b == 28 and rl_b == 26
    assert len(TOPIC_A) == 13 and len(PAYLOAD_A) == 13
    assert len(TOPIC_B) == 12 and len(PAYLOAD_B) == 12

    combined = pdu_a + pdu_b
    assert len(combined) == wire_a + wire_b == 58
    assert combined[:wire_a] == pdu_a
    assert combined[wire_a:] == pdu_b

    seq_data = CLIENT_ISN + 1  # 1001
    next_client_seq = seq_data + len(combined)  # 1059
    broker_seq = BROKER_ISN + 1  # 5001

    frames = [
        # offset_us, source, sequence, acknowledgement, flags, payload
        (0, "client", CLIENT_ISN, 0, 0x002, b""),
        (5_000, "broker", BROKER_ISN, CLIENT_ISN + 1, 0x012, b""),
        (6_000, "client", CLIENT_ISN + 1, BROKER_ISN + 1, 0x010, b""),
        (10_000, "client", seq_data, broker_seq, 0x018, combined),  # PSH,ACK — both PDUs
        (15_000, "broker", broker_seq, next_client_seq, 0x010, b""),  # ACK
    ]

    packets: list[bytes] = []
    for index, (_offset, source, sequence, acknowledgement, flags, payload) in enumerate(frames, start=1):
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
                identification=0x3000 + index,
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
            "tcp_flags": "PSH,ACK",
            "tcp_sequence_number": 1001,
            "tcp_acknowledgement_number": 5001,
            "tcp_payload_length_bytes": 58,
            "mqtt_pdu_count_in_segment": 2,
            "mqtt_pdu_offsets_bytes": [
                {"mqtt_message_index": 0, "offset": 0, "wire_length_bytes": 30, "packet_type": "PUBLISH"},
                {"mqtt_message_index": 1, "offset": 30, "wire_length_bytes": 28, "packet_type": "PUBLISH"},
            ],
            "note": "Single TCP segment carries two complete concatenated MQTT PUBLISH PDUs.",
        },
        {
            "frame": 5,
            "timestamp_offset_us": 15000,
            "direction": "responder_to_initiator",
            "tcp_flags": "ACK",
            "tcp_sequence_number": 5001,
            "tcp_acknowledgement_number": 1059,
            "tcp_payload_length_bytes": 0,
        },
    ]

    manifest = {
        "fixture_id": FIXTURE_ID,
        "fixture_version": "1.0",
        "generation_method": (
            "Python 3 standard library handcrafted classic libpcap; Ethernet II, IPv4, TCP, "
            "and MQTT 3.1.1 bytes with computed IPv4/TCP checksums; two complete PUBLISH PDUs "
            "concatenated in one TCP segment"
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
            "tcp_data_segment_count": 1,
            "expected_mqtt_pdu_count": 2,
            "sha256": pcap_sha256,
        },
        "coalescing": {
            "tcp_data_frame": 4,
            "tcp_payload_length_bytes": 58,
            "pdu_a_wire_length_bytes": wire_a,
            "pdu_a_remaining_length_bytes": rl_a,
            "pdu_a_topic_length_bytes": len(TOPIC_A),
            "pdu_a_payload_length_bytes": len(PAYLOAD_A),
            "pdu_b_wire_length_bytes": wire_b,
            "pdu_b_remaining_length_bytes": rl_b,
            "pdu_b_topic_length_bytes": len(TOPIC_B),
            "pdu_b_payload_length_bytes": len(PAYLOAD_B),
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
            "status": "task_specification_supersedes_design_four_pdu_layout",
            "folder_and_id": (
                "The approved design names fixture FIX-03_tcp_coalesced_pdus with four PDUs "
                "(2 PUBLISH + PINGREQ + DISCONNECT). This generation follows the FIX-03 task "
                "specification: fixture id/folder FIX-03_multiple_pdus_one_segment with exactly "
                "two QoS 0 PUBLISH PDUs in one TCP segment."
            ),
            "pdu_content": (
                "Task-mandated synthetic topics/payloads (fixture/alpha + message_alpha, "
                "fixture/beta + message_beta) replace the design's dev/1 and dev/2 examples. "
                "Raw topic/payload strings are not retained in JSON metadata."
            ),
            "frame_count": (
                "Task requires handshake + one data segment + broker ACK (5 frames). Design's "
                "four-frame map omitted the broker ACK; this fixture includes the ACK for "
                "correct TCP acknowledgement of the combined payload."
            ),
        },
        "tshark_preferences_verified": {
            "tcp.desegment_tcp_streams": "TRUE (default)",
            "tcp.relative_sequence_numbers": "forced FALSE during validation",
            "mqtt.desegment": "not present in TShark 4.6.9",
            "mqtt_preferences_present": ["mqtt.default_version", "mqtt.show_msg_as_text"],
        },
    }
    write_json(MANIFEST_PATH, manifest)

    expected_output = {
        "fixture_id": FIXTURE_ID,
        "tcp_stream_id": TCP_STREAM_ID,
        "prediction_unit": "reconstructed_mqtt_pdu",
        "expected_packet_count": 5,
        "expected_tcp_handshake_frames": 3,
        "expected_tcp_data_segment_count": 1,
        "expected_mqtt_pdu_count": 2,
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
                "contributing_frame_ids": [4],
                "tcp_segment_offset_bytes": 0,
                "reassembly_status": "complete",
                "decoder_status": "decoded",
                "wire_length_bytes": 30,
                "remaining_length_bytes": 28,
                "publish": {
                    "qos": 0,
                    "dup": 0,
                    "retain": 0,
                    "topic_length_bytes": 13,
                    "payload_length_bytes": 13,
                    "packet_identifier": None,
                },
            },
            {
                "mqtt_message_index": 1,
                "packet_type": "PUBLISH",
                "packet_type_code": 3,
                "direction": "initiator_to_responder",
                "contributing_frame_ids": [4],
                "tcp_segment_offset_bytes": 30,
                "reassembly_status": "complete",
                "decoder_status": "decoded",
                "wire_length_bytes": 28,
                "remaining_length_bytes": 26,
                "publish": {
                    "qos": 0,
                    "dup": 0,
                    "retain": 0,
                    "topic_length_bytes": 12,
                    "payload_length_bytes": 12,
                    "packet_identifier": None,
                },
            },
        ],
    }
    write_json(EXPECTED_PATH, expected_output)

    README_PATH.write_text(
        "# FIX-03 Multiple MQTT PDUs in One TCP Segment\n\n"
        "This isolated fixture is a deterministic five-frame classic libpcap containing a TCP "
        "three-way handshake, one TCP data segment that carries exactly two complete MQTT 3.1.1 "
        "QoS 0 PUBLISH PDUs concatenated back-to-back (58 bytes total), and a broker ACK.\n\n"
        "## Files\n\n"
        "- `traffic.pcap` — Ethernet II / IPv4 / TCP fixture capture.\n"
        "- `fixture_manifest.json` — reproducibility metadata, packet map, hashes, and design reconciliation.\n"
        "- `expected_output.json` — expected reconstructed-PDU metadata without raw application contents.\n"
        "- `generate_fix_03.py` — standard-library deterministic generator.\n"
        "- `validate_fix_03.py` — independent structural checker (not a substitute for TShark).\n"
        "- `validate_with_tshark.py` — independent TShark multi-PDU validation.\n"
        "- `GENERATION_AND_VALIDATION_REPORT.md` — generation and validation report.\n\n"
        "## Generation\n\n"
        "Run `python generate_fix_03.py` from this directory. The PCAP timestamp base is "
        "2024-01-01T00:00:00Z and frame offsets are fixed. Re-running with the same inputs "
        "produces identical PCAP bytes and SHA-256.\n\n"
        "## Coalescing\n\n"
        "- Frame 4: TCP PSH,ACK, Seq 1001, Len 58 — PDU A (30 bytes) then PDU B (28 bytes).\n"
        "- Frame 5: Broker ACK acknowledging sequence through 1058 (Ack 1059).\n"
        "- Both PDUs are complete within the single segment; neither spans additional TCP segments.\n\n"
        "## Privacy\n\n"
        "JSON metadata and reports retain only types, flags, lengths, status, addresses, "
        "sequence data, hashes, and boolean match results — never raw application payloads, "
        "topic strings, or credentials. Validators compare against known synthetic constants "
        "in-process without persisting those strings in result JSON.\n\n"
        "## Design reconciliation\n\n"
        "The approved design describes `FIX-03_tcp_coalesced_pdus` with four PDUs. This fixture "
        "follows the FIX-03 task specification: folder/id `FIX-03_multiple_pdus_one_segment` "
        "with exactly two PUBLISH PDUs and a broker ACK frame.\n",
        encoding="utf-8",
    )

    print(f"Wrote {PCAP_PATH.name} sha256={pcap_sha256}")
    print(f"pdu_a={wire_a} pdu_b={wire_b} combined={len(combined)}")


if __name__ == "__main__":
    main()
