# MQTTGuard dashboard

## Run the dashboard

From `C:\MQTTGuard`, start the FastAPI service with the project environment:

```powershell
& .\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

In another terminal:

```powershell
cd C:\MQTTGuard\dashboard
npm install
npm run dev
```

Open the Vite URL printed in the terminal. The development server proxies `/health`, `/predict` and `/predict/batch` to `http://127.0.0.1:8000`.

## Pages

- **Traffic prediction** sends one manually supplied feature row to `POST /predict`.
- **Batch analysis** uploads a whole feature CSV to `POST /predict/batch`, shows total, classified and rejected counts, six-class and attack-category distributions, a per-record results table and a downloadable results CSV. Records the frozen preprocessing refuses are listed with their row number and the encoder's reason; dataset labels are shown only when the file contains a recognised `label`/`class`/`target` column.

## Run browser end-to-end tests

Install the single browser-test dependency and the Chromium browser once:

```powershell
cd C:\MQTTGuard\dashboard
npm install
npm run test:e2e:install
```

Run the end-to-end suite:

```powershell
npm run test:e2e
```

Playwright starts the backend using `C:\MQTTGuard\.venv\Scripts\python.exe` and starts Vite on port 4173. Existing services on those ports are reused locally. Set `MQTTGUARD_PYTHON` to override the Python executable if needed. The successful prediction test calls the real backend and uses the local `data\Data\CSV\bruteforce.csv`; only the API-error and backend-unavailable cases are intercepted.

Open the HTML report after a run:

```powershell
npm run test:e2e:report
```

The existing CSV importer and batch-helper unit tests run with `npm test`; the production build remains `npm run build`.
