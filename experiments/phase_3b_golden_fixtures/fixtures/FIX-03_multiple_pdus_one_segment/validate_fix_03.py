"""Read-only structural validation for FIX-03, separate from its generator.

Verifies libpcap framing, Ethernet/IPv4/TCP integrity, checksums, exactly one
TCP data segment, and that the segment payload contains exactly two complete
MQTT 3.1.1 QoS 0 PUBLISH PDUs with correct boundaries. Does not emit raw MQTT
topic or payload content in the result JSON.
"""

from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path


FIXTURE_DIR = Path(__file__).resolve().parent
PCAP_PATH = FIXTURE_DIR / "traffic.pcap"
RESULT_PATH = FIXTURE_DIR / "structural_validation.json"

EXPECTED_PACKET_COUNT = 5
EXPECTED_DATA_SEGMENTS = 1
EXPECTED_PDU_COUNT = 2
WIRE_A = 30
WIRE_B = 28
COMBINED_LEN = WIRE_A + WIRE_B  # 58
RL_A = 28
RL_B = 26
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


def decode_remaining_length(pdu: bytes, start: int = 1) -> tuple[int, int]:
    multiplier = 1
    remaining = 0
    index = start
    while True:
        if index >= len(pdu) or index - start >= 4:
            raise ValueError("invalid MQTT Remaining Length encoding")
        encoded = pdu[index]
        index += 1
        remaining += (encoded & 0x7F) * multiplier
        if not encoded & 0x80:
            break
        multiplier *= 128
    return remaining, index


def parse_complete_publish(pdu: bytes) -> dict[str, object]:
    if len(pdu) < 2:
        raise ValueError("PDU too short")
    if pdu[0] != 0x30:
        raise ValueError(f"expected PUBLISH 0x30, got 0x{pdu[0]:02x}")
    remaining, header_end = decode_remaining_length(pdu)
    if header_end + remaining != len(pdu):
        raise ValueError("Remaining Length does not match PDU length")
    topic_len = struct.unpack_from("!H", pdu, header_end)[0]
    topic = pdu[header_end + 2 : header_end + 2 + topic_len]
    payload = pdu[header_end + 2 + topic_len :]
    if 2 + topic_len + len(payload) != remaining:
        raise ValueError("topic/payload do not consume Remaining Length")
    return {
        "remaining_length_bytes": remaining,
        "wire_length_bytes": len(pdu),
        "topic_length_bytes": topic_len,
        "payload_length_bytes": len(payload),
        "topic_matches": topic,
        "payload_matches": payload,
        "qos": (pdu[0] >> 1) & 0x03,
        "dup": (pdu[0] >> 3) & 0x01,
        "retain": pdu[0] & 0x01,
    }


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
        packets.append(data[offset : offset + included_length])
        timestamps.append((seconds, microseconds))
        offset += included_length
    if offset != len(data):
        errors.append("trailing or unread PCAP bytes")
    if len(packets) != EXPECTED_PACKET_COUNT:
        errors.append(f"expected {EXPECTED_PACKET_COUNT} packets, found {len(packets)}")
    else:
        checks.append(f"packet count is {EXPECTED_PACKET_COUNT}")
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
        parsed.append(
            {
                "frame": frame_number,
                "source_port": source_port,
                "destination_port": destination_port,
                "sequence": sequence,
                "acknowledgement": acknowledgement,
                "flags": tcp[13],
                "payload": tcp[tcp_header_length:],
            }
        )
    if len(parsed) == EXPECTED_PACKET_COUNT and not any("checksum" in error for error in errors):
        checks.append("all IPv4 and TCP checksums are valid")

    expected_tcp = [
        (54321, 1883, 1000, 0, 0x02, 0),
        (1883, 54321, 5000, 1001, 0x12, 0),
        (54321, 1883, 1001, 5001, 0x10, 0),
        (54321, 1883, 1001, 5001, 0x18, COMBINED_LEN),
        (1883, 54321, 5001, 1059, 0x10, 0),
    ]
    if len(parsed) == len(expected_tcp):
        for value, expected in zip(parsed, expected_tcp, strict=True):
            observed = (
                value["source_port"],
                value["destination_port"],
                value["sequence"],
                value["acknowledgement"],
                value["flags"],
                len(value["payload"]),
            )
            if observed != expected:
                errors.append(
                    f"frame {value['frame']}: TCP fields do not match the deterministic fixture map "
                    f"(got {observed}, expected {expected})"
                )
        if not any("TCP fields" in error for error in errors):
            checks.append(
                "TCP sequence numbers, acknowledgements, flags, and payload lengths match the fixture map"
            )

    data_frames = [value for value in parsed if value["payload"]]
    if len(data_frames) != EXPECTED_DATA_SEGMENTS:
        errors.append(f"expected {EXPECTED_DATA_SEGMENTS} TCP data segment, found {len(data_frames)}")
    else:
        checks.append(f"TCP data segment count is {EXPECTED_DATA_SEGMENTS}")

    mqtt_pdu_count = 0
    mqtt_summaries: list[dict[str, object]] = []
    if len(data_frames) == 1:
        payload = bytes(data_frames[0]["payload"])  # type: ignore[arg-type]
        if len(payload) != COMBINED_LEN:
            errors.append(f"TCP payload length {len(payload)} != {COMBINED_LEN}")
        else:
            checks.append(f"TCP data segment payload length is {COMBINED_LEN}")

        cursor = 0
        expected_pdus = [
            (WIRE_A, RL_A, TOPIC_A, PAYLOAD_A, "A"),
            (WIRE_B, RL_B, TOPIC_B, PAYLOAD_B, "B"),
        ]
        for wire, rl, topic, app_payload, label in expected_pdus:
            if cursor + wire > len(payload):
                errors.append(f"PDU {label}: truncated in TCP payload")
                break
            chunk = payload[cursor : cursor + wire]
            try:
                parsed_pdu = parse_complete_publish(chunk)
            except ValueError as exc:
                errors.append(f"PDU {label}: {exc}")
                break
            if parsed_pdu["remaining_length_bytes"] != rl:
                errors.append(f"PDU {label}: Remaining Length mismatch")
            if parsed_pdu["topic_matches"] != topic:
                errors.append(f"PDU {label}: topic bytes do not match expected synthetic constant")
            if parsed_pdu["payload_matches"] != app_payload:
                errors.append(f"PDU {label}: payload bytes do not match expected synthetic constant")
            if (parsed_pdu["qos"], parsed_pdu["dup"], parsed_pdu["retain"]) != (0, 0, 0):
                errors.append(f"PDU {label}: unexpected PUBLISH flags")
            mqtt_pdu_count += 1
            mqtt_summaries.append(
                {
                    "label": label,
                    "tcp_segment_offset_bytes": cursor,
                    "wire_length_bytes": parsed_pdu["wire_length_bytes"],
                    "remaining_length_bytes": parsed_pdu["remaining_length_bytes"],
                    "topic_length_bytes": parsed_pdu["topic_length_bytes"],
                    "payload_length_bytes": parsed_pdu["payload_length_bytes"],
                    "topic_match": True,
                    "payload_match": True,
                    "qos": parsed_pdu["qos"],
                    "dup": parsed_pdu["dup"],
                    "retain": parsed_pdu["retain"],
                }
            )
            cursor += wire

        if cursor != len(payload):
            errors.append(f"extra bytes after two PDUs: {len(payload) - cursor}")
        elif mqtt_pdu_count == EXPECTED_PDU_COUNT:
            checks.append("combined TCP payload contains exactly two complete MQTT PUBLISH PDUs and no extra bytes")
            checks.append("both Remaining Length fields and PDU boundaries are valid")
            checks.append("both PDUs match expected synthetic topic/payload constants (strings not retained)")

    result = {
        "fixture_id": "FIX-03_multiple_pdus_one_segment",
        "validator": "separate Python standard-library structural checker",
        "pcap_sha256": hashlib.sha256(data).hexdigest(),
        "packet_count": len(packets),
        "tcp_data_segment_count": len(data_frames),
        "mqtt_pdu_count_in_tcp_segment": mqtt_pdu_count,
        "mqtt_summaries": mqtt_summaries,
        "checks": checks,
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
        "limitation": (
            "This is a structural checker, not an independent TShark/Wireshark dissection. "
            "See tshark_validation.json for independent multi-PDU verification."
        ),
        "raw_application_payload_retained": False,
        "raw_topic_string_retained": False,
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if errors:
        raise SystemExit("; ".join(errors))


if __name__ == "__main__":
    main()
