"""Basic API tests using a stub instead of loading the saved model."""

from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.model import ModelArtifacts


FEATURES = ["feature_a", "feature_b"]
LABELS = {"legitimate": 3}


class StubPipeline:
    def predict(self, frame: pd.DataFrame) -> list[int]:
        assert list(frame.columns) == FEATURES
        assert len(frame) == 1
        assert frame.iloc[0].to_dict() == {"feature_a": 1, "feature_b": "x"}
        return [3]


@pytest.fixture
def client():
    artifacts = ModelArtifacts(StubPipeline(), FEATURES, LABELS)
    app = create_app(model_loader=lambda: artifacts)
    with TestClient(app) as test_client:
        yield test_client


def test_health_reports_loaded_model(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_loaded": True}


def test_prediction_returns_class_name_and_id(client):
    response = client.post(
        "/predict",
        json={"features": {"feature_a": 1, "feature_b": "x", "extra": "ignored"}},
    )

    assert response.status_code == 200
    assert response.json() == {"prediction": "legitimate", "class_id": 3}


def test_prediction_rejects_missing_features(client):
    response = client.post("/predict", json={"features": {"feature_a": 1}})

    assert response.status_code == 422
    assert "feature_b" in response.json()["detail"]


def test_prediction_rejects_nested_feature_values(client):
    response = client.post(
        "/predict",
        json={"features": {"feature_a": {"unexpected": "object"}, "feature_b": "x"}},
    )

    assert response.status_code == 422


def test_model_loading_failure_is_visible():
    app = create_app(model_loader=lambda: (_ for _ in ()).throw(FileNotFoundError()))
    with TestClient(app) as test_client:
        assert test_client.get("/health").status_code == 503
        response = test_client.post(
            "/predict", json={"features": {"feature_a": 1, "feature_b": "x"}}
        )
        assert response.status_code == 503


def test_prediction_error_has_safe_response():
    class BrokenPipeline:
        def predict(self, frame: pd.DataFrame) -> list[int]:
            raise RuntimeError("internal detail")

    artifacts = ModelArtifacts(BrokenPipeline(), FEATURES, LABELS)
    app = create_app(model_loader=lambda: artifacts)
    with TestClient(app) as test_client:
        response = test_client.post(
            "/predict", json={"features": {"feature_a": 1, "feature_b": "x"}}
        )

    assert response.status_code == 500
    assert response.json() == {"detail": "Prediction failed"}
