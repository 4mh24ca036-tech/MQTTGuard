"""Tests for the batch CSV endpoint and its row-level reporting."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.batch import BatchSummary, InvalidCsvError, analyse_csv
from backend.eligibility import NOT_ELIGIBLE_STATUSES
from backend.main import create_app
from backend.model import ModelArtifacts


FEATURES = ["feature_a", "feature_b"]
LABELS = {"bruteforce": 0, "legitimate": 3}
MODEL_DIR = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "rf_baseline_seed7"
    / "20261015_151127"
)


class StubPipeline:
    """Rejects rows the way the frozen category encoder does."""

    def predict(self, frame: pd.DataFrame) -> list[int]:
        assert list(frame.columns) == FEATURES
        predictions: list[int] = []
        for _, row in frame.iterrows():
            if pd.isna(row["feature_a"]):
                raise ValueError("Unseen category in feature_a: [0]")
            predictions.append(3 if row["feature_a"] >= 0 else 0)
        return predictions


def make_artifacts() -> ModelArtifacts:
    return ModelArtifacts(StubPipeline(), FEATURES, LABELS)


def csv_text(rows: list[str], header: str = "feature_a,feature_b") -> str:
    return "\n".join([header, *rows]) + "\n"


@pytest.fixture
def client():
    app = create_app(model_loader=make_artifacts)
    with TestClient(app) as test_client:
        yield test_client


def test_batch_classifies_every_record(client):
    response = client.post(
        "/predict/batch",
        content=csv_text(["1,x", "2,y", "3,z"]).encode(),
        headers={"Content-Type": "text/csv"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_records"] == 3
    assert body["classified_records"] == 3
    assert body["rejected_records"] == 0
    assert body["prediction_counts"]["legitimate"] == 3
    assert body["legitimate_records"] == 3
    assert body["suspicious_records"] == 0
    assert [record["row_number"] for record in body["records"]] == [1, 2, 3]
    assert body["records_truncated"] is False


def test_batch_reports_rejected_rows_instead_of_dropping_them(client):
    response = client.post(
        "/predict/batch",
        content=csv_text(["1,x", ",y", "3,z"]).encode(),
        headers={"Content-Type": "text/csv"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_records"] == 3
    assert body["classified_records"] == 2
    assert body["rejected_records"] == 1
    assert body["records"][1]["status"] == "rejected"
    assert "Unseen category in feature_a" in body["records"][1]["rejection_reason"]
    # The rejection record keeps the encoder message plus why it failed and the
    # eligibility verdict, so a rejected row stays traceable in the export.
    assert body["rejected"] == [
        {
            "row_number": 2,
            "reason": "Unseen category in feature_a: [0]",
            "kind": "unsupported_value",
            "eligibility": "undetermined",
        }
    ]


def test_batch_rejects_csv_missing_required_features(client):
    response = client.post(
        "/predict/batch",
        content=csv_text(["1,x"], header="feature_a").encode(),
        headers={"Content-Type": "text/csv"},
    )

    assert response.status_code == 422
    assert "feature_b" in response.json()["detail"]


def test_batch_rejects_empty_upload(client):
    response = client.post(
        "/predict/batch",
        content=b"",
        headers={"Content-Type": "text/csv"},
    )

    assert response.status_code == 422
    assert "empty" in response.json()["detail"].lower()


def test_batch_reports_unavailable_model():
    app = create_app(model_loader=lambda: (_ for _ in ()).throw(FileNotFoundError()))
    with TestClient(app) as test_client:
        response = test_client.post(
            "/predict/batch",
            content=csv_text(["1,x"]).encode(),
            headers={"Content-Type": "text/csv"},
        )

    assert response.status_code == 503


def test_batch_keeps_file_name_and_label_column():
    text = csv_text(["1,x,flood", "2,y,legitimate"], header="feature_a,feature_b,target")
    summary = analyse_csv(text, make_artifacts(), file_name="sample.csv")

    assert summary.file_name == "sample.csv"
    assert summary.label_column == "target"
    assert [record.dataset_label for record in summary.records] == ["flood", "legitimate"]
    assert [record.prediction for record in summary.records] == ["legitimate", "legitimate"]


def test_batch_does_not_invent_labels_without_one_label_column():
    without_label = analyse_csv(csv_text(["1,x"]), make_artifacts(), file_name="a.csv")
    assert without_label.label_column is None
    assert without_label.records[0].dataset_label is None

    ambiguous = analyse_csv(
        csv_text(["1,x,flood,flood"], header="feature_a,feature_b,target,label"),
        make_artifacts(),
        file_name="b.csv",
    )
    assert ambiguous.label_column is None
    assert ambiguous.records[0].dataset_label is None


def test_batch_counts_all_records_when_result_rows_are_capped():
    summary = analyse_csv(
        csv_text(["1,x", "2,y", "3,z", "4,w"]),
        make_artifacts(),
        file_name="cap.csv",
        max_result_rows=2,
        chunk_size=2,
    )

    assert summary.total_records == 4
    assert summary.classified_records == 4
    assert len(summary.records) == 2
    assert summary.records_truncated is True
    assert summary.prediction_counts["legitimate"] == 4


def test_batch_chunk_boundaries_keep_row_numbers_contiguous():
    summary = analyse_csv(
        csv_text(["1,x", ",y", "3,z", "4,w", "5,v"]),
        make_artifacts(),
        file_name="chunks.csv",
        chunk_size=2,
    )

    assert [record.row_number for record in summary.records] == [1, 2, 3, 4, 5]
    assert [record.status for record in summary.records] == [
        "classified",
        "rejected",
        "classified",
        "classified",
        "classified",
    ]


def test_batch_rejects_unreadable_csv():
    with pytest.raises(InvalidCsvError):
        analyse_csv("", make_artifacts(), file_name="empty.csv")


@pytest.fixture(scope="module")
def real_artifacts():
    if not (MODEL_DIR / "frozen_pipeline.joblib").is_file():
        pytest.skip("saved baseline artifacts are not available")
    from backend.model import load_artifacts

    return load_artifacts()


def test_batch_matches_single_row_predictions_on_a_real_sample(real_artifacts):
    from backend.model import InvalidFeaturesError, predict_class

    sample_path = Path(__file__).resolve().parents[2] / "data" / "Data" / "CSV" / "bruteforce.csv"
    if not sample_path.is_file():
        pytest.skip("sample CSV is not available")

    frame = pd.read_csv(sample_path, nrows=20, low_memory=False)
    summary = analyse_csv(
        frame.to_csv(index=False), real_artifacts, file_name="bruteforce-sample.csv"
    )
    assert summary.total_records == len(frame)

    compared = 0
    for record, row in zip(summary.records, frame.to_dict("records")):
        # Blank CSV cells reach the encoder as NaN, exactly like a JSON null.
        values = {
            name: (None if pd.isna(value) else value) for name, value in row.items()
        }
        values = {name: values[name] for name in real_artifacts.features}
        try:
            expected = predict_class(real_artifacts, values)
        except (InvalidFeaturesError, ValueError):
            assert record.status == "rejected"
            continue
        # bruteforce.csv rows are mostly bare TCP segments, so the batch result is
        # either a full MQTT classification or a reported not_eligible prediction.
        assert record.status in ("classified", "not_eligible")
        assert record.status == (
            "not_eligible" if record.eligibility in NOT_ELIGIBLE_STATUSES else "classified"
        )
        assert (record.prediction, record.class_id) == expected
        compared += 1

    assert compared > 0
    assert (
        summary.classified_records
        + summary.rejected_records
        + summary.not_eligible_records
        + summary.error_records
        == summary.total_records
    )


def test_batch_summary_serialises_to_json():
    summary = analyse_csv(csv_text(["1,x"]), make_artifacts(), file_name="json.csv")
    payload = BatchSummary.model_validate(json.loads(summary.model_dump_json()))
    assert payload.total_records == 1
