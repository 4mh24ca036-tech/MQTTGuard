"""Independent TShark validation for FIX-02 TCP fragmentation / MQTT reassembly.

Preference names are taken from the installed TShark 4.6.9 catalog:
  - tcp.desegment_tcp_streams (present; default TRUE)
  - mqtt.desegment is NOT present in this version
  - mqtt.default_version / mqtt.show_msg_as_text are the only mqtt.* prefs

PDU count must NOT be inferred from `-Y mqtt` frame matches alone. This script
inspects field exports and JSON layer trees for reassembled MQTT PDUs and
tcp.reassembled_* / tcp.segment* evidence.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


FIXTURE_DIR = Path(__file__).resolve().parent
PCAP_PATH = FIXTURE_DIR / "traffic.pcap"
RESULT_PATH = FIXTURE_DIR / "tshark_validation.json"

TSHARK_DEFAULT = r"C:\Program Files\Wireshark\tshark.exe"
EXPECTED_TCP = {
    "1": ["1000", "0", "0"],
    "2": ["5000", "1001", "0"],
    "3": ["1001", "5001", "0"],
    "4": ["1001", "5001", "1400"],
    "5": ["2401", "5001", "1000"],
    "6": ["5001", "3401", "0"],
}


def executable() -> str | None:
    candidates = [shutil.which("tshark"), TSHARK_DEFAULT]
    return next((candidate for candidate in candidates if candidate and Path(candidate).is_file()), None)


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")


def discover_preferences(tshark: str) -> dict[str, Any]:
    """Empirically list TCP/MQTT prefs from this TShark install."""
    result = run([tshark, "-G", "currentprefs"])
    lines = result.stdout.splitlines()
    tcp_mqtt: dict[str, str] = {}
    for line in lines:
        stripped = line.lstrip("#").strip()
        if not stripped or ":" not in stripped:
            continue
        key, _, value = stripped.partition(":")
        key = key.strip()
        if key.startswith("tcp.") or key.startswith("mqtt."):
            tcp_mqtt[key] = value.strip()
    return {
        "command_ok": result.returncode == 0,
        "tcp_desegment_tcp_streams_present": "tcp.desegment_tcp_streams" in tcp_mqtt,
        "tcp_desegment_tcp_streams_default": tcp_mqtt.get("tcp.desegment_tcp_streams"),
        "mqtt_desegment_present": "mqtt.desegment" in tcp_mqtt,
        "mqtt_preferences": {k: v for k, v in tcp_mqtt.items() if k.startswith("mqtt.")},
        "relevant_tcp_preferences": {
            k: v
            for k, v in tcp_mqtt.items()
            if k
            in {
                "tcp.desegment_tcp_streams",
                "tcp.reassemble_out_of_order",
                "tcp.analyze_sequence_numbers",
                "tcp.relative_sequence_numbers",
                "tcp.check_checksum",
            }
        },
    }


def count_mqtt_pdus_in_json(frames: list[dict[str, Any]]) -> tuple[int, list[dict[str, Any]]]:
    """Count distinct MQTT layer objects across JSON frames (not frame matches)."""
    pdus: list[dict[str, Any]] = []
    for frame in frames:
        layers = frame.get("_source", {}).get("layers", {})
        frame_num = None
        frame_layer = layers.get("frame", {})
        if isinstance(frame_layer, dict):
            frame_num = frame_layer.get("frame.number")
        mqtt_keys = [key for key in layers if key == "mqtt" or key.startswith("mqtt_")]
        for key in mqtt_keys:
            value = layers[key]
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        pdus.append({"frame": frame_num, "layer_key": key, "mqtt": item})
            elif isinstance(value, dict):
                pdus.append({"frame": frame_num, "layer_key": key, "mqtt": value})
    return len(pdus), pdus


def extract_publish_fields(mqtt_obj: dict[str, Any]) -> dict[str, Any]:
    """Pull PUBLISH fields from a TShark MQTT JSON object without retaining topic text."""
    msgtype = mqtt_obj.get("mqtt.msgtype")
    # Nested trees sometimes place flags under hdrflags
    qos = mqtt_obj.get("mqtt.qos")
    dup = mqtt_obj.get("mqtt.dupflag")
    retain = mqtt_obj.get("mqtt.retain")
    topic_len = mqtt_obj.get("mqtt.topic_len")
    remaining = mqtt_obj.get("mqtt.len")
    # Topic string may appear; record length only.
    has_topic = "mqtt.topic" in mqtt_obj
    return {
        "msgtype": msgtype,
        "qos": qos,
        "dupflag": dup,
        "retain": retain,
        "topic_len": topic_len,
        "remaining_length": remaining,
        "topic_field_present": has_topic,
    }


def main() -> None:
    tshark = executable()
    if tshark is None:
        result = {
            "fixture_id": "FIX-02_tcp_fragmented_pdu",
            "status": "NOT_RUN",
            "reason": "TShark executable was not found",
            "raw_application_payload_retained": False,
        }
        RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        raise SystemExit("TShark executable was not found")

    version = run([tshark, "--version"])
    prefs = discover_preferences(tshark)

    # Absolute sequence numbers for deterministic checks; enable TCP desegmentation.
    common_opts = [
        "-n",
        "-r",
        str(PCAP_PATH),
        "-o",
        "tcp.relative_sequence_numbers:FALSE",
        "-o",
        "tcp.desegment_tcp_streams:TRUE",
        "-o",
        "tcp.check_checksum:TRUE",
    ]

    fields_command = [
        tshark,
        *common_opts,
        "-T",
        "fields",
        "-E",
        "separator=\t",
        "-E",
        "occurrence=a",
        "-e",
        "frame.number",
        "-e",
        "tcp.seq_raw",
        "-e",
        "tcp.ack_raw",
        "-e",
        "tcp.len",
        "-e",
        "tcp.reassembled_in",
        "-e",
        "tcp.reassembled.length",
        "-e",
        "tcp.segment",
        "-e",
        "tcp.segment.count",
        "-e",
        "mqtt.msgtype",
        "-e",
        "mqtt.len",
        "-e",
        "mqtt.qos",
        "-e",
        "mqtt.dupflag",
        "-e",
        "mqtt.retain",
        "-e",
        "mqtt.topic_len",
        "-e",
        "_ws.col.Protocol",
        "-e",
        "_ws.col.Info",
    ]
    fields = run(fields_command)
    rows = [line.split("\t") for line in fields.stdout.splitlines() if line]

    mqtt_filter_frames = run([*([tshark] + common_opts), "-Y", "mqtt", "-T", "fields", "-e", "frame.number"])
    mqtt_matching_frame_numbers = [line.strip() for line in mqtt_filter_frames.stdout.splitlines() if line.strip()]

    json_command = [tshark, *common_opts, "-Y", "mqtt", "-T", "json"]
    json_export = run(json_command)
    json_frames: list[dict[str, Any]] = []
    json_parse_error = None
    if json_export.returncode == 0 and json_export.stdout.strip():
        try:
            json_frames = json.loads(json_export.stdout)
        except json.JSONDecodeError as exc:
            json_parse_error = str(exc)

    mqtt_pdu_count, mqtt_pdu_details = count_mqtt_pdus_in_json(json_frames)
    publish_field_summaries = [
        extract_publish_fields(detail["mqtt"]) for detail in mqtt_pdu_details if isinstance(detail.get("mqtt"), dict)
    ]

    # Reassembly evidence from field rows (columns after frame/seq/ack/len):
    # 0 frame, 1 seq, 2 ack, 3 len, 4 reassembled_in, 5 reassembled.length,
    # 6 segment, 7 segment.count, 8 msgtype, ...
    reassembled_in_observations: list[dict[str, str]] = []
    reassembled_length_observations: list[dict[str, str]] = []
    segment_count_observations: list[dict[str, str]] = []
    mqtt_msgtype_rows: list[dict[str, str]] = []
    for row in rows:
        if len(row) < 9:
            continue
        frame_no, seq, ack, length = row[0], row[1], row[2], row[3]
        reassembled_in = row[4] if len(row) > 4 else ""
        reassembled_length = row[5] if len(row) > 5 else ""
        segment = row[6] if len(row) > 6 else ""
        segment_count = row[7] if len(row) > 7 else ""
        msgtype = row[8] if len(row) > 8 else ""
        mqtt_len = row[9] if len(row) > 9 else ""
        qos = row[10] if len(row) > 10 else ""
        dupflag = row[11] if len(row) > 11 else ""
        retain = row[12] if len(row) > 12 else ""
        topic_len = row[13] if len(row) > 13 else ""
        if reassembled_in:
            reassembled_in_observations.append({"frame": frame_no, "tcp.reassembled_in": reassembled_in})
        if reassembled_length:
            reassembled_length_observations.append({"frame": frame_no, "tcp.reassembled.length": reassembled_length})
        if segment_count:
            segment_count_observations.append(
                {"frame": frame_no, "tcp.segment.count": segment_count, "tcp.segment": segment}
            )
        if msgtype:
            mqtt_msgtype_rows.append(
                {
                    "frame": frame_no,
                    "mqtt.msgtype": msgtype,
                    "mqtt.len": mqtt_len,
                    "mqtt.qos": qos,
                    "mqtt.dupflag": dupflag,
                    "mqtt.retain": retain,
                    "mqtt.topic_len": topic_len,
                    "tcp.seq": seq,
                    "tcp.ack": ack,
                    "tcp.len": length,
                }
            )

    warning_expert = run([tshark, *common_opts, "-q", "-z", "expert,warn"])
    error_expert = run([tshark, *common_opts, "-q", "-z", "expert,error"])

    tcp_mismatches: list[str] = []
    for row in rows:
        if len(row) < 4 or row[0] not in EXPECTED_TCP:
            tcp_mismatches.append(f"unparseable TShark TCP export row: {row!r}")
            continue
        if row[1:4] != EXPECTED_TCP[row[0]]:
            tcp_mismatches.append(f"frame {row[0]} expected seq/ack/len {EXPECTED_TCP[row[0]]}, got {row[1:4]}")

    errors: list[str] = []
    notes: list[str] = []
    if version.returncode != 0:
        errors.append("TShark version invocation failed")
    if fields.returncode != 0:
        errors.append("TShark full-capture field extraction failed")
    if json_export.returncode != 0:
        errors.append("TShark JSON MQTT export failed")
    if json_parse_error:
        errors.append(f"TShark JSON parse failed: {json_parse_error}")
    if warning_expert.returncode != 0:
        errors.append("TShark warning expert report failed")
    if error_expert.returncode != 0:
        errors.append("TShark error expert report failed")
    if not prefs.get("tcp_desegment_tcp_streams_present"):
        errors.append("tcp.desegment_tcp_streams preference not found in this TShark install")
    if prefs.get("mqtt_desegment_present"):
        notes.append("mqtt.desegment unexpectedly present; validation still uses tcp.desegment_tcp_streams")
    else:
        notes.append("Confirmed: mqtt.desegment preference is absent in TShark 4.6.9; MQTT relies on TCP desegmentation")

    if len(rows) != 6:
        errors.append(f"expected 6 TShark-decoded frames, found {len(rows)}")
    errors.extend(tcp_mismatches)

    # Independent PDU verification (not -Y mqtt frame count alone).
    notes.append(
        f"-Y mqtt matched {len(mqtt_matching_frame_numbers)} frame(s) "
        f"{mqtt_matching_frame_numbers}; this is a frame match count, not a PDU count"
    )

    tshark_verified_reassembly = False
    if mqtt_pdu_count != 1:
        errors.append(
            f"expected exactly 1 reconstructed MQTT PDU in JSON layer tree, found {mqtt_pdu_count}"
        )
    else:
        notes.append("JSON layer tree contains exactly 1 MQTT PDU object")

    if len(mqtt_msgtype_rows) != 1:
        errors.append(
            f"expected exactly 1 mqtt.msgtype field occurrence across capture, found {len(mqtt_msgtype_rows)}"
        )
    else:
        row = mqtt_msgtype_rows[0]
        if row["mqtt.msgtype"] != "3":
            errors.append(f"expected mqtt.msgtype=3 (PUBLISH), got {row['mqtt.msgtype']}")
        if row["mqtt.len"] not in {"2397", "2,397"}:
            # TShark may format with thousands separators in some locales; accept plain int string.
            try:
                if int(row["mqtt.len"].replace(",", "")) != 2397:
                    errors.append(f"expected mqtt.len=2397, got {row['mqtt.len']}")
            except ValueError:
                errors.append(f"expected mqtt.len=2397, got {row['mqtt.len']}")
        # QoS / DUP / Retain: TShark may emit 0/False/false
        def as_zero(value: str) -> bool:
            return value in {"0", "False", "false", "FALSE"}

        if not as_zero(row["mqtt.qos"]):
            errors.append(f"expected mqtt.qos=0, got {row['mqtt.qos']}")
        if not as_zero(row["mqtt.dupflag"]):
            errors.append(f"expected mqtt.dupflag=0/false, got {row['mqtt.dupflag']}")
        if not as_zero(row["mqtt.retain"]):
            errors.append(f"expected mqtt.retain=0/false, got {row['mqtt.retain']}")
        if row["mqtt.topic_len"] != "14":
            errors.append(f"expected mqtt.topic_len=14, got {row['mqtt.topic_len']}")

    # Reassembly evidence: incomplete first segment should point to completing frame,
    # and/or completing frame should report reassembled length / segment count.
    reassembly_evidence: list[str] = []
    for obs in reassembled_in_observations:
        reassembly_evidence.append(f"frame {obs['frame']} tcp.reassembled_in={obs['tcp.reassembled_in']}")
    for obs in reassembled_length_observations:
        reassembly_evidence.append(f"frame {obs['frame']} tcp.reassembled.length={obs['tcp.reassembled.length']}")
    for obs in segment_count_observations:
        reassembly_evidence.append(
            f"frame {obs['frame']} tcp.segment.count={obs['tcp.segment.count']} tcp.segment={obs['tcp.segment']}"
        )

    has_reassembled_length_2400 = any(
        obs.get("tcp.reassembled.length") in {"2400", "2,400"} for obs in reassembled_length_observations
    )
    has_segment_count_2 = any(obs.get("tcp.segment.count") == "2" for obs in segment_count_observations)
    has_reassembled_in = bool(reassembled_in_observations)

    if mqtt_pdu_count == 1 and len(mqtt_msgtype_rows) == 1 and (has_reassembled_in or has_reassembled_length_2400 or has_segment_count_2):
        tshark_verified_reassembly = True
        notes.append("TShark independently verified TCP reassembly for the MQTT PUBLISH PDU")
    elif mqtt_pdu_count == 1 and len(mqtt_msgtype_rows) == 1:
        # PDU decoded but reassembly tree fields absent — mark PARTIAL / fail per instructions.
        errors.append(
            "TShark decoded one MQTT PUBLISH but tcp.reassembled_in / tcp.reassembled.length / "
            "tcp.segment.count evidence was not observed; cannot independently verify reassembly"
        )
        notes.append("Reassembly field evidence missing despite single decoded PUBLISH")
    else:
        notes.append("Reassembly verification incomplete because PDU count checks failed")

    if not has_reassembled_in and not has_reassembled_length_2400 and not has_segment_count_2:
        notes.append(f"Reassembly field observations: {reassembly_evidence or 'none'}")

    warnings = [line for line in warning_expert.stdout.splitlines() if line.strip()]
    expert_errors = [line for line in error_expert.stdout.splitlines() if line.strip()]
    # Filter expert summary headers that are not actual findings.
    def meaningful_expert_lines(lines: list[str]) -> list[str]:
        skip_prefixes = ("Errors", "Warns", "Notes", "Chats", "Comments", "-----------", "==========")
        out = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if any(stripped.startswith(prefix) for prefix in skip_prefixes):
                continue
            if stripped.lower().startswith("warn") and "0" in stripped and "error" not in stripped.lower():
                # e.g. "Warns : 0"
                continue
            out.append(stripped)
        return out

    meaningful_warnings = meaningful_expert_lines(warnings)
    meaningful_errors = meaningful_expert_lines(expert_errors)
    if meaningful_errors:
        errors.append("TShark reported expert error records")
    # Some expert warn lines may be informational about checksums if disabled; with
    # tcp.check_checksum:TRUE unexpected warns still fail the fixture.
    if meaningful_warnings:
        # Allow only empty / count-zero style already filtered; remaining are unexpected.
        errors.append(f"TShark reported unexpected expert warnings: {meaningful_warnings}")

    status = "PASS" if not errors and tshark_verified_reassembly else ("FAIL" if errors else "PARTIAL")

    result = {
        "fixture_id": "FIX-02_tcp_fragmented_pdu",
        "validator": "TShark independent dissection with TCP desegmentation",
        "tshark_executable": tshark,
        "tshark_version": next((line.strip() for line in version.stdout.splitlines() if line.strip()), None),
        "preferences_discovered": prefs,
        "preferences_applied": {
            "tcp.desegment_tcp_streams": "TRUE",
            "tcp.relative_sequence_numbers": "FALSE",
            "tcp.check_checksum": "TRUE",
            "mqtt.desegment": "not_applicable_absent_in_4.6.9",
        },
        "commands": {
            "full_capture_field_export": fields_command[1:],
            "mqtt_json_export": json_command[1:],
        },
        "counts": {
            "decoded_frame_count": len(rows),
            "tcp_data_segments_expected": 2,
            "mqtt_display_filter_matching_frames": len(mqtt_matching_frame_numbers),
            "mqtt_display_filter_matching_frame_numbers": mqtt_matching_frame_numbers,
            "mqtt_pdu_objects_in_json": mqtt_pdu_count,
            "mqtt_msgtype_field_occurrences": len(mqtt_msgtype_rows),
        },
        "actual": {
            "tcp_sequence_acknowledgement_length_mismatches": tcp_mismatches,
            "mqtt_msgtype_rows": mqtt_msgtype_rows,
            "publish_field_summaries_from_json": publish_field_summaries,
            "reassembly_evidence": reassembly_evidence,
            "reassembled_in_observations": reassembled_in_observations,
            "reassembled_length_observations": reassembled_length_observations,
            "segment_count_observations": segment_count_observations,
        },
        "tshark_independently_verified_reassembly": tshark_verified_reassembly,
        "expert": {"warnings_raw": warnings, "errors_raw": expert_errors, "meaningful_warnings": meaningful_warnings, "meaningful_errors": meaningful_errors},
        "stderr": {
            "full_capture": fields.stderr.splitlines(),
            "json": json_export.stderr.splitlines(),
            "expert_warning": warning_expert.stderr.splitlines(),
            "expert_error": error_expert.stderr.splitlines(),
        },
        "notes": notes,
        "errors": errors,
        "status": status,
        "raw_application_payload_retained": False,
        "raw_topic_string_retained": False,
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if status != "PASS":
        raise SystemExit(f"FIX-02 TShark validation {status}: " + "; ".join(errors or notes))


if __name__ == "__main__":
    main()
