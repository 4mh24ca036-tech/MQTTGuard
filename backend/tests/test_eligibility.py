"""Eligibility rules and value canonicalisation, checked against real data.

The eligibility fixture is shared with the dashboard so the Python rules and the
TypeScript mirror are asserted against the same expectations.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from backend.canonicalize import (
    FILL_TOKENS,
    canonicalisable_features,
    canonicalise_frame,
    canonicalise_text,
    feature_schemas,
    text_features,
    unsupported_rows,
)
from backend.eligibility import (
    DETAILS,
    LABELS,
    MQTT,
    MQTT_FEATURES,
    NOT_ELIGIBLE_STATUSES,
    NO_PAYLOAD,
    STATUSES,
    UNDETERMINED,
    assess,
    assess_frame,
    describe,
    is_signal,
)
from backend.model import ModelArtifacts

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "models" / "rf_baseline_seed7" / "20261015_151127"
CASES = json.loads((Path(__file__).parent / "fixtures" / "eligibility_cases.json").read_text())
CSV_DIR = ROOT / "recovery" / "mqqset_original" / "Data" / "CSV"


@pytest.fixture(scope="module")
def real_artifacts():
    if not (MODEL_DIR / "frozen_pipeline.joblib").is_file():
        pytest.skip("saved baseline artifacts are not available")
    from backend.model import load_artifacts

    return load_artifacts()


@pytest.mark.parametrize("case", CASES["cases"], ids=[case["name"] for case in CASES["cases"]])
def test_assess_matches_the_shared_fixture(case):
    result = assess(case["values"])
    assert result.status == case["expected"]
    assert result.eligible == (case["expected"] not in NOT_ELIGIBLE_STATUSES)
    assert result.label and result.detail


def test_every_status_has_a_label_and_a_detail():
    assert set(STATUSES) == set(LABELS) == set(DETAILS)
    for status in STATUSES:
        label, detail = describe(status)
        assert label and detail


def test_unknown_status_falls_back_to_undetermined():
    label, detail = describe("not-a-status")
    assert (label, detail) == (LABELS[UNDETERMINED], DETAILS[UNDETERMINED])


def test_not_eligible_statuses_never_claim_mqtt_evidence():
    assert set(NOT_ELIGIBLE_STATUSES) == {"no_payload", "payload_without_mqtt", "invalid_mqtt"}
    assert assess({"tcp.len": 0}).status == "no_payload"
    assert not assess({"tcp.len": 0}).eligible
    assert assess({"tcp.len": 10}).status == "payload_without_mqtt"
    assert not assess({"tcp.len": 10}).eligible
    assert assess({"tcp.len": 0, "mqtt.msgtype": 2}).status == "invalid_mqtt"
    assert not assess({"tcp.len": 0, "mqtt.msgtype": 2}).eligible


@pytest.mark.parametrize(
    "value, expected",
    [
        (None, False),
        ("", False),
        ("   ", False),
        (0, False),
        (0.0, False),
        ("0", False),
        ("0.0", False),
        (float("nan"), False),
        (1, True),
        (0.5, True),
        ("MQTT", True),
        ("0x00000010", True),
        (True, True),
    ],
)
def test_is_signal_treats_absence_and_zero_as_no_observation(value, expected):
    assert is_signal(value) is expected


def test_missing_tcp_length_is_undetermined_not_eligible_or_rejected():
    result = assess({"mqtt.msgtype": 3})
    assert result.status == UNDETERMINED
    # The prediction stays available: only the MQTT interpretation is withheld.
    assert result.eligible is True
    assert "does not expose tcp.len" in result.detail


def test_mqtt_detail_names_the_message_type():
    detail = assess({"tcp.len": 10, "mqtt.msgtype": 3}).detail
    assert "type 3" in detail


def test_mqtt_feature_list_covers_the_saved_schema(real_artifacts):
    assert set(MQTT_FEATURES) <= set(real_artifacts.features)
    assert len(MQTT_FEATURES) == 30


def test_assess_frame_agrees_with_assess_on_real_rows(real_artifacts):
    path = CSV_DIR / "flood.csv"
    if not path.is_file():
        pytest.skip("sample CSV is not available")

    frame = pd.read_csv(path, nrows=200, low_memory=False)[real_artifacts.features]
    vectorised = assess_frame(frame)
    for position, row in enumerate(frame.to_dict("records")):
        single = assess(row)
        assert vectorised[position].status == single.status
        assert vectorised[position].eligible == single.eligible


def test_assess_frame_without_tcp_len_is_all_undetermined():
    frame = pd.DataFrame([{"feature_a": 1}, {"feature_a": 2}])
    results = assess_frame(frame)
    assert [result.status for result in results] == [UNDETERMINED, UNDETERMINED]
    assert all(result.eligible for result in results)


def test_real_flood_file_splits_into_mqtt_and_payload_free_rows(real_artifacts):
    path = CSV_DIR / "flood.csv"
    if not path.is_file():
        pytest.skip("sample CSV is not available")

    frame = pd.read_csv(path, nrows=613, low_memory=False)[real_artifacts.features]
    statuses = [result.status for result in assess_frame(frame)]
    assert MQTT in statuses
    assert NO_PAYLOAD in statuses
    # Measured on the whole file: every row is either an MQTT message or a bare
    # TCP segment; nothing else is claimed.
    assert set(statuses) <= {MQTT, NO_PAYLOAD}


def test_canonicalisation_is_limited_to_features_the_vocabulary_supports(real_artifacts):
    schemas = feature_schemas(real_artifacts)
    assert set(schemas) == set(real_artifacts.features)
    # tcp.flags holds hex text and never the numeric fill category, so the fill
    # token "0" must not silently become 0 for it.
    assert schemas["tcp.flags"].numeric_only is False
    assert schemas["tcp.flags"].has_numeric_zero is False
    # MQTT text fields carry the fill category as a number and are read as text.
    assert schemas["mqtt.conflags"].has_numeric_zero is True
    assert "mqtt.conflags" in text_features(real_artifacts)
    assert "tcp.flags" in text_features(real_artifacts)
    # Numeric-only features are deliberately absent from text_features: reading
    # them as strings would turn counts and lengths into categories.
    assert "tcp.len" not in text_features(real_artifacts)
    assert "tcp.len" in canonicalisable_features(real_artifacts)


def test_canonicalise_value_maps_only_categories_the_model_knows(real_artifacts):
    key = "mqtt.conflags"
    assert canonicalise_text(key, "0", real_artifacts) == 0
    assert canonicalise_text(key, "0.0", real_artifacts) == 0
    # An exact saved category is preserved untouched.
    assert canonicalise_text(key, "0x00000002", real_artifacts) == "0x00000002"
    # Values outside the vocabulary are left alone so the encoder still refuses them.
    assert canonicalise_text(key, "0x000000ff", real_artifacts) == "0x000000ff"
    # Blank cells are pandas' missing value, not a category.
    assert canonicalise_text(key, "", real_artifacts) == ""


def test_canonicalise_value_restores_integer_text_for_float_cells(real_artifacts):
    # The FINAL_CSV files round-trip a text payload such as "31" through float.
    assert canonicalise_text("mqtt.msg", "31.0", real_artifacts) == "31"
    assert canonicalise_text("mqtt.msg", 31.0, real_artifacts) == "31"
    # A payload with no saved category stays unknown instead of becoming a number.
    assert canonicalise_text("mqtt.msg", "999999.0", real_artifacts) == "999999.0"


def test_canonicalise_value_leaves_hex_text_intact(real_artifacts):
    assert canonicalise_text("tcp.flags", "0x00000010", real_artifacts) == "0x00000010"
    assert canonicalise_text("tcp.flags", "0", real_artifacts) == "0"


def test_fill_tokens_are_the_document_spellings():
    assert FILL_TOKENS == {"0", "0.0"}


def test_fill_tokens_never_change_a_prediction(real_artifacts):
    """A blank cell and the text '0' must reach the encoder as the same value."""
    path = CSV_DIR / "malaria.csv"
    if not path.is_file():
        pytest.skip("sample CSV is not available")

    frame = pd.read_csv(path, nrows=400, low_memory=False)
    frame = frame[frame["mqtt.msgtype"].notna()].head(3)
    assert len(frame) == 3

    baseline = real_artifacts.pipeline.predict(frame[real_artifacts.features])
    with_zeros = frame.fillna(0)
    assert list(real_artifacts.pipeline.predict(with_zeros[real_artifacts.features])) == list(baseline)

    text_zeros = frame.astype(object).where(frame.notna(), "0")
    text_zeros, normalised = canonicalise_frame(text_zeros, real_artifacts)
    assert normalised, "the fill tokens must have been rewritten for this row"
    assert list(real_artifacts.pipeline.predict(text_zeros[real_artifacts.features])) == list(baseline)


def test_unsupported_rows_matches_the_frozen_encoder(real_artifacts):
    """The vectorised check must name exactly the rows the encoder refuses."""
    path = CSV_DIR / "malaria.csv"
    if not path.is_file():
        pytest.skip("sample CSV is not available")

    frame = pd.read_csv(path, nrows=60, low_memory=False)[real_artifacts.features]
    # Force a value the vocabulary cannot contain.
    frame = frame.copy()
    frame.iloc[7, frame.columns.get_loc("mqtt.conflags")] = "0xdeadbeef"

    unsupported, reasons = unsupported_rows(frame, real_artifacts)
    assert unsupported.count(True) == 1
    assert unsupported.index(True) == 7
    assert "mqtt.conflags" in reasons[7]

    for position in range(len(frame)):
        try:
            real_artifacts.pipeline.predict(frame.iloc[[position]])
        except (ValueError, TypeError) as error:
            assert unsupported[position], position
            assert str(error).splitlines()[0][:300] == reasons[position]
        else:
            assert not unsupported[position], position


def test_unsupported_rows_treats_blank_like_fillna_zero(real_artifacts):
    frame = pd.read_csv(CSV_DIR / "flood.csv", nrows=5, low_memory=False)[
        real_artifacts.features
    ]
    blank = frame.copy()
    blank["mqtt.conflags"] = None
    unsupported, _ = unsupported_rows(blank, real_artifacts)
    # mqtt.conflags has 0 in its vocabulary, so a blank cell is accepted.
    assert not any(unsupported)


def test_unsupported_rows_without_a_schema_reports_nothing():
    artifacts = ModelArtifacts(pipeline=object(), features=["feature_a"], label_mapping={"a": 0})
    frame = pd.DataFrame([{"feature_a": 1}, {"feature_a": 2}])
    unsupported, reasons = unsupported_rows(frame, artifacts)
    assert unsupported == [False, False]
    assert reasons == [None, None]
