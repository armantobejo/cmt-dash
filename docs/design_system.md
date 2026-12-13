# Design System — CMT Dashboard

**Status**: Draft (validated)
**Derives from**: `DESIGN.md` (source of truth for tokens and visual rules), `docs/srs.md`, `src/app/templates/`, `src/app/static/`

This document describes the existing visual and interaction design elements. The goal is to document, not to change, unless a change is required for a functional requirement (e.g., adding a sync status indicator). Where this document and `DESIGN.md` disagree, `DESIGN.md` wins.

## 1. Color Palette (dark-first)

Dark is the default; a light theme exists for projector/print moments and re-derives badge colors rather than reusing dark values, inheriting CoreUI's own light values through `--cui-*` for surfaces/text/borders. Tokens as declared in `DESIGN.md`; the page background is the `surface` token (CoreUI's `--cui-body-bg`) and has no separate token:

- **Primary**: `#5856d6` (links, active nav, focus rings)
- **Accent**: `#6a5fc1`
- **On-primary**: `#ffffff`
- **Surface**: `#212631` (card backgrounds **and** the page background, per `DESIGN.md` §Decisions Log 2026-12-13)
- **Surface raised**: `#323a49`
- **Surface subtle**: `#2a303d`
- **Text**: `rgba(255, 255, 255, 0.87)` (primary text)
- **Text muted**: `rgba(255, 255, 255, 0.6)` (labels, subtitles)
- **Text faint**: `rgba(255, 255, 255, 0.38)`
- **Border**: `#323a49`
- **Border subtle**: `rgba(255, 255, 255, 0.1)`
- **Success**: `#1b9e3e`
- **Info**: `#3399ff`
- **Warning**: `#f9b115`
- **Danger**: `#e55353`

Shipment-kind hues — badges and trend-chart series only, never text or backgrounds elsewhere: import `#6a5fc1`, export `#db6d28`, domestic `#2ba86f`, trucking `#8aab2f`, breakbulk `#d4567a`.

## 2. Typography

- **Font family**: `IBM Plex Sans` — loaded from Google Fonts at weights 400/500/600 with `display=swap`; stack is `"IBM Plex Sans", "IBM Plex Sans Fallback", system-ui, sans-serif`. Chosen over the system stack for unambiguous zeros and tight tabular alignment.
- **Type tokens** (from `DESIGN.md`):

| Token | Family | Weight | Size | Line height / tracking |
|-------|--------|--------|------|------------------------|
| display | IBM Plex Sans | 500 | `1.75rem` | letter-spacing 0 |
| body | IBM Plex Sans | 400 | `1rem` | line-height 1.5 |
| label | IBM Plex Sans | 600 | `0.75rem` | letter-spacing `0.04em` |
| mono | `SFMono-Regular, Menlo, Consolas, monospace` | — | — | `font-feature-settings: tnum` |

- **Scale in use**: page titles `h3`/`h4`; card titles `h5`/`h6` or `fw-semibold` spans; body `1rem`; table meta and sidebar sub-items `0.875rem`; uppercase group labels `0.75rem` with wide tracking. Stat values may use slightly negative tracking; labels never do.
- **Numeric alignment**: every right-aligned number column sets `font-variant-numeric: tabular-nums` (global for `.table .text-end`) — never remove it. Reference numbers, account codes and DB stems use the mono stack.

## 3. Spacing

All spacing comes from the `DESIGN.md` scale — no arbitrary values:

| Token | Value |
|-------|-------|
| xs | `4px` |
| sm | `8px` |
| md | `16px` |
| lg | `24px` |
| xl | `32px` |
| 2xl | `48px` |

Content rhythm is `row g-3`; toolbars wrap with `flex-wrap gap-2` instead of hiding controls.

## 4. Key Components

The UI is built with standard components from **Bootstrap 5** and **CoreUI 5**, composed into the patterns below.

- **Cards**: Primary layout container for all content blocks — surface + 1px border + `md` radius, no drop shadows.
- **Tables (table card, the core pattern)**: `.card` → `.card-header` with title left and filter form right → `.table-responsive` → `.table table-striped table-hover table-sm align-middle mb-0` → optional `.card-footer` with page count and pagination controls. Tables are paginated (never "last N records"), money and date columns are `text-nowrap` with `tabular-nums`, and sortable headers are links carrying a `bi-chevron-up/down` indicator — never hand-rolled sort UI. Tables scroll horizontally inside `.table-responsive`; the page never scrolls horizontally.
- **Stat cards**: centered label above a large value, used 4-up (`col-12 col-md-6 col-lg-3`); label stays muted, value may use a semantic hue.
- **Buttons**: Standard primary and secondary buttons for actions like "Sign In" and "Logout".
- **Forms**: Used for login (`login.html`). Standard Bootstrap form controls.
- **Badges**: shipment-kind badges use their own hue; module badges (INV/OPR/AP/AR/BYR…) and status use semantic `-subtle` background + matching text pairs. One badge per concept.
- **Alerts**: Used for displaying errors (e.g., on the login page).
- **Empty state**: centered check-circle in `success`, one headline, one muted sentence — no illustration, no button theater.
- **Icons**: **Bootstrap Icons** are used for decorative and functional purposes (e.g., `bi-box-seam` on the login page). Sidebar icons all render at one shared size in a fixed-width box.

## 5. Layout

- **Global**: CoreUI fixed sidebar (256px, collapsible to icons) + sticky header + fluid content. The main application uses this shell (`base.html`); the login page (`login.html`) is a standalone centered layout. List pages are a single card; detail pages stack an info card above the table card.
- **Breakpoints**: CoreUI's — 576/768/992/1200/1400.
- **Responsiveness**: The layout is responsive and works on mobile devices, thanks to the Bootstrap grid system. Long values get `text-break`/`text-truncate` with a `title` tooltip; dates and money get `text-nowrap` so values never split mid-string.

## 6. Internationalization (i18n)

- **Mechanism**: A simple `_t(key)` function powered by JSON files (`src/app/translations/{lang}.json`). Every user-visible string goes through `_t()`; machine values are mapped through label helpers, never rendered raw.
- **Languages**: `id` (Indonesian), `en` (English), `zh` (Chinese).
- **Detection**: Language is set via a `cmt_lang` cookie. A language switcher is present in the UI to set this cookie.

## 7. Interaction Patterns

- **Data Sync**: Triggered by a button click which sends a `POST` request to `/sync`. This is an asynchronous action from the user's perspective; the UI does not currently provide real-time feedback on its progress or completion.
- **Filtering**: Each table card carries its filter form in the `.card-header` (title left, filters right). Data for the `customer` role is additionally filtered server-side.
- **Motion**: minimal-functional — 100-120ms `ease-out` on enter, `ease-in` on exit, no longer transitions. The one authored moment is the sidebar active-indicator sliding between items.
- **Authentication**: Standard form-based login. Session is maintained via an `HttpOnly` cookie.
