"""Perform the independent TShark validation for FIX-01.

The validator stores field-level results and expert warning/error output without
recording raw MQTT application values. It validates decoded MQTT field values,
not merely the number of frames matching a display filter.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


FIXTURE_DIR = Path(__file__).resolve().parent
PCAP_PATH = FIXTURE_DIR / "traffic.pcap"
RESULT_PATH = FIXTURE_DIR / "tshark_validation.json"
EXPECTED_TYPES = ["1", "2", "3", "14"]
EXPECTED_TCP = {
    "1": ["1000", "0", "0"],
    "2": ["5000", "1001", "0"],
    "3": ["1001", "5001", "0"],
    "4": ["1001", "5001", "28"],
    "5": ["5001", "1029", "4"],
    "6": ["1029", "5005", "22"],
    "7": ["1051", "5005", "2"],
}


def executable() -> str | None:
    candidates = [shutil.which("tshark"), r"C:\Program Files\Wireshark\tshark.exe"]
    return next((candidate for candidate in candidates if candidate and Path(candidate).is_file()), None)


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")


def main() -> None:
    tshark = executable()
    if tshark is None:
        result = {
            "fixture_id": "FIX-01_normal_connect_publish",
            "status": "NOT_RUN",
            "reason": "TShark executable was not found",
            "raw_application_payload_retained": False,
        }
        RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        raise SystemExit("TShark executable was not found")

    version = run([tshark, "--version"])
    fields_command = [
        tshark, "-n", "-r", str(PCAP_PATH),
        "-o", "tcp.relative_sequence_numbers:FALSE",
        "-T", "fields", "-E", "separator=\t", "-E", "occurrence=a",
        "-e", "frame.number", "-e", "tcp.seq_raw", "-e", "tcp.ack_raw", "-e", "tcp.len",
        "-e", "mqtt.msgtype", "-e", "mqtt.len", "-e", "_ws.col.Protocol",
    ]
    fields = run(fields_command)
    rows = [line.split("\t") for line in fields.stdout.splitlines() if line]
    mqtt_rows = [row for row in rows if len(row) >= 5 and row[4]]
    actual_types = [row[4] for row in mqtt_rows]
    frame_count_ok = len(rows) == 7
    pdu_count_ok = len(mqtt_rows) == 4
    types_ok = actual_types == EXPECTED_TYPES
    tcp_mismatches: list[str] = []
    for row in rows:
        if len(row) < 4 or row[0] not in EXPECTED_TCP:
            tcp_mismatches.append(f"unparseable TShark TCP export row: {row!r}")
            continue
        if row[1:4] != EXPECTED_TCP[row[0]]:
            tcp_mismatches.append(f"frame {row[0]} expected seq/ack/len {EXPECTED_TCP[row[0]]}, got {row[1:4]}")

    mqtt_fields_command = [
        tshark, "-n", "-r", str(PCAP_PATH), "-Y", "mqtt",
        "-T", "fields", "-E", "separator=\t", "-E", "occurrence=a",
        "-e", "frame.number", "-e", "mqtt.msgtype", "-e", "mqtt.len",
        "-e", "mqtt.conflag.cleansess", "-e", "mqtt.conflag.willflag",
        "-e", "mqtt.conack.flags.sp", "-e", "mqtt.conack.val",
        "-e", "mqtt.qos", "-e", "mqtt.dupflag", "-e", "mqtt.retain",
    ]
    mqtt_fields = run(mqtt_fields_command)
    warning_expert = run([tshark, "-n", "-r", str(PCAP_PATH), "-q", "-z", "expert,warn"])
    error_expert = run([tshark, "-n", "-r", str(PCAP_PATH), "-q", "-z", "expert,error"])

    errors: list[str] = []
    if version.returncode != 0:
        errors.append("TShark version invocation failed")
    if fields.returncode != 0:
        errors.append("TShark full-capture field extraction failed")
    if mqtt_fields.returncode != 0:
        errors.append("TShark MQTT field extraction failed")
    if warning_expert.returncode != 0:
        errors.append("TShark warning expert report failed")
    if error_expert.returncode != 0:
        errors.append("TShark error expert report failed")
    if not frame_count_ok:
        errors.append(f"expected 7 TShark-decoded frames, found {len(rows)}")
    if not pdu_count_ok:
        errors.append(f"expected 4 decoded MQTT PDUs, found {len(mqtt_rows)}")
    if not types_ok:
        errors.append(f"expected MQTT types {EXPECTED_TYPES}, got {actual_types}")
    errors.extend(tcp_mismatches)

    warnings = [line for line in warning_expert.stdout.splitlines() if line.strip()]
    expert_errors = [line for line in error_expert.stdout.splitlines() if line.strip()]
    if expert_errors:
        errors.append("TShark reported expert error records")
    result = {
        "fixture_id": "FIX-01_normal_connect_publish",
        "validator": "TShark independent dissection",
        "tshark_executable": tshark,
        "tshark_version": next((line.strip() for line in version.stdout.splitlines() if line.strip()), None),
        "commands": {"full_capture_field_export": fields_command[1:], "mqtt_field_export": mqtt_fields_command[1:]},
        "actual": {
            "decoded_frame_count": len(rows),
            "decoded_mqtt_pdu_count": len(mqtt_rows),
            "decoded_mqtt_packet_type_codes": actual_types,
            "tcp_sequence_acknowledgement_length_mismatches": tcp_mismatches,
            "mqtt_field_export_rows": [line for line in mqtt_fields.stdout.splitlines() if line],
        },
        "expert": {"warnings": warnings, "errors": expert_errors},
        "stderr": {
            "full_capture": fields.stderr.splitlines(),
            "mqtt": mqtt_fields.stderr.splitlines(),
            "expert_warning": warning_expert.stderr.splitlines(),
            "expert_error": error_expert.stderr.splitlines(),
        },
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
        "raw_application_payload_retained": False,
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if errors:
        raise SystemExit("; ".join(errors))


if __name__ == "__main__":
    main()
