# WAVE TWIN design system (Phase 10)

Sources:
- `frontend/src/shell/shell.css`: tokens, layout and primitives.
- `frontend/src/shell/ui.tsx`: React primitives.
- `frontend/src/shell/format.ts`: value formatting.
- `frontend/src/workspaces/workspaces.css`: page layouts.

Legacy workspaces (Scene Studio, Simulation Lab, Coverage, Experiments) keep their component styles inside the shell. Their headers were replaced by the shell toolbar portal.

## Tokens

| Token | Value | Use |
|---|---|---|
| `--wt-bg` | `#0e161c` | Application background |
| `--wt-surface` / `--wt-panel` / `--wt-raised` | `#131e25` / `#17242c` / `#1d2c35` | Layered surfaces |
| `--wt-line` / `--wt-line-strong` | `#283a44` / `#36505c` | Dividers and control borders |
| `--wt-text` / `--wt-muted` / `--wt-faint` | `#d9e4e9` / `#8fa4ae` / `#6d838d` | Text hierarchy |
| `--wt-accent` / `--wt-accent-ink` | `#6fd6d2` / `#0d2526` | Primary actions, selection, focus |
| `--wt-ok` / `--wt-warn` / `--wt-bad` / `--wt-info` | `#8fd9a8` / `#e9c46a` / `#f08f7f` / `#8ab8f0` | Semantic status |
| `--wt-radius` | 5 px | Controls |
| `--wt-font` / `--wt-mono` | Segoe UI, Inter / Cascadia Code, Consolas | UI text / identifiers and values |
| `--wt-header` / `--wt-side` / `--wt-side-collapsed` | 48 / 212 / 52 px | Shell geometry |

## Shell layout

A CSS grid holds the header, the sidebar and the main region.
- The header carries: collapse toggle, brand, breadcrumb with sub-tabs and context, a workspace toolbar portal, active-job link, connection/mode badge, and the immersive-view button.
- The sidebar lists the 10 workspaces, plus Compatibility checks in the footer.
- Below 1100 px the sidebar collapses to icons automatically.
- Immersive mode hides the shell chrome and the workspace side panels. Esc restores them, including the user's previous panel state.

## Primitives (`ui.tsx`)

| Component | Notes |
|---|---|
| `Icon` | 21 line icons, `aria-hidden`. |
| `Button` | Variants `default`, `primary`, `ghost`, `danger`; optional icon. |
| `Link` | Calls `linkClick` so navigation stays inside the application; `/api/` links are excluded. |
| `Status` | Tone `ok`, `warn`, `bad`, `info`, `neutral`. Each tone has a shape glyph (● ▲ ■ ◆ ○), so state is never conveyed by colour alone. |
| `Metric`, `Panel`, `Collapsible`, `Tabs` | `Tabs` uses `role="tablist"` and `aria-selected`. |
| `Loading`, `ErrorMessage`, `Empty`, `Notice` | `Loading` is `role="status"`; `ErrorMessage` is `role="alert"` with optional Retry. |
| `Hint` | Tooltip that works on hover, focus and click. |
| `Dialog` | Closes with Esc and restores focus. |
| `DataTable`, `Pager` | Numeric columns use tabular figures. Pages are bounded. |

## Formatting rules (`format.ts`)

- Missing or non-finite numbers render as "Unavailable", never 0.
- Hashes are shortened only for display (`abc123…`); the full value is in a tooltip or the JSON.
- `stateTone` maps run states to tones: `invalid-artifact` → bad, `stopped-on-failure` → warn.

## Scientific labelling conventions

- Claim statuses are quoted verbatim from `docs/phase9/CLAIMS_REGISTER.md`. The tone follows the leading verdict; scoped support ("only", "conditional") is shown as warn.
- Live telemetry is always labelled device-wide. Historical benchmarks are labelled with their phase. Kernel ratios are labelled operation-level.
- Comparisons: strict FULL pairing is shown as ok. REFIT/DISCOVER/ROUND_ROBIN references are a "Labelled difference" (warn). Anything else is "Not comparable".
- Read-only mode uses the warn tone and an explanation wherever an action is disabled.

## Accessibility

- A skip link ("Skip to workspace") is the first focusable element.
- `:focus-visible` shows a 2 px accent outline.
- Navigation landmarks: header (banner), `Workspaces` sidebar, `Breadcrumb`, main.
- A browser test verifies that every visible button, link, select and input has an accessible name and every image has alt text, in all 10 workspaces.
- `prefers-reduced-motion` stops the spinner animation.
- Responsive coverage is tested at 1280×720, 1366×768, 1440×900 and 1920×1080.
