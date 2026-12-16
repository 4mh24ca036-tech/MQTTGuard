# End-to-End Testing

<cite>
**Referenced Files in This Document**
- [dashboard.spec.ts](file://dashboard/tests/e2e/dashboard.spec.ts)
- [playwright.config.ts](file://dashboard/playwright.config.ts)
- [package.json](file://dashboard/package.json)
- [README.md](file://dashboard/README.md)
- [App.tsx](file://dashboard/src/App.tsx)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Dependency Analysis](#dependency-analysis)
7. [Performance Considerations](#performance-considerations)
8. [Troubleshooting Guide](#troubleshooting-guide)
9. [Conclusion](#conclusion)
10. [Appendices](#appendices)

## Introduction
This document explains MQTTGuard’s end-to-end testing strategy for the dashboard using Playwright. It focuses on how the test suite validates user interactions, navigation flows, form submissions, file uploads, result visualization, backend connectivity, and error handling. It also provides guidance for writing new tests, handling asynchronous operations, debugging failures, and understanding cross-browser and performance characteristics.

The E2E suite is intentionally scoped to the dashboard UI and its integration with the local FastAPI backend through Vite’s development proxy. Tests simulate realistic workflows such as loading CSV rows, submitting prediction requests, running batch analysis, and verifying that the application remains usable when the backend is unavailable.

## Project Structure
The E2E testing setup lives under the `dashboard` directory:

- Test files are located at `dashboard/tests/e2e`.
- The Playwright configuration defines the test directory, browser settings, reporters, and web servers.
- The dashboard React application exposes pages for overview, traffic prediction, batch analysis, model performance, attack categories, and about information.
- Model metadata defines the 33 expected features, their input kinds, known categories, and class IDs used by both the UI and tests.

```mermaid
graph TB
subgraph "Dashboard"
App["App.tsx<br/>React dashboard"]
Metadata["modelMetadata.ts<br/>Features and class IDs"]
end
subgraph "Playwright E2E"
Spec["dashboard.spec.ts<br/>E2E test cases"]
Config["playwright.config.ts<br/>Test runner config"]
Package["package.json<br/>Scripts and dependencies"]
end
Spec --> Config
Spec --> App
Spec --> Metadata
App --> Metadata
Config --> |"starts"| Backend["FastAPI backend (uvicorn)"]
Config --> |"starts"| Vite["Vite dev server"]
App --> |"fetches via /health, /predict, /predict/batch"| Backend
```

**Diagram sources**
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)
- [playwright.config.ts:11-43](file://dashboard/playwright.config.ts#L11-L43)
- [App.tsx:96-255](file://dashboard/src/App.tsx#L96-L255)
- [modelMetadata.ts:4-63](file://dashboard/src/modelMetadata.ts#L4-L63)

**Section sources**
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)
- [playwright.config.ts:11-43](file://dashboard/playwright.config.ts#L11-L43)
- [package.json:1-28](file://dashboard/package.json#L1-L28)
- [README.md:1-51](file://dashboard/README.md#L1-L51)

## Core Components
The E2E strategy centers on three core components:

1. **Playwright test suite**: Contains page-level scenarios validating navigation, health status, CSV-based feature loading, validation errors, real API predictions, intercepted API errors, backend unavailability, and batch analysis workflows.
2. **Playwright configuration**: Starts the FastAPI backend and Vite dev server, sets the base URL, browser device profile, trace retention, retries, and reporters.
3. **Dashboard application**: Provides the interactive UI that the tests drive, including sidebar navigation, prediction form, batch analysis interface, and health indicators.

Key responsibilities:
- Navigation tests verify each sidebar section renders its expected heading.
- Health tests assert that the dashboard reports backend connection state and model availability.
- Prediction tests validate CSV row loading, required-field validation, successful classification, and readable API error messages.
- Batch tests validate dataset upload, summary metrics, rejection reporting, chart labels, results table visibility, and downloadable results.

**Section sources**
- [dashboard.spec.ts:35-182](file://dashboard/tests/e2e/dashboard.spec.ts#L35-L182)
- [playwright.config.ts:11-43](file://dashboard/playwright.config.ts#L11-L43)
- [App.tsx:96-255](file://dashboard/src/App.tsx#L96-L255)

## Architecture Overview
The E2E execution flow starts Playwright, which launches Chromium and starts two web servers:

- FastAPI backend listens on port 8000.
- Vite dev server listens on port 4173 and proxies `/health`, `/predict`, and `/predict/batch` to the backend.
- Tests navigate to the dashboard, interact with the UI, and assert visible outcomes.

```mermaid
sequenceDiagram
participant Runner as "Playwright Runner"
participant Browser as "Chromium Browser"
participant Dashboard as "Vite Dev Server : 4173"
participant Backend as "FastAPI Backend : 8000"
participant Spec as "dashboard.spec.ts"
Runner->>Runner : Start webServer commands
Runner->>Backend : Launch uvicorn backend.main : app
Runner->>Dashboard : Launch vite dev server
Runner->>Browser : Open page at baseURL
Browser->>Dashboard : GET "/"
Dashboard->>Backend : GET "/health"
Backend-->>Dashboard : Health response
Dashboard-->>Browser : Rendered dashboard UI
Spec->>Browser : Click sidebar buttons, fill forms, upload files
Browser->>Dashboard : Submit prediction or batch request
Dashboard->>Backend : POST "/predict" or "/predict/batch"
Backend-->>Dashboard : JSON result or error
Dashboard-->>Browser : Update UI with result or alert
Browser-->>Spec : Assertions pass or fail
```

**Diagram sources**
- [playwright.config.ts:24-42](file://dashboard/playwright.config.ts#L24-L42)
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [App.tsx:505-550](file://dashboard/src/App.tsx#L505-L550)
- [dashboard.spec.ts:109-131](file://dashboard/tests/e2e/dashboard.spec.ts#L109-L131)

## Detailed Component Analysis

### Test Setup and Configuration
The Playwright configuration defines:
- Test directory: `./tests/e2e`.
- Execution mode: sequential workers with no parallelism.
- CI behavior: forbid-only tests and one retry.
- Reporter: list reporter plus HTML report saved under `playwright-report`.
- Output directory: `test-results`.
- Browser: Desktop Chrome device profile with traces retained on failure.
- Base URL: `http://127.0.0.1:4173`.
- Web servers:
  - Backend: `uvicorn backend.main:app` on `127.0.0.1:8000`, health probe at `/health`.
  - Frontend: Vite dev server on `127.0.0.1:4173`.

The package scripts expose:
- `test:e2e`: runs Playwright tests.
- `test:e2e:install`: installs Chromium.
- `test:e2e:report`: opens the generated HTML report.

```mermaid
flowchart TD
Start(["npm run test:e2e"]) --> Install["Install Chromium if needed"]
Install --> StartServers["Start backend and Vite via playwright.config.ts"]
StartServers --> LaunchBrowser["Launch Chromium with Desktop Chrome profile"]
LaunchBrowser --> Navigate["Navigate to baseURL '/'"]
Navigate --> Interact["Interact with dashboard UI"]
Interact --> Assert["Assert visible headings, status, alerts, charts, tables"]
Assert --> Report["Generate HTML report and test results"]
```

**Diagram sources**
- [playwright.config.ts:11-23](file://dashboard/playwright.config.ts#L11-L23)
- [playwright.config.ts:24-42](file://dashboard/playwright.config.ts#L24-L42)
- [package.json:6-13](file://dashboard/package.json#L6-L13)

**Section sources**
- [playwright.config.ts:11-43](file://dashboard/playwright.config.ts#L11-L43)
- [package.json:6-13](file://dashboard/package.json#L6-L13)

### Page Object Patterns and Test Helpers
The test file uses lightweight helper functions rather than a formal page object class:
- `openBatch(page)`: navigates to the root, clicks the “Batch analysis” button, and asserts the heading.
- `openPrediction(page)`: navigates to the root, clicks the “Traffic prediction” button, and asserts the heading.
- `loadBruteforceRow(page, row)`: selects the bruteforce CSV, fills the data row number, clicks “Load row”, and asserts the status message.

These helpers encapsulate repeated navigation and setup steps, improving readability and reducing duplication across tests.

```mermaid
flowchart TD
HelperOpenBatch["openBatch(page)"] --> GotoRoot["page.goto('/')"]
GotoRoot --> ClickBatch["Click 'Batch analysis' button"]
ClickBatch --> AssertHeading["Assert 'Batch analysis' heading visible"]
HelperOpenPrediction["openPrediction(page)"] --> GotoRoot2["page.goto('/')"]
GotoRoot2 --> ClickPrediction["Click 'Traffic prediction' button"]
ClickPrediction --> AssertHeading2["Assert 'Traffic prediction' heading visible"]
HelperLoadRow["loadBruteforceRow(page, row)"] --> SelectFile["Set CSV file input"]
SelectFile --> FillRow["Fill 'Data row' field"]
FillRow --> LoadButton["Click 'Load row'"]
LoadButton --> AssertStatus["Assert status contains 'data row <row>'"]
```

**Diagram sources**
- [dashboard.spec.ts:16-33](file://dashboard/tests/e2e/dashboard.spec.ts#L16-L33)

**Section sources**
- [dashboard.spec.ts:16-33](file://dashboard/tests/e2e/dashboard.spec.ts#L16-L33)

### Dashboard Navigation and Sidebar Validation
The suite verifies that every sidebar section opens correctly:
- Overview shows the main title and key labels.
- Traffic prediction, batch analysis, model performance, attack categories, and about sections render their expected headings.
- Attack category cards display the correct class identifiers.

This ensures the navigation model defined in the application remains consistent with user expectations.

```mermaid
flowchart TD
NavStart["Sidebar navigation test"] --> ClickOverview["Click 'Overview'"]
ClickOverview --> AssertOverview["Assert 'MQTT traffic' heading"]
NavStart --> ClickPrediction["Click 'Traffic prediction'"]
ClickPrediction --> AssertPrediction["Assert 'Traffic prediction' heading"]
NavStart --> ClickBatch["Click 'Batch analysis'"]
ClickBatch --> AssertBatch["Assert 'Batch analysis' heading"]
NavStart --> ClickPerformance["Click 'Model performance'"]
ClickPerformance --> AssertPerformance["Assert 'Model performance' heading"]
NavStart --> ClickCategories["Click 'Attack categories'"]
ClickCategories --> AssertCategories["Assert 'Attack categories' heading"]
NavStart --> ClickAbout["Click 'About & limitations'"]
ClickAbout --> AssertAbout["Assert 'About & limitations' heading"]
```

**Diagram sources**
- [dashboard.spec.ts:43-73](file://dashboard/tests/e2e/dashboard.spec.ts#L43-L73)
- [App.tsx:64-80](file://dashboard/src/App.tsx#L64-L80)

**Section sources**
- [dashboard.spec.ts:43-73](file://dashboard/tests/e2e/dashboard.spec.ts#L43-L73)
- [App.tsx:64-80](file://dashboard/src/App.tsx#L64-L80)

### Backend Health and Connectivity Simulation
The suite validates:
- Healthy backend: displays “Backend connected”, “Loaded”, and “PREDICTION API CONNECTED”.
- Backend offline: routes `/health` to return a 503 error; the dashboard shows “Backend offline” and “PREDICTION API DISCONNECTED” while remaining navigable.

The application polls `/health` periodically and updates UI state accordingly.

```mermaid
sequenceDiagram
participant Spec as "dashboard.spec.ts"
participant Browser as "Chromium"
participant Dashboard as "App.tsx"
participant Backend as "FastAPI"
Spec->>Browser : Route "**/health" to 503
Browser->>Dashboard : GET "/"
Dashboard->>Backend : GET "/health"
Backend-->>Dashboard : 503 {"detail" : "..."}
Dashboard-->>Browser : Show "Backend offline" and disconnected indicator
Spec->>Browser : Click "Traffic prediction"
Browser-->>Spec : Heading "Traffic prediction" is visible
```

**Diagram sources**
- [dashboard.spec.ts:134-147](file://dashboard/tests/e2e/dashboard.spec.ts#L134-L147)
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

**Section sources**
- [dashboard.spec.ts:75-81](file://dashboard/tests/e2e/dashboard.spec.ts#L75-L81)
- [dashboard.spec.ts:134-147](file://dashboard/tests/e2e/dashboard.spec.ts#L134-L147)
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

### Prediction Workflow: Form Submission and Result Visualization
The prediction workflow covers:
- Loading a CSV row into the feature form.
- Validating that required fields are present and aligned with model metadata.
- Submitting the payload to `/predict`.
- Displaying predicted class name, class ID, and dataset label context.
- Showing readable validation errors when required values are missing.
- Rendering API error responses as form alerts.

```mermaid
sequenceDiagram
participant Spec as "dashboard.spec.ts"
participant Browser as "Chromium"
participant Dashboard as "App.tsx"
participant Backend as "FastAPI"
Spec->>Browser : openPrediction()
Spec->>Browser : loadBruteforceRow(page, 10)
Browser->>Dashboard : Feature fields populated from CSV
Spec->>Browser : Click "Classify traffic"
Dashboard->>Backend : POST "/predict" with features
Backend-->>Dashboard : {prediction, class_id}
Dashboard-->>Browser : Show "PREDICTED CLASS", class name, "CLASS ID", class ID
Spec->>Browser : Assert result content
```

**Diagram sources**
- [dashboard.spec.ts:83-119](file://dashboard/tests/e2e/dashboard.spec.ts#L83-L119)
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)

**Section sources**
- [dashboard.spec.ts:83-119](file://dashboard/tests/e2e/dashboard.spec.ts#L83-L119)
- [App.tsx:418-710](file://dashboard/src/App.tsx#L418-L710)

### Validation and Error Handling
The suite validates:
- Missing required feature values produce an alert containing the missing field names.
- API error responses are surfaced as readable alerts.
- Backend unavailability leaves the dashboard usable and navigable.

The application performs client-side validation before sending requests and converts backend errors into user-facing alerts.

```mermaid
flowchart TD
Start(["Submit prediction"]) --> CheckMissing["Check for missing feature values"]
CheckMissing --> |Missing| ShowAlert["Show alert with missing fields"]
CheckMissing --> |Complete| BuildPayload["Build JSON payload from features"]
BuildPayload --> SendRequest["POST /predict"]
SendRequest --> ResponseOk{"Response OK?"}
ResponseOk --> |No| ParseError["Parse detail and show alert"]
ResponseOk --> |Yes| DisplayResult["Display predicted class and class ID"]
ParseError --> End(["End"])
DisplayResult --> End
ShowAlert --> End
```

**Diagram sources**
- [dashboard.spec.ts:100-131](file://dashboard/tests/e2e/dashboard.spec.ts#L100-L131)
- [App.tsx:505-550](file://dashboard/src/App.tsx#L505-L550)

**Section sources**
- [dashboard.spec.ts:100-131](file://dashboard/tests/e2e/dashboard.spec.ts#L100-L131)
- [App.tsx:505-550](file://dashboard/src/App.tsx#L505-L550)

### Batch Analysis: File Uploads and Result Visualization
The batch analysis tests cover:
- Uploading a CSV file without specifying row numbers.
- Verifying dataset scope text, rejected count, absence of rejections, chart labels, results table rows, and download button visibility.
- Generating temporary CSV fixtures with a label column and invalid rows.
- Asserting label detection, total records, rejected records, rejection reasons, results table row count, and per-record labels.

```mermaid
sequenceDiagram
participant Spec as "dashboard.spec.ts"
participant Browser as "Chromium"
participant Dashboard as "App.tsx"
participant Backend as "FastAPI"
Spec->>Browser : openBatch()
Spec->>Browser : setInputFiles(flood.csv)
Spec->>Browser : Click "Analyse dataset"
Dashboard->>Backend : POST "/predict/batch"
Backend-->>Dashboard : Batch summary and results
Dashboard-->>Browser : Show scope, metrics, charts, table, download button
Spec->>Browser : Assert batch results
```

**Diagram sources**
- [dashboard.spec.ts:149-182](file://dashboard/tests/e2e/dashboard.spec.ts#L149-L182)
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)

**Section sources**
- [dashboard.spec.ts:149-182](file://dashboard/tests/e2e/dashboard.spec.ts#L149-L182)
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)

### Data Models and Metadata Alignment
The test suite imports the model metadata to generate batch rows and assert feature alignment. This ensures tests remain synchronized with the dashboard’s expected schema:
- Features define names, input kinds, numeric kinds, category counts, missing fill values, known values, and examples.
- Class IDs map category keys to numeric identifiers.
- Tests construct CSV rows using the same feature order and inject controlled values for `tcp.flags` and labels.

```mermaid
classDiagram
class ModelFeature {
+string name
+string inputKind
+string numericKind
+number categoryCount
+JsonScalar missingFillValue
+JsonScalar[] knownValues
+JsonScalar[] examples
}
class ClassIds {
+Record~string,number~ mapping
}
class TestSuite {
+batchRow(tcpFlags, label) string
+assertFeatureAlignment()
}
TestSuite --> ModelFeature : "imports features"
TestSuite --> ClassIds : "uses class IDs"
```

**Diagram sources**
- [modelMetadata.ts:1-63](file://dashboard/src/modelMetadata.ts#L1-L63)
- [dashboard.spec.ts:11-14](file://dashboard/tests/e2e/dashboard.spec.ts#L11-L14)

**Section sources**
- [modelMetadata.ts:1-63](file://dashboard/src/modelMetadata.ts#L1-L63)
- [dashboard.spec.ts:11-14](file://dashboard/tests/e2e/dashboard.spec.ts#L11-L14)

## Dependency Analysis
The E2E suite depends on:
- Playwright test framework and Chromium browser.
- Dashboard React application built with Vite.
- FastAPI backend served by Uvicorn.
- Model metadata defining feature schema and class IDs.
- Local CSV fixtures for prediction and batch scenarios.

```mermaid
graph TB
Spec["dashboard.spec.ts"] --> Playwright["@playwright/test"]
Spec --> Metadata["modelMetadata.ts"]
Spec --> CsvFixtures["CSV fixtures"]
Spec --> Dashboard["App.tsx"]
Dashboard --> Metadata
Config["playwright.config.ts"] --> Backend["FastAPI backend"]
Config --> Vite["Vite dev server"]
Dashboard --> Backend
```

**Diagram sources**
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)
- [playwright.config.ts:11-43](file://dashboard/playwright.config.ts#L11-L43)
- [App.tsx:96-255](file://dashboard/src/App.tsx#L96-L255)
- [modelMetadata.ts:1-63](file://dashboard/src/modelMetadata.ts#L1-L63)

**Section sources**
- [dashboard.spec.ts:1-183](file://dashboard/tests/e2e/dashboard.spec.ts#L1-L183)
- [playwright.config.ts:11-43](file://dashboard/playwright.config.ts#L11-L43)
- [modelMetadata.ts:1-63](file://dashboard/src/modelMetadata.ts#L1-L63)

## Performance Considerations
- Sequential execution: The configuration disables parallel workers (`fullyParallel: false`, `workers: 1`) to reduce contention between tests and shared services.
- Retries: One retry in CI helps mitigate flaky network or timing issues.
- Traces: Traces are retained only on failure to avoid large artifacts during normal runs.
- Backend startup timeout: The backend has a long startup timeout to accommodate model loading.
- Vite strict port: The Vite server uses `--strictPort` to avoid port reuse conflicts.
- Reuse existing servers: Locally, existing backend and Vite instances are reused to speed up test runs.

Recommendations:
- Keep tests focused on single user workflows to minimize coupling.
- Use explicit assertions for async states (status messages, alerts, result containers).
- Avoid unnecessary waits; rely on Playwright’s auto-waiting and role-based selectors.
- Generate temporary fixtures in memory or temp directories to prevent test pollution.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Backend not reachable:
  - Ensure the FastAPI backend is started or let Playwright start it via `webServer`.
  - Verify the health endpoint responds at `http://127.0.0.1:8000/health`.
  - Check the Python executable path and environment variables (`MQTTGUARD_PYTHON`).

- Vite dev server not available:
  - Confirm port 4173 is free or allow reuse locally.
  - Inspect Vite logs captured by Playwright’s `stdout` and `stderr`.

- Flaky assertions:
  - Prefer role-based selectors like `getByRole("button", { name: ... })`.
  - Assert visible headings, status elements, alerts, and result containers instead of arbitrary DOM nodes.
  - Use timeouts explicitly for long-running operations like batch analysis.

- Failed test debugging:
  - Open the HTML report with `npm run test:e2e:report`.
  - Inspect traces retained on failure.
  - Add targeted route interception to isolate API behavior.

**Section sources**
- [playwright.config.ts:11-43](file://dashboard/playwright.config.ts#L11-L43)
- [dashboard.spec.ts:121-147](file://dashboard/tests/e2e/dashboard.spec.ts#L121-L147)
- [README.md:26-48](file://dashboard/README.md#L26-L48)

## Conclusion
MQTTGuard’s E2E testing strategy uses Playwright to validate the dashboard’s navigation, health indicators, prediction workflow, batch analysis, and error handling. The configuration manages backend and frontend services, while the test suite simulates realistic user interactions and asserts meaningful UI outcomes. By leveraging role-based selectors, helper functions, and selective route interception, the suite balances reliability with clarity. For new tests, follow the established patterns: navigate via helpers, interact with accessible elements, assert visible states, and handle asynchronous operations explicitly.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Writing New E2E Tests
Guidelines:
- Place new tests under `dashboard/tests/e2e`.
- Use helper functions for repeated navigation and setup.
- Prefer semantic selectors (`role`, `label`, `heading`) over brittle CSS classes.
- Assert user-visible outcomes: headings, status messages, alerts, charts, tables, and buttons.
- For API-dependent tests, intercept routes only when simulating error conditions; otherwise call the real backend.
- Generate temporary fixtures for complex scenarios and clean them up implicitly by using temp directories.

**Section sources**
- [dashboard.spec.ts:16-33](file://dashboard/tests/e2e/dashboard.spec.ts#L16-L33)
- [dashboard.spec.ts:109-182](file://dashboard/tests/e2e/dashboard.spec.ts#L109-L182)

### Cross-Browser Compatibility
Current configuration targets Desktop Chrome. To expand compatibility:
- Add additional devices in the Playwright configuration.
- Run tests against multiple browsers in CI.
- Validate critical paths across browsers due to potential differences in file input behavior and rendering.

**Section sources**
- [playwright.config.ts:19-23](file://dashboard/playwright.config.ts#L19-L23)

### Debugging Failed Scenarios
Steps:
- Run `npm run test:e2e` and inspect the HTML report.
- Use traces retained on failure to replay the failing scenario.
- Add route interception to reproduce backend errors deterministically.
- Isolate failing tests by running them individually.

**Section sources**
- [playwright.config.ts:15-22](file://dashboard/playwright.config.ts#L15-L22)
- [dashboard.spec.ts:121-147](file://dashboard/tests/e2e/dashboard.spec.ts#L121-L147)