import importlib.util
from pathlib import Path

import pandas as pd


MODULE_PATH = Path(__file__).with_name("phase_2d_investigation.py")
SPEC = importlib.util.spec_from_file_location("phase_2d_investigation", MODULE_PATH)
investigation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(investigation)


def test_decimal_places_preserves_written_precision_without_rounding():
    assert investigation.decimal_places("0.001333200") == 9
    assert investigation.decimal_places("1.2e-05") == 6
    assert investigation.decimal_places("not-a-number") is None


def test_timing_distribution_reports_exact_values_and_nulls():
    result = investigation.timing_distribution(
        ["0.000001", "0.000002", "0.000002", "", "inf"]
    )

    assert result["rows"] == 5
    assert result["null_or_empty_count"] == 1
    assert result["invalid_or_nonfinite_count"] == 1
    assert result["numeric_count"] == 3
    assert result["unique_numeric_values"] == 2
    assert result["minimum_seconds"] == 0.000001
    assert result["maximum_seconds"] == 0.000002
    assert result["median_seconds"] == 0.000002
    assert result["written_decimal_places_distribution"] == {"6": 3}


def test_payload_decoder_reports_bytes_and_utf8_without_mutating_value():
    value = "4d515454"
    original = value
    decoded = investigation.decode_hex_payload(value)

    assert value == original
    assert decoded["is_valid_hex"] is True
    assert decoded["byte_length"] == 4
    assert decoded["utf8_text"] == "MQTT"
    assert investigation.decode_hex_payload("zz")["is_valid_hex"] is False


def test_packet_key_normalizes_type_display_and_missing():
    assert investigation._packet_key(1.0) == "1"
    assert investigation._packet_key("2.0") == "2"
    assert investigation._packet_key("") == "<missing>"
    assert investigation._packet_key(float("nan")) == "<missing>"


def test_csv_scan_groups_field_presence_by_packet_type(tmp_path):
    rows = []
    for msgtype, conflag, conack, payload in [
        ("1", "0x00000002", "", ""),
        ("2", "", "0x00000000", ""),
        ("3", "", "", "2d3432"),
        ("", "", "", ""),
    ]:
        row = {field: "" for field in investigation.MQTT_FIELDS}
        row.update(
            {
                "tcp.time_delta": "0.000001200",
                "mqtt.msgtype": msgtype,
                "mqtt.conflags": conflag,
                "mqtt.conack.flags": conack,
                "mqtt.msg": payload,
            }
        )
        rows.append(row)
    path = tmp_path / "small.csv"
    pd.DataFrame(rows).to_csv(path, index=False)

    stats, summary = investigation._scan_csv(path, "test", chunksize=2)

    assert stats["rows"] == 4
    assert stats["timing"]["unique_numeric_values"] == 1
    assert stats["packet_type_counts"] == {
        "1": 1,
        "2": 1,
        "3": 1,
        "<missing>": 1,
    }
    assert stats["presence_by_packet_type"]["1"]["mqtt.conflags"]["present"] == 1
    assert stats["presence_by_packet_type"]["2"]["mqtt.conack.flags"]["present"] == 1
    assert stats["presence_by_packet_type"]["3"]["mqtt.msg"]["present"] == 1
    assert stats["payload_counts"]["2d3432"] == 1
    assert summary["mqtt_field_null_counts"]["mqtt.msg"] == 3
