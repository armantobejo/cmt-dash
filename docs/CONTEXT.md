# Context

Stable facts. Read on demand, not every turn.

## Stack

- PHP: Laravel 12 + Filament + Blade + Livewire, app root `laravel/` (port 8000).
- Python 3: sync only — `tools/sync_db.py` (DBF -> SQLite), `tools/schema.py` (view SQL), `tools/parity_gate.py`, `tools/run_gates.py`.
- Data: legacy FoxPro `DBF/` (read-only SoT) -> `data/*.db` SQLite (5 company dirs; `CMT` is the reference).
- Tests: pytest (`tests/`, `tests/parity/`), PHPUnit (`laravel/tests/`).
- Agent tooling: codegraph index in `.codegraph/`; kanban board `cmt`.

## Commands

```bash
# setup
make sync
cd laravel && composer install && cp .env.example .env && php artisan key:generate && php artisan migrate
# dev
cd laravel && php artisan serve            # :8000
# test
make test-laravel                         # PHPUnit (needs -d extension=pdo_sqlite -d extension=sqlite3)
make test                                 # pytest app tests — currently ImportError, see STATE.md
make parity                               # parity suite + gate + vectors check
dev-verify: make gates-fast
# full gate (needs data/)
make gates
# lint
make lint
```

## Paths

| what | where |
|---|---|
| Laravel app | `laravel/app/` |
| Blade views | `laravel/resources/views/` |
| Translations | `laravel/lang/cmt/{en,id,zh}.json` |
| Python sync | `tools/sync_db.py`, `tools/schema.py` |
| DBF source | `DBF/` (read-only) |
| SQLite output | `data/*.db`, `laravel/database.sqlite` |
| Tests | `tests/`, `tests/parity/`, `laravel/tests/` |
| Migrations | `laravel/database/migrations/` |
| Parity tracking | `docs/parity-checklist.yaml`, `PRD.md` |
| Security evidence | `docs/security/`, `strix_runs/` |
| Docs | `docs/` |

## Invariants

- `DBF/` read-only; dashboard read-only; `CMT_USERS` is the only credential source.
- Sync is atomic (`os.replace`); a failed sync never corrupts the live DB.
- `UnifiedShipment` SQL only in `tools/schema.py`.
- Company queries via `App\Support\CmtQueries` + `CompanyConnectionFactory`; no hardcoded connections.
- Count/data query pairs share one WHERE/JOIN spec.
- Tests never widen `tests/parity/fixtures/real_schema.json`.
- All UI text through `laravel/lang/cmt/*.json`.

## Docs

- `docs/STATE.md` — current state, pilot-owned
- `README.md` — quickstart, env vars, route table, known issues
- `docs/CONTRIBUTING.md` — how to add a query / translation / route
- `PRD.md` §4 + §9 — parity inventory and stop condition
