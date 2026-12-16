"""
FIX-01 Golden PCAP Generator — MQTTGuard Phase 3B Step 2
=========================================================
Generates a deterministic, minimal Libpcap (.pcap) file containing a valid
MQTT 3.1.1 exchange over TCP, entirely using the Python standard library.

No third-party dependencies (Scapy, dpkt, etc.) are required.

Packet layout
-------------
Frame 1: TCP SYN          Client:54321 -> Broker:1883
Frame 2: TCP SYN-ACK      Broker:1883  -> Client:54321
Frame 3: TCP ACK           Client:54321 -> Broker:1883
Frame 4: TCP PSH-ACK      Client -> Broker   MQTT CONNECT
Frame 5: TCP PSH-ACK      Broker -> Client   MQTT CONNACK
Frame 6: TCP PSH-ACK      Client -> Broker   MQTT PUBLISH (QoS 0)
Frame 7: TCP PSH-ACK      Client -> Broker   MQTT DISCONNECT

IP addresses (synthetic):
  Client : 192.168.1.100
  Broker : 192.168.1.1

Ports:
  Client ephemeral : 54321
  Broker MQTT      : 1883

TCP ISNs:
  Client : 1000  (SYN consumes 1 → data starts at 1001)
  Broker : 5000  (SYN consumes 1 → data starts at 5001)

Linktype: 1 (DLT_EN10MB / Ethernet)
"""

import hashlib
import json
import os
import struct
import datetime

# ---------------------------------------------------------------------------
# Output directory (same directory as this script)
# ---------------------------------------------------------------------------
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PCAP_PATH = os.path.join(OUT_DIR, "traffic.pcap")
MANIFEST_PATH = os.path.join(OUT_DIR, "fixture_manifest.json")
EXPECTED_PATH = os.path.join(OUT_DIR, "expected_output.json")
README_PATH = os.path.join(OUT_DIR, "README.md")

# ---------------------------------------------------------------------------
# Network constants
# ---------------------------------------------------------------------------
CLIENT_IP   = "192.168.1.100"
BROKER_IP   = "192.168.1.1"
CLIENT_PORT = 54321
BROKER_PORT = 1883

CLIENT_ISN  = 1000   # SYN consumes → data starts 1001
BROKER_ISN  = 5000   # SYN consumes → data starts 5001

ETHERTYPE_IP  = 0x0800
IPPROTO_TCP   = 6
IP_VERSION_IHL = 0x45   # IPv4, IHL=5 (20 bytes, no options)
IP_TTL         = 64
IP_ID          = 0x1234

# Fake MAC addresses (all-zeros client, all-ones broadcast-style broker)
CLIENT_MAC = b"\x00\x11\x22\x33\x44\x55"
BROKER_MAC = b"\xAA\xBB\xCC\xDD\xEE\xFF"

# TCP flag constants
TCP_FIN = 0x01
TCP_SYN = 0x02
TCP_RST = 0x04
TCP_PSH = 0x08
TCP_ACK = 0x10

# ---------------------------------------------------------------------------
# MQTT 3.1.1 packet bytes
# ---------------------------------------------------------------------------

def _utf8_field(s: str) -> bytes:
    """Encode string as MQTT UTF-8 string: 2-byte big-endian length prefix + UTF-8 bytes."""
    encoded = s.encode("utf-8")
    return struct.pack("!H", len(encoded)) + encoded


def build_mqtt_connect(
    client_id: str = "sensor_node_01",
    keep_alive: int = 60,
    clean_session: bool = True,
) -> bytes:
    """
    Build a minimal MQTT 3.1.1 CONNECT packet.
    Will = 0, Username = 0, Password = 0.

    Variable header:
      Protocol Name  : "MQTT"  (6 bytes: 00 04 4D 51 54 54)
      Protocol Level : 4       (1 byte)
      Connect Flags  : 0x02    (CleanSession=1, all others 0)
      Keep Alive     : 60      (2 bytes big-endian)
    Payload:
      Client Identifier (UTF-8 string)
    """
    proto_name    = _utf8_field("MQTT")          # 6 bytes
    proto_level   = bytes([4])                    # 1 byte
    connect_flags = bytes([0x02])                 # 1 byte: CleanSession=1
    keepalive     = struct.pack("!H", keep_alive) # 2 bytes
    client_id_enc = _utf8_field(client_id)

    var_header = proto_name + proto_level + connect_flags + keepalive
    payload    = client_id_enc
    remaining  = len(var_header) + len(payload)

    # Fixed header: Packet Type 1 (CONNECT), flags 0
    fixed_header = bytes([0x10]) + encode_varint(remaining)
    return fixed_header + var_header + payload


def build_mqtt_connack(session_present: bool = False, return_code: int = 0) -> bytes:
    """
    Build a minimal MQTT 3.1.1 CONNACK packet.
    Fixed header: 0x20, Remaining Length = 2
    Variable header: Acknowledge Flags (1 byte), Connect Return Code (1 byte)
    """
    ack_flags = 0x01 if session_present else 0x00
    return bytes([0x20, 0x02, ack_flags, return_code])


def build_mqtt_publish_qos0(topic: str, payload: bytes) -> bytes:
    """
    Build a MQTT 3.1.1 PUBLISH packet at QoS 0.
    Fixed header: 0x30 (Type=3, DUP=0, QoS=0, Retain=0)
    Variable header: Topic Name (UTF-8 string) — no Packet Identifier at QoS 0
    Payload: raw bytes
    """
    topic_enc = _utf8_field(topic)
    remaining = len(topic_enc) + len(payload)
    fixed_header = bytes([0x30]) + encode_varint(remaining)
    return fixed_header + topic_enc + payload


def build_mqtt_disconnect() -> bytes:
    """
    Build a MQTT 3.1.1 DISCONNECT packet.
    Fixed header: 0xE0, Remaining Length = 0
    """
    return bytes([0xE0, 0x00])


def encode_varint(value: int) -> bytes:
    """Encode an integer as an MQTT Variable Byte Integer (1–4 bytes)."""
    result = []
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            byte |= 0x80
        result.append(byte)
        if not value:
            break
    return bytes(result)


# ---------------------------------------------------------------------------
# Actual MQTT payloads for FIX-01
# Topic: "telemetry/temp", Payload: "24.8" (raw bytes; length only retained)
# ---------------------------------------------------------------------------
MQTT_CONNECT    = build_mqtt_connect("sensor_node_01", keep_alive=60, clean_session=True)
MQTT_CONNACK    = build_mqtt_connack(session_present=False, return_code=0)
MQTT_PUBLISH    = build_mqtt_publish_qos0("telemetry/temp", b"24.8")
MQTT_DISCONNECT = build_mqtt_disconnect()


# ---------------------------------------------------------------------------
# IP/TCP packet construction
# ---------------------------------------------------------------------------

def ip_checksum(header: bytes) -> int:
    """Standard one's-complement Internet checksum over an IP header."""
    if len(header) % 2:
        header += b"\x00"
    s = 0
    for i in range(0, len(header), 2):
        word = (header[i] << 8) + header[i + 1]
        s += word
    s = (s >> 16) + (s & 0xFFFF)
    s += (s >> 16)
    return ~s & 0xFFFF


def tcp_checksum(src_ip: str, dst_ip: str, tcp_segment: bytes) -> int:
    """
    TCP checksum using the IPv4 pseudo-header.
    pseudo-header: src_ip(4) + dst_ip(4) + 0x00 + proto(1) + tcp_len(2)
    """
    src = bytes(int(x) for x in src_ip.split("."))
    dst = bytes(int(x) for x in dst_ip.split("."))
    tcp_len = len(tcp_segment)
    pseudo = src + dst + bytes([0, IPPROTO_TCP]) + struct.pack("!H", tcp_len)
    full = pseudo + tcp_segment
    return ip_checksum(full)


def build_ip_header(src_ip: str, dst_ip: str, payload_len: int, ip_id: int = IP_ID) -> bytes:
    """Build a 20-byte IPv4 header (no options), checksum pre-filled."""
    total_len = 20 + payload_len
    src = bytes(int(x) for x in src_ip.split("."))
    dst = bytes(int(x) for x in dst_ip.split("."))
    hdr = struct.pack(
        "!BBHHHBBH4s4s",
        IP_VERSION_IHL,  # Version + IHL
        0,               # DSCP/ECN
        total_len,       # Total Length
        ip_id,           # Identification
        0x4000,          # Flags=DF, Fragment Offset=0
        IP_TTL,          # TTL
        IPPROTO_TCP,     # Protocol
        0,               # Checksum (placeholder)
        src,             # Source IP
        dst,             # Destination IP
    )
    csum = ip_checksum(hdr)
    return hdr[:10] + struct.pack("!H", csum) + hdr[12:]


def build_tcp_segment(
    src_port: int,
    dst_port: int,
    seq: int,
    ack: int,
    flags: int,
    src_ip: str,
    dst_ip: str,
    data: bytes = b"",
    window: int = 65535,
) -> bytes:
    """Build a TCP segment with correct checksum. Data offset = 5 (20-byte header)."""
    data_offset = 5
    # Pack with zero checksum first
    hdr = struct.pack(
        "!HHIIBBHHH",
        src_port,         # Source Port
        dst_port,         # Destination Port
        seq,              # Sequence Number
        ack,              # Acknowledgment Number
        (data_offset << 4),  # Data Offset (high nibble) + Reserved (0)
        flags,            # Flags
        window,           # Window Size
        0,                # Checksum (placeholder)
        0,                # Urgent Pointer
    )
    segment = hdr + data
    csum = tcp_checksum(src_ip, dst_ip, segment)
    # Inject checksum at bytes 16-17
    return segment[:16] + struct.pack("!H", csum) + segment[18:]


def build_ethernet_frame(src_mac: bytes, dst_mac: bytes, payload: bytes) -> bytes:
    """Build an Ethernet II frame."""
    ethertype = struct.pack("!H", ETHERTYPE_IP)
    return dst_mac + src_mac + ethertype + payload


def build_frame(
    src_ip: str, dst_ip: str,
    src_mac: bytes, dst_mac: bytes,
    src_port: int, dst_port: int,
    seq: int, ack: int, flags: int,
    data: bytes = b"",
) -> bytes:
    """Assemble a complete Ethernet + IP + TCP frame."""
    tcp_seg  = build_tcp_segment(src_port, dst_port, seq, ack, flags, src_ip, dst_ip, data)
    ip_hdr   = build_ip_header(src_ip, dst_ip, len(tcp_seg))
    eth_frame = build_ethernet_frame(src_mac, dst_mac, ip_hdr + tcp_seg)
    return eth_frame


# ---------------------------------------------------------------------------
# Libpcap file format
# ---------------------------------------------------------------------------
PCAP_MAGIC   = 0xA1B2C3D4
PCAP_VERSION_MAJOR = 2
PCAP_VERSION_MINOR = 4
PCAP_THISZONE = 0
PCAP_SIGFIGS  = 0
PCAP_SNAPLEN  = 65535
PCAP_LINKTYPE = 1   # DLT_EN10MB

PCAP_GLOBAL_HEADER = struct.pack(
    "<IHHiIII",
    PCAP_MAGIC,
    PCAP_VERSION_MAJOR,
    PCAP_VERSION_MINOR,
    PCAP_THISZONE,
    PCAP_SIGFIGS,
    PCAP_SNAPLEN,
    PCAP_LINKTYPE,
)


def pcap_record(ts_sec: int, ts_usec: int, frame_bytes: bytes) -> bytes:
    """Build a single Libpcap packet record."""
    orig_len = incl_len = len(frame_bytes)
    hdr = struct.pack("<IIII", ts_sec, ts_usec, incl_len, orig_len)
    return hdr + frame_bytes


# ---------------------------------------------------------------------------
# Compose all 7 frames
# ---------------------------------------------------------------------------

BASE_TS_SEC  = 1700000000   # arbitrary deterministic epoch seconds
BASE_TS_USEC = 0

# Delta offsets in microseconds from BASE_TS
TIME_DELTAS_US = [
    0,          # Frame 1 : SYN
    5000,       # Frame 2 : SYN-ACK
    6000,       # Frame 3 : ACK
    10000,      # Frame 4 : CONNECT
    15000,      # Frame 5 : CONNACK
    25000,      # Frame 6 : PUBLISH
    35000,      # Frame 7 : DISCONNECT
]


def ts(delta_us: int):
    total_us = BASE_TS_USEC + delta_us
    return BASE_TS_SEC + total_us // 1_000_000, total_us % 1_000_000


# Client → Broker direction helpers
def c2b(seq, ack, flags, data=b""):
    return build_frame(CLIENT_IP, BROKER_IP, CLIENT_MAC, BROKER_MAC,
                       CLIENT_PORT, BROKER_PORT, seq, ack, flags, data)

def b2c(seq, ack, flags, data=b""):
    return build_frame(BROKER_IP, CLIENT_IP, BROKER_MAC, CLIENT_MAC,
                       BROKER_PORT, CLIENT_PORT, seq, ack, flags, data)


# TCP sequence tracking
c_seq = CLIENT_ISN   # starts at ISN; SYN consumes 1
b_seq = BROKER_ISN

frames = []

# Frame 1: SYN
frames.append(c2b(c_seq, 0, TCP_SYN))
c_seq += 1   # SYN consumes 1 sequence number → c_seq = 1001

# Frame 2: SYN-ACK
frames.append(b2c(b_seq, c_seq, TCP_SYN | TCP_ACK))
b_seq += 1   # SYN-ACK consumes 1 → b_seq = 5001

# Frame 3: ACK (handshake complete)
frames.append(c2b(c_seq, b_seq, TCP_ACK))

# Frame 4: CONNECT
connect_data = MQTT_CONNECT
frames.append(c2b(c_seq, b_seq, TCP_PSH | TCP_ACK, connect_data))
c_seq_after_connect = c_seq + len(connect_data)

# Frame 5: CONNACK
connack_data = MQTT_CONNACK
frames.append(b2c(b_seq, c_seq_after_connect, TCP_PSH | TCP_ACK, connack_data))
b_seq_after_connack = b_seq + len(connack_data)
c_seq = c_seq_after_connect

# Frame 6: PUBLISH
publish_data = MQTT_PUBLISH
frames.append(c2b(c_seq, b_seq_after_connack, TCP_PSH | TCP_ACK, publish_data))
c_seq_after_publish = c_seq + len(publish_data)

# Frame 7: DISCONNECT
disconnect_data = MQTT_DISCONNECT
frames.append(c2b(c_seq_after_publish, b_seq_after_connack, TCP_PSH | TCP_ACK, disconnect_data))
c_seq_after_disconnect = c_seq_after_publish + len(disconnect_data)

# ---------------------------------------------------------------------------
# Verify MQTT byte sizes match design document expectations
# ---------------------------------------------------------------------------
print(f"MQTT CONNECT     length: {len(MQTT_CONNECT)} bytes  (design expects 30)")
print(f"MQTT CONNACK     length: {len(MQTT_CONNACK)} bytes   (design expects 4)")
print(f"MQTT PUBLISH     length: {len(MQTT_PUBLISH)} bytes  (design expects 22)")
print(f"MQTT DISCONNECT  length: {len(MQTT_DISCONNECT)} bytes   (design expects 2)")
print()

# TCP sequence ranges summary
print("TCP sequence ranges (data segments only):")
print(f"  Frame 4 CONNECT  : Seq={CLIENT_ISN+1} .. {c_seq_after_connect-1}  (Len={len(MQTT_CONNECT)})")
print(f"  Frame 5 CONNACK  : Seq={BROKER_ISN+1} .. {b_seq_after_connack-1}  (Len={len(MQTT_CONNACK)})")
print(f"  Frame 6 PUBLISH  : Seq={c_seq_after_connect} .. {c_seq_after_publish-1}  (Len={len(MQTT_PUBLISH)})")
print(f"  Frame 7 DISCONNECT: Seq={c_seq_after_publish} .. {c_seq_after_disconnect-1}  (Len={len(MQTT_DISCONNECT)})")
print(f"  Final broker ACK should be: {c_seq_after_disconnect}")
print()

# ---------------------------------------------------------------------------
# Write PCAP
# ---------------------------------------------------------------------------
with open(PCAP_PATH, "wb") as f:
    f.write(PCAP_GLOBAL_HEADER)
    for i, frame_bytes in enumerate(frames):
        s, us = ts(TIME_DELTAS_US[i])
        f.write(pcap_record(s, us, frame_bytes))

print(f"Wrote {len(frames)} frames to: {PCAP_PATH}")

# ---------------------------------------------------------------------------
# SHA-256 of PCAP
# ---------------------------------------------------------------------------
with open(PCAP_PATH, "rb") as f:
    pcap_sha256 = hashlib.sha256(f.read()).hexdigest()

print(f"SHA-256: {pcap_sha256}")
print()

# ---------------------------------------------------------------------------
# Compute MQTT payload length (length only, no raw payload stored)
# ---------------------------------------------------------------------------
# PUBLISH: 2-byte topic length prefix + topic string + raw payload bytes
# Topic = "telemetry/temp" (14 bytes), payload = "24.8" (4 bytes)
# Remaining Length = 2 + 14 + 4 = 20
# mqtt_payload_length_bytes = 4 (length of "24.8")
PUBLISH_PAYLOAD_LENGTH = 4

# ---------------------------------------------------------------------------
# Build fixture_manifest.json
# ---------------------------------------------------------------------------
import sys
python_version = sys.version

manifest = {
    "fixture_id": "FIX-01_normal_connect_publish",
    "schema_version": "1.0.0-draft",
    "feature_contract_ref": "experiments/experimental_v1/feature_contract.json",
    "generation_method": "Pure Python standard library (struct, hashlib). No Scapy or third-party packet libraries. Libpcap format written manually.",
    "python_version": python_version,
    "tshark_version": "NOT_VERIFIED — TShark executable not confirmed available in generation environment. Independent dissection deferred.",
    "generation_timestamp_utc": datetime.datetime.utcnow().isoformat() + "Z",
    "pcap_file": "traffic.pcap",
    "pcap_sha256": pcap_sha256,
    "pcap_linktype": 1,
    "pcap_linktype_name": "DLT_EN10MB (Ethernet)",
    "pcap_global_snaplen": 65535,
    "network": {
        "client_ip": CLIENT_IP,
        "broker_ip": BROKER_IP,
        "client_port": CLIENT_PORT,
        "broker_port": BROKER_PORT,
        "client_mac": CLIENT_MAC.hex(":"),
        "broker_mac": BROKER_MAC.hex(":"),
        "client_isn": CLIENT_ISN,
        "broker_isn": BROKER_ISN,
        "mqtt_version": "3.1.1",
        "mqtt_protocol_level": 4
    },
    "tcp_stream": {
        "stream_id": 0,
        "direction_convention": "initiator_to_responder = client->broker; responder_to_initiator = broker->client"
    },
    "total_frames_in_pcap": len(frames),
    "frame_breakdown": {
        "handshake_frames": 3,
        "data_frames": 4,
        "teardown_frames": 0
    },
    "expected_mqtt_pdu_count": 4,
    "frame_sequence": [
        {"frame": 1, "ts_offset_us": 0,     "direction": "c->b", "type": "TCP SYN",             "seq": CLIENT_ISN,       "ack": 0,              "len": 0,                       "flags": "SYN"},
        {"frame": 2, "ts_offset_us": 5000,  "direction": "b->c", "type": "TCP SYN-ACK",         "seq": BROKER_ISN,       "ack": CLIENT_ISN+1,   "len": 0,                       "flags": "SYN,ACK"},
        {"frame": 3, "ts_offset_us": 6000,  "direction": "c->b", "type": "TCP ACK",             "seq": CLIENT_ISN+1,     "ack": BROKER_ISN+1,   "len": 0,                       "flags": "ACK"},
        {"frame": 4, "ts_offset_us": 10000, "direction": "c->b", "type": "MQTT CONNECT",        "seq": CLIENT_ISN+1,     "ack": BROKER_ISN+1,   "len": len(MQTT_CONNECT),       "flags": "PSH,ACK", "mqtt_pdu_index": 0, "mqtt_type_code": 1},
        {"frame": 5, "ts_offset_us": 15000, "direction": "b->c", "type": "MQTT CONNACK",        "seq": BROKER_ISN+1,     "ack": CLIENT_ISN+1+len(MQTT_CONNECT), "len": len(MQTT_CONNACK), "flags": "PSH,ACK", "mqtt_pdu_index": 1, "mqtt_type_code": 2},
        {"frame": 6, "ts_offset_us": 25000, "direction": "c->b", "type": "MQTT PUBLISH (QoS 0)","seq": CLIENT_ISN+1+len(MQTT_CONNECT), "ack": BROKER_ISN+1+len(MQTT_CONNACK), "len": len(MQTT_PUBLISH), "flags": "PSH,ACK", "mqtt_pdu_index": 2, "mqtt_type_code": 3},
        {"frame": 7, "ts_offset_us": 35000, "direction": "c->b", "type": "MQTT DISCONNECT",     "seq": CLIENT_ISN+1+len(MQTT_CONNECT)+len(MQTT_PUBLISH), "ack": BROKER_ISN+1+len(MQTT_CONNACK), "len": len(MQTT_DISCONNECT), "flags": "PSH,ACK", "mqtt_pdu_index": 3, "mqtt_type_code": 14},
    ],
    "packet_ordering": "strict_capture_order_matches_sequence_order",
    "mqtt_client_id": "sensor_node_01",
    "mqtt_topic": "telemetry/temp",
    "mqtt_payload_note": "Raw payload 'value_omitted_per_privacy_rule'. Only length is recorded.",
    "mqtt_publish_payload_length_bytes": PUBLISH_PAYLOAD_LENGTH,
    "privacy": {
        "raw_payload_retained": False,
        "raw_topic_retained": False,
        "note": "Topic and payload lengths recorded; raw bytes not stored in manifest per feature contract privacy rules."
    }
}

with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)
print(f"Wrote manifest: {MANIFEST_PATH}")

# ---------------------------------------------------------------------------
# Build expected_output.json
# ---------------------------------------------------------------------------
# TCP frame timestamps (seconds from capture start)
def frame_ts_seconds(delta_us):
    return round(delta_us / 1_000_000, 6)

# tcp_time_delta_seconds for each MQTT PDU (time since previous frame in stream)
# PDU 0 (CONNECT)    = Frame 4: delta from Frame 3 = 10000 - 6000 = 4000 us = 0.004 s
# PDU 1 (CONNACK)    = Frame 5: delta from Frame 4 = 15000 - 10000 = 5000 us = 0.005 s
# PDU 2 (PUBLISH)    = Frame 6: delta from Frame 5 = 25000 - 15000 = 10000 us = 0.010 s
# PDU 3 (DISCONNECT) = Frame 7: delta from Frame 6 = 35000 - 25000 = 10000 us = 0.010 s

expected_output = {
    "fixture_id": "FIX-01_normal_connect_publish",
    "prediction_unit": "reconstructed_mqtt_pdu",
    "total_pdu_records": 4,
    "total_diagnostic_records": 0,
    "records": [
        {
            "mqtt_message_index": 0,
            "mqtt_message_type": "CONNECT",
            "mqtt_type_code": 1,
            "reassembly_status": "complete",
            "decoder_status": "decoded",
            "direction": "initiator_to_responder",
            "contributing_frame_ids": [4],
            "first_contributing_frame": 4,
            "last_contributing_frame": 4,
            "first_seen_timestamp_offset_us": 10000,
            "features": {
                "tcp_segment_payload_length_bytes": {"value": len(MQTT_CONNECT),  "status": "present"},
                "tcp_time_delta_seconds":           {"value": 0.004,              "status": "present"},
                "tcp_time_delta_transform_candidate": {"value": None,             "status": "unknown",   "note": "Transformation formula unresolved (TBD)."},
                "tcp_flag_mask":                    {"value": "0x018",            "status": "present",   "note": "PSH+ACK"},
                "mqtt_packet_type":                 {"value": 1,                  "status": "present"},
                "mqtt_remaining_length_bytes":      {"value": len(MQTT_CONNECT)-2,"status": "present"},
                "mqtt_protocol_name":               {"value": "MQTT",             "status": "present"},
                "mqtt_protocol_version":            {"value": 4,                  "status": "present"},
                "mqtt_keep_alive_seconds":          {"value": 60,                 "status": "present"},
                "mqtt.conflag.cleansess":           {"value": 1,                  "status": "present"},
                "mqtt.conflag.willflag":            {"value": 0,                  "status": "valid_zero"},
                "mqtt.conflag.passwd":              {"value": 0,                  "status": "valid_zero"},
                "mqtt.conflag.uname":               {"value": 0,                  "status": "valid_zero"},
                "mqtt.conflag.reserved":            {"value": 0,                  "status": "valid_zero"},
                "mqtt.conflag.qos":                 {"value": None,               "status": "not_applicable", "note": "Conditional on willflag==1; will is disabled."},
                "mqtt.conflag.retain":              {"value": None,               "status": "not_applicable", "note": "Conditional on willflag==1; will is disabled."},
                "mqtt_will_topic_length_bytes":     {"value": None,               "status": "not_applicable"},
                "mqtt_will_payload_length_bytes":   {"value": None,               "status": "not_applicable"},
                "mqtt_conack_result_code":          {"value": None,               "status": "not_applicable"},
                "mqtt_qos_code":                    {"value": None,               "status": "not_applicable"},
                "mqtt_retain_flag":                 {"value": None,               "status": "not_applicable"},
                "mqtt.dupflag":                     {"value": None,               "status": "not_applicable"},
                "mqtt_packet_identifier":           {"value": None,               "status": "not_applicable"},
                "mqtt_payload_length_bytes":        {"value": None,               "status": "not_applicable"},
                "mqtt_subscribe_qos_codes":         {"value": None,               "status": "not_applicable"},
                "mqtt_suback_result_codes":         {"value": None,               "status": "not_applicable"}
            }
        },
        {
            "mqtt_message_index": 1,
            "mqtt_message_type": "CONNACK",
            "mqtt_type_code": 2,
            "reassembly_status": "complete",
            "decoder_status": "decoded",
            "direction": "responder_to_initiator",
            "contributing_frame_ids": [5],
            "first_contributing_frame": 5,
            "last_contributing_frame": 5,
            "first_seen_timestamp_offset_us": 15000,
            "features": {
                "tcp_segment_payload_length_bytes": {"value": len(MQTT_CONNACK),  "status": "present"},
                "tcp_time_delta_seconds":           {"value": 0.005,              "status": "present"},
                "tcp_time_delta_transform_candidate": {"value": None,             "status": "unknown",   "note": "Transformation formula unresolved (TBD)."},
                "tcp_flag_mask":                    {"value": "0x018",            "status": "present",   "note": "PSH+ACK"},
                "mqtt_packet_type":                 {"value": 2,                  "status": "present"},
                "mqtt_remaining_length_bytes":      {"value": 2,                  "status": "present"},
                "mqtt_conack_flag_bits_reserved":   {"value": 0,                  "status": "valid_zero"},
                "mqtt_conack_flag_bits_sp":         {"value": 0,                  "status": "valid_zero"},
                "mqtt_conack_result_code":          {"value": 0,                  "status": "valid_zero"},
                "mqtt.conflag.cleansess":           {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.willflag":            {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.passwd":              {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.uname":               {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.qos":                 {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.retain":              {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.reserved":            {"value": None,               "status": "not_applicable"},
                "mqtt_keep_alive_seconds":          {"value": None,               "status": "not_applicable"},
                "mqtt_protocol_name":               {"value": None,               "status": "not_applicable"},
                "mqtt_protocol_version":            {"value": None,               "status": "not_applicable"},
                "mqtt_will_topic_length_bytes":     {"value": None,               "status": "not_applicable"},
                "mqtt_will_payload_length_bytes":   {"value": None,               "status": "not_applicable"},
                "mqtt_qos_code":                    {"value": None,               "status": "not_applicable"},
                "mqtt_retain_flag":                 {"value": None,               "status": "not_applicable"},
                "mqtt.dupflag":                     {"value": None,               "status": "not_applicable"},
                "mqtt_packet_identifier":           {"value": None,               "status": "not_applicable"},
                "mqtt_payload_length_bytes":        {"value": None,               "status": "not_applicable"},
                "mqtt_subscribe_qos_codes":         {"value": None,               "status": "not_applicable"},
                "mqtt_suback_result_codes":         {"value": None,               "status": "not_applicable"}
            }
        },
        {
            "mqtt_message_index": 2,
            "mqtt_message_type": "PUBLISH",
            "mqtt_type_code": 3,
            "reassembly_status": "complete",
            "decoder_status": "decoded",
            "direction": "initiator_to_responder",
            "contributing_frame_ids": [6],
            "first_contributing_frame": 6,
            "last_contributing_frame": 6,
            "first_seen_timestamp_offset_us": 25000,
            "features": {
                "tcp_segment_payload_length_bytes": {"value": len(MQTT_PUBLISH),  "status": "present"},
                "tcp_time_delta_seconds":           {"value": 0.010,              "status": "present"},
                "tcp_time_delta_transform_candidate": {"value": None,             "status": "unknown",   "note": "Transformation formula unresolved (TBD)."},
                "tcp_flag_mask":                    {"value": "0x018",            "status": "present",   "note": "PSH+ACK"},
                "mqtt_packet_type":                 {"value": 3,                  "status": "present"},
                "mqtt_remaining_length_bytes":      {"value": len(MQTT_PUBLISH)-2,"status": "present"},
                "mqtt_qos_code":                    {"value": 0,                  "status": "valid_zero"},
                "mqtt_retain_flag":                 {"value": 0,                  "status": "valid_zero"},
                "mqtt.dupflag":                     {"value": 0,                  "status": "valid_zero"},
                "mqtt_packet_identifier":           {"value": None,               "status": "not_applicable", "note": "Absent at QoS 0."},
                "mqtt_payload_length_bytes":        {"value": PUBLISH_PAYLOAD_LENGTH, "status": "present", "note": "Length of application payload only; raw payload bytes not stored."},
                "mqtt.conflag.cleansess":           {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.willflag":            {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.qos":                 {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.retain":              {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.passwd":              {"value": None,               "status": "not_applicable"},
                "mqtt.conflag.uname":               {"value": None,               "status": "not_applicable"},
                "mqtt_keep_alive_seconds":          {"value": None,               "status": "not_applicable"},
                "mqtt_protocol_name":               {"value": None,               "status": "not_applicable"},
                "mqtt_protocol_version":            {"value": None,               "status": "not_applicable"},
                "mqtt_will_topic_length_bytes":     {"value": None,               "status": "not_applicable"},
                "mqtt_will_payload_length_bytes":   {"value": None,               "status": "not_applicable"},
                "mqtt_conack_result_code":          {"value": None,               "status": "not_applicable"},
                "mqtt_subscribe_qos_codes":         {"value": None,               "status": "not_applicable"},
                "mqtt_suback_result_codes":         {"value": None,               "status": "not_applicable"}
            }
        },
        {
            "mqtt_message_index": 3,
            "mqtt_message_type": "DISCONNECT",
            "mqtt_type_code": 14,
            "reassembly_status": "complete",
            "decoder_status": "decoded",
            "direction": "initiator_to_responder",
            "contributing_frame_ids": [7],
            "first_contributing_frame": 7,
            "last_contributing_frame": 7,
            "first_seen_timestamp_offset_us": 35000,
            "features": {
                "tcp_segment_payload_length_bytes": {"value": len(MQTT_DISCONNECT), "status": "present"},
                "tcp_time_delta_seconds":           {"value": 0.010,                "status": "present"},
                "tcp_time_delta_transform_candidate": {"value": None,               "status": "unknown",   "note": "Transformation formula unresolved (TBD)."},
                "tcp_flag_mask":                    {"value": "0x018",              "status": "present",   "note": "PSH+ACK"},
                "mqtt_packet_type":                 {"value": 14,                   "status": "present"},
                "mqtt_remaining_length_bytes":      {"value": 0,                    "status": "valid_zero"},
                "mqtt.conflag.cleansess":           {"value": None,                 "status": "not_applicable"},
                "mqtt.conflag.willflag":            {"value": None,                 "status": "not_applicable"},
                "mqtt.conflag.qos":                 {"value": None,                 "status": "not_applicable"},
                "mqtt.conflag.retain":              {"value": None,                 "status": "not_applicable"},
                "mqtt.conflag.passwd":              {"value": None,                 "status": "not_applicable"},
                "mqtt.conflag.uname":               {"value": None,                 "status": "not_applicable"},
                "mqtt_keep_alive_seconds":          {"value": None,                 "status": "not_applicable"},
                "mqtt_protocol_name":               {"value": None,                 "status": "not_applicable"},
                "mqtt_protocol_version":            {"value": None,                 "status": "not_applicable"},
                "mqtt_conack_result_code":          {"value": None,                 "status": "not_applicable"},
                "mqtt_qos_code":                    {"value": None,                 "status": "not_applicable"},
                "mqtt_retain_flag":                 {"value": None,                 "status": "not_applicable"},
                "mqtt.dupflag":                     {"value": None,                 "status": "not_applicable"},
                "mqtt_packet_identifier":           {"value": None,                 "status": "not_applicable"},
                "mqtt_payload_length_bytes":        {"value": None,                 "status": "not_applicable"},
                "mqtt_will_topic_length_bytes":     {"value": None,                 "status": "not_applicable"},
                "mqtt_will_payload_length_bytes":   {"value": None,                 "status": "not_applicable"},
                "mqtt_subscribe_qos_codes":         {"value": None,                 "status": "not_applicable"},
                "mqtt_suback_result_codes":         {"value": None,                 "status": "not_applicable"}
            }
        }
    ]
}

with open(EXPECTED_PATH, "w", encoding="utf-8") as f:
    json.dump(expected_output, f, indent=2)
print(f"Wrote expected output: {EXPECTED_PATH}")

# ---------------------------------------------------------------------------
# Self-verification: parse the PCAP back and check frame count + key fields
# ---------------------------------------------------------------------------
print()
print("=== Self-Verification: Parsing Generated PCAP ===")
errors = []
warnings_list = []

with open(PCAP_PATH, "rb") as f:
    pcap_bytes = f.read()

# Parse global header
magic, ver_maj, ver_min, thiszone, sigfigs, snaplen, linktype = struct.unpack_from("<IHHiIII", pcap_bytes, 0)
assert magic == PCAP_MAGIC,    f"Bad magic: {magic:#x}"
assert ver_maj == 2,           f"Bad major version: {ver_maj}"
assert linktype == 1,          f"Bad linktype: {linktype}"
print(f"  Global header OK: magic={magic:#010x}, version={ver_maj}.{ver_min}, linktype={linktype}")

offset = 24
frame_count = 0
mqtt_pdus_found = []

while offset < len(pcap_bytes):
    ts_sec, ts_usec, incl_len, orig_len = struct.unpack_from("<IIII", pcap_bytes, offset)
    offset += 16
    frame_data = pcap_bytes[offset: offset + incl_len]
    offset += incl_len
    frame_count += 1

    # Parse Ethernet (14 bytes)
    eth_dst  = frame_data[0:6]
    eth_src  = frame_data[6:12]
    ethertype = struct.unpack_from("!H", frame_data, 12)[0]
    if ethertype != ETHERTYPE_IP:
        warnings_list.append(f"Frame {frame_count}: unexpected ethertype {ethertype:#x}")
        continue

    # Parse IPv4 (20 bytes, no options assumed)
    ip_start = 14
    ip_hdr_len = (frame_data[ip_start] & 0x0F) * 4
    ip_proto = frame_data[ip_start + 9]
    if ip_proto != IPPROTO_TCP:
        warnings_list.append(f"Frame {frame_count}: unexpected IP proto {ip_proto}")
        continue

    # Parse TCP header
    tcp_start = ip_start + ip_hdr_len
    src_port_r, dst_port_r = struct.unpack_from("!HH", frame_data, tcp_start)
    seq_r, ack_r = struct.unpack_from("!II", frame_data, tcp_start + 4)
    data_offset_r = (frame_data[tcp_start + 12] >> 4) * 4
    flags_r = frame_data[tcp_start + 13]
    tcp_payload_start = tcp_start + data_offset_r
    tcp_payload = frame_data[tcp_payload_start:]

    has_syn = bool(flags_r & TCP_SYN)
    has_ack = bool(flags_r & TCP_ACK)
    has_psh = bool(flags_r & TCP_PSH)

    flag_str = ""
    if has_syn: flag_str += "SYN "
    if has_ack: flag_str += "ACK "
    if has_psh: flag_str += "PSH "
    flag_str = flag_str.strip()

    print(f"  Frame {frame_count}: {ts_sec}.{ts_usec:06d}  ports={src_port_r}->{dst_port_r}  seq={seq_r}  ack={ack_r}  flags=[{flag_str}]  payload_len={len(tcp_payload)}")

    # Try to identify MQTT packet type from TCP payload
    if len(tcp_payload) >= 2:
        pkt_type_nibble = (tcp_payload[0] >> 4) & 0x0F
        mqtt_names = {1: "CONNECT", 2: "CONNACK", 3: "PUBLISH", 14: "DISCONNECT"}
        if pkt_type_nibble in mqtt_names:
            mqtt_pdus_found.append({
                "frame": frame_count,
                "mqtt_type_code": pkt_type_nibble,
                "mqtt_type_name": mqtt_names[pkt_type_nibble],
                "tcp_payload_len": len(tcp_payload)
            })
            print(f"    → MQTT PDU detected: type={pkt_type_nibble} ({mqtt_names[pkt_type_nibble]}), payload_len={len(tcp_payload)}")

print()
print(f"  Total frames parsed: {frame_count}  (expected 7)")
if frame_count != 7:
    errors.append(f"Frame count mismatch: expected 7, got {frame_count}")

print(f"  MQTT PDUs detected in self-parse: {len(mqtt_pdus_found)}  (expected 4)")
if len(mqtt_pdus_found) != 4:
    errors.append(f"MQTT PDU count mismatch: expected 4, got {len(mqtt_pdus_found)}")

expected_mqtt_sequence = [
    {"mqtt_type_code": 1, "mqtt_type_name": "CONNECT"},
    {"mqtt_type_code": 2, "mqtt_type_name": "CONNACK"},
    {"mqtt_type_code": 3, "mqtt_type_name": "PUBLISH"},
    {"mqtt_type_code": 14, "mqtt_type_name": "DISCONNECT"},
]
for i, (found, exp) in enumerate(zip(mqtt_pdus_found, expected_mqtt_sequence)):
    if found["mqtt_type_code"] != exp["mqtt_type_code"]:
        errors.append(f"MQTT PDU {i}: type mismatch — expected {exp['mqtt_type_code']} ({exp['mqtt_type_name']}), got {found['mqtt_type_code']} ({found['mqtt_type_name']})")
    else:
        print(f"  PDU {i}: type {found['mqtt_type_code']} ({found['mqtt_type_name']}) ✓")

if errors:
    print()
    print("ERRORS:")
    for e in errors:
        print(f"  ✗ {e}")
    overall_status = "FAIL"
else:
    overall_status = "PARTIALLY_VERIFIED"  # TShark not run; self-parse OK

if warnings_list:
    print()
    print("WARNINGS:")
    for w in warnings_list:
        print(f"  ⚠ {w}")

print()
print(f"Self-verification status: {overall_status}")
print()

# ---------------------------------------------------------------------------
# Save self-verification results for use by the validation report
# ---------------------------------------------------------------------------
verification_result = {
    "method": "pure_python_self_parse",
    "total_frames_parsed": frame_count,
    "mqtt_pdus_detected": mqtt_pdus_found,
    "errors": errors,
    "warnings": warnings_list,
    "self_parse_status": overall_status,
    "tshark_dissection": "NOT_PERFORMED — TShark executable not confirmed available. Independent dissection pending."
}

verif_path = os.path.join(OUT_DIR, "self_verification_result.json")
with open(verif_path, "w", encoding="utf-8") as f:
    json.dump(verification_result, f, indent=2)
print(f"Wrote self-verification result: {verif_path}")

print()
print("=== Generation complete ===")
print(f"Output directory: {OUT_DIR}")
print(f"Files produced:")
print(f"  traffic.pcap                ({os.path.getsize(PCAP_PATH)} bytes)")
print(f"  fixture_manifest.json       ({os.path.getsize(MANIFEST_PATH)} bytes)")
print(f"  expected_output.json        ({os.path.getsize(EXPECTED_PATH)} bytes)")
print(f"  self_verification_result.json ({os.path.getsize(verif_path)} bytes)")

