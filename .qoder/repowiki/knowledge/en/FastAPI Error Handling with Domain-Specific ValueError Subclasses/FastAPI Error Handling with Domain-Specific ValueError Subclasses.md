---
kind: error_handling
name: FastAPI Error Handling with Domain-Specific ValueError Subclasses
category: error_handling
scope:
    - '**'
source_files:
    - backend/model.py
    - backend/main.py
    - backend/batch.py
---

## Approach

MQTTGuard's backend is a FastAPI application that uses a layered error strategy:

1. **Domain-level exceptions** are raised by the business logic modules (`model.py`, `batch.py`).
2. **HTTP-layer handlers** in `main.py` catch those domain exceptions and translate them into `fastapi.HTTPException` responses with appropriate status codes.
3. **Pydantic models** (`PredictionRequest`, `BatchRecord`, `BatchSummary`) provide request/response validation at the API boundary.
4. There is no global exception handler middleware; each endpoint performs its own try/except blocks.

There is no use of `panic`/`recover` (this is Python), no custom sentinel-error module, and no centralized error-code registry.

## Key Files

- `backend/model.py` — defines `InvalidFeaturesError(ValueError)` and raises it for contract violations (missing features, unsupported types, non-finite values, unexpected model output). Also raises `FileNotFoundError`, `ValueError`, `TypeError`, and `RuntimeError` for artifact-loading and internal consistency failures.
- `backend/batch.py` — defines `InvalidCsvError(ValueError)` and raises it for CSV parsing, missing columns, empty files, and parser errors. Uses `_describe_rejection()` to truncate raw encoder messages into user-facing strings.
- `backend/main.py` — FastAPI app factory (`create_app`) that catches domain exceptions and maps them to HTTP status codes: 422 for client input errors, 413 for oversized uploads, 503 when the model failed to load, 500 for unexpected failures.

## Architecture and Conventions

### Exception hierarchy

Both domain error classes inherit from `ValueError`:

```python
class InvalidFeaturesError(ValueError): ...   # model.py
class InvalidCsvError(ValueError): ...        # batch.py
```

This keeps them as "ordinary" Python exceptions while giving endpoints a precise type to catch.

### Endpoint-level mapping

`main.py` follows a consistent pattern per route:

| Condition | Status Code | Detail |
|---|---:|---|
| Model artifacts not loaded (lifespan failure) | 503 | `"Model is unavailable"` |
| Missing or malformed feature fields | 422 | `str(error)` from `InvalidFeaturesError` |
| Unsupported category / value type from frozen encoder | 422 | `"Feature values are not supported by the saved model"` |
| Upload exceeds `MAX_UPLOAD_BYTES` (50 MB) | 413 | Human-readable message including the limit |
| Non-UTF-8 body | 422 | `"The uploaded file must be UTF-8 text"` |
| Malformed CSV | 422 | `str(error)` from `InvalidCsvError` |
| Any other exception | 500 | `"Prediction failed"` / `"Batch prediction failed"` |

Each caught exception is re-raised with `from error` so the original traceback is preserved in logs.

### Startup health vs. runtime availability

The lifespan context manager loads artifacts once at startup. If loading fails, `app.state.artifacts` is set to `None` and the `/health` endpoint returns 503. Every subsequent endpoint checks `artifacts is None` before proceeding, ensuring the service stays partially usable even when the model cannot be loaded.

### Batch rejection reporting

`batch.py` deliberately does not silently drop bad rows. `_predict_chunk` first tries to predict an entire chunk; if any row fails, it falls back to predicting row-by-row so each rejected record gets an individual reason string. Rejected rows are capped at `MAX_REJECTED_ROWS` (500) and total result rows at `MAX_RESULT_ROWS` (20,000); `records_truncated` / `rejected_truncated` flags on `BatchSummary` signal truncation to callers.

### Logging

Only `main.py` uses logging (`logger.exception(...)`). The two top-level exception branches log `"Prediction failed"` and `"Batch prediction failed"`. No structured logger or log-level configuration is present.

### Frontend

The React dashboard (`dashboard/src/`) has no dedicated error-handling framework. It consumes the API responses directly via `fetch` calls in `src/App.tsx`; there is no global error boundary or retry middleware visible in the inspected files.

## Conventions Observed

- Domain logic raises plain `ValueError` subclasses (`InvalidFeaturesError`, `InvalidCsvError`); FastAPI handlers convert them to `HTTPException(422)`.
- Unexpected/internal failures raise `RuntimeError` (e.g. `class_name_for`, `predict_class` when the model returns an ID absent from `label_mapping.json`).
- All caught exceptions are re-raised with `from error` to preserve tracebacks.
- Client-input problems consistently map to HTTP 422; server-side problems map to 500; resource-unavailable conditions map to 503; payload-too-large maps to 413.
- The model-loading path is isolated behind `create_app(model_loader=...)` so tests can inject a mock loader instead of loading the real scikit-learn pipeline.
- Batch processing caps memory/output via `CHUNK_SIZE`, `MAX_RESULT_ROWS`, and `MAX_REJECTED_ROWS` constants rather than raising explicit overflow errors.