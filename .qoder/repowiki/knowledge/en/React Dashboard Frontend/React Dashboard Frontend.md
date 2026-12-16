---
kind: external_dependency
name: React Dashboard Frontend
slug: react
category: external_dependency
category_hints:
    - framework_behavior
scope:
    - '**'
---

### Identity

### Role in this repo
- Serves the Traffic Prediction page and the new Batch Analysis page.
- Communicates with the FastAPI backend over HTTP; development uses Vite's dev server on port 5173 proxying to the API on port 8000.
- Production bundles live under `dashboard/dist/` and must be rebuilt via `npm run build` before serving.

### Integration notes
- The Batch Analysis page posts raw CSV text to `POST /predict/batch` and renders summary cards, two CSS bar charts, a results table, and a download button.
- E2E tests use Playwright against Chromium; unit tests run via Node's native test runner with `--experimental-strip-types`.