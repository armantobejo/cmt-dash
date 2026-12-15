---
# gstack: design-md-format=spec
name: CMT Dashboard
description: Raw, monospaced, high-contrast table-first UI for a dense freight ledger. AI-ready template.
colors:
  primary: "#000000"
  secondary: "#FFFFFF"
  tertiary: "#FF0000"
  neutral: "#0000FF"
  surface: "#808080"
  accent: "#FFFF00"
typography:
  h1:
    fontFamily: Courier New
    fontSize: 2.5rem
    fontWeight: 700
  body-md:
    fontFamily: Courier New
    fontSize: 1rem
    fontWeight: 400
  ui-labels:
    fontFamily: Courier New
    fontWeight: 500
    fontSize: 0.875rem
  monospace:
    fontFamily: Courier New
    used for code, metadata, reference numbers, account codes, DB stems
scale:
  hero: clamp(2.5rem, 5vw, 4rem)
  h1: 2.5rem
  h2: 2rem
  h3: 1.5rem
  h4: 1.25rem
  h5: 1.125rem
  h6: 1rem
  body: 1rem / 1.5
  small: 0.875rem
  uppercase-group-labels: 0.75rem with 0.1em tracking
numeric-alignment: every right-aligned number column sets `font-variant-numeric: tabular-nums` (done globally for `.table .text-end`) — never remove it.
rounded:
  sm: 4px
  md: 6px
  lg: 8px
  full: 50rem
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 48px
components:
  table:
    container: ".table-responsive inside .card"
    rowDensity: compact
    headerTreatment: inherit-theme
  stat-card:
    backgroundColor: "{colors.surface}"
    borderColor: "{colors.border}"
    rounded: "{rounded.md}"
  badge-shipment:
    backgroundColor: "{colors.shipment-import}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
  money-cell:
    fontFeature: tnum
    align: right
    whiteSpace: nowrap
  nav-group-label:
    textColor: "{colors.text-muted}"
    textTransform: uppercase
---

# CMT Dashboard

## Overview

**Creative North Star:** A quiet, dense ledger — the interface disappears and the numbers stay sharp.
**Product context:** Internal read-only dashboard over legacy FoxPro cargo/accounting databases; five company DBs, Indonesian/English/Chinese users, finance and operations staff who live in tables all day.
**Mode per surface:** Operate everywhere — login, dashboards, list pages, drill-downs, and admin are all task surfaces. There is no marketing surface.
**Key characteristics:** Dark-first enterprise palette; tabular figures everywhere money appears; module-colored badges as the only chroma; table cards as the dominant layout unit; almost no motion.

## Colors

**Strategy:** Restrained — one purple family carries brand and interaction; five shipment-kind hues are the only decorative color, and they encode data, not mood.
**Light or dark:** Both themes exist. Dark is the default because the tool is used all day on office desktops next to green-terminal exports from the legacy system; light exists for projector/print moments and must never invert surfaces blindly — the light theme re-derives badge colors to keep contrast, it does not reuse dark values. Light inherits CoreUI's `--cui-*` values rather than a hand-picked palette.

Named rules: `primary` carries links, active nav, and focus rings. Shipment-kind colors (`shipment-*`) appear **only** on badges and the trend chart series — never as text or backgrounds elsewhere. Semantic `success/info/warning/danger` are reserved for state, and badge text on tinted backgrounds always uses the `-subtle` background + matching text pair so both themes pass contrast. Muted text derives from white at 60% opacity in dark; never pick arbitrary greys.

## Typography

Courier New is the typographic system: a finance tool needs unambiguous zeros, tight tabular alignment, and a mechanical voice that matches the FoxPro heritage. No webfont is loaded — `font-family: "Courier New", monospace` is the whole dependency.

- **Display / Hero:** Courier New — Weight 700, tight tracking, used for headline impact. `h1` 2.5rem.
- **Body:** Courier New — Weight 400, 1rem/1.5 line-height, max 72ch per line.
- **UI Labels / Captions:** Courier New — 0.875rem, weight 500, slight letter-spacing.
- **Monospace:** Courier New — used for code, metadata, reference numbers, account codes, and DB stems.

Scale:
- Hero: clamp(2.5rem, 5vw, 4rem)
- H1: 2.5rem
- H2: 2rem
- H3: 1.5rem
- H4: 1.25rem
- H5: 1.125rem
- H6: 1rem
- Body: 1rem / 1.5
- Small: 0.875rem
- Uppercase group labels: 0.75rem with 0.1em tracking

**Numeric alignment:** every right-aligned number column sets `font-variant-numeric: tabular-nums` (done globally for `.table .text-end`) — never remove it. Stat values may pull tracking slightly negative; labels never get negative tracking.

## Layout

CoreUI fixed sidebar (256px, collapsible to icons) + sticky header + fluid content. Content uses the Bootstrap grid with `row g-3` rhythm; list pages are a single card; detail pages stack an info card above the table card. Breakpoints are CoreUI's (576/768/992/1200/1400); toolbars wrap with `flex-wrap gap-2` rather than hiding controls. Long values get `text-break`/`text-truncate` with a `title` tooltip; **dates and money get `text-nowrap`** so values never split mid-string. Tables scroll horizontally inside `.table-responsive` — the page itself must never scroll horizontally.

## Elevation & Depth

Depth comes from borders, not shadows: cards are paper + 1px border + 0px radius; hovering a nav item or row shifts the background to grey tint, it never lifts. No drop shadows on cards, no zero-offset glows. The only "raised" surface is dropdown/flyout UI from CoreUI itself, plus the hard 4px/4px offset shadow used on buttons, cards, and stat cards as a structural device rather than a soft shadow.

- **Physics:** Ease-out curves, 200-300ms duration. Smooth and predictable.
- **Entry animations:** Fade + translate-Y (16px → 0) over 420ms ease-out, applied to cards, stat cards, and table cards.
- **Hover states:** color shift + border-color shift over 200ms; no lift.
- **Page transitions:** Fade only (200ms).
- **Performance:** Only transform and opacity animated. `prefers-reduced-motion: reduce` suppresses all transitions and animations.

## Shapes

Base corner radius: 0px. No rounded corners anywhere — buttons, cards, inputs, badges, modals, pills, and the company selector chip all render square. Nested elements keep inner radius = outer − padding.

## Components

- **Primary Button:** Sharp edges (0px). Black fill with blue text, or yellow accent fill with black text. Hover: 8% darken + hard offset shadow shift over 200ms. Active: -1px translate tactile press. Font weight 700. No outer glows.
- **Secondary / Ghost Button:** Outline variant. 2px border in ink. Text in ink. Hover: invert to ink background with paper text.
- **Cards (table card — the core pattern):** Sharp edges (0px). Paper background, 1px ink border, hard offset shadow (no soft blur). `.card` → `.card-header` with title left, filter form right → `.table-responsive` → `.table table-striped table-hover table-sm align-middle mb-0` → optional `.card-footer` with page count + pagination. Sortable headers are links with a `bi-chevron-up/down` indicator; never hand-rolled sort UI.
- **Tables:** full 2px ink grid, ink header row with paper text, grey row-hover, tabular figures. Money cells right-aligned, `text-nowrap`, formatted through the `money` Jinja filter — always pass the currency explicitly (`|money('idr')`); totals across mixed currencies convert via `EXRATE` before summing.
- **Inputs:** label above input, 2px ink border, ink text on paper. Focus ring: 2px accent yellow offset 2px. Error text below in semantic red. No floating labels.
- **Badges:** shipment-kind badges use their own dark-tinted fill with white text, bold; module badges (INV/OPR/AP/AR/BYR…) use semantic `-subtle` pairs; status uses `success/danger-subtle`. One badge per concept.
- **Stat cards:** centered muted label above a large value, used in 4-up grids (`col-12 col-md-6 col-lg-3`); value color may use a semantic hue for emphasis, label stays muted.
- **Navigation (sidebar):** paper background, ink text; active item = 3px left accent bar + ink fill + paper text + yellow icon indicator; font weight 700. Group labels are uppercase muted; sub-items are muted until hover/active and differentiate by smaller text and indent, not smaller icons. All icons render at one shared size in a fixed-width box. Revealed groups get a grey inset background so children read as a nested block; groups auto-expand when their `active_page` matches.
- **Empty States:** Icon-based composition with descriptive text and action button — check-circle in `success`, one headline, one muted sentence, no illustration.
- **Skeletons:** Shimmer animation matching component dimensions where a loading state exists; no circular spinners.
- **i18n:** every user-visible string goes through `_t()` with keys in EN/ID/ZH; badges map machine values through label helpers (`anomaly_label`), never render raw enum text.

## Do's and Don'ts

- Do: wrap every data table in the table-card pattern; add new columns with nowrap/truncate rules; extend `--color-*` tokens instead of writing hex in templates; scope per-company pages to the active DB from the header selector.
- Don't: hardcode `table-light` or any light-only treatment (breaks dark theme); render amounts without an explicit currency; introduce a second accent hue; put decorative cards around single values that aren't stats; add animation beyond the 120ms hover transition.

## Motion

- **Approach:** minimal-functional — this is a ledger, not a showcase.
- **Easing:** enter(ease-out) exit(ease-in) move(ease-in-out)
- **Duration:** micro(100-120ms) for hover/active; no longer transitions anywhere.
- **The one authored moment:** the sidebar active-indicator bar sliding between items as you navigate.
- **Reduced motion:** `prefers-reduced-motion: reduce` suppresses every transition and animation.

## Decisions Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-09-11 | Initial design system created | Extracted from theme.css + CoreUI dark tokens during the 2026-09-11 design review; verified against all eight live pages |
| 2026-09-11 | Explicit-currency rule for money filter | IDR rows rendered with `$` when the default was relied on (FINDING-001) |
| 2026-09-11 | tabular-nums global on right-aligned table cells | Money columns must align digit-for-digit across rows and themes |
| 2026-12-13 | New DESIGN.md reference adopted: brutalist palette + Courier New replace the purple/dark-enterprise spec (DESIGN_AUDIT.md, review/int-t_c16dbf0b) | User supplied a new brutalist reference; the previous purple family, IBM Plex Sans, and 120ms motion no longer apply. `theme.css` is retuned to Courier New, black/white/red/blue/yellow tokens, 0px radius, and 200-300ms motion. Table cards, money/badge/stat-card/sidebar patterns and the CoreUI light/dark toggle are preserved. |
| 2026-12-13 | Landing-page sections of the new reference are not applicable to this console | The reference targets landing pages/SaaS (split hero, zig-zag feature rows, 1280px marketing column). This product has no marketing surface; those sections are dropped, and §Layout/§Components describe the console shell and table cards instead. |
| 2026-12-13 | Light/Dark stays Full/Full, deviating from the reference's Full/No | The app ships a theme toggle used in projector/print moments; removing the light theme would break the header switcher. Both themes share one paper-and-ink system, and badge fills darken the kind hue 28% toward black so white text clears 4.5:1 in both themes. |
| 2026-12-13 | `surface` mid-grey is a secondary region color, not the page background | `#808080` behind a dense finance table fails legibility; the page stays paper (white) or ink (black) with grey reserved for secondary text, borders, and revealed nav groups. Recorded as the deliberate deviation from §Colors' "Dark surface, primary background" reading. |

## Use Case

Internal freight operations console: login, dashboards, list pages, drill-downs, admin. Landing pages and SaaS marketing surfaces are explicitly out of scope for this repository.

<!-- Source: https://designmd.app/library/brutalist-web-design \u00b7 designmd.app -->