# Laravel → FastAPI port report (historical)

> **Historical — 2026-12-13.** The Laravel app was deleted; Python + FastAPI is
> the only supported stack. This report records what the PHP build did that was
> carried over, and what was intentionally dropped. It is the reference for
> "why is feature X not here?" questions — see also `CHANGELOG.md`.

Scope: every row marked `missing` or `partial` in the parity tables of
`docs/laravel-removal-inventory.md` (§3), plus the `n/a` rows that could be
mistaken for gaps. Base commit: `c6b470a` (main). Laravel is deleted by a
sibling task; nothing from it is ported outside this list.

## Implemented

### 1. Weak-credential purge — was `missing`

`CmtAuth::weakPasswordsFor` + `php artisan cmt:auth:purge-weak-credentials`
had no Python twin, so an upgraded DB could keep `admin:admin` forever.

- `src/app/auth.py`: `WEAK_PASSWORDS`, `weak_passwords_for()`,
  `UserStore.find_weak_credentials(delete=False)` — scans the users table,
  re-hashes each candidate password with the row's salt, and (with
  `delete=True`) removes the account plus its sessions.
- `tools/purge_weak_credentials.py`: CLI at parity with the artisan command —
  report-only by default, `--delete` to purge.
- `tests/test_weak_credentials.py`: detects known defaults and
  `username==password`, leaves accounts in place in report mode, deletes only
  weak users and only their sessions, and exercises the CLI.

Deliberate divergence, recorded: Laravel's CMT_USERS seeding *rejected* weak
passwords; FastAPI's seeding repairs declared users instead, because
`CMT_USERS` is authoritative (see the CMT_USERS task). The purge is therefore
the control for pre-existing rows rather than for new seeds.

### 2. i18n catalogs — was `partial`

73 `laravel/lang/cmt/en.json` keys were absent from
`src/app/translations/en.json`. 69 are now ported verbatim, in all three
locales: `src/app/translations/{en,id,zh}.json` (271 → 340 keys each), copied
from `laravel/lang/cmt/{en,id,zh}.json` while the tree still existed.

Dropped 4 keys: `Misc`, `Language`, `Theme`, `Light` — Filament admin-panel
chrome; FastAPI has no Filament panel, and the four labels have no other
consumer.

The 69 keys are catalog data plus the live labels for the F-28 listings (§4):
the listings now render those columns, the Laravel empty-state strings
(`No agents found.` / `No shippers found.` / `No consignees found.`) and the
search placeholders (`Search agent code, name, or sub code`, …), so the ported
translations are exercised, not dead entries.

`tests/test_i18n_catalog_parity.py` pins the invariant that matters: all three
locales carry the same key set, and the report-page labels are present in
each — an asymmetric port would silently fall back to the raw key.

### 3. Filament slugs `/account` and `/consignee` — were `partial`

`src/app/main.py` now serves both old slugs as temporary redirects (307) to
`/accounts` and `/consignees`. Temporary, not 301/308: a permanent redirect
would let browsers cache the old slug after the canonical one changes again.
Covered by `test_filament_slug_aliases_redirect` in
`tests/test_reference_pages.py`.

### 4. F-28 listing columns — were `partial`

The four Laravel Filament listings rendered far more fields than the FastAPI
pages, and `docs/f-28-listing-reference.md` specifies the full sets, so the
FastAPI listings did not meet their own spec:

| Page | Before | After (spec) | New columns |
| --- | --- | --- | --- |
| `/agents` | 5 | 11 | Agent Code, Sub Code, Invoice Agent, Rate, Address, Fax, PIC, Credit Account |
| `/shippers` | 5 | 14 | Shipper Code, BU, Customer Type, Payment Term, Address, Phone, Fax, NPWP Address, NPWP Date, SIUP No, SIUP Date, Account Code |
| `/consignees` | 4 | 5 | Consignee Code, Phone, Fax |
| `/accounts` | 6 (4th header repeated `Group`) | 8 | Account Name, Normal Balance, Entry Allowed, Inactive From; duplicate header dropped |

Column sources are the real DBF schema, verified against
`data/CMT.db`: `AGENT.ADDRESS1..3`, `SHIPPER.ADDRESS1..3`,
`NPWP_ALAMA`/`NPWP_ALAM2`, `NPWP_DATE`, `NO_SIUP`, `TGL_SIUP`,
`ACCOUNT.ENTRY`/`NOACTIVE`. Address parts are joined into one cell, empty
parts dropped. Sort headers stay on the columns the spec lists as sortable.

Touched: `src/app/queries.py` (3 SELECTs), `src/app/templates/{agents,
shippers,consignees,accounts}.html`, `tests/conftest.py` (test DDL),
`tests/parity/parity_dataset.py` (dataset tables widened to the production
column sets so `test_schema_gate` keeps catching production-absent columns).

`test_listing_columns_match_the_f28_reference` asserts the header set *and its
order* for all four pages, plus that the new column values reach the HTML.
`test_agents_listing`'s two empty-state assertions moved from `No data` to
`No agents found.` (the Laravel empty-state wording, now a live key).

## Intentionally dropped (with reason)

| Row | Status | Reason |
| --- | --- | --- |
| `CmtQueries::getPerformanceBy{Shipper,ShippingLines,Agent,ConsigneeImport}`, `getArReceipts`, `getApPayments` | dropped | These PHP readers back `DashboardController` methods that have **no route** and no Blade view (`arReceipt`/`apPayment`/`rateByDestination`/`statementOfAccount`), so nothing in Laravel could display them — dead code, not a feature. |
| FastAPI `/projects-jobs`, `/performance`, `/ap-payment`, `/ar-receipt`, `/statement-of-account`, `/gross-profit` | not a port | FastAPI-only URLs that 500 on missing templates/services (inventory §0.3). They need new templates + services against the synced DBF schema; there is no Laravel page to port from. Tracked as its own FastAPI task. |
| Laravel `cache` / `jobs` migrations | dropped | FastAPI has no queue or cache layer; no code reads those tables. |
| `app/Parity/*`, `app/CaptureHarness/*`, `php artisan parity:capture`, `tests/Parity/Suite/*`, 20 snapshot JSONs | dropped | Snapshots assert Laravel framework internals (Eloquent, events, policies, validation, notifications, routing). No Python analogue exists or is meaningful; the Python parity harness (`tests/parity/`, `tools/parity_*.py`) is the surviving implementation. |
| Filament `AdminPanelProvider`, `Support/Panel/CmtGuard`, `Filament/Pages/*` | dropped | Already absent from git at `c6b470a`; no admin panel exists in FastAPI (hand-rolled Jinja + role gates). |
| `AddSecurityHeaders` middleware | dropped | Already absent from git; `src/app/middleware.py` sets the same headers. |
| Laravel `/api/*` routes | dropped | `routes/api.php` is an empty `Route::prefix('api')` group — never existed. FastAPI's `/api/*` endpoints are FastAPI-only. |
| `POST /ledger`, `GET /ledger/entries*`, `GET|POST /ledger/{id}` | dropped | PHP handlers return `{"ok": true}` stubs; no behaviour to port. |
| `P5RouteTest`, `ApiSummaryScopeTest` | dropped | Assert routes Laravel never had (`/api/health`, `/api/summary`, `/api/sync-status`); they fail by construction. |

## Base-branch defect found while verifying (not fixed here)

`c6b470a` (main) is missing two files the deployed merge `4b2a39e` contains, so
`app.main` cannot be imported and pytest cannot collect on this base:

- `src/app/tables.py` — imported by `src/app/queries.py:10`. Fixed by commit
  `80ad99a` on branch `wt/t_fde6f606`.
- `src/app/templates/macros.html` — imported by every F-28 listing
  (`{% from 'macros.html' import filter_bar, paginator %}`). Fixed by
  `0bb8ce4`, which reaches `4b2a39e`.

Verification below used both files placed temporarily in the worktree and
**left out of this commit** (they belong to the branches that own the fixes).
Both must land before this branch merges, otherwise the post-merge suite cannot
run.

## Verification

Run on this branch with the two temp files above in place, `py -3.13` (3.13 is
the interpreter with fastapi/pytest; the `python3` on PATH is 3.14 without the
deps):

| Command | Result |
| --- | --- |
| `py -3.13 -m pytest tests/ -q` | 190 passed, 1 skipped, 6 failed |
| `py -3.13 -m pytest tests/parity -q` | 39 passed |
| `py -3.13 -m pytest tests/test_schema_gate.py -q` | 4 passed, 1 skipped |

The same 6 failures occur on the untouched base (verified by stashing this
branch's changes and re-running `tests/test_aging_reports.py` and
`tests/test_cross_links.py`): `test_cross_links` needs the unported
`/performance` template (§ dropped-rows table), and `test_aging_reports`' three
failures are pre-existing FastAPI defects in the A/R aging service — neither is
a Laravel port and neither is touched here. Baseline at base commit with the
two temp files: 162 passed / 6 failed; branch: 190 passed / 6 failed (28 new
passing tests, no new failures).

