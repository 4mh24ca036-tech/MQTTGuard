---
kind: frontend_style
name: Dashboard CSS Design System — Dark Theme with Custom Properties and BEM-style Classes
category: frontend_style
scope:
    - '**'
source_files:
    - dashboard/src/styles.css
    - dashboard/package.json
---

## Approach

The MQTTGuard dashboard is a single-page React application built with Vite + TypeScript. Styling is centralized in one stylesheet (`dashboard/src/styles.css`, ~508 lines) imported by the app entry point. There is no component-scoped CSS, no CSS-in-JS library, no design-token framework (no Tailwind, no PostCSS config, no SCSS), and no third-party UI kit — only React and ReactDOM are runtime dependencies.

The visual system is defined entirely through:
- A `:root` CSS custom properties block declaring the theme palette and typography tokens.
- Flat, BEM-inspired class names (e.g. `.sidebar`, `.nav-item.active`, `.status-card-icon.good`, `.button-primary`).
- Google Fonts loaded via `@import url(...)` for three typefaces: **DM Sans** (body), **DM Mono** (code/labels), **Manrope** (headings).

## Key Files

- `dashboard/src/styles.css` — the sole stylesheet; defines theme variables, layout, components, responsive breakpoints, and animations.
- `dashboard/package.json` — declares React 19, Vite 6, TypeScript 5.8, Playwright for e2e tests; no styling-related devDependencies beyond those.
- `dashboard/index.html` — HTML shell that imports the compiled CSS.

## Architecture & Conventions

### Design Tokens (`:root`)
All colors and fonts flow from these custom properties:

| Token | Value / Meaning |
|---|---|
| `--bg` | `#09131e` (page background) |
| `--panel` / `--panel-soft` | Panel surfaces (`#101d2a`, `#0e1a26`) |
| `--line` / `--line-strong` | Divider borders (`rgba(148,174,197,.13)`, `.22`) |
| `--text` / `--muted` / `--subtle` | Text hierarchy |
| `--green` | `#2ec996` — primary accent, success state, brand color |
| `--blue` | `#4a9cf5` — secondary accent |
| `--mono` | `"DM Mono", Consolas, monospace` |

Typography defaults: body uses `font-family: "DM Sans", "Segoe UI", sans-serif`; headings use Manrope; code/labels use DM Mono. Font sizes are small and dense (8–14px range), consistent with a data-dense security dashboard.

### Color Semantics
A small set of semantic tone classes is reused across cards, dots, and bars:
- `.tone-green` / `.tone-blue` / `.tone-red` / `.tone-amber` / `.tone-purple` / `.tone-orange`
- Status indicators: `.online` (green glow), amber/orange for warnings, red for errors.
- Success/warning/error outcomes map to `.success`, `.warning`, `.error` on `.outcome-mark`.

### Component Class Naming
Classes follow a flat, descriptive naming convention without a preprocessor or scoping tool:
- Layout shells: `.app-shell`, `.sidebar`, `.main-content`, `.topbar`, `.page-wrap`, `.page-footer`.
- Panels/cards: `.hero-panel`, `.status-card`, `.metric-card`, `.category-card`, `.limitation-card`, `.panel`.
- Buttons: `.button-primary`, `.button-subtle`.
- Forms: `.feature-value-input`, `.feature-type-select`, `.csv-file-control`, `.csv-row-control`.
- Tables: `.data-table`, `.confusion-table`.
- Batch results: `.batch-upload`, `.batch-summary-grid`, `.batch-chart`, `.batch-bar-fill`.

Modifier patterns use suffixes rather than nested selectors: `.status-card-icon.good|bad|neutral|blue`, `.connection-pill.connected`, `.evaluation-tabs button.selected`, `.batch-bar-fill.tone-*`.

### Responsive Strategy
Breakpoints are declared as `@media` queries at the bottom of the file:
- `min-width: 1500px` — wider page padding.
- `max-width: 1150px` — narrows sidebar to 218px, collapses overview grid to 2 columns.
- `max-width: 820px` — switches sidebar to a top bar, stacks hero and prediction layouts.
- `max-width: 560px` — mobile layout: single-column grids, hidden sidebar chrome, smaller touch targets.
- `max-width: 900px` — batch chart grid collapses to single column.
- `prefers-reduced-motion: reduce` — disables all animations/transitions globally.

No CSS Grid/Flexbox utility library is used; layout is written directly with native `display: grid` / `display: flex` rules.

### Animations
Two keyframes are defined inline:
- `@keyframes ring-breathe` — pulsing center shield in the hero network visualization.
- `@keyframes batch-spin` — spinner for batch processing progress.

Both are suppressed under `prefers-reduced-motion: reduce`.

### Accessibility Signals
- Focus-visible outlines are styled with the green accent (`outline: 2px solid rgba(46,201,150,.8)`).
- `prefers-reduced-motion` is honored.
- Semantic HTML elements (`h1`–`h4`, `strong`, `small`, `code`, `pre`) are styled directly rather than via wrapper classes.

## Constraints & Rules Observed

1. **Single stylesheet**: All styles live in `dashboard/src/styles.css`; there are no other CSS/SCSS/Less files in the project.
2. **No CSS framework**: No Tailwind, Bootstrap, Material, or similar dependency appears in `package.json` or the stylesheet.
3. **Global scope**: Styles are global; there is no CSS Modules, Shadow DOM, or scoped-CSS mechanism configured.
4. **Theme via CSS variables**: Colors and fonts are referenced exclusively through `var(--*)` tokens defined in `:root`.
5. **BEM-like modifiers**: Variant states are expressed as additional class suffixes (`.active`, `.connected`, `.selected`, `.good`, `.bad`, `.online`) rather than nested selectors or CSS-in-JS conditionals.
6. **Responsive via media queries**: Layout adaptation is done with `@media` blocks; no container queries or JS-driven resizing.
7. **Fonts loaded from Google Fonts**: The three typefaces (DM Sans, DM Mono, Manrope) are imported via URL at the top of the stylesheet.