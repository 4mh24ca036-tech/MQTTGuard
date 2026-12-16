"""Batch accounting, eligibility reporting and CSV representation consistency.

These tests use the real saved artifacts and the real class CSVs. They never fit
or modify the model; they only check how uploaded rows are counted, classified
and reported.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from backend.batch import analyse_csv
from backend.eligibility import MQTT, NOT_ELIGIBLE_STATUSES, STATUSES
from backend.model import InvalidFeaturesError, ModelArtifacts, predict_class

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "models" / "rf_baseline_seed7" / "20261015_151127"
CSV_DIR = ROOT / "recovery" / "mqqset_original" / "Data" / "CSV"
FINAL_DIR = ROOT / "recovery" / "mqqset_original" / "Data" / "FINAL_CSV"

# legitimate_1w.csv is 3.1 GB; it is not sampled here on purpose.
DATASETS = ("bruteforce", "flood", "malaria", "malformed", "slowite")


@pytest.fixture(scope="module")
def artifacts():
    if not (MODEL_DIR / "frozen_pipeline.joblib").is_file():
        pytest.skip("saved baseline artifacts are not available")
    from backend.model import load_artifacts

    return load_artifacts()


def sample_text(name: str, rows: int = 200) -> str:
    path = CSV_DIR / f"{name}.csv"
    if not path.is_file():
        pytest.skip(f"{path.name} is not available")
    return pd.read_csv(path, nrows=rows, low_memory=False).to_csv(index=False)


def reconciled(summary) -> bool:
    return (
        summary.classified_records
        + summary.rejected_records
        + summary.not_eligible_records
        + summary.error_records
        == summary.total_records
    )


@pytest.mark.parametrize("name", DATASETS)
def test_every_uploaded_row_is_accounted_for_exactly_once(artifacts, name):
    summary = analyse_csv(sample_text(name), artifacts, file_name=f"{name}.csv")

    assert summary.total_records > 0
    assert reconciled(summary), "the four outcome buckets must add up to the input"
    assert sum(summary.eligibility_counts.values()) == summary.total_records
    assert [record.row_number for record in summary.records] == list(
        range(1, summary.total_records + 1)
    )
    for record in summary.records:
        assert record.status in ("classified", "rejected", "not_eligible", "error")
        assert record.eligibility in STATUSES
        assert record.eligibility_detail


@pytest.mark.parametrize("name", DATASETS)
def test_classified_rows_all_carry_mqtt_evidence(artifacts, name):
    summary = analyse_csv(sample_text(name), artifacts, file_name=f"{name}.csv")

    for record in summary.records:
        if record.status == "classified":
            assert record.eligibility == MQTT
            assert record.prediction is not None
        elif record.status == "not_eligible":
            assert record.eligibility in NOT_ELIGIBLE_STATUSES
            # The model output stays available for technical review.
            assert record.prediction is not None
        elif record.status == "rejected":
            assert record.rejection_reason


@pytest.mark.parametrize("name", DATASETS)
def test_prediction_counts_match_the_reported_rows(artifacts, name):
    summary = analyse_csv(sample_text(name), artifacts, file_name=f"{name}.csv")

    counted = {label: 0 for label in artifacts.label_mapping}
    for record in summary.records:
        if record.status == "classified":
            counted[record.prediction] += 1
    assert counted == summary.prediction_counts
    assert sum(summary.ineligible_prediction_counts.values()) == summary.not_eligible_records


def test_flood_sample_separates_mqtt_messages_from_bare_tcp_segments(artifacts):
    summary = analyse_csv(sample_text("flood", rows=613), artifacts, file_name="flood.csv")

    assert summary.eligibility_counts[MQTT] > 0
    assert summary.eligibility_counts["no_payload"] > 0
    assert summary.classified_records > 0
    assert summary.not_eligible_records > 0
    assert summary.rejected_records == 0


def test_test30_reduced_is_readable_after_canonicalisation(artifacts):
    path = FINAL_DIR / "test30_reduced.csv"
    if not path.is_file():
        pytest.skip("test30_reduced.csv is not available")

    text = "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[:301]) + "\n"
    summary = analyse_csv(text, artifacts, file_name=path.name)

    assert summary.total_records == 300
    assert summary.rejected_records == 0
    assert reconciled(summary)
    assert summary.normalised_values, "fill tokens should have been rewritten"
    assert summary.classified_records + summary.not_eligible_records == 300


def test_without_canonicalisation_test30_reduced_is_still_rejected(artifacts):
    """Documents the representation problem the canonicaliser fixes."""
    path = FINAL_DIR / "test30_reduced.csv"
    if not path.is_file():
        pytest.skip("test30_reduced.csv is not available")

    text = "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[:41]) + "\n"
    summary = analyse_csv(text, artifacts, file_name=path.name, canonicalise=False)

    assert summary.classified_records == 0
    assert summary.rejected_records == summary.total_records
    assert "Unseen category" in summary.rejected[0].reason
    assert summary.normalised_values == {}
    assert reconciled(summary)


def test_blank_and_fill_token_rows_produce_the_same_result(artifacts):
    """The same record written with blanks and with '0' must not change."""
    path = CSV_DIR / "malaria.csv"
    if not path.is_file():
        pytest.skip("malaria.csv is not available")

    frame = pd.read_csv(path, nrows=400, low_memory=False)
    frame = frame[frame["mqtt.msgtype"].notna()].head(1)

    blank_csv = frame.to_csv(index=False)
    zero_csv = frame.astype(object).where(frame.notna(), "0").to_csv(index=False)
    decimal_csv = frame.fillna(0).to_csv(index=False)

    results = [
        analyse_csv(text, artifacts, file_name="variant.csv").records[0]
        for text in (blank_csv, zero_csv, decimal_csv)
    ]
    assert results[0].status == "classified"
    assert [(record.prediction, record.class_id) for record in results] == [
        (results[0].prediction, results[0].class_id)
    ] * 3


def test_batch_matches_the_single_row_endpoint_for_a_text_formatted_row(artifacts):
    """A CSV that spells numbers as text must classify like the JSON payload."""
    path = CSV_DIR / "malaria.csv"
    if not path.is_file():
        pytest.skip("malaria.csv is not available")

    frame = pd.read_csv(path, nrows=400, low_memory=False)
    row = frame[frame["mqtt.msgtype"].notna()].head(1)
    values = {
        name: (None if pd.isna(value) else value.item() if hasattr(value, "item") else value)
        for name, value in row.iloc[0].items()
    }
    expected = predict_class(
        artifacts, {name: values[name] for name in artifacts.features}
    )

    as_text = row.astype(object).map(lambda value: "" if pd.isna(value) else str(value))
    summary = analyse_csv(as_text.to_csv(index=False), artifacts, file_name="text.csv")

    record = summary.records[0]
    assert record.status == "classified"
    assert (record.prediction, record.class_id) == expected


def test_unsupported_category_is_reported_with_its_row_and_feature(artifacts):
    frame = pd.read_csv(CSV_DIR / "flood.csv", nrows=20, low_memory=False)
    frame = frame.copy()
    frame.iloc[4, frame.columns.get_loc("mqtt.conflags")] = "0xdeadbeef"

    summary = analyse_csv(frame.to_csv(index=False), artifacts, file_name="bad.csv")

    assert summary.total_records == 20
    assert summary.rejected_records == 1
    assert summary.rejected[0].row_number == 5
    assert "mqtt.conflags" in summary.rejected[0].reason
    assert summary.rejected[0].kind == "unsupported_value"
    assert reconciled(summary)
    # The refused row is still listed in the record table, with its reason.
    refused = summary.records[4]
    assert refused.status == "rejected"
    assert refused.rejection_reason == summary.rejected[0].reason


def test_records_carry_the_eligibility_verdict_for_export(artifacts):
    summary = analyse_csv(sample_text("flood", rows=50), artifacts, file_name="flood.csv")
    payload = summary.model_dump()

    for record in payload["records"]:
        for key in ("row_number", "status", "eligibility", "eligibility_detail"):
            assert key in record
    assert payload["mqtt_eligible_records"] >= payload["classified_records"]
    assert payload["rejected_truncated"] is False


def test_stub_model_without_tcp_len_still_classifies_everything():
    """Older or alternative models may not expose tcp.len; eligibility is unknown."""

    class StubPipeline:
        def predict(self, frame: pd.DataFrame) -> list[int]:
            return [3 for _ in range(len(frame))]

    artifacts = ModelArtifacts(StubPipeline(), ["feature_a"], {"legitimate": 3})
    summary = analyse_csv("feature_a\n1\n2\n", artifacts, file_name="stub.csv")

    assert summary.classified_records == 2
    assert summary.eligibility_counts["undetermined"] == 2
    assert summary.prediction_counts["legitimate"] == 2
    assert reconciled(summary)


def test_predict_class_still_rejects_missing_values(artifacts):
    values = {name: 0 for name in artifacts.features}
    values["tcp.flags"] = "0xdeadbeef"
    values["tcp.len"] = 10
    with pytest.raises((InvalidFeaturesError, ValueError)):
        predict_class(artifacts, values)
