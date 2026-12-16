"""FastAPI application exposing health and saved-model prediction endpoints."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Callable

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from backend.batch import (
    MAX_UPLOAD_BYTES,
    BatchSummary,
    InvalidCsvError,
    analyse_csv,
)
from backend.canonicalize import canonicalise_value, feature_schemas
from backend.model import (
    InvalidFeaturesError,
    ModelArtifacts,
    load_artifacts,
    predict_class,
)


logger = logging.getLogger(__name__)


class PredictionRequest(BaseModel):
    """JSON request containing one object of named model features."""

    model_config = ConfigDict(extra="forbid")

    features: dict[str, Any]


def create_app(model_loader: Callable[[], ModelArtifacts] = load_artifacts) -> FastAPI:
    """Create the API; injection keeps endpoint tests independent of the large model."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.schemas = {}
        try:
            app.state.artifacts = model_loader()
            # Read-only view of the saved vocabularies, shared by every request.
            app.state.schemas = feature_schemas(app.state.artifacts)
        except Exception:
            # Keep the health route available so deployment issues are observable.
            app.state.artifacts = None
            logger.exception("Could not load the saved model artifacts")
        yield

    app = FastAPI(
        title="MQTTGuard Prediction API",
        description="Predicts a class from supplied feature data using the existing model.",
        lifespan=lifespan,
    )

    @app.get("/health")
    def health(request: Request):
        """Report whether the API started with a usable model."""
        if request.app.state.artifacts is None:
            raise HTTPException(status_code=503, detail="Model is unavailable")
        return {"status": "ok", "model_loaded": True}

    @app.post("/predict")
    def predict(payload: PredictionRequest, request: Request):
        """Return the predicted class for a single correctly shaped feature row."""
        artifacts = request.app.state.artifacts
        if artifacts is None:
            raise HTTPException(status_code=503, detail="Model is unavailable")

        try:
            # Map equivalent spellings onto the saved vocabulary with the same rules
            # the batch endpoint uses, so one record cannot classify differently
            # depending on how it was submitted. The request and response shapes are
            # unchanged, and values outside the vocabulary are still rejected.
            schemas = request.app.state.schemas
            values = {
                name: canonicalise_value(schemas.get(name), value)
                for name, value in payload.features.items()
            }
            class_name, class_id = predict_class(artifacts, values)
        except InvalidFeaturesError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        except (ValueError, TypeError) as error:
            # The frozen encoder rejects categories not seen when the model was made.
            raise HTTPException(
                status_code=422,
                detail="Feature values are not supported by the saved model",
            ) from error
        except Exception as error:
            logger.exception("Prediction failed")
            raise HTTPException(status_code=500, detail="Prediction failed") from error

        return {"prediction": class_name, "class_id": class_id}

    @app.post("/predict/batch", response_model=BatchSummary)
    async def predict_batch(request: Request, file_name: str = "uploaded.csv"):
        """Classify every record of an uploaded feature CSV.

        The CSV is sent as the raw request body so no multipart dependency is
        needed; the single-row /predict contract is left untouched.
        """
        artifacts = request.app.state.artifacts
        if artifacts is None:
            raise HTTPException(status_code=503, detail="Model is unavailable")

        body = await request.body()
        if len(body) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=(
                    "The uploaded file is larger than the "
                    f"{MAX_UPLOAD_BYTES // (1024 * 1024)} MB batch limit"
                ),
            )

        try:
            text = body.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise HTTPException(
                status_code=422, detail="The uploaded file must be UTF-8 text"
            ) from error

        try:
            return analyse_csv(text, artifacts, file_name=_clean_file_name(file_name))
        except InvalidCsvError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        except Exception as error:
            logger.exception("Batch prediction failed")
            raise HTTPException(status_code=500, detail="Batch prediction failed") from error

    return app


def _clean_file_name(file_name: str) -> str:
    """Keep only the base name of an uploaded file for reporting."""
    base = Path(file_name.replace("\\", "/")).name.strip()
    return base[:120] or "uploaded.csv"


app = create_app()
