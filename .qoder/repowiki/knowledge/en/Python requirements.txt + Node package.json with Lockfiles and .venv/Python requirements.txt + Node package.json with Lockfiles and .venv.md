---
kind: dependency_management
name: Python requirements.txt + Node package.json with Lockfiles and .venv
category: dependency_management
scope:
    - '**'
source_files:
    - backend/requirements.txt
    - backend/requirements-dev.txt
    - dashboard/package.json
    - dashboard/package-lock.json
    - models/rf_baseline_seed7/20261015_151127/requirements-lock.txt
    - recovery/mqqset_original/requirements.txt
---

## Approach

The MQTTGuard platform uses two independent, per-component dependency manifests:

- **Python (backend + experiments + recovery)**: `requirements.txt` / `requirements-dev.txt` files consumed via `pip install -r ...`. No virtual environment manager (no `pyproject.toml`, no `poetry.lock`, no `Pipfile`).
- **Node.js (dashboard)**: `package.json` under `dashboard/`, with a generated `package-lock.json` lockfile.

There is no shared top-level manifest; each sub-project pins its own dependencies. A Python virtual environment is created at the repository root as `.venv/` (visible in the directory tree) and referenced from docs (`& .\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload` in `dashboard/README.md`).

## Key Files

- `backend/requirements.txt` — production Python deps for the FastAPI service.
- `backend/requirements-dev.txt` — dev-only extras (`httpx`, `pytest`) that include `-r requirements.txt`.
- `dashboard/package.json` — Node runtime + build/test tooling.
- `dashboard/package-lock.json` — deterministic lockfile for Node deps.
- `models/rf_baseline_seed7/20261015_151127/requirements-lock.txt` — frozen dep set used to reproduce the baseline RF experiment.
- `recovery/mqqset_original/requirements.txt` — loose unpinned list for the legacy mqqset recovery scripts.

## Versioning Conventions

| Component | Pinning style | Versions observed |
|---|---|---|
| Backend Python | Exact pins (`==`) | `fastapi==0.115.12`, `uvicorn==0.34.2`, `numpy==2.1.3`, `pandas==2.3.3`, `scikit-learn==1.6.1`, `joblib==1.6.0` |
| Dev Python | Exact pins on extras only; base pulled via `-r requirements.txt` | `httpx==0.28.1`, `pytest==8.3.5` |
| Dashboard Node | Caret ranges (`^`) for runtime deps, tilde for TypeScript (`~5.8.3`) | `react ^19.1.0`, `vite ^6.3.5`, `typescript ~5.8.3` |
| Baseline model run | Exact pins matching backend | `numpy==2.1.3`, `pandas==2.3.3`, `scikit-learn==1.6.1`, `joblib==1.6.0`, `matplotlib==3.10.0` |
| Legacy recovery | Unpinned names only | `sklearn`, `pandas`, `keras`, `tensorflow`, `xgboost` |

## Architecture & Conventions

- **Per-subsystem manifests**: The backend, dashboard, and the frozen model run each carry their own dependency file. There is no monorepo-level dependency aggregator.
- **Exact pinning for reproducibility**: Production Python dependencies use `==` so `pip install -r backend/requirements.txt` resolves deterministically. The same exact versions appear in `models/.../requirements-lock.txt`, ensuring the baseline experiment can be re-run against the same transitive graph.
- **Dev vs prod split**: `backend/requirements-dev.txt` includes the prod file via `-r requirements.txt` and adds only test/runtime helpers (`httpx`, `pytest`), keeping the production surface minimal.
- **Lockfile usage**: Only the Node side ships a lockfile (`dashboard/package-lock.json`). The Python side relies on exact pins rather than a pip freeze output.
- **No private registry or proxy configuration**: No `--index-url`, `PIP_INDEX_URL`, `PYPI_URL`, `PIP_EXTRA_INDEX_URL`, `GOPRIVATE`, or `.npmrc` was found anywhere in the repo. Dependencies are resolved from the default PyPI and npm registries.
- **Virtual environment location**: `.venv/` lives at the repository root and is activated by the documented commands in `backend/README.md` and `dashboard/README.md`.

## Constraints Enforced by the Codebase

- The backend import graph requires the exact pinned versions: `main.py` imports `fastapi`, `model.py` loads `scikit-learn` pipelines serialized via `joblib`, and `batch.py` consumes `pandas` DataFrames — any version drift would break serialization compatibility.
- The baseline experiment artifacts under `models/rf_baseline_seed7/20261015_151127/` were produced with the versions declared in `requirements-lock.txt`; reproducing them requires installing that file exactly.
- The dashboard's `build` script runs `tsc -b && vite build`, so TypeScript and Vite versions must remain compatible with the `tsconfig.app.json` / `tsconfig.node.json` setup.
- E2E tests depend on Playwright being installed via `playwright install chromium` (script `test:e2e:install` in `package.json`); the browser binary is not managed through `package.json`.