# Dashboard Overview & Navigation

<cite>
**Referenced Files in This Document**   
- [App.tsx](file://dashboard/src/App.tsx)
- [styles.css](file://dashboard/src/styles.css)
- [main.tsx](file://dashboard/src/main.tsx)
- [index.html](file://dashboard/index.html)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [dashboard.spec.ts](file://dashboard/tests/e2e/dashboard.spec.ts)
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

## Introduction
This document explains the MQTTGuard dashboard overview section and its navigation system. It covers the main application shell, the six-section sidebar, health monitoring indicators, responsive layout behavior, accessibility features, visual hierarchy, breadcrumb navigation, top bar environment and backend connection state, and how to interpret the system snapshot cards on the Overview page.

The dashboard is a React single-page interface that renders different functional areas without reloading the page. The Overview section provides an initial status snapshot, quick actions, supported traffic classes, and saved evaluation summaries.

## Project Structure
The dashboard frontend lives under `dashboard/`. The entry point mounts the React application into the HTML page, and the main UI logic is implemented in one primary component file with shared styles and model metadata.

```mermaid
graph TB
HTML["index.html<br/>HTML shell"] --> MAIN["main.tsx<br/>React bootstrap"]
MAIN --> APP["App.tsx<br/>Shell, navigation, sections"]
APP --> STYLES["styles.css<br/>Layout, responsiveness, visuals"]
APP --> METADATA["modelMetadata.ts<br/>Features, class IDs"]
```

**Diagram sources**
- [index.html:1-17](file://dashboard/index.html#L1-L17)
- [main.tsx:1-11](file://dashboard/src/main.tsx#L1-L11)
- [App.tsx:1-10](file://dashboard/src/App.tsx#L1-L10)
- [styles.css:1-25](file://dashboard/src/styles.css#L1-L25)
- [modelMetadata.ts:1-21](file://dashboard/src/modelMetadata.ts#L1-L21)

**Section sources**
- [index.html:1-17](file://dashboard/index.html#L1-L17)
- [main.tsx:1-11](file://dashboard/src/main.tsx#L1-L11)
- [App.tsx:1-10](file://dashboard/src/App.tsx#L1-L10)

## Core Components
The dashboard is built around a small set of core components:

- Application shell: wraps the sidebar, top bar, active content area, and footer.
- Sidebar navigation: contains brand, workspace chip, six navigation items, health indicator, and version label.
- Top bar: shows breadcrumbs, environment tag, backend connection pill, and avatar.
- Overview section: hero panel, system snapshot cards, supported classes list, and baseline performance glance.
- Supporting components: `StatusCard`, `MetricMini`, and other page-specific panels.

Key responsibilities:
- Manage the active navigation section.
- Poll the backend `/health` endpoint for connection and model availability.
- Load saved baseline and API sample data from static JSON files.
- Render the correct section based on the active navigation ID.

**Section sources**
- [App.tsx:96-256](file://dashboard/src/App.tsx#L96-L256)
- [App.tsx:258-389](file://dashboard/src/App.tsx#L258-L389)
- [App.tsx:391-416](file://dashboard/src/App.tsx#L391-L416)

## Architecture Overview
The dashboard uses a client-side routing pattern driven by React state rather than a router library. The `activeSection` state controls which section component is rendered. Health checks are performed periodically, and saved evaluation artifacts are loaded once at startup.

```mermaid
sequenceDiagram
participant Browser as "Browser"
participant App as "App.tsx"
participant Backend as "FastAPI /health"
participant StaticData as "baseline.json / api-sample.json"
Browser->>App : Load dashboard
App->>Backend : GET /health (initial)
Backend-->>App : {status, model_loaded, detail}
App->>StaticData : Fetch saved evaluation data
StaticData-->>App : Evaluation objects
App->>App : Set activeSection = "overview"
App->>App : Render Overview + snapshot cards
loop Every 15 seconds
App->>Backend : GET /health
Backend-->>App : Updated health
App->>App : Update connected / modelLoaded / checkedAt
end
```

**Diagram sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:236-248](file://dashboard/src/App.tsx#L236-L248)

## Detailed Component Analysis

### Main Application Shell
The shell defines the overall layout:
- A fixed left sidebar containing branding, workspace context, navigation, health status, and version.
- A scrollable main content area with a sticky top bar.
- Conditional rendering of section components based on `activeSection`.
- A footer with research prototype messaging.

Navigation is defined as a typed array of six items:
1. Overview
2. Traffic prediction
3. Batch analysis
4. Model performance
5. Attack categories
6. About & limitations

The sidebar’s `aria-label="Dashboard sections"` makes the navigation region discoverable for assistive technologies. Each navigation item is a button with an icon and label; the active item receives an `active` class.

The top bar includes:
- Breadcrumbs showing `MQTTGuard / Active Section Title`.
- An environment tag labeled `LOCAL ENVIRONMENT`.
- A connection pill showing `Backend connected` or `Backend offline`.
- An avatar button with `aria-label="MQTTGuard research workspace"`.

```mermaid
flowchart TD
Start(["App render"]) --> Shell["Render app-shell"]
Shell --> Sidebar["Render sidebar<br/>brand, workspace, nav, health, version"]
Shell --> MainContent["Render main-content"]
MainContent --> Topbar["Render topbar<br/>breadcrumbs, environment, connection, avatar"]
MainContent --> Section{"activeSection"}
Section --> |overview| OverviewPanel["Overview component"]
Section --> |prediction| PredictionPanel["Prediction component"]
Section --> |batch| BatchPanel["BatchAnalysis component"]
Section --> |performance| PerformancePanel["Performance component"]
Section --> |categories| CategoriesPanel["AttackCategories component"]
Section --> |about| AboutPanel["About component"]
MainContent --> Footer["Render page-footer"]
```

**Diagram sources**
- [App.tsx:96-256](file://dashboard/src/App.tsx#L96-L256)
- [App.tsx:64-71](file://dashboard/src/App.tsx#L64-L71)

**Section sources**
- [App.tsx:96-256](file://dashboard/src/App.tsx#L96-L256)
- [App.tsx:64-71](file://dashboard/src/App.tsx#L64-L71)

### Sidebar Navigation
The sidebar has six navigation entries. Clicking any item updates `activeSection`, causing the main content to re-render the corresponding section.

Important details:
- The navigation array defines `id`, `label`, and `icon`.
- The `Traffic prediction` item has a live dot indicator.
- The sidebar health card shows:
  - A colored status dot.
  - A strong label such as `API operational`, `Model unavailable`, or `API disconnected`.
  - A secondary label indicating whether it is waiting for the backend or using the local inference endpoint.
  - A pulsing ring element.

Accessibility:
- The navigation container uses `aria-label="Dashboard sections"`.
- Decorative icons use `aria-hidden="true"`.
- Buttons have explicit labels through visible text.

Visual hierarchy:
- Brand and workspace chip sit above the navigation.
- Navigation items use subtle hover and active states.
- Health status is visually separated near the bottom of the sidebar.

**Section sources**
- [App.tsx:64-71](file://dashboard/src/App.tsx#L64-L71)
- [App.tsx:194-220](file://dashboard/src/App.tsx#L194-L220)
- [styles.css:45-93](file://dashboard/src/styles.css#L45-L93)

### Top Bar and Breadcrumb Navigation
The top bar communicates current location and backend connectivity:

- Breadcrumbs: `MQTTGuard / Active Title`.
- Environment tag: `LOCAL ENVIRONMENT`.
- Connection pill:
  - Connected state: green dot and `Backend connected`.
  - Disconnected state: amber/orange dot and `Backend offline`.
- Avatar: decorative user placeholder with an accessible label.

The active title is derived from the currently selected navigation item.

**Section sources**
- [App.tsx:173-233](file://dashboard/src/App.tsx#L173-L233)
- [styles.css:96-108](file://dashboard/src/styles.css#L96-L108)

### Health Monitoring Status Indicators
Health state is represented by:
- `connected`: whether the `/health` endpoint responded successfully.
- `modelLoaded`: whether the backend reports that the model is loaded.
- `checkedAt`: timestamp of the last successful health check.
- Optional `error` message when the health request fails.

The dashboard:
- Calls `/health` immediately on mount.
- Repeats the call every 15 seconds.
- Updates the sidebar health card and top bar connection pill.
- Shows a live beacon in the Overview hero copy indicating auto-checks.

```mermaid
stateDiagram-v2
[*] --> Checking
Checking --> Connected : "GET /health succeeds"
Checking --> Disconnected : "GET /health fails"
Connected --> Connected : "Poll every 15 seconds"
Disconnected --> Connected : "Next poll succeeds"
Disconnected --> Disconnected : "Next poll still fails"
```

**Diagram sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

**Section sources**
- [App.tsx:46-51](file://dashboard/src/App.tsx#L46-L51)
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [App.tsx:211-218](file://dashboard/src/App.tsx#L211-L218)
- [App.tsx:227-230](file://dashboard/src/App.tsx#L227-L230)

### Overview Section
The Overview section is the default landing area. It includes:

1. Hero panel:
   - Eyebrow text identifying IoT network defense and model console context.
   - Headline and description.
   - Primary action: navigate to Traffic prediction.
   - Secondary action: navigate to Model performance.
   - Live API status note indicating 15-second polling.
   - Abstract network visualization with status labels.

2. System Snapshot cards:
   - Backend connection: Connected or Offline.
   - Model availability: Loaded, Unavailable, or Unknown.
   - Input features: fixed value 33.
   - Traffic classes: fixed value 06.

3. Supported traffic classes:
   - List of six classes with color-coded tones.
   - Link to the Attack categories section.

4. Baseline snapshot:
   - Saved held-out evaluation metrics.
   - Note about the original test split.
   - Separate API sample summary if available.

Interpretation guidance:
- Backend connection reflects whether the FastAPI service responded to `/health`.
- Model availability indicates whether the saved Random Forest pipeline is loaded.
- Input features count is tied to the model schema and should remain 33.
- Traffic classes count represents the six classifier labels.

**Section sources**
- [App.tsx:258-389](file://dashboard/src/App.tsx#L258-L389)
- [App.tsx:320-349](file://dashboard/src/App.tsx#L320-L349)
- [App.tsx:351-386](file://dashboard/src/App.tsx#L351-L386)

### Status Card Visual Hierarchy
Each system snapshot card follows a consistent structure:
- Icon area with state-based coloring.
- Title.
- Large value.
- Subtitle explaining context.

States include:
- `good`: positive status such as Connected or Loaded.
- `bad`: negative status such as Offline.
- `neutral`: informational status such as Unknown.
- `blue`: informational metric such as Input features or Traffic classes.

**Section sources**
- [App.tsx:391-416](file://dashboard/src/App.tsx#L391-L416)
- [styles.css:157-166](file://dashboard/src/styles.css#L157-L166)

### Responsive Design Patterns
The dashboard adapts across screen sizes:

- Desktop (`>1150px`):
  - Fixed 246px sidebar.
  - Four-column overview grid.
  - Two-column prediction and performance layouts.

- Medium (`≤1150px`):
  - Narrower sidebar.
  - Two-column overview grid.
  - Single-column performance layout.

- Tablet/mobile (`≤820px`):
  - Sidebar collapses to a compact top bar.
  - Navigation, workspace chip, health card, and version are hidden.
  - Hero panel stacks vertically.
  - Feature grids collapse to single columns.

- Small mobile (`≤560px`):
  - Compact top bar.
  - Connection pill becomes a small dot-only control.
  - Smaller typography and tighter spacing.
  - Category and limitation cards stack in one column.

Reduced motion preference is respected by disabling animations and transitions.

**Section sources**
- [styles.css:371-461](file://dashboard/src/styles.css#L371-L461)

### Accessibility Features
The dashboard implements several accessibility practices:

- Semantic HTML:
  - `<aside>` for sidebar.
  - `<nav>` for dashboard navigation.
  - `<main>` for primary content.
  - `<header>` for top bar.
  - `<section>` for major content regions.
  - `<article>` for category cards and limitation cards.
  - `<table>` for results and confusion matrix.

- ARIA attributes:
  - `aria-label="Dashboard sections"` on the navigation container.
  - `aria-label="Abstract network traffic visualization"` on the hero visual.
  - `aria-label="MQTTGuard research workspace"` on the avatar button.
  - `aria-hidden="true"` on decorative icons and SVG elements.
  - `role="alert"` for error messages.
  - `role="status"` for loading and progress announcements.
  - `role="tablist"`, `role="tab"`, and `aria-selected` for evaluation tabs.
  - `aria-live="polite"` for dynamic inference result updates.

- Keyboard and focus:
  - Focus-visible outlines are styled for buttons, links, inputs, and selects.
  - All interactive controls are native buttons or form elements.

- Screen reader considerations:
  - Error banners use `role="alert"`.
  - Dynamic result regions use `aria-live`.
  - Decorative graphics use `aria-hidden`.

**Section sources**
- [App.tsx:177-233](file://dashboard/src/App.tsx#L177-L233)
- [App.tsx:287-308](file://dashboard/src/App.tsx#L287-L308)
- [App.tsx:667-685](file://dashboard/src/App.tsx#L667-L685)
- [App.tsx:1063-1069](file://dashboard/src/App.tsx#L1063-L1069)
- [styles.css:36-41](file://dashboard/src/styles.css#L36-L41)

### User Navigation Flow
Users navigate between functional areas by clicking sidebar buttons. The flow is:

1. User clicks a navigation button.
2. React updates `activeSection`.
3. The shell conditionally renders the matching section component.
4. The top bar breadcrumbs update to show the active title.
5. The Overview section can also navigate users to Traffic prediction or Model performance via hero actions.

```mermaid
flowchart TD
User["User clicks sidebar button"] --> SetState["Set activeSection"]
SetState --> RenderMain["Re-render main-content"]
RenderMain --> ShowSection["Show selected section component"]
ShowSection --> UpdateBreadcrumbs["Update breadcrumbs title"]
```

**Diagram sources**
- [App.tsx:97-102](file://dashboard/src/App.tsx#L97-L102)
- [App.tsx:196-207](file://dashboard/src/App.tsx#L196-L207)
- [App.tsx:222-248](file://dashboard/src/App.tsx#L222-L248)

**Section sources**
- [App.tsx:97-102](file://dashboard/src/App.tsx#L97-L102)
- [App.tsx:196-207](file://dashboard/src/App.tsx#L196-L207)
- [App.tsx:222-248](file://dashboard/src/App.tsx#L222-L248)

### Interpreting System Snapshot Cards
| Card | Meaning | How to interpret |
|---|---|---|
| Backend connection | Whether `/health` responded successfully | Connected means the dashboard can reach the FastAPI service; Offline means the request failed or the service is not running. |
| Model availability | Whether the backend reported the model is loaded | Loaded means the saved Random Forest pipeline is ready; Unavailable means the backend is reachable but the model is not loaded; Unknown means the dashboard has not yet confirmed backend connectivity. |
| Input features | Number of model input fields | Always 33 for this dashboard; values must match the expected feature schema. |
| Traffic classes | Number of classifier output labels | Always 06; one legitimate class plus five anomaly classes. |

**Section sources**
- [App.tsx:320-349](file://dashboard/src/App.tsx#L320-L349)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)

## Dependency Analysis
The dashboard frontend has clear internal dependencies:

- `main.tsx` imports `App` and global styles.
- `App.tsx` imports:
  - React hooks and types.
  - Model metadata for feature definitions and class IDs.
  - CSV tools for row import.
  - Batch tools for batch analysis utilities.
- `styles.css` provides all layout, visual, and responsive rules.
- End-to-end tests assert that all sidebar sections open and display their headings.

```mermaid
graph LR
MAIN["main.tsx"] --> APP["App.tsx"]
APP --> METADATA["modelMetadata.ts"]
APP --> BATCH["batchTools.ts"]
APP --> CSV["csvTools.ts"]
APP --> CSS["styles.css"]
TESTS["dashboard.spec.ts"] --> APP
```

**Diagram sources**
- [main.tsx:1-11](file://dashboard/src/main.tsx#L1-L11)
- [App.tsx:1-18](file://dashboard/src/App.tsx#L1-L18)
- [dashboard.spec.ts:43-58](file://dashboard/tests/e2e/dashboard.spec.ts#L43-L58)

**Section sources**
- [main.tsx:1-11](file://dashboard/src/main.tsx#L1-L11)
- [App.tsx:1-18](file://dashboard/src/App.tsx#L1-L18)
- [dashboard.spec.ts:43-58](file://dashboard/tests/e2e/dashboard.spec.ts#L43-L58)

## Performance Considerations
- Health polling runs every 15 seconds. This keeps the UI responsive to backend changes while avoiding excessive requests.
- Saved evaluation data is fetched once at startup using parallel promises.
- The Overview section displays static counts for input features and traffic classes, reducing unnecessary computation.
- Batch analysis and prediction flows handle errors gracefully and avoid rendering invalid results.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and interpretation guidance:

- Backend disconnected:
  - The sidebar health card shows `API disconnected`.
  - The top bar connection pill shows `Backend offline`.
  - Check whether the FastAPI service is running at `127.0.0.1:8000`.

- Model unavailable:
  - The sidebar health card shows `Model unavailable`.
  - The backend may be reachable, but the saved model artifacts did not load.
  - Review backend logs and model artifact paths.

- Data loading errors:
  - A red alert banner appears if saved baseline or API sample JSON cannot be loaded.
  - The dashboard continues to render, but evaluation-related sections may show loading or missing data.

- Overview assertions:
  - End-to-end tests verify that the Overview heading, Accuracy metric, and Input features label appear.
  - If these are missing, check whether saved JSON files exist and are valid.

**Section sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:235-235](file://dashboard/src/App.tsx#L235-L235)
- [dashboard.spec.ts:35-41](file://dashboard/tests/e2e/dashboard.spec.ts#L35-L41)

## Conclusion
The MQTTGuard dashboard overview and navigation system centers on a simple React state-driven shell. Users navigate through six clearly labeled sections using the sidebar. The Overview page provides immediate insight into backend connectivity, model readiness, feature schema size, and classifier scope. Health monitoring is automatic and reflected in both the sidebar and top bar. The interface emphasizes semantic structure, ARIA attributes, keyboard focus visibility, and responsive design so that users can inspect MQTT traffic classification results safely and accessibly.

[No sources needed since this section summarizes without analyzing specific files]