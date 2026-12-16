"""Does MQTT eligibility hide malformed traffic?

Four measurements, all read-only:

1. CSV level - split every small MQTTset class CSV into
   (a) TCP segment without payload,
   (b) payload with a decoded MQTT message,
   (c) payload without any decoded MQTT message,
   using the production rule in ``backend.eligibility``.
2. Packet level - the same split on ``malformed.pcap`` and the golden fixtures
   with the installed TShark, which is the tool that produced the CSVs.
3. Boundary tests - payloads TShark cannot decode as MQTT (truncated PDU,
   random bytes, HTTP text on port 1883), so the rule is observed on traffic
   that really is undecodable instead of being assumed.
4. End to end - ``backend.batch.analyse_csv`` on ``malformed.csv``, to reproduce
   the demonstration counts and to show that not-eligible rows are reported.

Run with the project interpreter:

    .venv\\Scripts\\python.exe experiments/submission/malformed_eligibility_probe.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.batch import analyse_csv  # noqa: E402
from backend.eligibility import MQTT_FEATURES, assess_frame  # noqa: E402
from backend.model import load_artifacts  # noqa: E402

TSHARK = Path(r"C:\Program Files\Wireshark\tshark.exe")
TEXT2PCAP = Path(r"C:\Program Files\Wireshark\text2pcap.exe")

CLASS_CSVS = [
    ROOT / "data/Data/CSV/bruteforce.csv",
    ROOT / "data/Data/CSV/flood.csv",
    ROOT / "data/Data/CSV/malformed.csv",
    ROOT / "data/Data/CSV/slowite.csv",
    ROOT / "data/Data/CSV/malaria.csv",
]
MALFORMED_CSV = ROOT / "data/Data/CSV/malformed.csv"
MALFORMED_PCAP = ROOT / "recovery/mqqset_original/Data/PCAP/malformed.pcap"
FIXTURES = sorted((ROOT / "experiments/phase_3b_golden_fixtures/fixtures").glob("FIX-*/traffic.pcap"))

#: Payloads that go through text2pcap as one TCP segment each, on port 1883.
BOUNDARY_CASES = {
    # Fixed header readable, body truncated: TShark waits for the rest of the PDU.
    "truncated_connect": "10 0c 00 04 4d 51 54 54",
    # Nothing that looks like an MQTT fixed header.
    "random_bytes": "ff fe ff fe ff fe ff fe ff fe ff fe ff fe ff fe",
    "http_text_on_1883": "47 45 54 20 2f 20 48 54 54 50 2f 31 2e 31 0d 0a 0d 0a",
    # Deliberately broken MQTT: reserved message type 0, then a bad protocol name.
    "reserved_msgtype_zero": "00 00",
    "bad_protocol_name": "10 0c 00 04 4d 51 54 58 04 02 00 3c",
}


def _tshark_fields(pcap: Path, display_filter: str) -> pd.DataFrame:
    """One row per frame with the saved MQTT fields plus payload and malformed flags."""
    command = [
        str(TSHARK),
        "-r",
        str(pcap),
        "-Y",
        display_filter,
        "-T",
        "fields",
        "-E",
        "separator=/t",
        "-E",
        "occurrence=f",
        "-e",
        "frame.number",
        "-e",
        "tcp.len",
        "-e",
        "tcp.flags",
        "-e",
        "_ws.malformed",
    ]
    for name in MQTT_FEATURES:
        command += ["-e", name]
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    columns = ["frame.number", "tcp.len", "tcp.flags", "_ws.malformed", *MQTT_FEATURES]
    rows = [line.split("\t") for line in completed.stdout.splitlines() if line.strip()]
    frame = pd.DataFrame(rows, columns=columns)
    frame["tcp.len"] = pd.to_numeric(frame["tcp.len"], errors="coerce")
    return frame


def _split(frame: pd.DataFrame) -> dict:
    """Apply the production rule to a frame table and count the four outcomes."""
    eligibility = assess_frame(frame[["tcp.len", *MQTT_FEATURES]].reset_index(drop=True))
    statuses = pd.Series([item.status for item in eligibility])
    malformed = frame["_ws.malformed"].fillna("").astype(str).str.strip().ne("")
    zero_payload = frame["tcp.len"].eq(0)
    payload = frame["tcp.len"].gt(0)
    decoded = statuses.eq("mqtt")
    return {
        "frames": int(len(frame)),
        "zero_payload": int((zero_payload).sum()),
        "payload_with_decoded_mqtt": int((payload & decoded).sum()),
        "payload_without_decoded_mqtt": int((payload & ~decoded).sum()),
        "wireshark_malformed_flag": int(malformed.sum()),
        "wireshark_malformed_flag_with_payload": int((malformed & payload).sum()),
        "undecoded_payload_tcp_flags": (
            frame.loc[payload & ~decoded, "tcp.flags"].value_counts().to_dict()
        ),
    }


def measure_csv(path: Path) -> dict:
    """Four-way split of a raw MQTTset class CSV using the production rule."""
    frame = pd.read_csv(path, dtype=str, low_memory=False)
    mqtt_columns = [name for name in frame.columns if name.startswith("mqtt.")]
    schema_columns = ["tcp.len", *[name for name in MQTT_FEATURES if name in frame.columns]]
    eligibility = assess_frame(frame[schema_columns].reset_index(drop=True))
    statuses = pd.Series([item.status for item in eligibility])

    # Independent check: did TShark write any MQTT cell at all for this row?
    any_mqtt_cell = frame[mqtt_columns].apply(
        lambda series: series.fillna("").astype(str).str.strip().ne("")
        & series.fillna("").astype(str).str.strip().ne("0"),
    ).any(axis=1)

    tcp_len = pd.to_numeric(frame["tcp.len"], errors="coerce")
    decoded = statuses.eq("mqtt")
    payload = tcp_len.gt(0)
    msgtypes = pd.to_numeric(frame.get("mqtt.msgtype"), errors="coerce")
    return {
        "file": path.name,
        "rows": int(len(frame)),
        "zero_payload": int(tcp_len.eq(0).sum()),
        "payload_with_decoded_mqtt": int((payload & decoded).sum()),
        "payload_without_decoded_mqtt": int((payload & ~decoded).sum()),
        "undetermined_tcp_len": int(tcp_len.isna().sum()),
        "rows_with_any_mqtt_cell": int(any_mqtt_cell.sum()),
        # A row the rule calls "payload without MQTT" yet TShark did write an MQTT
        # cell would be a real blind spot in the rule.
        "rule_blind_spots": int((payload & ~decoded & any_mqtt_cell).sum()),
        "msgtype_counts": {
            str(int(key)) if key == key else "NaN": int(value)
            for key, value in msgtypes[payload & decoded].value_counts().head(12).items()
        },
        "tcp_flags_unclassified": frame.loc[payload & ~decoded, "tcp.flags"]
        .fillna("")
        .value_counts()
        .head(8)
        .to_dict(),
    }


def measure_boundary_cases() -> list[dict]:
    """Build undecodable payloads and observe what TShark and the rule do with them."""
    results: list[dict] = []
    with tempfile.TemporaryDirectory() as directory:
        workspace = Path(directory)
        for name, payload in BOUNDARY_CASES.items():
            dump = workspace / f"{name}.txt"
            pcap = workspace / f"{name}.pcap"
            dump.write_text(f"000000 {payload}\n", encoding="utf-8")
            subprocess.run(
                [str(TEXT2PCAP), "-q", "-T", "50000,1883", str(dump), str(pcap)],
                capture_output=True,
                text=True,
                check=True,
            )
            tcp_frames = _tshark_fields(pcap, "tcp")
            mqtt_frames = _tshark_fields(pcap, "mqtt")
            split = _split(tcp_frames)
            results.append(
                {
                    "case": name,
                    "payload_bytes": len(payload.split()),
                    "frames_seen_with_tcp_filter": split["frames"],
                    "frames_extracted_with_default_mqtt_filter": int(len(mqtt_frames)),
                    "payload_with_decoded_mqtt": split["payload_with_decoded_mqtt"],
                    "payload_without_decoded_mqtt": split["payload_without_decoded_mqtt"],
                    "wireshark_malformed_flag": split["wireshark_malformed_flag"],
                    "msgtype_read_by_tshark": (
                        tcp_frames["mqtt.msgtype"].replace("", pd.NA).dropna().tolist()
                    ),
                }
            )
    return results


def measure_end_to_end() -> dict:
    """Reproduce the demonstration counts and inspect the not-eligible records."""
    artifacts = load_artifacts()
    text = MALFORMED_CSV.read_text(encoding="utf-8", errors="replace")
    summary = analyse_csv(
        text,
        artifacts,
        file_name=MALFORMED_CSV.name,
        max_result_rows=50_000,
        max_rejected_rows=500,
    )
    not_eligible = [record for record in summary.records if record.status == "not_eligible"]
    classified = [record for record in summary.records if record.status == "classified"]
    return {
        "total_records": summary.total_records,
        "classified_records": summary.classified_records,
        "not_eligible_records": summary.not_eligible_records,
        "rejected_records": summary.rejected_records,
        "error_records": summary.error_records,
        "accounting_identity_holds": (
            summary.classified_records
            + summary.not_eligible_records
            + summary.rejected_records
            + summary.error_records
            == summary.total_records
        ),
        "eligibility_counts": summary.eligibility_counts,
        "prediction_counts": summary.prediction_counts,
        "ineligible_prediction_counts": summary.ineligible_prediction_counts,
        "record_rows_present": int(len(summary.records)),
        "not_eligible_rows_kept_with_prediction": int(
            sum(1 for record in not_eligible if record.prediction)
        ),
        "not_eligible_sample": [
            {
                "row_number": record.row_number,
                "eligibility": record.eligibility,
                "prediction": record.prediction,
                "status": record.status,
            }
            for record in not_eligible[:3]
        ],
        "classified_sample": [
            {
                "row_number": record.row_number,
                "eligibility": record.eligibility,
                "prediction": record.prediction,
                "status": record.status,
            }
            for record in classified[:3]
        ],
    }


def main() -> dict:
    report = {
        "tshark": subprocess.run(
            [str(TSHARK), "--version"], capture_output=True, text=True, check=True
        ).stdout.splitlines()[0],
        "class_csv_split": [measure_csv(path) for path in CLASS_CSVS if path.exists()],
        "malformed_pcap": {
            "path": str(MALFORMED_PCAP.relative_to(ROOT)),
            **_split(_tshark_fields(MALFORMED_PCAP, "tcp")),
        },
        "golden_fixtures": {
            pcap.parent.name: _split(_tshark_fields(pcap, "tcp")) for pcap in FIXTURES
        },
        "boundary_cases": measure_boundary_cases(),
        "end_to_end_malformed_csv": measure_end_to_end(),
    }
    output = ROOT / "experiments/submission/malformed_eligibility_probe.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\nwritten: {output}")
    return report


if __name__ == "__main__":
    main()
