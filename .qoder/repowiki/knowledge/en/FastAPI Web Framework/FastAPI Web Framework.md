---
kind: external_dependency
name: FastAPI Web Framework
slug: fastapi
category: external_dependency
category_hints:
    - framework_behavior
scope:
    - '**'
---

### Identity

### Role in this repo
- Exposes `/health`, `/predict` (single-row prediction), and `POST /predict/batch` (batch CSV analysis).
- The batch endpoint accepts raw `text/csv` request bodies up to 50 MB; it does not use multipart/form-data because `python-multipart` is absent from `backend/requirements.txt`.
- All model loading goes through `backend/model.py`; FastAPI itself carries no ML logic.

### Integration notes
- Batch processing uses chunked pandas reads (`chunksize=2000`) inside the FastAPI route so large CSVs do not consume all memory.
- Error responses are mapped to HTTP 413 (payload too large), 422 (validation — missing columns), and 500 (model/preprocessing failure).
- Verify exact request/response shapes against the FastAPI docs if extending routes.