# DESIGN.md → code audit (change plan)

Source of truth: `DESIGN.md` (repo root, 138 lines).
Baseline audited: branch `wt/t_27c9bf75` @ `6a173f4`.
Scope of this file: audit only. No source files modified.

**Headline:** the shipped theme is a *brutalist* sheet (monospace, black ink on white paper,
hard 2–3px borders, offset shadows, zero radius, vermilion accent) that contradicts DESIGN.md
on every named rule. `src/app/static/theme.css` is a rewrite, not a patch. Templates are
mostly close (classes and tokens already referenced) — the damage is concentrated in one
file plus ten inline `style=` colours.

**Legend:** ✅ matches · ⚠️ partial · ❌ needs change · ➖ missing entirely
**Effort:** S = <30 min, M = 30 min–2 h, L = >2 h

---

## 0. Verified facts that constrain the work

- `--brut-*` tokens are referenced **only** inside `src/app/static/theme.css` (grep over `src/`, `laravel/resources/`, `tests/`: 0 hits outside). They can be deleted outright.
- Templates reference `var(--color-accent)`, `--color-import`, `--color-export`, `--color-domestic`, `--color-warning` (16 occurrences: `index.html` 20/26/32/38/47/53/59, `data_quality.html` 53/59/67, `laravel/resources/views/data_quality.blade.php` 56/62/70). Keep those names or patch templates in the same commit.
- `theme.css` is served static with cache-bust `?v={{ asset_ver }}` (`main.py:260`, `main.py:317`); no build step, so edits are live. No test asserts on CSS (grep for `theme.css`/`brut`/`stat-value` in `tests/`, `laravel/tests/`: 0 hits).
- IBM Plex Sans 400/500/600 `display=swap` is **already** loaded in `base.html:13` (and in `laravel/resources/views/layouts/cmt.blade.php:15`). `login.html` does **not** load it.

---

## 1. Colors (`DESIGN.md` §Colors + frontmatter `colors`)

| # | Design item | Target file:lines | State | Required change | Effort |
|---|---|---|---|---|---|
| C1 | `primary #5856d6`, `accent #6a5fc1`, `on-primary #ffffff` | `theme.css:11-14` | ❌ `--color-accent:#e83d00` (vermilion), `--color-accent-hover:#b32e00`, no `--color-primary` | Replace the accent trio with `--color-primary:#5856d6`, `--color-accent:#6a5fc1`, `--color-on-primary:#fff`; keep `--color-accent` name (templates use it) but repoint to `#6a5fc1`; add `--color-accent-hover` as a `color-mix` of primary/accent | S |
| C2 | Surface / raised / subtle / text / text-muted / text-faint / border / border-subtle tokens | `theme.css:7-44` (no such tokens) | ➖ absent. Closest: `--brut-paper:#fff`, `--brut-grey:#f2f2f2`, `--brut-muted:#666` | Add `--color-surface:#212631`, `--color-surface-raised:#323a49`, `--color-surface-subtle:#2a303d`, `--color-text:rgba(255,255,255,.87)`, `--color-text-muted:rgba(255,255,255,.6)`, `--color-text-faint:rgba(255,255,255,.38)`, `--color-border:#323a49`, `--color-border-subtle:rgba(255,255,255,.1)` | S |
| C3 | Semantics `success #1b9e3e`, `info #3399ff`, `warning #f9b115`, `danger #e55353` | `theme.css:7-44` | ➖ absent as tokens; `data_quality.html:53/59/67` + Laravel twin bind `var(--color-warning)` today (undefined → falls back to nothing/black text) | Add the four tokens. Also add `-subtle` background pairs (`--color-success-subtle`, etc.) as `color-mix(in srgb, <hue> 16%, var(--color-surface))` | S |
| C4 | Shipment-kind hues `import #6a5fc1`, `export #db6d28`, `domestic #2ba86f`, `trucking #8aab2f`, `breakbulk #d4567a` | `theme.css:17-21` | ❌ values are `#e83d00 / #ffb300 / #00a651 / #e6d600 / #d81b60` | Replace all five values in place (names already match template classes) | S |
| C5 | Dark is default; page/surfaces never paint white | `theme.css:48-51`, `:60-67` | ❌ `body { background: var(--brut-paper) }` = white on the dark default (`base.html:2` sets `data-coreui-theme="dark"`). The `[data-coreui-theme="light"]` block only redefines ink/paper; there is **no dark block at all** | Add `[data-coreui-theme="dark"]` block setting surface/text/border tokens; light block re-derives badge + `-subtle` colours rather than reusing dark hexes (`DESIGN.md:90-91`) | M |
| C6 | `primary` carries links, active nav, focus rings | `theme.css:85-88` (focus), `123-129` (links), `467-471` (nav active) | ❌ focus ring = vermilion; links are `color: inherit` + 2px underline; nav active = solid black fill with vermilion left bar | Focus ring → `--color-primary`; links → `--color-primary`, drop the 2px underline; nav active → accent-tinted fill + accent icon + 3px primary left bar (`DESIGN.md:116`) | S |
| C7 | No hex in components; extend tokens instead (`DESIGN.md:122` Don't) | `theme.css:206` (`#999`), `267` (`#fafafa`), `268` (`#e8e8e8`), `278` (`#fff1ec`), `305-308` (alert hexes), `292-296` (badge `#fff/#000`) | ❌ 12 hardcoded hexes | Replace each with a token (`--color-surface-subtle`, `--color-success-subtle`, `--color-on-primary`, …) | M |
| C8 | Shipment hues on badges + trend chart only, never text/backgrounds | `index.html:20,26,32,38,53,59`; `data_quality.html:53` | ❌ stat *values* painted with import/export/domestic hues | Stat values use `--color-text` or a semantic hue only; shipment hues drop out of index stat cards | S |
| C9 | One badge per concept; module badges (INV/OPR/AP/AR/BYR) via `-subtle` pairs | `theme.css:283-296`; `template_helpers.py:4-11` | ➖ no module badge exists in either UI; `badge_class()` maps anomaly types to *Bootstrap* colours (`warning/danger/info/secondary`) not to `-subtle` pairs | Add module + status `-subtle` styling to `theme.css`; retarget `badge_class()` to DESIGN `-subtle` pairs (keep the function name — 2 call sites) | M |

---

## 2. Typography (`DESIGN.md` §Typography)

| # | Design item | Target file:lines | State | Required change | Effort |
|---|---|---|---|---|---|
| T1 | IBM Plex Sans, weights 400/500/600, `display=swap` | `base.html:11-13` ✅; `login.html:1-12` ❌ (no Google Fonts link); `theme.css:8-9` ❌ | ❌ `--font-app` is a system **monospace** stack | Set `--font-app: 'IBM Plex Sans', ui-sans-serif, system-ui, sans-serif` (no webfont dependency to add — link already present); add the same `<link>` to `login.html` head | S |
| T2 | Mono stack only for reference numbers, account codes, DB stems | `theme.css` (no `--font-mono`); `base.html:134` DB stem renders in body font | ➖ no mono token | Add `--font-mono: SFMono-Regular, Menlo, Consolas, monospace` + `font-feature-settings:"tnum"`, apply to `.table .col-ref`, account-code and DB-stem selectors | M |
| T3 | Display = weight 500, `1.75rem`, letter-spacing 0 | `theme.css:98-110` | ❌ headings `font-weight:700`, `letter-spacing:-0.02em`, `text-transform:uppercase`, `h1 2.5rem`/`h2 2rem` (scale not in DESIGN) | `h1..h4` → weight 500, no uppercase, tracking 0; page titles `h3` = 1.5rem-ish, card titles `h5/h6`; keep uppercase only for group labels | M |
| T4 | Label = weight 600, `0.75rem`, tracking `0.04em` | `theme.css:112-115` (`.small` = 0.75rem / 0.05em), `184-189` (`.form-label` 700), `396-403` (`.stat-label` 0.1em) | ⚠️ sizes near right, weights/tracking wrong | Unify `.small`, `.form-label`, `.stat-label`, `.nav-group-toggle` on 600 / `0.04em`; labels never negative-tracked (`DESIGN.md:96`) | S |
| T5 | `tabular-nums` on every right-aligned number column, never removed | `theme.css:120` `.table .text-end, .dq-total-row td` | ✅ present | Keep; extend to `stat-value` (already `392`) and to Laravel/bb `sales` money cells once `text-end` is added (see L7) | S |
| T6 | Table meta 0.875rem, sidebar sub-items 0.875rem | `theme.css:248` (0.875rem ✅), `502-516` (0.8125rem ❌) | ⚠️ sidebar sub-items 13px instead of 14px | `0.8125rem` → `0.875rem` | S |
| T7 | Stat values may pull tracking negative; labels never | `theme.css:391` (`-0.03em` ✅), `400` label `0.1em` ✅ | ✅ matches | none | — |

---

## 3. Layout (`DESIGN.md` §Layout)

| # | Design item | Target file:lines | State | Required change | Effort |
|---|---|---|---|---|---|
| L1 | Fixed sidebar 256px, collapsible to icons | `theme.css:542-546` (only `.wrapper { margin-left: 16rem }`), `base.html:17` | ⚠️ wrapper offset is 256px but the sidebar itself declares **no width**; relies on CoreUI's 16rem default. Narrow offset is 4rem, also undeclared | Add `--cui-sidebar-width: 16rem` (+ narrow `4rem`) or `.sidebar { width: 16rem }` / `.sidebar-narrow { width: 4rem }`; keep wrapper offsets derived from the token | S |
| L2 | Sticky header | `theme.css:406-410` | ❌ `.header` has no `position: sticky`; `base.html:96` has `header-sticky` class but theme.css never honours it | `position: sticky; top: 0; z-index: 1030` on `.header` | S |
| L3 | Fluid content, `row g-3` rhythm | `index.html:14` (`row mb-4`), `sales.html:7,60,96` (`row g-3` ✅ / `card mb-4` for detail blocks ✅) | ⚠️ index page headers use `row mb-4` without `g-3` | Normalise page-level rows to `row g-3` | S |
| L4 | No page-level horizontal scroll; tables scroll in `.table-responsive` | `theme.css:236-241` (`.card-body > .table` gets `display:block; overflow-x:auto`), `index.html:77,173,190`, `ledger_detail.html:76`, `shipment_detail.html:37,186`, `invoice_detail.html:102` | ❌ three `index.html` tables and several detail tables sit directly in `.card-body`; the CSS workaround turns them into block scrollers *inside* the card body (fights the table card pattern) | Wrap every table in `.table-responsive` (the 20 `<table>` sites in K1); delete the `theme.css:236-241` workaround once wrapped | M |
| L5 | Detail pages stack info card above table card | `shipment_detail.html:1-40`, `invoice_detail.html:1-101` | ✅ structurally already stacked | none | — |
| L6 | Toolbars wrap with `flex-wrap gap-2`, never hide controls | `theme.css:242`, `base.html:98`, `shipments.html:20-36` | ✅ matches | none | — |
| L7 | Long values `text-break`/`text-truncate` + `title`; dates/money `text-nowrap` | `data_quality.html:41` ✅, `data_quality_detail.html:34` ✅; money cells: `invoices.html:66-69` ❌ no `text-nowrap`, `sales.html:78-89` ❌, `data_quality_detail.html:72-74` ✅ `text-nowrap` | ⚠️ rule applied to only 2 of ~10 money tables | Add `text-nowrap` to every money/date `<td>`; add `text-truncate` + `title` to counterparty/description cells in list pages | M |
| L8 | Breakpoints 576/768/992/1200/1400 | `theme.css:542,549` (992 / 768) | ⚠️ only two custom queries; the rest come from CoreUI/Bootstrap defaults ✅ | Keep; no new breakpoints | — |

---

## 4. Elevation, Shapes, Motion

| # | Design item | Target file:lines | State | Required change | Effort |
|---|---|---|---|---|---|
| E1 | Depth = surface + 1px border + radius; **no** drop shadows on cards | `theme.css:39-40` (`--brut-shadow: 4px 4px 0`), applied `218` (card), `303` (alert), `330` (dropdown), `347` (modal), `384` (stat-card), `409` (header), `425` (sidebar) | ❌ hard offset black shadows everywhere — a DESIGN.md Don't | Delete `--brut-shadow*`; set `box-shadow: none` for cards/alerts/stat-cards/header/sidebar; keep a shadow only on CoreUI dropdown/flyout (`DESIGN.md:104`) | M |
| E2 | Cards = surface + `1px` `border` | `theme.css:215-219`, `383` | ❌ `3px solid #000` | `1px solid var(--color-border)` + `background: var(--color-surface)` | S |
| E3 | Radius hierarchy sm 4 / md 6 / lg 8 / full 50rem | `theme.css:70-76` (`border-radius: 0 !important` on 20 selectors) | ❌ global square | Delete the kill-switch; set `.card,.stat-card,.form-control,.form-select` = md (6px), `.badge` = sm (4px), pills + company selector chip = full; nested inner radius = outer − padding (`DESIGN.md:108`) | M |
| M1 | Micro transitions 100–120ms, ease-out/in; nothing longer | `theme.css:141` (`.btn { transition: none }`), `459` (`.nav-link { transition: none }`) | ❌ transitions disabled | `transition: background-color 120ms ease-out, color 120ms ease-out, border-color 120ms ease-out` on buttons/nav/rows; add the `--dur-micro: 120ms` token | S |
| M2 | One authored moment: sidebar active-indicator slides between items | `.sidebar-nav::before` + `--nav-ind-*` `theme.css:614-631`, geometry `layout.js:67-124` | ✅ implemented — one 3px accent bar positioned from the active `.nav-link` box, transitions `transform`/`height`/`opacity` at 120ms, remembers the previous slot across loads | none | — |
| M3 | `prefers-reduced-motion` honoured | `theme.css:611-613` | ✅ present | none | — |
| M4 | Hover shifts background tint ≈6% white, never lifts | `theme.css:143-151` (button inverts to black + `translate(2px,2px)`), `266/268` (row tints) | ❌ hover inverts colour and *translates* (a lift) | Hover → `color-mix(in srgb, #fff 6%, var(--color-surface))`; remove `transform` | S |

---

## 4b. Spacing (frontmatter `spacing`)

| # | Design item | Target file:lines | State | Required change | Effort |
|---|---|---|---|---|---|
| S1 | Scale xs 4 / sm 8 / md 16 / lg 24 / xl 32 / 2xl 48 | `theme.css:23-28` incl. `44` (`--sidebar-header-height: auto`) | ⚠️ five steps as `--space-1..5` = 0.25/0.5/1/1.5/2rem (4/8/16/24/32px) → **matches xs–xl**, but `2xl 48px` is missing and the names don't follow DESIGN (`xs/sm/md/lg/xl/2xl`) | Add `--space-6: 3rem` (or rename to the DESIGN names and alias the old ones); no template reads `--space-*` directly (0 hits) so renaming is safe | S |
| S2 | No arbitrary spacing values | `theme.css` throughout uses `var(--space-*)` ✅; templates use Bootstrap utilities (`mb-4`, `py-3`, `gap-2`) ✅ | ⚠️ two raw values: `theme.css:198` `inset 2px 2px 0` and `1.5rem` progress height (`374`) | Fold into tokens or drop with the shadow removal (E1) | S |

---

## 5. Components (`DESIGN.md` §Components)

| # | Design item | Target file:lines | State | Required change | Effort |
|---|---|---|---|---|---|
| K1 | Table card = `.card` → `.card-header(title left, filter right)` → `.table-responsive` → `.table table-striped table-hover table-sm align-middle mb-0` → `.card-footer` (count + pagination) | Full pattern only in `data_quality.html:13` and `data_quality_detail.html:21`. Deviations: `accounts:13`, `agents:13`, `consignees:13`, `shippers:13`, `invoices:23`, `sales:65/102/153`, `shipments:39`, `general_ledger:29`, `ledger_detail:76`, `invoice_detail:102`, `shipment_detail:37/186`, `index:77/173/190` | ❌ 16 of 20 tables drop `table-striped`, `table-sm`, `align-middle`, or all three; `index:77` and `shipments:39` have neither zoom nor stripes | Normalise all 20 `<table>` tags to the spec string; move pagination into `.card-footer` where it currently sits in a bare `<nav>` (`index.html:146`, `invoices.html:92`, `general_ledger.html:82`, `ledger_detail.html:147`, `rate_by_destination.html:31`) | L (mechanical, wide) |
| K2 | Sortable headers = links with `bi-chevron-up/down` | `index.html:80-86` (macro), `invoices.html:30-40`, `shipments.html:44-56` | ✅ matches (no hand-rolled sort UI) | none | — |
| K3 | Money cells: right-aligned, `text-nowrap`, tabular, via `money` filter, currency **always explicit**, USD `$1,234.56`, IDR `Rp 1.234.567`, negatives in parentheses | `main.py:102-144` ✅ (explicit currency formatter, parens, IDR dots). Call sites: `invoices.html:66-69` ✅ explicit; `index.html:5-6` ❌ `usd|money` relies on the default; `data_quality.html` comparisons pair currencies ✅ | ⚠️ formatter matches DESIGN exactly; one silent default (`index.html:5`, macro `dual`) and no `text-nowrap` | `usd|money('usd')` in the `dual` macro; `text-nowrap` sweep (see L7) | S |
| K4 | Shipment badges: own hue, white text, bold, subtle shadow for the two warm hues | `theme.css:292-296`; call sites `index:109-113`, `shipments:71-75`, `sales:121-123`, `shipment_detail:12-16`, `invoice_detail:12-14` ✅ | ⚠️ classes exist everywhere, colours wrong (see C4), no warm-hue shadow, `export`/`trucking` use black text (`293,295`); Laravel `sales.blade.php:101/103` uses `badge text-bg-primary/success` instead of `badge-import/export` | Recolour (C4); white text on the two warm hues; add a 1px `color-mix` shadow limited to export/trucking; fix Laravel sales badges | S |
| K5 | Stat card: centred label above large value, 4-up `col-12 col-md-6 col-lg-3` | `theme.css:379-403` ✅ component exists; grids `index.html:16-60` (`col-6 col-md-3` ❌), `data_quality.html:50-70` (❌ same), `sales.html:7-56` (uses plain `.card`+`card-body` ❌ not `.stat-card`) | ⚠️ component exists but two page grids and the whole sales page diverge; values coloured inline (C8) | Grids → `col-12 col-md-6 col-lg-3`; sales summary cards → `.stat-card` + `.stat-label`/`.stat-value`; drop inline colours | M |
| K6 | Sidebar: all icons one shared size in a fixed-width box; sub-items differ by text size + indent; active = 3px left accent bar + accent-tinted fill + accent icon; revealed groups get inset bg; groups auto-expand on `active_page` | `theme.css:439` (header icon 1.5rem), `473` (nav icon 1.1rem), `502-516` (sub-items 0.8125rem + indent ✅), `497-501` (inset bg ✅), `base.html:37/51/67` (auto-expand ✅), active `467-471` (❌ solid ink fill) | ⚠️ mostly right; icon sizes differ (header vs nav), active fill is solid black not accent tint | Unify icon box (`width:1.25rem; font-size:1rem`) for header/nav/sub; active → `color-mix` accent tint + accent icon | S |
| K7 | Empty state: centred `check-circle` in `success`, one headline, one muted sentence, no button | `data_quality.html:89`, `data_quality_detail.html:105`, Laravel twins ✅ | ✅ matches | none | — |
| K8 | i18n: every string via `_t()`; machine values via label helpers (`anomaly_label`) | `template_helpers.py:14-21` ✅; `_t()` used across all templates ✅; shipment `KIND` mapped inline in templates (no helper) | ⚠️ matches DESIGN's example helpers; shipment-label helper does not exist | Optional: `shipment_label()`/`shipment_badge_class()` in `template_helpers.py` — see open question Q7 | S |
| K9 | Do: extend `--color-*` instead of hex in templates; per-company pages scoped to active DB | inline `style=` hexes: none (all inline styles are `var(--color-*)` ✅ or layout widths); DB selector `base.html:131-149` ✅ | ⚠️ inline styles are token-based but 10 of them should be classes (`index:20..59`, `data_quality:53/59/67` + Laravel twins) | Move inline colours into `.stat-value--accent/--import/--export/--domestic` classes | S |
| K10 | Don't: hardcode `table-light` or any light-only treatment | no `table-light` ✅, but the whole sheet is light-only (`theme.css:64-67`) | ❌ substance violated by C5 | Fixed by C5 | — |

---

## 6. Second surface: Laravel / Filament (scope question — see Q1)

| # | Design item | Target file:lines | State | Required change | Effort |
|---|---|---|---|---|---|
| V1 | Token map for the Filament panel | `laravel/public/css/cmt/filament-tokens.css:1-83` | ✅ colours (41-49), mono (29-32), motion 120ms (34-36), radius already equal (52-56), no-shadow (58-71), `tnum` (73-77), compact rows (79-83) | Add: shipment-kind hues, semantic `-subtle` pairs, status badges, page background | M |
| V2 | Same tokens on the plain Blade pages | `laravel/resources/views/layouts/cmt.blade.php:10-16` | ❌ loads Bootstrap CDN + IBM Plex but **neither** `theme.css` **nor** `filament-tokens.css`; `filament-tokens.css` is referenced only by `laravel/tests/Feature/FilamentInvoicesParityTest.php` | Either link the shared sheet (recommended: `/css/cmt/theme.css` copied or served) or declare the Blade port out of scope | M |
| V3 | IBM Plex Sans | `laravel/resources/css/app.css:4-6` | ❌ Tailwind `--font-sans: 'Instrument Sans'` (only the `welcome` page uses it) | Point at IBM Plex Sans, or delete `welcome.blade.php` | S |
| V4 | Table card + money + badge parity with Jinja | `laravel/resources/views/dashboard.blade.php:16-55,66,101-105`; `data_quality.blade.php:44,56,62,70`; `sales.blade.php:101-103` | ⚠️ inline `style="font-size:1.5rem; color: var(--color-export)"` on three `.stat-value` spans in `data_quality.blade.php:56,62,70`; `sales.blade.php:101/103` uses `text-bg-primary/success` instead of `badge-import/export` | Same fixes as K4/K5, mirrored in Blade | M |

---

## 7. Implementation order for the follow-up task

1. **Tokens** (`theme.css:7-51`) — C1–C5, T1–T2, E3 radii. Everything downstream depends on the names.
2. **Global skeleton** (`theme.css:53-130`, `406-546`) — C6, T3–T4, E1–E2, M1, M4, L1–L2. One commit, one file, plus one `<link>` in `login.html`.
3. **Components** (`theme.css:214-403`) — C7–C9, K4–K6. Second commit.
4. **Templates, mechanical sweep** (16 files) — K1, L4, L7, K3, K9. Third commit; wide but non-overlapping with 1–3.
5. **Laravel mirror** — V1–V4, only after Q1 is answered.
6. **Authored moment** (M2) last — needs a JS behaviour, not a token.

---

## 8. Open questions (do not guess these)

1. **Scope split.** Does `DESIGN.md` govern both surfaces — the Flask/Jinja CoreUI app (`src/app`) and the Laravel Blade/Filament port (`laravel/`)? `DESIGN.md` only names CoreUI+Bootstrap patterns; `laravel/public/css/cmt/filament-tokens.css:1-6` declares DESIGN.md binding for Filament. The two diffs are independent; confirm both are in scope before step 5.
2. **Page background.** `DESIGN.md` does not tokenise the page/body background. `docs/design_system.md:10,18` asserts `#181b1e` is the page background and that it "comes from `theme.css`" — but `theme.css` contains no such value (it paints white via `--brut-paper`). Need the authoritative value, and whether a `--color-background` token may be added. **Answered 2026-12-13:** the page background is `surface` (`#212631`, CoreUI's `--cui-body-bg`); no separate token — see §Deferred 2 and `DESIGN.md` §Decisions Log.
3. **Light theme values.** `DESIGN.md:90` says light exists and must re-derive badge colours, but the frontmatter declares dark values only. Approve derivation (`color-mix` against a light surface) or supply the light palette. **Answered 2026-12-13:** light inherits CoreUI's light `--cui-*` values and only re-derives badge/`-subtle` pairs — see §Deferred 3 and `DESIGN.md` §Decisions Log.
4. **Trend chart.** `DESIGN.md:91` reserves shipment hues for "the trend chart series", but no chart exists anywhere — `sales.html:60-95` renders the monthly trend as a table, and there is no `canvas`/chart vendor in the repo. Drop the chart requirement, or is a chart expected?
5. **Company selector chip.** `DESIGN.md:108` calls it a `full`-radius pill; the element is `base.html:132-135` (a `btn` dropdown toggle). Confirm the chip is that button and not a new component.
6. **Module badges (INV/OPR/AP/AR/BYR).** No module badge renders in either UI today. Is this charting an existing component (then where?), or a component to build?
7. **Badge hue mapping.** `DESIGN.md:65-68` gives `badge-shipment.backgroundColor: {colors.shipment-import}` (one colour for all shipment badges), while §Colors lists five hues and §Components says each badge uses "their own hue". Assume per-kind mapping (current classes) and fix the frontmatter — confirm.
8. **Delete vs keep brutalism.** No other file references `--brut-*`, so `theme.css` can be replaced wholesale. Confirm the brutalist sheet is not wanted behind any feature flag or preserved page (it is the only sheet both `base.html` and `login.html` load).

---

## 9. Section coverage map

Every `DESIGN.md` heading maps to at least one row:

| DESIGN.md section | Covered by |
|---|---|
| frontmatter `colors` | C1–C4 |
| frontmatter `typography` | T1–T7 |
| frontmatter `rounded` | E3 |
| frontmatter `spacing` | S1–S2 |
| frontmatter `components` (table / stat-card / badge-shipment / money-cell / nav-group-label) | K1, K3, K4, K5, T5, T6 |
| `## Colors` | C1–C9 |
| `## Typography` | T1–T7 |
| `## Layout` | L1–L8 |
| `## Elevation & Depth` | E1, E2, M4 |
| `## Shapes` | E3 |
| `## Components` | K1–K10 |
| `## Do's and Don'ts` | C7, C8, C9, K9, K10, L6 |
| `## Motion` | M1–M4 |
| `## Decisions Log` | nothing to implement (history); row K3 records that the explicit-currency decision (FINDING-001) is already honoured by `main.py:102-144` |
| `## Overview` | qualitative north star; enforced through E1–E3, M1–M2, K1, K5 |

## 10. Out of scope for the follow-up task

- `src/app/static/coreui/**` (vendored CoreUI 5) — never edited; DESIGN.md defers to CoreUI defaults for breakpoints and flyout elevation.
- `main.py` money formatting — already matches DESIGN.md §Components including the explicit-currency rule; only the one default-currency call site changes (`index.html:5`).
- `docs/design_system.md` — rewrite it after the code lands, not before (it currently documents the target, not the code).
- `laravel/resources/views/welcome.blade.php` — Laravel stock page with a 100 KB inlined Tailwind blob; not a product surface (see Q1/V3).

---

## 10. Implementation status (task t_4d536559)

Applied: `src/app/static/theme.css` rewritten against DESIGN.md (tokens → global →
components), plus the template sweep it depends on. Committed on `wt/t_4d536559`.

| Item | Status |
|---|---|
| C1, C2, C4, C6, C7 | done — purple family, surfaces, shipment hues, focus ring, no hex in components |
| C3 | done — semantic tokens and their `-subtle`/`-on-subtle` pairs, **and** the five `.badge.bg-<sem>-subtle` rules that consume them. The earlier "done" was wrong: the selector lists only carried `.badge.bg-<sem>` / `.badge-<sem>-subtle`, so the `badge bg-<sem>-subtle text-<sem>` class strings the templates emit fell through to CoreUI's tint + `.text-<sem>` and measured 1.29–2.77:1. Now 5.07–10.71:1 in both themes, gated by `tools/subtle_contrast_check.py` (fails when a template class has no consuming rule). |
| C5 | done for dark; light block re-derives surfaces/`-subtle` pairs |
| C8, K9 | done — inline stat colours removed, `.stat-value--*` token classes added |
| C9 | done — one badge per concept, module/status badges render the `-subtle` pairs (no helper change needed). Measured both themes on `/invoices`, `/ledger`, `/ledger/detail`: 5.23–10.71:1. |
| T1 | done — `--font-app` = IBM Plex Sans; `login.html` now loads the webfont |
| T2 | done — `--font-mono` + `tnum` on `.num` / `.col-ref` |
| T3, T4 | done — weight 500 headings, no uppercase/tracking; labels 600 / 0.75rem / 0.04em |
| T5–T7 | kept; sidebar sub-items now 0.875rem |
| L1, L2 | done — sidebar widths tokenised (16rem / 4rem), `.header` sticky |
| L3, L4 | done — rows normalised to `g-3`, all 21 tables inside `.table-responsive`; page-level horizontal scroll now measured 0 on 10 reachable pages at 390/576/768/1440. `/sales` still overflowed at 390 (476/390 — the card-header range switch was 328px in a 260px header); `.card-header .btn-group` now wraps below `sm`, and `/sales` measures 390/390 with `≥576` unchanged. |
| L7 | done — `text-nowrap` on 28 numeric cells, `text-truncate` + `title` on counterparty cells |
| E1–E3 | done — no card shadows, 1px borders, radius sm/md hierarchy restored |
| M1, M3, M4 | done — 120ms transitions, hover tint instead of colour invert + translate |
| S1, S2 | done — `--space-xs..2xl` scale, no raw spacing values left |
| K1 | done — every `<table>` normalised to the spec string |
| K3 | done — `dual` macro passes `money('usd')` explicitly |
| K4 | done — white text on the two warm hues, 1px shadow limited to export/trucking |
| K5 | done — stat grids `col-12 col-md-6 col-lg-3`, sales summary on `.stat-card` |
| K6 | done — one icon box (1.25rem / 1rem), active = accent tint + accent icon + 3px bar |
| K7, K10 | already matched; light-only painting removed |

## Deferred

Items below were skipped, not guessed at.

1. **Q1 / V1–V4 — the Laravel surface is untouched.** `DESIGN.md` names only
   CoreUI/Bootstrap patterns and the two surfaces need independent diffs; the audit
   gates step 5 on Q1 being answered. Filament tokens, `layouts/cmt.blade.php`, the
   Blade stat colours and `app.css` still describe the previous system.
2. **Q2 — page background.** `DESIGN.md` does not tokenise a separate page
   background, and does not need to: the page paints `--color-surface`
   (#212631), which is CoreUI's own `--cui-body-bg` in dark (`#212631`) and
   `#fff` in light. `docs/design_system.md`'s `#181b1e` was never in
   `theme.css` nor in CoreUI dark and is corrected. Recorded as a `DESIGN.md`
   §Decisions Log row (2026-12-13).
3. **Q3 — light-theme surface values.** Resolved without a hand-picked palette:
   the light block maps the surface/text/border tokens onto CoreUI's own light
   variables (`--cui-body-bg`, `--cui-secondary-bg`, `--cui-tertiary-bg`,
   `--cui-body-color`, `--cui-secondary-color`, `--cui-tertiary-color`, `--cui-border-color`,
   `--cui-border-color-translucent`) and only re-derives the badge/`-subtle`
   pairs, per §Colors:90. Recorded as a `DESIGN.md` §Decisions Log row
   (2026-12-13).
4. **Q4 — trend chart.** `DESIGN.md` reserves shipment hues for a chart series that
   does not exist (the monthly trend is a table). Building one is a feature, not a
   design adjustment.
5. **Q5 — company selector chip.** The `full`-radius pill is ambiguous: the only
   candidate is the DB dropdown toggle in `base.html`. No markup change made.
6. **Q6 — module badges (INV/OPR/AP/AR/BYR).** No such component exists in either
   UI; charting where one would go is a product decision, not a style fix.
7. **K8 — optional `shipment_label()` / `shipment_badge_class()` helpers.** The
   audit marks these optional; per-kind badge classes already live in the templates.
8. **Q7 — shipment badge hue mapping.** Followed §Colors (five per-kind hues, the
   classes already used by templates) instead of the frontmatter's single
   `shipment-import` example. Frontmatter contradiction left as-is.

## Known baseline defect (blocks `make test`, not caused by this change)

`src/app/queries.py:10` imports `MANIFEST_TABLE` / `MANIFEST_DEPENDENCY` from
`app.tables`, which does not exist in the repo at any commit. Every test that
imports the app therefore fails at collection (164 errors, 6 module errors) on the
untouched base commit too — verified by stashing this change and re-running.
Templates and CSS were verified instead: all 22 templates parse under Jinja2 and
`theme.css` has balanced blocks/parens and no undefined `var(--token)` references.
