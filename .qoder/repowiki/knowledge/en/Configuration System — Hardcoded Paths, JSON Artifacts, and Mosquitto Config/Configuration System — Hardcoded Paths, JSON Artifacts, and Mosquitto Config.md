---
kind: configuration_system
name: Configuration System — Hardcoded Paths, JSON Artifacts, and Mosquitto Config
category: configuration_system
scope:
    - '**'
source_files:
    - backend/model.py
    - backend/batch.py
    - backend/main.py
    - models/rf_baseline_seed7/20261015_151127/run_config.json
    - models/rf_baseline_seed7/20261015_151127/features.json
    - models/rf_baseline_seed7/20261015_151127/label_mapping.json
    - mosquitto-test.conf
    - dashboard/vite.config.ts
    - dashboard/src/App.tsx
---

## Overview

MQTTGuard does not use a centralized configuration framework (no `.env`, no `pydantic-settings`, no YAML/TOML loader). Runtime settings are expressed in three distinct, mostly static locations:

1. **Python constants** inside the FastAPI backend (`backend/model.py`, `backend/batch.py`).
2. **JSON artifacts** shipped alongside the frozen model under `models/rf_baseline_seed7/20261015_151127/`.
3. **Mosquitto broker config** at the repo root (`mosquitto-test.conf`).
4. **Vite dev-server proxy** for the React dashboard (`dashboard/vite.config.ts`).

There is no environment-variable-based configuration layer, no feature-flag system, and no secrets manager integration.

## Key Files

- `backend/model.py` — defines `MODEL_DIR` (hardcoded path to the frozen RF pipeline) and loads `features.json`, `label_mapping.json`, and `frozen_pipeline.joblib`.
- `backend/batch.py` — module-level constants `CHUNK_SIZE`, `MAX_RESULT_ROWS`, `MAX_REJECTED_ROWS`, `MAX_UPLOAD_BYTES`, and `LABEL_COLUMNS`.
- `backend/main.py` — constructs the FastAPI app; model loading happens in a lifespan hook with a fallback that leaves `/health` alive but marks the model unavailable.
- `models/rf_baseline_seed7/20261015_151127/run_config.json` — experiment metadata (seeds, split sizes, RF hyperparameters, dependency versions, platform info).
- `models/rf_baseline_seed7/20261015_151127/features.json` / `label_mapping.json` — schema contract consumed by both the API and the dashboard.
- `mosquitto-test.conf` — Mosquitto broker listener on `127.0.0.1:1884`, anonymous access enabled, persistence disabled.
- `dashboard/vite.config.ts` — dev server proxies `/health` and `/predict` to `http://127.0.0.1:8000`.
- `dashboard/src/App.tsx` — hardcodes the backend URL as `127.0.0.1:8000` in UI strings and relies on Vite's proxy for requests.

## Architecture and Conventions

### Model artifact resolution
`MODEL_DIR` in `backend/model.py` resolves to `Path(__file__).resolve().parents[1] / "models" / "rf_baseline_seed7" / "20261015_151127"`. The directory must exist at runtime; otherwise `load_artifacts()` raises `FileNotFoundError`. On load, the model directory is temporarily prepended to `sys.path` so that `joblib.load("frozen_pipeline.joblib")` can resolve the `FrozenCategoryEncoder` class referenced by the pickle.

### JSON-driven schema contract
The API's input contract is derived from `features.json` (a list of feature names) and `label_mapping.json` (class name → integer mapping). `load_artifacts()` validates that features are unique non-empty strings and that label mappings map strings to integers. The dashboard imports the same feature list via `./modelMetadata` to render its form fields, keeping frontend and backend schemas in sync through shared JSON rather than code duplication.

### Batch limits as module constants
Batch processing uses module-level constants:
- `CHUNK_SIZE = 2000`
- `MAX_RESULT_ROWS = 20_000`
- `MAX_REJECTED_ROWS = 500`
- `MAX_UPLOAD_BYTES = 50 * 1024 * 1024` (50 MB)
- `LABEL_COLUMNS = frozenset({"label", "class", "class_name", "attack", "attack_type", "target"})`
These are the only knobs exposed for tuning batch behavior.

### Experiment run configuration
Training scripts write a `run_config.json` per run containing seeds, split parameters, RF hyperparameters, dependency versions, platform details, and paper targets. This file is both an artifact and a human-readable record of how the frozen model was produced.

### Mosquitto broker configuration
`mosquitto-test.conf` is a minimal development broker config: listens on `127.0.0.1:1884`, allows anonymous connections, disables persistence, and logs all events. It is intended for local testing, not production.

### Dashboard-to-backend connection
The React dashboard connects to the FastAPI backend via two mechanisms:
- During development, `vite.config.ts` proxies `/health` and `/predict` to `http://127.0.0.1:8000`.
- At runtime, the dashboard hardcodes `127.0.0.1:8000` in its status card text.
There is no runtime override of the backend URL.

## Conventions and Constraints

- **No environment variables**: No code reads `os.environ`, `dotenv`, or any `.env` file. All paths, ports, and limits are literal values in source or JSON.
- **Model directory is mandatory**: `MODEL_DIR.is_dir()` is checked before loading; if absent, startup fails fast.
- **Feature schema validation is enforced at load time**: `features.json` must contain unique, non-empty string names; `label_mapping.json` must map strings to integers; the loaded pipeline must expose a callable `predict` method.
- **Request payload validation**: `PredictionRequest` uses Pydantic `ConfigDict(extra="forbid")`, rejecting unknown keys. `predict_class` rejects missing required features, non-scalar types, and non-finite floats.
- **Batch upload size limit**: Requests exceeding `MAX_UPLOAD_BYTES` return HTTP 413.
- **Label column inference is restricted**: Only columns whose stripped lowercase name matches one of `LABEL_COLUMNS` are considered; ambiguity (multiple matching columns) means no label column is used.
- **Rejection reporting is preserved**: When a chunked prediction fails, `_predict_chunk` falls back to row-by-row prediction so each rejected row gets an attributable reason instead of being silently dropped.
- **Development-only Mosquitto settings**: Anonymous access and no persistence are explicitly set in `mosquitto-test.conf`, indicating this config is not for production use.
- **Hardcoded backend address**: Both the Vite proxy target and the dashboard UI text assume the backend runs on `127.0.0.1:8000`; there is no mechanism to reconfigure this without editing source.