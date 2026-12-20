# Repo Audit — D:/PROJECTS/cmt-dash

Repository root: `D:/PROJECTS/cmt-dash`. Audited from file tree and manifests; no code changes made.

## Stack

| Layer | Technology | Source |
|---|---|---|
| Main web app | PHP 8.2, Laravel 12, Filament 5.10.2, Livewire | `laravel/composer.json` |
| Front-end build | Vite 7, Tailwind CSS 4, axios, concurrently | `laravel/package.json` |
| Legacy sync service | Python 3.11 (Docker) / 3.13 (local), `dbfread` 2.0.7, stdlib `sqlite3` | `tools/Dockerfile`, `src/requirements.txt` |
| Web routes (Laravel) | `routes/web.php`, `routes/api.php` | `laravel/routes/` |
| Database | SQLite (one file per company: `data/CMT.db`, `CME.db`, `CSM.db`, `MAL.db`, `SBY.db`) | `data/`, `docker-compose.yml` |
| Source of truth | Legacy FoxPro DBF files under `DBF/` and `data/dbf/` | `tools/sync_db.py`, `README.md` |
| CI | GitHub Actions: `.github/workflows/gates.yml`, `parity-verification.yml` | `.github/workflows/` |
| Task runner | GNU Make (`Makefile`) | `Makefile` |

Key detail: the FastAPI web app described in `README.md` and `CONTEXT.md` no longer exists. `src/app/` contains only empty `static/` and `templates/` dirs; `src/app/main.py` is gone. Python is now sync-only: `tools/sync_db.py` + `tools/schema.py` (see `tools/Dockerfile`, which copies only those two files). The active web UI is the Laravel app under `laravel/`.

Lockfiles / manifests present:
- `src/requirements.txt`, `src/requirements-dev.txt`, `src/requirements.lock`
- `laravel/composer.json`, `laravel/composer.lock`
- `laravel/package.json`, `laravel/node_modules/.package-lock.json`
- `skills-lock.json`

## Layout

Top-level (depth 1, directories only):
- `laravel/` — active Laravel web app (app, bootstrap, config, database, lang, public, resources, routes, storage, tests, tools, vendor)
- `src/` — Python: `requirements*.txt`, `*.db` files; `app/` now empty (static/, templates/)
- `docs/` — specifications, decisions, security reports, feature briefs (see Docs status)
- `tests/` — Python pytest suites, parity fixtures, subdirs `parity/`, `projects_jobs/`, `statement/`, `statement_ui/`
- `tools/` — Python scripts: `sync_db.py`, `schema.py`, parity/gate/audit tools, `Dockerfile`
- `data/` — generated SQLite DBs + `dbf/` source copies (gitignored)
- `DBF/` — legacy FoxPro DBF source files (CME, CMT, CSM, MAL, SBY: DATA/ + INIT/)
- `specs/`, `kanban/`, `memory/`, `PROMPTS/` — planning / workflow artifacts
- `.github/workflows/` — CI
- `.agents/`, `.claude/`, `.hermes/`, `.gstack/`, `.specify/`, `.impeccable/`, `.freebuff/` — agent/tooling config
- `strix_runs/`, `laravel/strix_runs/`, `docs/security/` — pentest outputs

`laravel/app/` subdirs: `CaptureHarness`, `Console`, `Filament`, `Http`, `Listeners`, `Models`, `Parity`, `Providers`, `Support` (+ `Support/Dbf`, `Support/Panel`).

`laravel/config/` files: `app.php`, `auth.php`, `cache.php`, `cmt.php`, `database.php`, `filesystems.php`, `logging.php`, `mail.php`, `queue.php`, `services.php`, `session.php`.

Generated/artifact files at root include `diff*.txt`, `gate*.txt`, `*.log`, `htmlcov/`, `.coverage`, `.pytest_cache/`, `.test_venv/`, `.hypothesis/`.

## Entry points

| Entry | File | Purpose |
|---|---|---|
| Web front door | `laravel/public/index.php` | Laravel HTTP entry (served by `php artisan serve` / web server) |
| CLI | `laravel/artisan` | Artisan commands; includes `parity:capture` (used by CI) |
| Web routes | `laravel/routes/web.php` | Login, dashboard, shipments, invoices, reports, `/sync`, user admin |
| API routes | `laravel/routes/api.php` | `/health`, `/summary`, aging + report endpoints |
| Python sync | `tools/sync_db.py` (line 25 imports `schema.create_unified_view`) | One-off DBF→SQLite rebuild; Docker `CMD ["python", "sync_db.py"]` |
| Shared SQL | `tools/schema.py` | Single source of truth for `UnifiedShipment` view SQL |
| Docker sync image | `tools/Dockerfile` | `FROM python:3.11-slim`, installs `src/requirements.lock` |
| Compose | `docker-compose.yml` | Single `sync` service (context `.`, `tools/Dockerfile`); mounts `DBF/` ro + `data/` |
| Make targets | `Makefile` | `up`, `sync`, `test`, `test-parity`, `test-laravel`, `test-migration`, `parity`, `parity-gate`, `gates`, `gates-fast`, `production-audit`, `audit`, `lint` |
| CI | `.github/workflows/gates.yml`, `.github/workflows/parity-verification.yml` | Python 3.13 + PHP 8.2 setup, gate set, parity hash check |

Routes registered in `laravel/routes/web.php`: `GET/POST /login`, `POST /logout`, `POST /set-db`, `POST /set-lang`, `/users*` (admin+), `/data-quality*` (superadmin), `/`, `/shipments`, `/shipments/detail`, `/invoices`, `/invoices/detail`, report pages, `/ledger*`, `/sales`, `POST /sync` (management+), `/rate-by-destination`, `/statement-of-account`. Middleware: `cmt.auth`, `cmt.role:<role>`, plus `throttle:login` on `POST /login`.

## How to run

Facts from `README.md`, `Makefile`, `docker-compose.yml`, `laravel/composer.json`:

- Docker sync: `docker compose up --build` (per `README.md` quickstart; `docker-compose.yml` currently defines only the `sync` one-off job; the `dashboard` service described in `README.md` is not present in the file).
- Python sync (local): `DBF_DIR="$(pwd)/DBF" DATABASE_URL="$(pwd)/data/cmt.db" python tools/sync_db.py` — `Makefile` `sync` target uses `DATA_DIR="$(CURDIR)/data"` and `DATABASE_URL="$(CURDIR)/data/CMT.db"`.
- Laravel app: `cd laravel && composer install && cp .env.example .env && php artisan key:generate && php artisan migrate && php artisan serve` — mirrors `laravel/composer.json` `setup` script (which also runs `npm install && npm run build`).
- Laravel dev (concurrent server/queue/logs/vite): `cd laravel && composer dev` (`composer.json` `dev` script).
- Python tests: `python -m pytest tests/ --ignore=tests/parity` (`Makefile test`); parity harness: `python -m pytest tests/parity -q` (`Makefile test-parity`).
- Laravel tests: `cd laravel && php -d extension=pdo_sqlite -d extension=sqlite3 vendor/bin/phpunit` (`Makefile test-laravel`).
- Full gate set: `make gates` / hosted CI equivalent `python tools/run_gates.py --fast` (`.github/workflows/gates.yml`).
- Legacy local FastAPI command in `README.md` line 29 (`uvicorn app.main:app --app-dir src --port 8000`) is stale — `src/app/main.py` does not exist.

## Config

Env vars referenced in code/docs:
- `DATABASE_URL` — SQLite output path; default `/data/cmt.db` in `tools/sync_db.py` line 29; `/data/CMT.db` in `docker-compose.yml`.
- `DBF_DIR` — DBF source dir; default `/data/dbf` in `tools/sync_db.py` line 28; `/data/dbf` in Docker.
- `DATA_DIR` — default parent of `DB_PATH` (`tools/sync_db.py` line 30); `/data` in Docker.
- `CMT_USERS` — credential seeding, `user:pass:role[:company],...`; sole credential source. Set in root `.env` and `laravel/.env.example` (line 74).
- `CMT_COOKIE_SECURE` — `0` in root `.env`; `README.md` documents `1` for TLS.
- `SYNC_TABLES`, `SYNC_ALL_TABLES` — override table set synced (`tools/sync_db.py` lines 38-39).
- `SYNC_LOG_JSON=1` — machine-readable sync logs (`README.md` line 98).
- `CMT_LANG` — default `id` (`README.md` line 66).
- Laravel: `CMT_DATA_DIR`, `CMT_DEFAULT_DB` (commented in `laravel/.env.example` lines 68-69, see `laravel/config/cmt.php`); standard Laravel `APP_*`, `DB_CONNECTION=sqlite`, `SESSION_DRIVER=database`, `QUEUE_CONNECTION=database`, `CACHE_STORE=database`, `BCRYPT_ROUNDS=12`, mail/AWS/VITE vars.

Files: root `.env` (2 vars set), `laravel/.env`, `laravel/.env.example`, `laravel/config/cmt.php`, `laravel/config/database.php`. Root `.env.example` not present; `laravel/.env.dev-backup` exists.

## Docs status

Present and substantive:
- `README.md` — quickstart, architecture, env vars, roles, routes, operations. Describes FastAPI dashboard (stale vs current layout: `src/app/` empty; `docker-compose.yml` has no `dashboard` service).
- `AGENTS.md`, `CONTEXT.md`, `IDEA.md`, `PRD.md`, `DESIGN.md`, `DEPLOY.md`, `CHANGELOG.md`, `CLAUDE.md` — agent context, original concept, product/design/deploy specs. `AGENTS.md` states goal: "Laravel rebuild to full parity (cutover when ready per PRD); SC-001 pentest clean + SC-002 parity 100%".
- `docs/CONTRIBUTING.md` — setup + "how to add a query/translation/route" instructions reference the removed `src/app/queries.py`, `src/app/main.py`, `src/app/db.py`, and `src/app/translations/*.json` (stale).
- `docs/srs.md` — 9 FRs + 6 NFRs + validation gate (unchecked items at line 112-114). Describes FastAPI hardening scope; stale relative to Laravel cutover.
- `docs/data_model.md` — DBF→SQLite table map, `users`/`sessions` proposed tables, `UnifiedShipment` view source in `tools/schema.py`.
- `docs/information_architecture.md`, `docs/design_system.md`, `docs/user_flows/`, `docs/system_logics/` — SoT docs per `docs/CONTRIBUTING.md` lines 3-5.
- `docs/decisions/` — 14 ADR-style records (dbf-reading, filament-view-layer, laravel-parity-harness, p5-parity-*, f-21-frontend-write-path, etc.).
- `docs/security/` — extensive Strix/SC-001 pentest reports and replays, incl. `SC001-RETEST-REPORT-2026-11-26.md`, `sc-001-laravel-deep-2026-11-24.md`, `run_strix_8000.sh`.
- `docs/parity-checklist.yaml`, `docs/migration-test-status.md`, `docs/probe-scope.md`, `docs/ponytail-debt.md`, `docs/yagni-cuts.md`, `docs/f-22`–`f-32` feature briefs.
- `specs/cmt-dashboard/spec.md`, `plan.md`, `tasks.md` — Spec-Kit artifacts for the hardening pass (`feat/system-hardening`).
- `kanban/README.md`, `kanban/SPEC.md`, `kanban/{todo,review,done}/` — local workflow backlog.

Drift summary (facts only):
- `README.md`, `CONTEXT.md`, `docs/CONTRIBUTING.md`, `docs/srs.md`, `docs/data_model.md`, `specs/cmt-dashboard/*` all describe the FastAPI app under `src/app/`; that tree is now empty and the active app is Laravel.
- `docker-compose.yml` defines only the `sync` service; `README.md` describes two services (`dashboard` + `sync`).
- `.github/workflows/parity-verification.yml` paths hardcode `/d/PROJECTS/cmt-dash/...` (host-specific); matrix tests Laravel `10.x`/`11.x` while `composer.json` requires `^12.0`.
- `AGENTS.md` states stop condition "Parity checklist 100% + SC-001 pentest clean + cutover complete"; `docs/parity-checklist.yaml` and `docs/security/` hold the tracking data.

No fixes applied, per task scope.
