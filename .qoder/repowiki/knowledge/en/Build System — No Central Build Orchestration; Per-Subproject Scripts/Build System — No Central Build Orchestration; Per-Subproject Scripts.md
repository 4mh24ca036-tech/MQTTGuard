---
kind: build_system
name: Build System — No Central Build Orchestration; Per-Subproject Scripts
category: build_system
scope:
    - '**'
source_files:
    - backend/requirements.txt
    - backend/requirements-dev.txt
    - backend/README.md
    - dashboard/package.json
    - dashboard/vite.config.ts
    - dashboard/playwright.config.ts
    - dashboard/tests/e2e/dashboard.spec.ts
    - backend/tests/test_api.py
    - backend/tests/test_batch.py
---

## What system/approach is used

MQTTGuard has **no repository-wide build system**. There is no `Makefile`, no `Dockerfile`, no `docker-compose.yml`, no `.github/` or `.gitlab-ci.yml`, no `Jenkinsfile`, no `pyproject.toml`, and no top-level `setup.py`. Each subproject manages its own dependencies and scripts independently:

- **Backend (FastAPI)**: Python package pinned via `backend/requirements.txt` (`fastapi==0.115.12`, `uvicorn==0.34.2`, `numpy==2.1.3`, `pandas==2.3.3`, `scikit-learn==1.6.1`, `joblib==1.6.0`). Development-only test dependency lives in `backend/requirements-dev.txt` (`pytest==8.3.5`). The backend README documents the install/run/test commands explicitly as shell invocations rather than through a shared script.
- **Dashboard (React + Vite + TypeScript)**: Managed by `dashboard/package.json`. Build pipeline: `npm run build` → `tsc -b && vite build`; dev server: `npm run dev`; unit tests: `npm test` → `node --experimental-strip-types --test tests/csvTools.test.mjs tests/batchTools.test.mjs`; E2E tests: `npm run test:e2e` → `playwright test` with Chromium installed via `npm run test:e2e:install`.
- **Top-level Python utilities** (`src/`, `experiments/`, `evaluate_api.py`, `inspect_pipeline.py`, etc.): Run directly against the repo's virtual environment (`.venv/`) using `python -m pytest` for tests and ad-hoc `python <script>` invocations. Documentation references Windows-specific paths like `.\venv\Scripts\python.exe`.

## Key files and packages

- `backend/requirements.txt` — pinned production Python dependencies for the FastAPI service.
- `backend/requirements-dev.txt` — development/test dependencies (pytest).
- `backend/README.md` — documents how to install deps, run tests (`python -m pytest backend\tests`), and start the server (`python -m uvicorn backend.main:app --reload`).
- `dashboard/package.json` — defines all build/dev/test scripts; declares Vite 6.3.5, React 19.1.0, TypeScript ~5.8.3, Playwright 1.64.1.
- `dashboard/vite.config.ts` — Vite build configuration for the dashboard SPA.
- `dashboard/playwright.config.ts` — Playwright E2E test configuration.
- `dashboard/tsconfig*.json` — TypeScript compilation settings consumed by `tsc -b` in the build script.
- `backend/tests/test_api.py`, `backend/tests/test_batch.py` — Pytest-based API and batch endpoint tests.
- `dashboard/tests/csvTools.test.mjs`, `dashboard/tests/batchTools.test.mjs` — Node native test runner unit tests invoked by `npm test`.
- `dashboard/tests/e2e/dashboard.spec.ts` — Playwright E2E spec.

## Architecture and conventions

- **No cross-project orchestration**: There is no single command that builds both backend and dashboard together. Consumers are expected to build each subproject separately.
- **Dependency pinning**: Backend Python dependencies are pinned to exact versions in `requirements.txt`; dashboard dependencies use caret ranges in `package.json` but lock versions via `package-lock.json`.
- **Testing per subproject**: Backend uses pytest; dashboard uses two parallel testing approaches — Node's built-in `--test` runner for JS unit tests and Playwright for browser E2E tests.
- **Virtual environment usage**: The repo ships a pre-created `.venv/` directory at the root, and documentation references it directly (including Windows-style paths). This suggests local development assumes an existing venv rather than bootstrapping one from scratch.
- **Artifacts are committed alongside code**: Pre-trained model artifacts live under `models/rf_baseline_seed7/20261015_151127/` (including `frozen_pipeline.joblib`, `random_forest.joblib`, `preprocessing.joblib`, `label_mapping.json`, `features.json`, `run_config.json`, `status.json`), so the backend can be started without retraining.

## Conventions and constraints

- **Backend installation**: `python -m pip install -r backend\requirements.txt` (per `backend/README.md`).
- **Backend testing**: `python -m pytest backend\tests` (per `backend/README.md`).
- **Backend server**: `python -m uvicorn backend.main:app --reload` (per `backend/README.md`).
- **Dashboard build**: `npm run build` which runs `tsc -b && vite build` (per `dashboard/package.json`).
- **Dashboard unit tests**: `npm test` which invokes `node --experimental-strip-types --test tests/csvTools.test.mjs tests/batchTools.test.mjs` (per `dashboard/package.json`).
- **Dashboard E2E tests**: `npm run test:e2e` which runs `playwright test` (per `dashboard/package.json`).
- **Top-level Python tests**: `pytest tests/ -v` (documented in `FEATURE_EXTRACTION_README.md` and `src/README.md`).
- **No containerization**: No Dockerfile or docker-compose file exists anywhere in the tree.
- **No CI pipeline**: No GitHub Actions, GitLab CI, Jenkinsfile, or similar CI configuration exists.
- **No Makefile or shell wrapper**: No `Makefile`, `build.sh`, or equivalent orchestrator exists at the repository root or within subprojects.