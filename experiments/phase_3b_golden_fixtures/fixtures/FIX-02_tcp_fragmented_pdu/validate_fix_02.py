"""Read-only structural validation for FIX-02, separate from its generator.

Verifies libpcap framing, Ethernet/IPv4/TCP integrity, checksums, contiguous
sequence numbers across the two data segments, and that the concatenated TCP
payloads form exactly one complete MQTT 3.1.1 QoS 0 PUBLISH PDU. Neither
segment alone must be a complete PDU. Does not emit raw MQTT payload content.
"""

from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path


FIXTURE_DIR = Path(__file__).resolve().parent
PCAP_PATH = FIXTURE_DIR / "traffic.pcap"
RESULT_PATH = FIXTURE_DIR / "structural_validation.json"

EXPECTED_PACKET_COUNT = 6
EXPECTED_DATA_SEGMENTS = 2
SEGMENT1_LEN = 1400
SEGMENT2_LEN = 1000
TOTAL_PDU_LEN = 2400
REMAINING_LENGTH = 2397
TOPIC = b"bulk/telemetry"
PAYLOAD_LEN = 2381


def checksum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\x00"
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    total = (total & 0xFFFF) + (total >> 16)
    total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def decode_remaining_length(pdu: bytes, start: int = 1) -> tuple[int, int]:
    """Return (remaining_length, index_after_varint)."""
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
        parsed.append({
            "frame": frame_number,
            "source_port": source_port,
            "destination_port": destination_port,
            "sequence": sequence,
            "acknowledgement": acknowledgement,
            "flags": tcp[13],
            "payload": tcp[tcp_header_length:],
        })
    if len(parsed) == EXPECTED_PACKET_COUNT and not any("checksum" in error for error in errors):
        checks.append("all IPv4 and TCP checksums are valid")

    expected_tcp = [
        (54321, 1883, 1000, 0, 0x02, 0),
        (1883, 54321, 5000, 1001, 0x12, 0),
        (54321, 1883, 1001, 5001, 0x10, 0),
        (54321, 1883, 1001, 5001, 0x10, SEGMENT1_LEN),
        (54321, 1883, 2401, 5001, 0x18, SEGMENT2_LEN),
        (1883, 54321, 5001, 3401, 0x10, 0),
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
        errors.append(f"expected {EXPECTED_DATA_SEGMENTS} TCP data segments, found {len(data_frames)}")
    else:
        checks.append(f"TCP data segment count is {EXPECTED_DATA_SEGMENTS}")

    reconstructed_pdu_count = 0
    mqtt_summary: dict[str, object] = {}
    if len(data_frames) == 2:
        seg1 = data_frames[0]["payload"]
        seg2 = data_frames[1]["payload"]
        assert isinstance(seg1, (bytes, bytearray))
        assert isinstance(seg2, (bytes, bytearray))
        if data_frames[0]["sequence"] + len(seg1) != data_frames[1]["sequence"]:
            errors.append("TCP data segment sequence numbers are not contiguous")
        else:
            checks.append("TCP data segment sequence numbers are contiguous (1001+1400 -> 2401)")

        # Neither segment alone is a complete MQTT PDU.
        incomplete_alone = True
        for label, segment in (("segment1", seg1), ("segment2", seg2)):
            try:
                if len(segment) < 2:
                    continue
                remaining, header_end = decode_remaining_length(bytes(segment))
                if header_end + remaining == len(segment):
                    incomplete_alone = False
                    errors.append(f"{label} alone forms a complete MQTT PDU (must not)")
            except ValueError:
                pass
        if incomplete_alone:
            checks.append("neither TCP data segment alone contains a complete MQTT PDU")

        combined = bytes(seg1) + bytes(seg2)
        if len(combined) != TOTAL_PDU_LEN:
            errors.append(f"combined TCP payload length {len(combined)} != {TOTAL_PDU_LEN}")
        else:
            checks.append(f"combined TCP payloads are exactly {TOTAL_PDU_LEN} bytes")

        try:
            if combined[0] != 0x30:
                errors.append(f"expected PUBLISH fixed header 0x30, got 0x{combined[0]:02x}")
            remaining, header_end = decode_remaining_length(combined)
            if remaining != REMAINING_LENGTH:
                errors.append(f"Remaining Length {remaining} != {REMAINING_LENGTH}")
            if header_end + remaining != len(combined):
                errors.append("Remaining Length does not match combined PDU length")
            else:
                reconstructed_pdu_count = 1
                checks.append("combined bytes form exactly one complete MQTT PDU")
            topic_len = struct.unpack_from("!H", combined, header_end)[0]
            topic = combined[header_end + 2:header_end + 2 + topic_len]
            payload = combined[header_end + 2 + topic_len:]
            if topic_len != len(TOPIC) or topic != TOPIC:
                errors.append("reconstructed topic length/value mismatch")
            else:
                checks.append("reconstructed topic length matches expected (topic string not retained in result)")
            if len(payload) != PAYLOAD_LEN:
                errors.append(f"payload length {len(payload)} != {PAYLOAD_LEN}")
            else:
                checks.append(f"reconstructed payload length is {PAYLOAD_LEN}")
            qos = (combined[0] >> 1) & 0x03
            dup = (combined[0] >> 3) & 0x01
            retain = combined[0] & 0x01
            if (qos, dup, retain) != (0, 0, 0):
                errors.append(f"unexpected PUBLISH flags qos={qos} dup={dup} retain={retain}")
            else:
                checks.append("PUBLISH QoS=0 DUP=0 Retain=0")
            mqtt_summary = {
                "packet_type_code": 3,
                "remaining_length_bytes": remaining,
                "wire_length_bytes": len(combined),
                "topic_length_bytes": topic_len,
                "payload_length_bytes": len(payload),
                "qos": qos,
                "dup": dup,
                "retain": retain,
            }
        except (ValueError, struct.error) as exc:
            errors.append(f"MQTT reconstruction failed: {exc}")

    result = {
        "fixture_id": "FIX-02_tcp_fragmented_pdu",
        "validator": "separate Python standard-library structural checker",
        "pcap_sha256": hashlib.sha256(data).hexdigest(),
        "packet_count": len(packets),
        "tcp_data_segment_count": len(data_frames),
        "mqtt_pdu_count_reconstructed_from_tcp_payloads": reconstructed_pdu_count,
        "mqtt_summary": mqtt_summary,
        "checks": checks,
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
        "limitation": (
            "This is a structural checker, not an independent TShark/Wireshark dissection. "
            "See tshark_validation.json for independent reassembly verification."
        ),
        "raw_application_payload_retained": False,
        "raw_topic_string_retained": False,
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if errors:
        raise SystemExit("; ".join(errors))


if __name__ == "__main__":
    main()
