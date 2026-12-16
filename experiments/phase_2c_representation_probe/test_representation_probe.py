import importlib.util
from pathlib import Path

import pandas as pd


MODULE_PATH = Path(__file__).with_name("representation_probe.py")
SPEC = importlib.util.spec_from_file_location("representation_probe", MODULE_PATH)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


def test_hex_conversion_uses_existing_equal_integer_category():
    converted, details = probe.convert_hex(
        "0x0018", ["0x00000010", "0x00000018", "0x00000020"]
    )

    assert converted == "0x00000018"
    assert details["status"] == "converted"
    assert details["parsed_integer"] == details["target_integer"] == 24


def test_hex_conversion_rejects_malformed_and_unseen_values():
    malformed, malformed_details = probe.convert_hex("0x0g", ["0x00000000"])
    unseen, unseen_details = probe.convert_hex("0x02", ["0x00000010"])

    assert malformed == "0x0g"
    assert malformed_details["status"] == "rejected"
    assert unseen == "0x02"
    assert unseen_details["status"] == "unseen"


def test_numeric_conversion_uses_manifest_dtype_and_rejects_invalid_values():
    integer, integer_details = probe.convert_numeric("14", "int64")
    floating, floating_details = probe.convert_numeric("0.00123456789", "float64")
    fractional_integer, fractional_details = probe.convert_numeric("1.2", "int64")
    decimal_integer, decimal_details = probe.convert_numeric("1.0", "int64")
    nonfinite, nonfinite_details = probe.convert_numeric("inf", "float64")
    malformed, malformed_details = probe.convert_numeric("abc", "float64")

    assert integer == 14 and isinstance(integer, int)
    assert integer_details["status"] == "converted"
    assert floating == 0.00123456789
    assert floating_details["status"] == "converted"
    assert fractional_integer == "1.2"
    assert fractional_details["status"] == "rejected"
    assert decimal_integer == "1.0"
    assert decimal_details["status"] == "rejected"
    assert nonfinite == "inf"
    assert nonfinite_details["status"] == "rejected"
    assert malformed == "abc"
    assert malformed_details["status"] == "rejected"


def test_boolean_conversion_is_explicit_and_does_not_force_category_match():
    false_value, false_details = probe.convert_boolean("False")
    true_value, true_details = probe.convert_boolean("True")
    invalid, invalid_details = probe.convert_boolean("not-a-bool")
    assert false_value == 0.0 and false_details["status"] == "converted"
    assert true_value == 1.0 and true_details["status"] == "converted"
    assert invalid == "not-a-bool"
    assert invalid_details["status"] == "rejected"
    assert not probe._category_match(true_value, [0.0])


def test_empty_values_and_unknown_payloads_remain_unchanged():
    empty, empty_details = probe.convert_numeric("", "float64")
    payload = "deadbeef"
    assert empty == ""
    assert empty_details["status"] == "preserved_empty"
    assert not probe._category_match(payload, ["0", "known-payload"])


def test_real_probe_preserves_payload_and_does_not_round_timing(tmp_path):
    features = ["tcp.time_delta", "tcp.len", "mqtt.msg"]
    original = pd.DataFrame(
        {
            "tcp.time_delta": ["0.000000123456", "0.5"],
            "tcp.len": ["12", "13"],
            "mqtt.msg": ["unknown-payload", ""],
        }
    )
    categories = {
        "tcp.time_delta": [0.5],
        "tcp.len": [12, 13],
        "mqtt.msg": ["known-payload", 0.0],
    }
    transformed, _ = probe._stage_transform(
        original,
        features,
        {"tcp.time_delta": "float64", "tcp.len": "int64"},
        categories,
        {"numeric"},
    )

    assert transformed.loc[0, "tcp.time_delta"] == 0.000000123456
    assert transformed.loc[0, "mqtt.msg"] == "unknown-payload"
    assert transformed.loc[1, "mqtt.msg"] == ""


def test_end_to_end_report_has_stages_and_only_experiment_outputs(tmp_path):
    result = probe.run_probe(output_dir=tmp_path)

    assert result["prediction_api_called"] is False
    assert result["predictions_made"] is False
    assert set(result["experiments"]) == {"A", "B"}
    for experiment in ("A", "B"):
        stages = result["experiments"][experiment]["stages"]
        assert stages["original"]["compatible_records"] == 0
        assert stages["after_all_supported_conversions"]["compatible_records"] == 0
    assert (tmp_path / "transformed_test_a.csv").is_file()
    assert (tmp_path / "transformed_test_b.csv").is_file()
    assert (tmp_path / "representation_probe_summary.json").is_file()
    assert (tmp_path / "PHASE_2C_REPRESENTATION_PROBE_REPORT.md").is_file()
