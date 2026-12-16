"""Independent TShark validation for FIX-03 multi-PDU coalescing.

Preference names are taken from the installed TShark 4.6.9 catalog:
  - tcp.desegment_tcp_streams (present; default TRUE)
  - mqtt.desegment is NOT present in this version

CRITICAL: `-Y mqtt` frame counts are NOT PDU counts. This script uses
`-E occurrence=a` field export and JSON layer trees to identify exactly two
distinct PUBLISH PDUs in the single data-bearing frame.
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
    "4": ["1001", "5001", "58"],
    "5": ["5001", "1059", "0"],
}
TOPIC_A = "fixture/alpha"
PAYLOAD_A = "message_alpha"
TOPIC_B = "fixture/beta"
PAYLOAD_B = "message_beta"


def executable() -> str | None:
    candidates = [shutil.which("tshark"), TSHARK_DEFAULT]
    return next((candidate for candidate in candidates if candidate and Path(candidate).is_file()), None)


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")


def discover_preferences(tshark: str) -> dict[str, Any]:
    result = run([tshark, "-G", "currentprefs"])
    tcp_mqtt: dict[str, str] = {}
    for line in result.stdout.splitlines():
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


def split_multi(value: str) -> list[str]:
    """Split TShark multi-occurrence field values (comma-separated with occurrence=a)."""
    if value == "":
        return []
    # occurrence=a uses comma as default separator between occurrences when using -E separator=\t
    # for the field delimiter; multi-values within a field are comma-separated.
    return [part for part in value.split(",") if part != ""]


def as_zero(value: str) -> bool:
    return value in {"0", "False", "false", "FALSE"}


def normalize_mqtt_msg(value: str) -> str:
    """Normalize TShark mqtt.msg export (often hex) to a UTF-8 text string."""
    if value == "":
        return value
    # JSON may already provide a text string; field export often provides hex.
    try:
        return bytes.fromhex(value).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return value


def payload_matches(exported: str, expected: str) -> bool:
    if exported == expected:
        return True
    return normalize_mqtt_msg(exported) == expected


def collect_mqtt_objects_from_json(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collect distinct MQTT layer objects from TShark JSON (handles list/dict/_N keys)."""
    pdus: list[dict[str, Any]] = []
    for frame in frames:
        layers = frame.get("_source", {}).get("layers", {})
        frame_num = None
        frame_layer = layers.get("frame", {})
        if isinstance(frame_layer, dict):
            frame_num = frame_layer.get("frame.number")
        mqtt_keys = sorted(key for key in layers if key == "mqtt" or key.startswith("mqtt_"))
        for key in mqtt_keys:
            value = layers[key]
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        pdus.append({"frame": frame_num, "layer_key": key, "mqtt": item})
            elif isinstance(value, dict):
                pdus.append({"frame": frame_num, "layer_key": key, "mqtt": value})
    return pdus


def dig_mqtt_fields(mqtt_obj: dict[str, Any]) -> dict[str, Any]:
    """Extract PUBLISH fields from nested TShark MQTT JSON without retaining raw topic/payload text."""
    flat: dict[str, Any] = {}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key in {
                    "mqtt.msgtype",
                    "mqtt.len",
                    "mqtt.qos",
                    "mqtt.dupflag",
                    "mqtt.retain",
                    "mqtt.topic_len",
                    "mqtt.topic",
                    "mqtt.msg",
                    "mqtt.msg_len",
                }:
                    flat[key] = value
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(mqtt_obj)
    topic = flat.get("mqtt.topic")
    msg = flat.get("mqtt.msg")
    msg_text = normalize_mqtt_msg(str(msg)) if msg is not None else None
    return {
        "msgtype": flat.get("mqtt.msgtype"),
        "len": flat.get("mqtt.len"),
        "qos": flat.get("mqtt.qos"),
        "dupflag": flat.get("mqtt.dupflag"),
        "retain": flat.get("mqtt.retain"),
        "topic_len": flat.get("mqtt.topic_len"),
        "topic_match_alpha": topic == TOPIC_A,
        "topic_match_beta": topic == TOPIC_B,
        "payload_match_alpha": msg_text == PAYLOAD_A if msg_text is not None else False,
        "payload_match_beta": msg_text == PAYLOAD_B if msg_text is not None else False,
        "topic_present": "mqtt.topic" in flat,
        "payload_present": "mqtt.msg" in flat,
    }


def meaningful_expert_lines(lines: list[str]) -> list[str]:
    skip_prefixes = ("Errors", "Warns", "Notes", "Chats", "Comments", "-----------", "==========")
    out: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if any(stripped.startswith(prefix) for prefix in skip_prefixes):
            continue
        out.append(stripped)
    return out


def main() -> None:
    tshark = executable()
    if tshark is None:
        result = {
            "fixture_id": "FIX-03_multiple_pdus_one_segment",
            "status": "NOT_RUN",
            "reason": "TShark executable was not found",
            "raw_application_payload_retained": False,
        }
        RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        raise SystemExit("TShark executable was not found")

    version = run([tshark, "--version"])
    prefs = discover_preferences(tshark)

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

    # Full capture TCP map + multi-occurrence MQTT fields
    fields_command = [
        tshark,
        *common_opts,
        "-T",
        "fields",
        "-E",
        "separator=\t",
        "-E",
        "occurrence=a",
        "-E",
        "aggregator=,",
        "-E",
        "quote=n",
        "-e",
        "frame.number",
        "-e",
        "tcp.seq_raw",
        "-e",
        "tcp.ack_raw",
        "-e",
        "tcp.len",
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
        "mqtt.topic",
        "-e",
        "mqtt.msg",
        "-e",
        "_ws.col.Protocol",
    ]
    fields = run(fields_command)
    rows = [line.split("\t") for line in fields.stdout.splitlines() if line]

    mqtt_filter_frames = run([tshark, *common_opts, "-Y", "mqtt", "-T", "fields", "-e", "frame.number"])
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

    mqtt_objects = collect_mqtt_objects_from_json(json_frames)
    json_field_summaries = [dig_mqtt_fields(obj["mqtt"]) for obj in mqtt_objects]

    # Also try PDML for boundary confirmation
    pdml_command = [tshark, *common_opts, "-Y", "mqtt", "-T", "pdml"]
    pdml_export = run(pdml_command)
    pdml_mqtt_proto_count = pdml_export.stdout.count('<proto name="mqtt"')

    warning_expert = run([tshark, *common_opts, "-q", "-z", "expert,warn"])
    error_expert = run([tshark, *common_opts, "-q", "-z", "expert,error"])

    tcp_mismatches: list[str] = []
    for row in rows:
        if len(row) < 4 or row[0] not in EXPECTED_TCP:
            tcp_mismatches.append(f"unparseable TShark TCP export row: {row!r}")
            continue
        if row[1:4] != EXPECTED_TCP[row[0]]:
            tcp_mismatches.append(f"frame {row[0]} expected seq/ack/len {EXPECTED_TCP[row[0]]}, got {row[1:4]}")

    # Parse multi-occurrence MQTT fields from the data frame (frame 4)
    data_row = next((row for row in rows if row and row[0] == "4"), None)
    occurrence_summary: dict[str, Any] = {}
    if data_row is not None and len(data_row) >= 12:
        msgtypes = split_multi(data_row[4] if len(data_row) > 4 else "")
        lens = split_multi(data_row[5] if len(data_row) > 5 else "")
        qoses = split_multi(data_row[6] if len(data_row) > 6 else "")
        dups = split_multi(data_row[7] if len(data_row) > 7 else "")
        retains = split_multi(data_row[8] if len(data_row) > 8 else "")
        topic_lens = split_multi(data_row[9] if len(data_row) > 9 else "")
        topics = split_multi(data_row[10] if len(data_row) > 10 else "")
        msgs = split_multi(data_row[11] if len(data_row) > 11 else "")
        occurrence_summary = {
            "frame": "4",
            "mqtt.msgtype_occurrences": msgtypes,
            "mqtt.len_occurrences": lens,
            "mqtt.qos_occurrences": qoses,
            "mqtt.dupflag_occurrences": dups,
            "mqtt.retain_occurrences": retains,
            "mqtt.topic_len_occurrences": topic_lens,
            "topic_match_order": [
                len(topics) >= 1 and topics[0] == TOPIC_A,
                len(topics) >= 2 and topics[1] == TOPIC_B,
            ],
            "payload_match_order": [
                len(msgs) >= 1 and payload_matches(msgs[0], PAYLOAD_A),
                len(msgs) >= 2 and payload_matches(msgs[1], PAYLOAD_B),
            ],
            "topic_occurrence_count": len(topics),
            "payload_occurrence_count": len(msgs),
            "mqtt_msg_export_encoding": "hex_bytes_normalized_to_utf8_for_comparison",
            # Store matches only; do not retain raw topic/payload strings.
            "pdu_a_topic_match": len(topics) >= 1 and topics[0] == TOPIC_A,
            "pdu_b_topic_match": len(topics) >= 2 and topics[1] == TOPIC_B,
            "pdu_a_payload_match": len(msgs) >= 1 and payload_matches(msgs[0], PAYLOAD_A),
            "pdu_b_payload_match": len(msgs) >= 2 and payload_matches(msgs[1], PAYLOAD_B),
        }
    else:
        msgtypes = []
        lens = []
        qoses = []
        dups = []
        retains = []
        topic_lens = []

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
    if pdml_export.returncode != 0:
        errors.append("TShark PDML MQTT export failed")
    if warning_expert.returncode != 0:
        errors.append("TShark warning expert report failed")
    if error_expert.returncode != 0:
        errors.append("TShark error expert report failed")
    if not prefs.get("tcp_desegment_tcp_streams_present"):
        errors.append("tcp.desegment_tcp_streams preference not found in this TShark install")
    if prefs.get("mqtt_desegment_present"):
        notes.append("mqtt.desegment unexpectedly present")
    else:
        notes.append("Confirmed: mqtt.desegment preference is absent in TShark 4.6.9")

    if len(rows) != 5:
        errors.append(f"expected 5 TShark-decoded frames, found {len(rows)}")
    errors.extend(tcp_mismatches)

    notes.append(
        f"-Y mqtt matched {len(mqtt_matching_frame_numbers)} frame(s) "
        f"{mqtt_matching_frame_numbers}; this is a frame match count, not a PDU count"
    )

    # Independent PDU counts from three methods
    field_pdu_count = len(msgtypes)
    json_pdu_count = len(mqtt_objects)
    pdml_pdu_count = pdml_mqtt_proto_count

    notes.append(
        f"PDU counts — field occurrence mqtt.msgtype={field_pdu_count}, "
        f"JSON mqtt objects={json_pdu_count}, PDML mqtt proto blocks={pdml_pdu_count}"
    )

    independently_verified_two_pdus = False

    if field_pdu_count != 2:
        errors.append(f"expected exactly 2 mqtt.msgtype occurrences on frame 4, found {field_pdu_count}: {msgtypes}")
    elif msgtypes != ["3", "3"]:
        errors.append(f"expected mqtt.msgtype occurrences ['3','3'], got {msgtypes}")
    else:
        notes.append("Field export shows exactly two PUBLISH (msgtype=3) occurrences on frame 4")

    if lens != ["28", "26"]:
        errors.append(f"expected mqtt.len occurrences ['28','26'], got {lens}")
    if topic_lens != ["13", "12"]:
        errors.append(f"expected mqtt.topic_len occurrences ['13','12'], got {topic_lens}")
    if len(qoses) != 2 or not all(as_zero(q) for q in qoses):
        errors.append(f"expected both mqtt.qos=0, got {qoses}")
    if len(dups) != 2 or not all(as_zero(d) for d in dups):
        errors.append(f"expected both mqtt.dupflag false/0, got {dups}")
    if len(retains) != 2 or not all(as_zero(r) for r in retains):
        errors.append(f"expected both mqtt.retain false/0, got {retains}")

    if not occurrence_summary.get("pdu_a_topic_match"):
        errors.append("PDU A topic does not match expected synthetic constant via TShark field export")
    if not occurrence_summary.get("pdu_b_topic_match"):
        errors.append("PDU B topic does not match expected synthetic constant via TShark field export")
    if not occurrence_summary.get("pdu_a_payload_match"):
        errors.append("PDU A payload does not match expected synthetic constant via TShark field export")
    if not occurrence_summary.get("pdu_b_payload_match"):
        errors.append("PDU B payload does not match expected synthetic constant via TShark field export")

    if json_pdu_count != 2:
        # Some TShark versions may emit one mqtt object with multi-value fields; note carefully.
        notes.append(
            f"JSON mqtt object count is {json_pdu_count} (may differ from field occurrence count "
            f"depending on how this TShark version nests repeated PDUs)"
        )
        if field_pdu_count == 2 and pdml_pdu_count == 2:
            notes.append("JSON object count mismatch tolerated only if field+PDML both show 2 PDUs")
        else:
            errors.append(
                f"expected 2 distinct MQTT PDUs in JSON and/or corroborating PDML; "
                f"json={json_pdu_count} pdml={pdml_pdu_count} fields={field_pdu_count}"
            )
    else:
        notes.append("JSON layer tree contains exactly 2 MQTT PDU objects")

    if pdml_pdu_count != 2:
        errors.append(f"expected 2 PDML <proto name=\"mqtt\"> blocks, found {pdml_pdu_count}")
    else:
        notes.append("PDML contains exactly 2 mqtt protocol blocks")

    if mqtt_matching_frame_numbers != ["4"]:
        errors.append(f"expected -Y mqtt to match only frame 4, got {mqtt_matching_frame_numbers}")
    else:
        notes.append("Both PDUs belong to the same TCP data segment (frame 4)")

    # Confirm no duplicate beyond the two expected
    if field_pdu_count == 2 and msgtypes == ["3", "3"] and pdml_pdu_count == 2:
        independently_verified_two_pdus = True
        notes.append("TShark independently verified exactly two separate MQTT PUBLISH PDUs in one TCP segment")

    warnings = [line for line in warning_expert.stdout.splitlines() if line.strip()]
    expert_errors = [line for line in error_expert.stdout.splitlines() if line.strip()]
    meaningful_warnings = meaningful_expert_lines(warnings)
    meaningful_errors = meaningful_expert_lines(expert_errors)
    if meaningful_errors:
        errors.append("TShark reported expert error records")
    if meaningful_warnings:
        errors.append(f"TShark reported unexpected expert warnings: {meaningful_warnings}")

    if independently_verified_two_pdus and not errors:
        status = "PASS"
    elif errors:
        status = "FAIL"
    else:
        status = "PARTIAL"

    result = {
        "fixture_id": "FIX-03_multiple_pdus_one_segment",
        "validator": "TShark independent multi-PDU dissection",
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
            "mqtt_pdml_export": pdml_command[1:],
        },
        "counts": {
            "decoded_frame_count": len(rows),
            "tcp_data_segments_expected": 1,
            "mqtt_display_filter_matching_frames": len(mqtt_matching_frame_numbers),
            "mqtt_display_filter_matching_frame_numbers": mqtt_matching_frame_numbers,
            "mqtt_msgtype_field_occurrences": field_pdu_count,
            "mqtt_pdu_objects_in_json": json_pdu_count,
            "mqtt_proto_blocks_in_pdml": pdml_pdu_count,
        },
        "actual": {
            "tcp_sequence_acknowledgement_length_mismatches": tcp_mismatches,
            "occurrence_summary": occurrence_summary,
            "json_field_summaries": [
                {
                    "msgtype": s.get("msgtype"),
                    "len": s.get("len"),
                    "qos": s.get("qos"),
                    "dupflag": s.get("dupflag"),
                    "retain": s.get("retain"),
                    "topic_len": s.get("topic_len"),
                    "topic_match_alpha": s.get("topic_match_alpha"),
                    "topic_match_beta": s.get("topic_match_beta"),
                    "payload_match_alpha": s.get("payload_match_alpha"),
                    "payload_match_beta": s.get("payload_match_beta"),
                }
                for s in json_field_summaries
            ],
        },
        "tshark_independently_verified_two_separate_pdus": independently_verified_two_pdus,
        "expert": {
            "warnings_raw": warnings,
            "errors_raw": expert_errors,
            "meaningful_warnings": meaningful_warnings,
            "meaningful_errors": meaningful_errors,
        },
        "stderr": {
            "full_capture": fields.stderr.splitlines(),
            "json": json_export.stderr.splitlines(),
            "pdml": pdml_export.stderr.splitlines(),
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
        raise SystemExit(f"FIX-03 TShark validation {status}: " + "; ".join(errors or notes))


if __name__ == "__main__":
    main()
