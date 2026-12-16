"""Generate the deterministic FIX-01 MQTT 3.1.1 PCAP and metadata.

This script intentionally uses only the Python standard library.  It is the
generation implementation; generated metadata contains lengths and protocol
attributes, never MQTT application payload bytes or text.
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

FIXTURE_ID = "FIX-01_normal_connect_publish"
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


def checksum(data: bytes) -> int:
    """Return the Internet checksum of an even or odd length byte string."""
    if len(data) % 2:
        data += b"\x00"
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    total = (total & 0xFFFF) + (total >> 16)
    total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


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
    pseudo_header = struct.pack("!4s4sBBH", source_ip, destination_ip, 0, 6, len(tcp_without_checksum) + len(payload))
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
    """Return the installed TShark executable/version, without making it required."""
    candidates = [shutil.which("tshark"), r"C:\Program Files\Wireshark\tshark.exe"]
    executable = next((candidate for candidate in candidates if candidate and Path(candidate).is_file()), None)
    if executable is None:
        return {"availability": "unavailable", "executable": None, "version": None}
    result = subprocess.run([executable, "--version"], check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")
    first_line = next((line.strip() for line in result.stdout.splitlines() if line.strip()), None)
    if result.returncode != 0 or first_line is None:
        return {"availability": "unavailable", "executable": executable, "version": None}
    return {"availability": "available", "executable": executable, "version": first_line}


def main() -> None:
    # Valid MQTT 3.1.1 PDUs. Raw values are used only to synthesize traffic.pcap.
    client_id = b"sensor_node_01"
    connect_variable_header = b"\x00\x04MQTT\x04\x02\x00\x3c"
    connect = b"\x10" + bytes([len(connect_variable_header) + 2 + len(client_id)]) + connect_variable_header + struct.pack("!H", len(client_id)) + client_id
    connack = b"\x20\x02\x00\x00"
    topic = b"telemetry/temp"
    application_payload = b"24.8"
    publish_remaining_length = 2 + len(topic) + len(application_payload)
    publish = b"\x30" + bytes([publish_remaining_length]) + struct.pack("!H", len(topic)) + topic + application_payload
    disconnect = b"\xe0\x00"

    assert len(connect) == 28
    assert len(connack) == 4
    assert len(publish) == 22
    assert len(disconnect) == 2

    frames = [
        # timestamp (microseconds), source, destination, sequence, acknowledgement, flags, payload
        (0, "client", "broker", CLIENT_ISN, 0, 0x002, b""),
        (5_000, "broker", "client", BROKER_ISN, CLIENT_ISN + 1, 0x012, b""),
        (6_000, "client", "broker", CLIENT_ISN + 1, BROKER_ISN + 1, 0x010, b""),
        (10_000, "client", "broker", CLIENT_ISN + 1, BROKER_ISN + 1, 0x018, connect),
        (15_000, "broker", "client", BROKER_ISN + 1, CLIENT_ISN + 1 + len(connect), 0x018, connack),
        (25_000, "client", "broker", CLIENT_ISN + 1 + len(connect), BROKER_ISN + 1 + len(connack), 0x018, publish),
        (35_000, "client", "broker", CLIENT_ISN + 1 + len(connect) + len(publish), BROKER_ISN + 1 + len(connack), 0x018, disconnect),
    ]

    packets: list[bytes] = []
    for index, (offset, source, destination, sequence, acknowledgement, flags, payload) in enumerate(frames, start=1):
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
                identification=0x1000 + index,
            )
        )

    pcap = struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    pcap += b"".join(pcap_record(frames[index][0], packet) for index, packet in enumerate(packets))
    PCAP_PATH.write_bytes(pcap)
    pcap_sha256 = hashlib.sha256(pcap).hexdigest()

    packet_order = [
        {"frame": 1, "timestamp_offset_us": 0, "direction": "initiator_to_responder", "tcp_flags": "SYN", "tcp_sequence_number": 1000, "tcp_acknowledgement_number": 0, "tcp_payload_length_bytes": 0},
        {"frame": 2, "timestamp_offset_us": 5000, "direction": "responder_to_initiator", "tcp_flags": "SYN,ACK", "tcp_sequence_number": 5000, "tcp_acknowledgement_number": 1001, "tcp_payload_length_bytes": 0},
        {"frame": 3, "timestamp_offset_us": 6000, "direction": "initiator_to_responder", "tcp_flags": "ACK", "tcp_sequence_number": 1001, "tcp_acknowledgement_number": 5001, "tcp_payload_length_bytes": 0},
        {"frame": 4, "timestamp_offset_us": 10000, "direction": "initiator_to_responder", "tcp_flags": "PSH,ACK", "tcp_sequence_number": 1001, "tcp_acknowledgement_number": 5001, "tcp_payload_length_bytes": 28, "mqtt_message_index": 0, "mqtt_packet_type": "CONNECT"},
        {"frame": 5, "timestamp_offset_us": 15000, "direction": "responder_to_initiator", "tcp_flags": "PSH,ACK", "tcp_sequence_number": 5001, "tcp_acknowledgement_number": 1029, "tcp_payload_length_bytes": 4, "mqtt_message_index": 1, "mqtt_packet_type": "CONNACK"},
        {"frame": 6, "timestamp_offset_us": 25000, "direction": "initiator_to_responder", "tcp_flags": "PSH,ACK", "tcp_sequence_number": 1029, "tcp_acknowledgement_number": 5005, "tcp_payload_length_bytes": 22, "mqtt_message_index": 2, "mqtt_packet_type": "PUBLISH"},
        {"frame": 7, "timestamp_offset_us": 35000, "direction": "initiator_to_responder", "tcp_flags": "PSH,ACK", "tcp_sequence_number": 1051, "tcp_acknowledgement_number": 5005, "tcp_payload_length_bytes": 2, "mqtt_message_index": 3, "mqtt_packet_type": "DISCONNECT"},
    ]
    manifest = {
        "fixture_id": FIXTURE_ID,
        "fixture_version": "1.0",
        "generation_method": "Python 3 standard library handcrafted classic libpcap; Ethernet II, IPv4, TCP, and MQTT 3.1.1 bytes with computed IPv4/TCP checksums",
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
            "expected_mqtt_pdu_count": 4,
            "sha256": pcap_sha256,
        },
        "packet_order": packet_order,
        "privacy": {
            "raw_application_payload_retained_outside_traffic_pcap": False,
            "raw_credentials_retained": False,
            "note": "Metadata records only protocol fields, flags, lengths, and hashes."
        },
        "design_reconciliation": {
            "status": "documented_deviation_required_for_valid_mqtt_and_tcp",
            "connect_length": "The design's stated client identifier is 14 bytes; a valid MQTT 3.1.1 CONNECT using it is 28 wire bytes (Remaining Length 26), not 30.",
            "sequence_numbers": "Consequently frame 5 acknowledges 1029, frame 6 begins at 1029, and frame 7 begins at 1051.",
            "teardown": "The design narrative mentions TCP teardown, but its explicit FIX-01 frame map and expected packet count contain only seven frames. This fixture follows the seven-frame map and contains no teardown frames."
        },
    }
    write_json(MANIFEST_PATH, manifest)

    expected_output = {
        "fixture_id": FIXTURE_ID,
        "tcp_stream_id": TCP_STREAM_ID,
        "prediction_unit": "reconstructed_mqtt_pdu",
        "expected_packet_count": 7,
        "expected_mqtt_pdu_count": 4,
        "expected_diagnostic_error_count": 0,
        "privacy": {"raw_application_payload_retained": False, "raw_credentials_retained": False},
        "mqtt_pdus": [
            {"mqtt_message_index": 0, "packet_type": "CONNECT", "packet_type_code": 1, "direction": "initiator_to_responder", "contributing_frame_ids": [4], "reassembly_status": "complete", "decoder_status": "decoded", "wire_length_bytes": 28, "remaining_length_bytes": 26, "connect": {"protocol_level": 4, "clean_session": 1, "will_flag": 0, "keep_alive_seconds": 60, "client_identifier_length_bytes": 14}},
            {"mqtt_message_index": 1, "packet_type": "CONNACK", "packet_type_code": 2, "direction": "responder_to_initiator", "contributing_frame_ids": [5], "reassembly_status": "complete", "decoder_status": "decoded", "wire_length_bytes": 4, "remaining_length_bytes": 2, "connack": {"session_present": 0, "return_code": 0}},
            {"mqtt_message_index": 2, "packet_type": "PUBLISH", "packet_type_code": 3, "direction": "initiator_to_responder", "contributing_frame_ids": [6], "reassembly_status": "complete", "decoder_status": "decoded", "wire_length_bytes": 22, "remaining_length_bytes": 20, "publish": {"qos": 0, "dup": 0, "retain": 0, "topic_length_bytes": 14, "payload_length_bytes": 4, "packet_identifier": None}},
            {"mqtt_message_index": 3, "packet_type": "DISCONNECT", "packet_type_code": 14, "direction": "initiator_to_responder", "contributing_frame_ids": [7], "reassembly_status": "complete", "decoder_status": "decoded", "wire_length_bytes": 2, "remaining_length_bytes": 0},
        ],
    }
    write_json(EXPECTED_PATH, expected_output)

    README_PATH.write_text(
        "# FIX-01 normal CONNECT/PUBLISH\n\n"
        "This isolated fixture is a deterministic seven-frame classic libpcap containing a TCP handshake followed by one MQTT 3.1.1 CONNECT, CONNACK, QoS 0 PUBLISH, and DISCONNECT PDU. It has exactly four MQTT PDUs, one per data-bearing TCP segment.\n\n"
        "## Files\n\n"
        "- `traffic.pcap` — Ethernet II / IPv4 / TCP fixture capture.\n"
        "- `fixture_manifest.json` — reproducibility metadata, packet map, hashes, and documented design reconciliation.\n"
        "- `expected_output.json` — expected reconstructed-PDU metadata and status, without raw application contents.\n"
        "- `generate_fix_01.py` — standard-library deterministic generator.\n"
        "- `validate_fix_01.py` — independent structural checker (not a substitute for TShark).\n"
        "- `structural_validation.json` — result from the structural checker.\n\n"
        "## Generation\n\n"
        "Run `python generate_fix_01.py` from this directory. The PCAP timestamp base is 2024-01-01T00:00:00Z and frame offsets are fixed. The generator computes IPv4 and TCP checksums directly.\n\n"
        "## Privacy\n\n"
        "The PCAP necessarily carries protocol traffic. JSON metadata, validation output, and documentation retain only types, flags, lengths, status, addresses, sequence data, and hashes—never raw application payloads, topics, identifiers, or credentials.\n\n"
        "## Design reconciliation\n\n"
        "The approved design names a 14-byte client identifier while also declaring a 30-byte CONNECT. A valid MQTT 3.1.1 CONNECT with that identifier is 28 bytes, so this fixture uses 28 bytes and the resulting correct TCP ACK/sequence values. The design's explicit seven-frame map also contains no teardown frames despite its prose mentioning teardown; this fixture preserves the seven-frame expected packet count.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
