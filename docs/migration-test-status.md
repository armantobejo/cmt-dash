# Migration branch: test status

Branch: `migration/laravel` (commit `70e7c90`)

## Green (new + existing, verified)

| Suite | Command | Result |
|---|---|---|
| Laravel API contract (new) | `cd laravel && php vendor/bin/phpunit --filter ApiContractTest` | 9 tests, 40 assertions, OK |
| Laravel auth (existing) | `--filter CmtAuthTest` | 31 tests, 147 assertions, OK |
| Laravel summary scope (existing) | `--filter ApiSummaryScopeTest` | 3 tests, 15 assertions, OK |
| Python sync (new + existing) | `py -3.13 -m pytest tests/test_sync_correctness.py tests/test_sync_preserves_users.py tests/test_sync_logging.py -q` | 12 tests, OK |

One runnable check: `make test-migration` (added to the Makefile) runs the sync
tests and the Laravel API contract tests in one shot.

## BUG: legacy Python FastAPI test suite no longer collects

The Laravel migration deleted `src/app/*` (main.py, db.py, auth.py, queries.py, …).
Every test module that imports the FastAPI app now errors at collection.

Repro:

```
cd /d/PROJECTS/cmt-dash
py -3.13 -m pytest tests/ -q
```

Actual: `Interrupted: 19 errors during collection`, e.g.

```
tests/test_auth_persistence.py
E   ModuleNotFoundError: No module named 'app.main'
```

Expected: either the modules are removed/ported, or skipped cleanly.

Affected modules (19): test_aging_reports, test_auth_logging,
test_auth_persistence, test_auth_session, test_cross_links,
test_data_quality_detail, test_db_safety, test_invoice_detail, test_logging,
test_logging_middleware, test_rbac, test_recent_shipments,
test_sales_company_filter, test_schema_gate, test_shipments_pagination,
test_switcher_dropdown, test_sync_button_click, test_sync_status,
test_unpaid_shipments.

Mitigation applied: `tests/conftest.py` now guards its `app`-dependent autouse
fixtures behind an `_APP_AVAILABLE` flag, so sync-only tests still run instead
of the whole session aborting. The 19 modules above still fail on their own
module-level `from app.main import app` / `from app import db` imports.

## BUG: parity harness no longer collects

`tests/parity/conftest.py:104` imports `app.main`, which no longer exists.

Repro:

```
cd /d/PROJECTS/cmt-dash
py -3.13 -m pytest tests/parity -q
```

Actual: `1 failed, 21 passed, 20 errors` — errors are
`ModuleNotFoundError: No module named 'app.main'`.

## Pre-existing (unchanged by this work)

`P2PagesTest` (9 failures) and `AuthGatesParityTest` (2 failures) fail on the
branch before this change; not caused by the new tests.
