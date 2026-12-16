# MQTTGuard prediction API

This small FastAPI service loads the existing Random Forest pipeline from
`models/rf_baseline_seed7/20261015_151127`. It does not train a model, change
the saved artifacts, or download datasets. The prediction endpoint processes
one feature row supplied by the caller; it does not capture or monitor live
network traffic.

## Files

- `main.py` creates the FastAPI app, loads the model on startup, and defines
  `/health`, `/predict` and `/predict/batch`.
- `model.py` loads the saved pipeline and its JSON feature/label metadata,
  checks feature values, and translates the predicted class ID to a name.
- `batch.py` classifies every record of an uploaded feature CSV in chunks using
  the same loaded pipeline. It never refits or rewrites the saved artifacts.
- `__init__.py` identifies `backend` as a Python package.
- `requirements.txt` pins the API and model-serving dependencies. The
  numerical/model-library versions match the saved run's `run_config.json`.
- `requirements-dev.txt` adds the HTTP client and test runner.
- `tests/test_api.py` tests the endpoints with a small stub pipeline, so tests
  do not need to load or retrain the full model.

## Setup and run

From the project root, create and activate a virtual environment, then install
the API dependencies:

```powershell
py -m venv .venv-api
.\.venv-api\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

To run the tests, install the development dependencies and execute pytest:

```powershell
python -m pip install -r backend\requirements-dev.txt
python -m pytest backend\tests
```

Start the API from the project root:

```powershell
python -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive API documentation.
`GET /health` reports whether model artifacts loaded successfully. If loading
fails, the service logs the error and returns HTTP 503 from `/health` and
`/predict`; the prediction response does not expose internal exception details.

## Prediction request

Send a JSON object with all 33 feature names from the model's `features.json`.
Values must be JSON strings, numbers, booleans, or null. Null values are handled
by the saved preprocessing; categories not present in the frozen model's
vocabulary are rejected. Extra feature keys are ignored.

```json
{
  "features": {
    "tcp.flags": 0,
    "tcp.time_delta": 0.001,
    "tcp.len": 64,
    "mqtt.conack.flags": "0",
    "mqtt.conack.flags.reserved": 0,
    "mqtt.conack.flags.sp": 0,
    "mqtt.conack.val": 0,
    "mqtt.conflag.cleansess": 1,
    "mqtt.conflag.passwd": 0,
    "mqtt.conflag.qos": 0,
    "mqtt.conflag.reserved": 0,
    "mqtt.conflag.retain": 0,
    "mqtt.conflag.uname": 0,
    "mqtt.conflag.willflag": 0,
    "mqtt.conflags": 2,
    "mqtt.dupflag": 0,
    "mqtt.hdrflags": 16,
    "mqtt.kalive": 60,
    "mqtt.len": 12,
    "mqtt.msg": 0,
    "mqtt.msgid": 0,
    "mqtt.msgtype": 2,
    "mqtt.proto_len": 4,
    "mqtt.protoname": "MQTT",
    "mqtt.qos": 0,
    "mqtt.retain": 0,
    "mqtt.sub.qos": 0,
    "mqtt.suback.qos": 0,
    "mqtt.ver": 4,
    "mqtt.willmsg": 0,
    "mqtt.willmsg_len": 0,
    "mqtt.willtopic": 0,
    "mqtt.willtopic_len": 0
  }
}
```

The feature values above illustrate the JSON shape only; a prediction is
meaningful only when values come from the same feature extraction process
expected by the saved model. A successful response contains `prediction`
(class name) and `class_id`.

## Batch prediction

`POST /predict/batch?file_name=<name>` accepts the CSV itself as the raw request
body (`Content-Type: text/csv`, UTF-8, at most 50 MB). The file must contain all
33 feature names from `features.json` in any column order. It is read in chunks
of 2000 rows and classified by the same saved pipeline, so the frozen category
vocabulary and the `fillna(0)` behaviour of the saved preprocessing are reused
unchanged.

The response reports `total_records`, `classified_records`,
`rejected_records`, per-class `prediction_counts`, `legitimate_records`,
`suspicious_records` and `processing_seconds`. Every rejected record appears in
`rejected` with its 1-based `row_number` and the reason raised by the saved
encoder; no record is dropped without a reason. A `target`/`label`/`class`
column is reported as `label_column` and echoed per row as `dataset_label`;
when the file has no such column the field is `null` and labels are never
inferred from the file name.

Per-record detail is returned for the first 20,000 rows and the first 500
rejections; the aggregate counts always cover the whole file. `row_number` is
stable, so a returned row can be traced back to the source CSV.
