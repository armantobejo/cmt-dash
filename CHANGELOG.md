# Changelog

All notable changes to the CMT Dashboard are documented here.

## [Unreleased]

### Removed
- **Laravel app deleted — Python + FastAPI is the only supported stack.** The
  whole `laravel/` tree (178 tracked files), the PHP-coupled cross-app parity
  tooling (`capture.sh`, `baseline/laravel.json`, `parity_gate.py`,
  `gen_parity_vectors.py`, `baseline_compare.py`, `make_p3_fixtures.py`,
  `parity-verification.yml`), the `test-laravel` Makefile target and every PHP
  step in CI are gone. Docs (README, DEPLOY, AGENTS, docs/) now describe only
  install / env / sync / run / test / deploy for Python.

### Intentionally dropped (not ported — no surprise work items)
See [`docs/laravel-port-report.md`](docs/laravel-port-report.md) for the reasoning;
these are deliberate omissions, not regressions:
- PHP-only report readers (`CmtQueries::getPerformanceBy*`, `getArReceipts`,
  `getApPayments`) — unrouted dead code, no Laravel page ever existed.
- The Laravel `/api/*` route group — it was empty and never existed.
- Ledger write endpoints + `/ledger/entries` — the PHP handlers returned
  `{ok:true}` stubs and wrote nothing.
- Laravel cache/jobs migrations — FastAPI has no queue or cache layer.
- `app/Parity/*`, `CaptureHarness`, `tests/Parity/Suite/*` and the 20 parity
  snapshot JSONs — Laravel framework internals (Eloquent, events, policies,
  validation, notifications, routing).
- Filament admin panel (`AdminPanelProvider`, `Support/Panel/CmtGuard`, Filament
  pages) — the panel was never carried over; FastAPI serves plain Jinja2 pages.
- 4 Filament chrome i18n keys (`Misc`, `Language`, `Theme`, `Light`) — no panel
  to render them.
- `AddSecurityHeaders` middleware — never existed; `src/app/middleware.py` sets the
  same headers.
- `P5RouteTest` + `ApiSummaryScopeTest` — asserted routes Laravel never had.
- Cross-app parity gate docs/ADRs (`docs/decisions/laravel-parity-harness.md`,
  `p5-capture-harness.md`, `p5-parity-diff-contract.md`, `p5-parity-gate.md`,
  `cross-app-primitive-parity.md`, `filament-view-layer.md`,
  `003-filament-defaultsort-source-of-truth.md`, `docs/f28-reference-report-pages.md`)
  — they documented deleted PHP tooling; the F-28 data contract lives in
  `docs/f-28-listing-reference.md` and `docs/f-28-listing-components-and-state.md`.

### Changed
- `docs/decisions/dbf-reading.md` (Q-01) is superseded: DBF reading stays in
  Python (`dbfread` + `tools/sync_db.py`); its sync-behaviour requirements
  (R1–R10) are retained as the contract.
- `docs/decisions/f-21-frontend-write-path.md` acceptance criteria rewritten in
  FastAPI terms (the decision itself is unchanged: `POST /sync` is the only
  exempt trigger, `tools/sync_db.py` is the sole writer of business tables).

### Known issues (observed on a clean checkout — app code, not docs)
Documented so the documented commands are not oversold; these are pre-existing
and belong to the app-code cards, not to this docs change:
- `python -m pytest tests/ --ignore=tests/parity` → **33 failed, 80 passed,
  1 skipped, 84 errors**. `python -m pytest tests/parity -q` → **39 passed**.
- Two Jinja templates are not tracked on `main`: `src/app/templates/macros.html`
  (imported by `agents.html`, `shippers.html`, `consignees.html`, `accounts.html`)
  and `src/app/templates/performance.html`. Those pages return 500 and fail
  their tests (`TemplateNotFound`).
- The app-suite fixture DB loses its tables partway through the session, so most
  later tests error with `sqlite3.OperationalError: no such table: …`
  (`QUOTATION_R`, `AGENT`, `NA`, `INVOICE`, …) — a test-fixture defect.
- `tools/run_gates.py --fast` reports `pytest parity harness PASSED`,
  `pytest app suite FAILED`, `PRD scope gate FAILED` (the gate script
  `tools/check_prd_scope.py` is not in the tree).
- Running the app itself is fine: `uvicorn app.main:app --app-dir src` serves
  `/api/health` 200, `/login` 200, `/` 303.

### Added
- General Ledger page with chart of accounts and journal entry drill-down
- Invoice detail page with line items and payment summary
- Sales Dashboard with Top Salesman, Top Customers, and Monthly Revenue cards
- Invoice status filters (Un-issued, Issued, Paid, Issued & Unpaid)
- Gross Profit display on Shipment Details (IDR conversion via per-document EXRATE)
- Shipment Info card now shows ETD, ETA, and ATA
- Shipper code + name resolution on Invoices list and Shipment Detail
- Custom 404 error page with translation support
- `--help` flag for `tools/sync_db.py` with env var documentation
- `CHANGELOG.md` (this file)
- General Ledger and Invoices grouped under "Accounting & Finance" sidebar menu
- Admin group with Users sub-menu in sidebar
- Sub-menu items with smaller icons and muted color scheme

### Changed
- Sync now only ingests 14 tables the app actually queries (was: every .dbf)
- Sync subprocess timeout raised to 600s (was: 300s), configurable via `SYNC_TIMEOUT_SECONDS`
- DBF source structure: data in `DATA/`, init tables in `INIT/` per company
- Invoice line items grouped by `K_INVOICE` (was: `NOINVOICE`, which merged duplicates)
- Sidebar restructured into main groups: Home, Sales, Shipments, Accounting & Finance, Admin
- Invoice corner totals convert USD at each document's own EXRATE

### Fixed
- `/invoices/detail` returning 500 — `q.get_invoice_detail()` was called but never defined; implemented (header + line items with SATUAN names, import/export customer branch)
- Customer-role dashboard returning 500 — `get_summary()` company filter was concatenated without an ` AND ` separator, producing invalid SQL
- Top Salesman card showing raw IDs instead of salesman names
- Invoice shipper code not resolving to company name
- Sync timeout when INIT folders added large accounting tables (JE_D, SALDO_ACCT)

## [0.1.0] - 2026-08-01

### Added
- Initial release: read-only dashboard over FoxPro DBF cargo/accounting data
- Docker-based deployment with auto-sync
- Multi-language support (ID, EN, ZH)
- Role-based access (superadmin, admin, management, staff, customer)
- Company database switcher
- Shipment and invoice listing with search, sort, and pagination
- Sync status API endpoint with staleness detection
- Structured JSON logging
- Request logging middleware
- Health check endpoint
