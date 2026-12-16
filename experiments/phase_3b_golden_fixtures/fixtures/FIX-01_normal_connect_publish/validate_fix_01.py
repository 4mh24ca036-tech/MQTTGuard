"""Read-only structural validation for FIX-01, separate from its generator.

This checker verifies libpcap framing, Ethernet/IPv4/TCP integrity, checksums,
sequence/acknowledgement behavior, and MQTT 3.1.1 framing without emitting raw
MQTT payload content. It is not an independent protocol dissection equivalent
to TShark.
"""

from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path


FIXTURE_DIR = Path(__file__).resolve().parent
PCAP_PATH = FIXTURE_DIR / "traffic.pcap"
RESULT_PATH = FIXTURE_DIR / "structural_validation.json"


def checksum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\x00"
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    total = (total & 0xFFFF) + (total >> 16)
    total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def parse_mqtt(pdu: bytes) -> tuple[int, int, int]:
    if len(pdu) < 2:
        raise ValueError("MQTT PDU is shorter than its fixed header")
    control = pdu[0]
    packet_type, flags = control >> 4, control & 0x0F
    multiplier = 1
    remaining = 0
    index = 1
    while True:
        if index >= len(pdu) or index > 4:
            raise ValueError("invalid MQTT Remaining Length encoding")
        encoded = pdu[index]
        index += 1
        remaining += (encoded & 0x7F) * multiplier
        if not encoded & 0x80:
            break
        multiplier *= 128
    if index + remaining != len(pdu):
        raise ValueError("MQTT Remaining Length does not match PDU length")
    if packet_type in (1, 2, 14) and flags != 0:
        raise ValueError("invalid reserved MQTT header flags")
    if packet_type == 3 and flags != 0:
        raise ValueError("expected QoS 0 PUBLISH flags are not zero")
    return packet_type, flags, remaining


def main() -> None:
    errors: list[str] = []
    checks: list[str] = []
    data = PCAP_PATH.read_bytes()
    if len(data) < 24:
        raise ValueError("PCAP is shorter than global header")
    magic, major, minor, _, _, snaplen, linktype = struct.unpack_from("<IHHIIII", data, 0)
    if (magic, major, minor, snaplen, linktype) != (0xA1B2C3D4, 2, 4, 65535, 1):
        errors.append("unexpected libpcap global header")
    else:
        checks.append("classic libpcap global header is valid")
    offset = 24
    packets: list[bytes] = []
    timestamps: list[tuple[int, int]] = []
    while offset < len(data):
        if offset + 16 > len(data):
            errors.append("truncated packet record header")
            break
        seconds, microseconds, included_length, original_length = struct.unpack_from("<IIII", data, offset)
        offset += 16
        if included_length != original_length or offset + included_length > len(data):
            errors.append("invalid captured/original packet length")
            break
        packets.append(data[offset:offset + included_length])
        timestamps.append((seconds, microseconds))
        offset += included_length
    if offset != len(data):
        errors.append("trailing or unread PCAP bytes")
    if len(packets) != 7:
        errors.append(f"expected 7 packets, found {len(packets)}")
    else:
        checks.append("packet count is 7")
    if timestamps != sorted(timestamps):
        errors.append("PCAP record timestamps are not monotonic")
    else:
        checks.append("timestamps are monotonic")

    parsed: list[dict[str, object]] = []
    for frame_number, frame in enumerate(packets, start=1):
        if len(frame) < 54:
            errors.append(f"frame {frame_number}: shorter than Ethernet+IPv4+TCP")
            continue
        if frame[12:14] != b"\x08\x00":
            errors.append(f"frame {frame_number}: non-IPv4 EtherType")
            continue
        ip = frame[14:]
        version, ihl = ip[0] >> 4, (ip[0] & 0x0F) * 4
        total_length = struct.unpack_from("!H", ip, 2)[0]
        if version != 4 or ihl != 20 or total_length != len(ip):
            errors.append(f"frame {frame_number}: invalid IPv4 sizing")
            continue
        if checksum(ip[:ihl]) != 0:
            errors.append(f"frame {frame_number}: invalid IPv4 checksum")
        if ip[9] != 6:
            errors.append(f"frame {frame_number}: non-TCP IPv4 protocol")
            continue
        tcp = ip[ihl:]
        tcp_header_length = (tcp[12] >> 4) * 4
        if tcp_header_length != 20 or len(tcp) < tcp_header_length:
            errors.append(f"frame {frame_number}: invalid TCP header length")
            continue
        source_ip, destination_ip = ip[12:16], ip[16:20]
        pseudo = struct.pack("!4s4sBBH", source_ip, destination_ip, 0, 6, len(tcp))
        if checksum(pseudo + tcp) != 0:
            errors.append(f"frame {frame_number}: invalid TCP checksum")
        source_port, destination_port, sequence, acknowledgement = struct.unpack_from("!HHII", tcp, 0)
        parsed.append({
            "frame": frame_number,
            "source_port": source_port,
            "destination_port": destination_port,
            "sequence": sequence,
            "acknowledgement": acknowledgement,
            "flags": tcp[13],
            "payload": tcp[tcp_header_length:],
        })
    if len(parsed) == 7 and not any("checksum" in error for error in errors):
        checks.append("all IPv4 and TCP checksums are valid")

    expected_tcp = [
        (54321, 1883, 1000, 0, 0x02, 0),
        (1883, 54321, 5000, 1001, 0x12, 0),
        (54321, 1883, 1001, 5001, 0x10, 0),
        (54321, 1883, 1001, 5001, 0x18, 28),
        (1883, 54321, 5001, 1029, 0x18, 4),
        (54321, 1883, 1029, 5005, 0x18, 22),
        (54321, 1883, 1051, 5005, 0x18, 2),
    ]
    if len(parsed) == len(expected_tcp):
        for value, expected in zip(parsed, expected_tcp, strict=True):
            observed = (value["source_port"], value["destination_port"], value["sequence"], value["acknowledgement"], value["flags"], len(value["payload"]))
            if observed != expected:
                errors.append(f"frame {value['frame']}: TCP fields do not match the deterministic fixture map")
        if not any("TCP fields" in error for error in errors):
            checks.append("TCP sequence numbers, acknowledgements, flags, and payload lengths match the fixture map")

    data_frames = [value for value in parsed if value["payload"]]
    expected_types = [1, 2, 3, 14]
    mqtt_types: list[int] = []
    for value, expected_type in zip(data_frames, expected_types, strict=False):
        try:
            packet_type, _, _ = parse_mqtt(value["payload"])
            mqtt_types.append(packet_type)
            if packet_type != expected_type:
                errors.append(f"frame {value['frame']}: unexpected MQTT packet type")
        except ValueError as exc:
            errors.append(f"frame {value['frame']}: {exc}")
    if len(data_frames) != 4:
        errors.append(f"expected 4 TCP data frames, found {len(data_frames)}")
    if mqtt_types == expected_types and len(data_frames) == 4:
        checks.append("four complete MQTT PDUs have valid framing and expected packet types")

    result = {
        "fixture_id": "FIX-01_normal_connect_publish",
        "validator": "separate Python standard-library structural checker",
        "pcap_sha256": hashlib.sha256(data).hexdigest(),
        "packet_count": len(packets),
        "tcp_data_segment_count": len(data_frames),
        "mqtt_pdu_count": len(mqtt_types),
        "mqtt_packet_types": ["CONNECT", "CONNACK", "PUBLISH", "DISCONNECT"] if mqtt_types == expected_types else mqtt_types,
        "checks": checks,
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
        "limitation": "This is a structural checker, not an independent TShark/Wireshark dissection. See tshark_validation.json for the independent dissection result.",
        "raw_application_payload_retained": False,
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if errors:
        raise SystemExit("; ".join(errors))


if __name__ == "__main__":
    main()
