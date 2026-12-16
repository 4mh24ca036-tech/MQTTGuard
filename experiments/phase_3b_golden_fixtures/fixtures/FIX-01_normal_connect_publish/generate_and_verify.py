"""
FIX-01 Golden PCAP Generator (canonical) — MQTTGuard Phase 3B Step 2.

Deterministic, dependency-free Libpcap synthesis using only the Python 3
standard library (struct, hashlib, json). Scapy was empirically verified as
NOT installed in this environment; the design document (section 6.2)
authorizes this pure-Python fallback.

All packet bytes, timestamps, addresses, ports, and TCP sequence numbers are
fixed constants: repeated runs produce a byte-identical traffic.pcap.
Independent TShark dissection is performed separately by verify_with_tshark.py.

The superseded earlier draft generate_fix01.py is retained for reference only;
this script is the canonical generator for FIX-01.
"""

import hashlib
import os
import struct
import json
import shutil
import subprocess
import sys

# ---------------------------------------------------------------------------
# This script produces the same PCAP as generate_fix01.py but is designed
# to be run as a one-shot bootstrap from any Python 3 environment (no deps).
# It writes ALL fixture files to its own directory.
# ---------------------------------------------------------------------------

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def detect_tshark():
    """Empirically locate TShark; never assume availability from documentation."""
    exe = shutil.which("tshark")
    if exe is None:
        candidate = r"C:\Program Files\Wireshark\tshark.exe"
        if os.path.isfile(candidate):
            exe = candidate
    if exe is None:
        return {"available": False, "executable": None, "version": None}
    try:
        proc = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30)
        first_line = proc.stdout.splitlines()[0] if proc.stdout else ""
        return {
            "available": proc.returncode == 0,
            "executable": exe,
            "version": first_line.strip() or None,
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "executable": exe, "version": None, "error": str(exc)}


# ===========================================================================
# 1. HELPER FUNCTIONS
# ===========================================================================

def encode_varint(value: int) -> bytes:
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

def utf8_field(s: str) -> bytes:
    enc = s.encode("utf-8")
    return struct.pack("!H", len(enc)) + enc

def internet_checksum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\x00"
    s = 0
    for i in range(0, len(data), 2):
        s += (data[i] << 8) + data[i+1]
    s = (s >> 16) + (s & 0xFFFF)
    s += s >> 16
    return (~s) & 0xFFFF

def ip_header(src_ip: str, dst_ip: str, payload_len: int, ip_id: int = 0x1234) -> bytes:
    total_len = 20 + payload_len
    src = bytes(int(x) for x in src_ip.split("."))
    dst = bytes(int(x) for x in dst_ip.split("."))
    h = struct.pack("!BBHHHBBH4s4s",
        0x45, 0, total_len, ip_id, 0x4000, 64, 6, 0, src, dst)
    csum = internet_checksum(h)
    return h[:10] + struct.pack("!H", csum) + h[12:]

def tcp_segment(src_p, dst_p, seq, ack_num, flags, src_ip, dst_ip, data=b"", win=65535):
    hdr = struct.pack("!HHIIBBHHH",
        src_p, dst_p, seq, ack_num, 0x50, flags, win, 0, 0)
    seg = hdr + data
    src = bytes(int(x) for x in src_ip.split("."))
    dst = bytes(int(x) for x in dst_ip.split("."))
    pseudo = src + dst + bytes([0, 6]) + struct.pack("!H", len(seg))
    csum = internet_checksum(pseudo + seg)
    return seg[:16] + struct.pack("!H", csum) + seg[18:]

def ethernet(dst_mac, src_mac, ip_data):
    return dst_mac + src_mac + struct.pack("!H", 0x0800) + ip_data

def frame(src_ip, dst_ip, src_mac, dst_mac, sp, dp, seq, ack, flags, data=b""):
    t = tcp_segment(sp, dp, seq, ack, flags, src_ip, dst_ip, data)
    i = ip_header(src_ip, dst_ip, len(t))
    return ethernet(dst_mac, src_mac, i + t)

def pcap_record(ts_sec, ts_usec, fdata):
    n = len(fdata)
    return struct.pack("<IIII", ts_sec, ts_usec, n, n) + fdata

# ===========================================================================
# 2. CONSTANTS
# ===========================================================================

C_IP  = "192.168.1.100"
B_IP  = "192.168.1.1"
C_MAC = b"\x00\x11\x22\x33\x44\x55"
B_MAC = b"\xAA\xBB\xCC\xDD\xEE\xFF"
C_PORT = 54321
B_PORT = 1883

SYN     = 0x02
SYN_ACK = 0x12
ACK     = 0x10
PSH_ACK = 0x18

C_ISN = 1000
B_ISN = 5000

TS = 1700000000   # Base timestamp (seconds)

# ===========================================================================
# 3. MQTT PACKETS
# ===========================================================================

# -- CONNECT (28 bytes) --
# Fixed:   10 1A
# VarHdr:  00 04 4D 51 54 54  04  02  00 3C
# Payload: 00 0E 73 65 6E 73 6F 72 5F 6E 6F 64 65 5F 30 31
_connect_varhdr  = utf8_field("MQTT") + bytes([4, 0x02]) + struct.pack("!H", 60)
_connect_payload = utf8_field("sensor_node_01")
_connect_rem     = len(_connect_varhdr) + len(_connect_payload)   # = 10 + 16 = 26
MQTT_CONNECT = bytes([0x10]) + encode_varint(_connect_rem) + _connect_varhdr + _connect_payload
assert len(MQTT_CONNECT) == 28, f"CONNECT size error: {len(MQTT_CONNECT)}"

# -- CONNACK (4 bytes) --
# Fixed: 20 02  VarHdr: 00 00
MQTT_CONNACK = bytes([0x20, 0x02, 0x00, 0x00])
assert len(MQTT_CONNACK) == 4

# -- PUBLISH QoS 0 (22 bytes) --
# Fixed: 30 14
# VarHdr topic: 00 0E + "telemetry/temp" (14 bytes)
# Payload: "24.8" (4 bytes)
_pub_topic   = utf8_field("telemetry/temp")   # 2 + 14 = 16
_pub_payload = b"24.8"                         # 4 bytes (retained in pcap for wire accuracy)
_pub_rem     = len(_pub_topic) + len(_pub_payload)   # 20
MQTT_PUBLISH = bytes([0x30]) + encode_varint(_pub_rem) + _pub_topic + _pub_payload
assert len(MQTT_PUBLISH) == 22, f"PUBLISH size error: {len(MQTT_PUBLISH)}"

# -- DISCONNECT (2 bytes) --
MQTT_DISCONNECT = bytes([0xE0, 0x00])

# ===========================================================================
# 4. BUILD FRAMES
# ===========================================================================

frames_data = []
timestamps  = [
    (TS, 0),        # Frame 1
    (TS, 5000),     # Frame 2
    (TS, 6000),     # Frame 3
    (TS, 10000),    # Frame 4
    (TS, 15000),    # Frame 5
    (TS, 25000),    # Frame 6
    (TS, 35000),    # Frame 7
]

# Frame 1: SYN  client→broker
frames_data.append(frame(C_IP, B_IP, C_MAC, B_MAC, C_PORT, B_PORT, C_ISN, 0, SYN))

# Frame 2: SYN-ACK  broker→client
frames_data.append(frame(B_IP, C_IP, B_MAC, C_MAC, B_PORT, C_PORT, B_ISN, C_ISN+1, SYN_ACK))

# Frame 3: ACK  client→broker
frames_data.append(frame(C_IP, B_IP, C_MAC, B_MAC, C_PORT, B_PORT, C_ISN+1, B_ISN+1, ACK))

# Frame 4: CONNECT  client→broker
seq4 = C_ISN + 1
frames_data.append(frame(C_IP, B_IP, C_MAC, B_MAC, C_PORT, B_PORT, seq4, B_ISN+1, PSH_ACK, MQTT_CONNECT))
seq4_next = seq4 + len(MQTT_CONNECT)   # 1029

# Frame 5: CONNACK  broker→client
seq5 = B_ISN + 1
frames_data.append(frame(B_IP, C_IP, B_MAC, C_MAC, B_PORT, C_PORT, seq5, seq4_next, PSH_ACK, MQTT_CONNACK))
seq5_next = seq5 + len(MQTT_CONNACK)   # 5005

# Frame 6: PUBLISH  client→broker
seq6 = seq4_next   # 1029
frames_data.append(frame(C_IP, B_IP, C_MAC, B_MAC, C_PORT, B_PORT, seq6, seq5_next, PSH_ACK, MQTT_PUBLISH))
seq6_next = seq6 + len(MQTT_PUBLISH)   # 1051

# Frame 7: DISCONNECT  client→broker
seq7 = seq6_next   # 1051
frames_data.append(frame(C_IP, B_IP, C_MAC, B_MAC, C_PORT, B_PORT, seq7, seq5_next, PSH_ACK, MQTT_DISCONNECT))
seq7_next = seq7 + len(MQTT_DISCONNECT)   # 1053

print("Sequence layout:")
print(f"  F4 CONNECT:    seq={seq4}  len={len(MQTT_CONNECT)}  next={seq4_next}")
print(f"  F5 CONNACK:    seq={seq5}  len={len(MQTT_CONNACK)}  next={seq5_next}")
print(f"  F6 PUBLISH:    seq={seq6}  len={len(MQTT_PUBLISH)}  next={seq6_next}")
print(f"  F7 DISCONNECT: seq={seq7}  len={len(MQTT_DISCONNECT)}  next={seq7_next}")
print(f"  Final cumulative ACK should equal: {seq7_next}")

# ===========================================================================
# 5. WRITE PCAP
# ===========================================================================

PCAP_GLOBAL = struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)

pcap_path = os.path.join(OUT_DIR, "traffic.pcap")
with open(pcap_path, "wb") as f:
    f.write(PCAP_GLOBAL)
    for i, (fd, (ts_s, ts_us)) in enumerate(zip(frames_data, timestamps)):
        f.write(pcap_record(ts_s, ts_us, fd))

with open(pcap_path, "rb") as f:
    raw = f.read()

sha256 = hashlib.sha256(raw).hexdigest()
print(f"\nPCAP written: {pcap_path}")
print(f"PCAP size:    {len(raw)} bytes")
print(f"SHA-256:      {sha256}")

# ===========================================================================
# 6. SELF-VERIFY: re-parse the PCAP
# ===========================================================================
print("\n=== Self-Verification ===")
errors = []
offset = 24   # skip global header
frame_no = 0
mqtt_found = []

MQTT_TYPE_NAMES = {1:"CONNECT", 2:"CONNACK", 3:"PUBLISH", 14:"DISCONNECT"}

while offset < len(raw):
    ts_s2, ts_us2, incl, orig = struct.unpack_from("<IIII", raw, offset)
    offset += 16
    fd = raw[offset: offset+incl]
    offset += incl
    frame_no += 1

    # Ethernet (14) → IP (20) → TCP (20) → payload
    ethertype = struct.unpack_from("!H", fd, 12)[0]
    if ethertype != 0x0800:
        continue
    ip_start  = 14
    ihl       = (fd[ip_start] & 0x0F) * 4
    proto     = fd[ip_start + 9]
    if proto != 6:
        continue
    tcp_start = ip_start + ihl
    doff      = (fd[tcp_start + 12] >> 4) * 4
    flags_v   = fd[tcp_start + 13]
    seq_v     = struct.unpack_from("!I", fd, tcp_start + 4)[0]
    ack_v     = struct.unpack_from("!I", fd, tcp_start + 8)[0]
    sp        = struct.unpack_from("!H", fd, tcp_start)[0]
    dp        = struct.unpack_from("!H", fd, tcp_start+2)[0]
    app       = fd[tcp_start + doff:]

    flag_names = []
    if flags_v & 0x02: flag_names.append("SYN")
    if flags_v & 0x10: flag_names.append("ACK")
    if flags_v & 0x08: flag_names.append("PSH")

    print(f"  F{frame_no}: ts={ts_s2}.{ts_us2:06d}  {sp}->{dp}  seq={seq_v}  ack={ack_v}  [{','.join(flag_names)}]  app_len={len(app)}")

    if len(app) >= 2:
        pkt_type = (app[0] >> 4) & 0x0F
        if pkt_type in MQTT_TYPE_NAMES:
            mqtt_found.append({"frame": frame_no, "type_code": pkt_type, "type_name": MQTT_TYPE_NAMES[pkt_type], "app_len": len(app)})
            print(f"       -> MQTT {pkt_type} ({MQTT_TYPE_NAMES[pkt_type]})  app_len={len(app)}")

print(f"\nFrames parsed:      {frame_no}  (expected 7)")
print(f"MQTT PDUs detected: {len(mqtt_found)}  (expected 4)")

exp_seq = [(1,"CONNECT"),(2,"CONNACK"),(3,"PUBLISH"),(14,"DISCONNECT")]
for i, (found, (ec, en)) in enumerate(zip(mqtt_found, exp_seq)):
    if found["type_code"] == ec:
        print(f"  PDU {i}: {ec} ({en}) [OK]")
    else:
        err = f"PDU {i}: expected {ec} ({en}), got {found['type_code']} ({found['type_name']})"
        errors.append(err)
        print(f"  PDU {i}: [FAIL] {err}")

if frame_no != 7:
    errors.append(f"Frame count: expected 7, got {frame_no}")
if len(mqtt_found) != 4:
    errors.append(f"MQTT PDU count: expected 4, got {len(mqtt_found)}")

if errors:
    print(f"\n[FAIL] ERRORS: {errors}")
    status = "FAIL"
else:
    print("\n[OK] Self-parse: all checks passed.")
    status = "SELF_PARSE_PASS"

print(f"Self-parse status: {status} (independent TShark dissection is performed by verify_with_tshark.py)")

# ===========================================================================
# 7. Write fixture_manifest.json
# ===========================================================================
tshark_info = detect_tshark()

manifest = {
    "fixture_id": "FIX-01_normal_connect_publish",
    "schema_version": "1.0.0-draft",
    "feature_contract_ref": "experiments/experimental_v1/feature_contract.json",
    "design_doc_ref": "experiments/phase_3b_golden_fixtures/GOLDEN_PCAP_FIXTURE_DESIGN.md",
    "generation_method": "Pure Python 3 standard library (struct, hashlib, json). No Scapy or third-party packet libraries. Libpcap v2.4 format written manually. Scapy empirically verified as not installed; design section 6.2 fallback applied.",
    "generator_script": "generate_and_verify.py",
    "python_version": sys.version,
    "python_executable": sys.executable,
    "tshark": tshark_info,
    "determinism": "All packet bytes, timestamps, addresses, ports, and TCP sequence numbers are fixed constants. No wall-clock values are embedded; repeated runs produce byte-identical traffic.pcap and manifest content.",
    "pcap_file": "traffic.pcap",
    "pcap_sha256": sha256,
    "pcap_size_bytes": len(raw),
    "pcap_linktype": 1,
    "pcap_linktype_name": "DLT_EN10MB (Ethernet II)",
    "pcap_global_snaplen": 65535,
    "pcap_magic": "0xa1b2c3d4 (little-endian timestamps)",
    "network": {
        "client_ip": C_IP,
        "broker_ip": B_IP,
        "client_port": C_PORT,
        "broker_port": B_PORT,
        "client_mac": "00:11:22:33:44:55",
        "broker_mac": "aa:bb:cc:dd:ee:ff",
        "client_isn": C_ISN,
        "broker_isn": B_ISN,
        "mqtt_version": "3.1.1",
        "mqtt_protocol_level_byte": 4
    },
    "tcp_stream": {
        "stream_id": 0,
        "direction_convention": "initiator_to_responder = client->broker  |  responder_to_initiator = broker->client"
    },
    "total_frames_in_pcap": 7,
    "frame_breakdown": {
        "handshake_frames": 3,
        "data_frames": 4,
        "teardown_frames": 0,
        "note": "No FIN/RST teardown frames generated; not required for golden MQTT PDU extraction testing."
    },
    "expected_mqtt_pdu_count": 4,
    "expected_diagnostic_records": 0,
    "frame_sequence": [
        {"frame_number": 1, "ts_offset_us": 0,     "direction": "c->b", "role": "TCP SYN",             "seq": C_ISN,   "ack": 0,         "data_len": 0,  "flags": "SYN"},
        {"frame_number": 2, "ts_offset_us": 5000,  "direction": "b->c", "role": "TCP SYN-ACK",         "seq": B_ISN,   "ack": C_ISN+1,   "data_len": 0,  "flags": "SYN,ACK"},
        {"frame_number": 3, "ts_offset_us": 6000,  "direction": "c->b", "role": "TCP ACK",             "seq": C_ISN+1, "ack": B_ISN+1,   "data_len": 0,  "flags": "ACK"},
        {"frame_number": 4, "ts_offset_us": 10000, "direction": "c->b", "role": "MQTT CONNECT",        "seq": C_ISN+1, "ack": B_ISN+1,   "data_len": len(MQTT_CONNECT),    "flags": "PSH,ACK", "mqtt_pdu_index": 0, "mqtt_type_code": 1,  "seq_inclusive_end": C_ISN+len(MQTT_CONNECT)},
        {"frame_number": 5, "ts_offset_us": 15000, "direction": "b->c", "role": "MQTT CONNACK",        "seq": B_ISN+1, "ack": C_ISN+1+len(MQTT_CONNECT), "data_len": len(MQTT_CONNACK), "flags": "PSH,ACK", "mqtt_pdu_index": 1, "mqtt_type_code": 2, "seq_inclusive_end": B_ISN+len(MQTT_CONNACK)},
        {"frame_number": 6, "ts_offset_us": 25000, "direction": "c->b", "role": "MQTT PUBLISH QoS0",   "seq": C_ISN+1+len(MQTT_CONNECT), "ack": B_ISN+1+len(MQTT_CONNACK), "data_len": len(MQTT_PUBLISH), "flags": "PSH,ACK", "mqtt_pdu_index": 2, "mqtt_type_code": 3, "seq_inclusive_end": C_ISN+len(MQTT_CONNECT)+len(MQTT_PUBLISH)},
        {"frame_number": 7, "ts_offset_us": 35000, "direction": "c->b", "role": "MQTT DISCONNECT",     "seq": C_ISN+1+len(MQTT_CONNECT)+len(MQTT_PUBLISH), "ack": B_ISN+1+len(MQTT_CONNACK), "data_len": len(MQTT_DISCONNECT), "flags": "PSH,ACK", "mqtt_pdu_index": 3, "mqtt_type_code": 14, "seq_inclusive_end": C_ISN+len(MQTT_CONNECT)+len(MQTT_PUBLISH)+len(MQTT_DISCONNECT)},
    ],
    "packet_ordering": "strict_capture_order_matches_sequence_order_no_gaps_no_retransmissions",
    "mqtt_client_id_length_bytes": 14,
    "mqtt_publish_topic_length_bytes": 14,
    "mqtt_publish_payload_length_bytes": 4,
    "content_spec_note": "Exact synthetic client ID, topic, and payload literals are defined in the design document (FIX-01 section) and in this generator's constants. They are intentionally not duplicated in this manifest; only byte lengths are recorded.",
    "design_doc_note": "Design document FIX-01 specified CONNECT Len=30 (Seq 1001..1030). Actual computed CONNECT length is 28 bytes (client_id='sensor_node_01', 14 chars). Sequence layout corrected: Frame 4 Seq=1001..1028, Frame 6 Seq=1029..1050, Frame 7 Seq=1051..1052. This correction is documented in the validation report.",
    "privacy": {
        "raw_payload_retained_in_pcap": True,
        "raw_payload_retained_in_manifest": False,
        "raw_payload_retained_in_expected_output": False,
        "raw_topic_retained_in_manifest": False,
        "note": "The PCAP necessarily contains wire-accurate synthetic application bytes for valid MQTT framing. Manifest and expected_output.json record lengths and flag values only, never raw payload or topic content."
    },
    "self_verification": {
        "frames_parsed": frame_no,
        "mqtt_pdus_detected": mqtt_found,
        "errors": errors,
        "self_parse_status": status,
        "note": "Generator-side self-parse only. Independent TShark dissection results are recorded in tshark_validation_result.json and FIX-01_VALIDATION_REPORT.md."
    }
}

manifest_path = os.path.join(OUT_DIR, "fixture_manifest.json")
with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)
print(f"\nManifest written: {manifest_path}")

# ===========================================================================
# 8. Write expected_output.json
# ===========================================================================
expected = {
    "fixture_id": "FIX-01_normal_connect_publish",
    "prediction_unit": "reconstructed_mqtt_pdu",
    "feature_contract_schema_id": "mqttguard_experimental_v1",
    "feature_contract_schema_version": "1.0.0-draft",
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
                "tcp_segment_payload_length_bytes":    {"value": 28,   "status": "present"},
                "tcp_time_delta_seconds":              {"value": 0.004, "status": "present", "note": "Delta from Frame 3 (t=6000us) to Frame 4 (t=10000us) = 4000us = 0.004s"},
                "tcp_time_delta_transform_candidate":  {"value": None,  "status": "unknown",  "note": "Transformation formula unresolved (TBD); not evaluated."},
                "tcp_flag_mask":                       {"value": "0x018","status": "present", "note": "PSH=0x008 + ACK=0x010 = 0x018"},
                "mqtt_packet_type":                    {"value": 1,     "status": "present"},
                "mqtt_remaining_length_bytes":         {"value": 26,    "status": "present"},
                "mqtt_protocol_name":                  {"value": "MQTT","status": "present"},
                "mqtt_protocol_version":               {"value": 4,     "status": "present"},
                "mqtt_keep_alive_seconds":             {"value": 60,    "status": "present"},
                "mqtt.conflag.cleansess":              {"value": 1,     "status": "present"},
                "mqtt.conflag.willflag":               {"value": 0,     "status": "valid_zero"},
                "mqtt.conflag.passwd":                 {"value": 0,     "status": "valid_zero"},
                "mqtt.conflag.uname":                  {"value": 0,     "status": "valid_zero"},
                "mqtt.conflag.reserved":               {"value": 0,     "status": "valid_zero"},
                "mqtt.conflag.qos":                    {"value": None,  "status": "not_applicable", "note": "Conditional on willflag==1; Will is disabled in this CONNECT."},
                "mqtt.conflag.retain":                 {"value": None,  "status": "not_applicable", "note": "Conditional on willflag==1; Will is disabled in this CONNECT."},
                "mqtt_will_topic_length_bytes":        {"value": None,  "status": "not_applicable"},
                "mqtt_will_payload_length_bytes":      {"value": None,  "status": "not_applicable"},
                "mqtt_conack_result_code":             {"value": None,  "status": "not_applicable"},
                "mqtt_qos_code":                       {"value": None,  "status": "not_applicable"},
                "mqtt_retain_flag":                    {"value": None,  "status": "not_applicable"},
                "mqtt.dupflag":                        {"value": None,  "status": "not_applicable"},
                "mqtt_packet_identifier":              {"value": None,  "status": "not_applicable"},
                "mqtt_payload_length_bytes":           {"value": None,  "status": "not_applicable"},
                "mqtt_subscribe_qos_codes":            {"value": None,  "status": "not_applicable"},
                "mqtt_suback_result_codes":            {"value": None,  "status": "not_applicable"}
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
                "tcp_segment_payload_length_bytes":   {"value": 4,    "status": "present"},
                "tcp_time_delta_seconds":             {"value": 0.005,"status": "present", "note": "Delta from Frame 4 (t=10000us) to Frame 5 (t=15000us) = 5000us = 0.005s"},
                "tcp_time_delta_transform_candidate": {"value": None, "status": "unknown", "note": "Transformation formula unresolved (TBD); not evaluated."},
                "tcp_flag_mask":                      {"value": "0x018","status": "present"},
                "mqtt_packet_type":                   {"value": 2,    "status": "present"},
                "mqtt_remaining_length_bytes":         {"value": 2,    "status": "present"},
                "mqtt_conack_flag_bits_reserved":     {"value": 0,    "status": "valid_zero"},
                "mqtt_conack_flag_bits_sp":           {"value": 0,    "status": "valid_zero"},
                "mqtt_conack_result_code":            {"value": 0,    "status": "valid_zero"},
                "mqtt.conflag.cleansess":             {"value": None, "status": "not_applicable"},
                "mqtt.conflag.willflag":              {"value": None, "status": "not_applicable"},
                "mqtt.conflag.qos":                   {"value": None, "status": "not_applicable"},
                "mqtt.conflag.retain":                {"value": None, "status": "not_applicable"},
                "mqtt.conflag.passwd":                {"value": None, "status": "not_applicable"},
                "mqtt.conflag.uname":                 {"value": None, "status": "not_applicable"},
                "mqtt.conflag.reserved":              {"value": None, "status": "not_applicable"},
                "mqtt_keep_alive_seconds":            {"value": None, "status": "not_applicable"},
                "mqtt_protocol_name":                 {"value": None, "status": "not_applicable"},
                "mqtt_protocol_version":              {"value": None, "status": "not_applicable"},
                "mqtt_will_topic_length_bytes":       {"value": None, "status": "not_applicable"},
                "mqtt_will_payload_length_bytes":     {"value": None, "status": "not_applicable"},
                "mqtt_qos_code":                      {"value": None, "status": "not_applicable"},
                "mqtt_retain_flag":                   {"value": None, "status": "not_applicable"},
                "mqtt.dupflag":                       {"value": None, "status": "not_applicable"},
                "mqtt_packet_identifier":             {"value": None, "status": "not_applicable"},
                "mqtt_payload_length_bytes":          {"value": None, "status": "not_applicable"},
                "mqtt_subscribe_qos_codes":           {"value": None, "status": "not_applicable"},
                "mqtt_suback_result_codes":           {"value": None, "status": "not_applicable"}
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
                "tcp_segment_payload_length_bytes":   {"value": 22,   "status": "present"},
                "tcp_time_delta_seconds":             {"value": 0.010,"status": "present", "note": "Delta from Frame 5 (t=15000us) to Frame 6 (t=25000us) = 10000us = 0.010s"},
                "tcp_time_delta_transform_candidate": {"value": None, "status": "unknown", "note": "Transformation formula unresolved (TBD); not evaluated."},
                "tcp_flag_mask":                      {"value": "0x018","status": "present"},
                "mqtt_packet_type":                   {"value": 3,    "status": "present"},
                "mqtt_remaining_length_bytes":         {"value": 20,   "status": "present"},
                "mqtt_qos_code":                      {"value": 0,    "status": "valid_zero"},
                "mqtt_retain_flag":                   {"value": 0,    "status": "valid_zero"},
                "mqtt.dupflag":                       {"value": 0,    "status": "valid_zero"},
                "mqtt_packet_identifier":             {"value": None, "status": "not_applicable", "note": "Packet Identifier absent at QoS 0."},
                "mqtt_payload_length_bytes":          {"value": 4,    "status": "present", "note": "Byte length of the application payload only; raw payload content is not stored in this record."},
                "mqtt.conflag.cleansess":             {"value": None, "status": "not_applicable"},
                "mqtt.conflag.willflag":              {"value": None, "status": "not_applicable"},
                "mqtt.conflag.qos":                   {"value": None, "status": "not_applicable"},
                "mqtt.conflag.retain":                {"value": None, "status": "not_applicable"},
                "mqtt.conflag.passwd":                {"value": None, "status": "not_applicable"},
                "mqtt.conflag.uname":                 {"value": None, "status": "not_applicable"},
                "mqtt_keep_alive_seconds":            {"value": None, "status": "not_applicable"},
                "mqtt_protocol_name":                 {"value": None, "status": "not_applicable"},
                "mqtt_protocol_version":              {"value": None, "status": "not_applicable"},
                "mqtt_will_topic_length_bytes":       {"value": None, "status": "not_applicable"},
                "mqtt_will_payload_length_bytes":     {"value": None, "status": "not_applicable"},
                "mqtt_conack_result_code":            {"value": None, "status": "not_applicable"},
                "mqtt_subscribe_qos_codes":           {"value": None, "status": "not_applicable"},
                "mqtt_suback_result_codes":           {"value": None, "status": "not_applicable"}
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
                "tcp_segment_payload_length_bytes":   {"value": 2,    "status": "present"},
                "tcp_time_delta_seconds":             {"value": 0.010,"status": "present", "note": "Delta from Frame 6 (t=25000us) to Frame 7 (t=35000us) = 10000us = 0.010s"},
                "tcp_time_delta_transform_candidate": {"value": None, "status": "unknown", "note": "Transformation formula unresolved (TBD); not evaluated."},
                "tcp_flag_mask":                      {"value": "0x018","status": "present"},
                "mqtt_packet_type":                   {"value": 14,   "status": "present"},
                "mqtt_remaining_length_bytes":         {"value": 0,    "status": "valid_zero"},
                "mqtt.conflag.cleansess":             {"value": None, "status": "not_applicable"},
                "mqtt.conflag.willflag":              {"value": None, "status": "not_applicable"},
                "mqtt.conflag.qos":                   {"value": None, "status": "not_applicable"},
                "mqtt.conflag.retain":                {"value": None, "status": "not_applicable"},
                "mqtt.conflag.passwd":                {"value": None, "status": "not_applicable"},
                "mqtt.conflag.uname":                 {"value": None, "status": "not_applicable"},
                "mqtt_keep_alive_seconds":            {"value": None, "status": "not_applicable"},
                "mqtt_protocol_name":                 {"value": None, "status": "not_applicable"},
                "mqtt_protocol_version":              {"value": None, "status": "not_applicable"},
                "mqtt_conack_result_code":            {"value": None, "status": "not_applicable"},
                "mqtt_qos_code":                      {"value": None, "status": "not_applicable"},
                "mqtt_retain_flag":                   {"value": None, "status": "not_applicable"},
                "mqtt.dupflag":                       {"value": None, "status": "not_applicable"},
                "mqtt_packet_identifier":             {"value": None, "status": "not_applicable"},
                "mqtt_payload_length_bytes":          {"value": None, "status": "not_applicable"},
                "mqtt_will_topic_length_bytes":       {"value": None, "status": "not_applicable"},
                "mqtt_will_payload_length_bytes":     {"value": None, "status": "not_applicable"},
                "mqtt_subscribe_qos_codes":           {"value": None, "status": "not_applicable"},
                "mqtt_suback_result_codes":           {"value": None, "status": "not_applicable"}
            }
        }
    ]
}

expected_path = os.path.join(OUT_DIR, "expected_output.json")
with open(expected_path, "w", encoding="utf-8") as f:
    json.dump(expected, f, indent=2)
print(f"Expected output written: {expected_path}")

print(f"\nAll files in {OUT_DIR}:")
for fn in os.listdir(OUT_DIR):
    fp = os.path.join(OUT_DIR, fn)
    print(f"  {fn}  ({os.path.getsize(fp)} bytes)")

