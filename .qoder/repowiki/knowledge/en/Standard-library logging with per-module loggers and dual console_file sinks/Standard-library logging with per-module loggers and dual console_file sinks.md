---
kind: logging_system
name: Standard-library logging with per-module loggers and dual console/file sinks
category: logging_system
scope:
    - '**'
source_files:
    - src/extract_pcap.py
    - backend/main.py
    - src/feature_extractor.py
    - src/feature_validator.py
    - models/mqtt_rf_source/train_rf.py
---

## What system/approach is used

MQTTGuard uses Python's standard `logging` module exclusively — no third-party logger framework (no `loguru`, `structlog`, `logbook`, etc.). Each module that emits logs creates its own logger via `logging.getLogger(__name__)`. There is no centralized logging configuration package; instead, each top-level script configures the root logger itself.

## Key files and packages

- `src/extract_pcap.py` — CLI entry point that calls `logging.basicConfig(...)` to set the default level (`INFO`), format, and stdout sink.
- `backend/main.py` — FastAPI application; obtains a per-module logger but does not call `basicConfig`; relies on whatever the process has configured.
- `src/feature_extractor.py` — Feature extraction engine; uses `logger.info/warning/error/debug` throughout.
- `src/feature_validator.py` — Validation engine; same per-module logger pattern.
- `models/mqtt_rf_source/train_rf.py` — Training script; sets up its own `basicConfig` writing both to `StreamHandler` and a file under the run directory (`run.log`).
- `models/rf_baseline_seed7/20261015_151127/train_rf.py` — Frozen copy of the training script with the same logging setup.

## Architecture and conventions

**Logger creation.** Every module follows the same idiom:

```python
import logging
logger = logging.getLogger(__name__)
```

This gives each module a distinct logger name (e.g. `src.extract_pcap`, `backend.main`, `src.feature_extractor`) while sharing handlers attached to the root logger.

**Configuration locations.**

- `src/extract_pcap.py` calls `logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', handlers=[logging.StreamHandler(sys.stdout)])` at import time.
- `models/mqtt_rf_source/train_rf.py` calls `logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s', handlers=[logging.StreamHandler(), logging.FileHandler(out / 'run.log', encoding='utf-8')])` inside `main()` before any work begins.
- `backend/main.py` does **not** configure the root logger; it only uses `logger.exception(...)` for error paths (model load failure, prediction failure, batch prediction failure). In production this means the API inherits whatever handler configuration the ASGI server (uvicorn/gunicorn) provides.

**Log levels observed in practice.**

- `INFO` — normal progress: TShark version, feature counts, saved-file confirmations, model/category loading.
- `WARNING` — non-fatal anomalies: unexpected PCAP extension, empty DataFrame, missing/unexpected columns, unseen categories, numeric values outside expected ranges.
- `ERROR` — failures: TShark return-code errors, missing columns, category-load failures, runtime exceptions.
- `DEBUG` — diagnostic detail such as the full TShark command line; enabled by passing `--verbose` to `extract_pcap.py`, which calls `logging.getLogger().setLevel(logging.DEBUG)`.

**Structured fields.** There are no structured JSON log records. Messages are plain text formatted with `%s` or f-strings. Structured metadata about runs is written to separate JSON artifacts (e.g. `extraction_report.json` alongside the CSV output, `validation_report.json` when requested, `status.json` and `run.log` under training run directories) rather than embedded in log lines.

**Sinks.**

- Console/stdout via `StreamHandler` (default in `extract_pcap.py`, also in `train_rf.py`).
- File via `FileHandler` only in the training script, writing to `<run_dir>/run.log`.
- No rotation, no syslog, no remote sink, no correlation IDs.

## Conventions and constraints

- **Per-module logger:** every logging-capable module obtains its logger through `logging.getLogger(__name__)` rather than calling `logging.info(...)` directly. This is consistent across `backend/main.py`, `src/extract_pcap.py`, `src/feature_extractor.py`, `src/feature_validator.py`, and `models/mqtt_rf_source/train_rf.py`.
- **No shared logging config module:** there is no `logging_config.py` or equivalent; each script owns its own `basicConfig` call.
- **Default verbosity is INFO:** both `extract_pcap.py` and `train_rf.py` initialize their root logger at `INFO`; verbose/debug output requires an explicit flag (`--verbose` for the extractor).
- **Errors use `logger.error` + raise/exit:** the extractor logs an error message then either raises `RuntimeError` or calls `sys.exit(1)`; the FastAPI endpoints wrap exceptions in `HTTPException` and additionally emit `logger.exception(...)` so stack traces reach the configured sink.
- **Validation results are side-effect artifacts, not log-only:** `FeatureValidator.generate_summary` returns a string and `save_report` writes JSON; these are the primary durable outputs, while `logger.warning/error` provide the concurrent console trace.
- **Training runs produce a `run.log`:** the training script explicitly opens `run.log` in the timestamped output directory via `FileHandler`, making each run self-contained.