# CMT Dashboard

Read-only web dashboard over a legacy FoxPro (DBF) cargo/accounting database.
Python + FastAPI is the only supported stack — the Laravel/PHP rebuild was
discontinued (see [`docs/laravel-port-report.md`](docs/laravel-port-report.md)
for what was carried over and what was dropped).

Product/requirements background: [`PRD.md`](PRD.md), [`docs/srs.md`](docs/srs.md),
[`docs/information_architecture.md`](docs/information_architecture.md).

## Requirements

- Python 3.13+ (CI runs 3.13; 3.14 works locally)
- Docker + Docker Compose (optional, recommended for deployments)
- A `DBF/` directory with the legacy data — **not in this repo**, it is the
  live legacy system's data (multi-GB). Everything below assumes you have it
  mounted or copied to `./DBF` (local) or `./DBF` (compose bind mount).

## Quickstart

### Docker (recommended)

```bash
CMT_USERS=superadmin:change-me-now:superadmin docker compose up --build
# dashboard: http://localhost:8000
```

Two services:

| Service | Purpose |
|---|---|
| `dashboard` | FastAPI + Jinja2 web app (port 8000), built from `src/Dockerfile` |
| `sync` | One-off DBF → SQLite sync job (`tools/Dockerfile`); runs on compose up, exits |

`DBF/` is bind-mounted read-only at `/data/dbf`; SQLite output goes to `./data`
mounted at `/data`.

### Local (no Docker)

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows (git-bash);  source .venv/bin/activate elsewhere
pip install -r src/requirements.txt -r src/requirements-dev.txt

# 1. build the SQLite DB from the legacy DBF files (relative paths work in bash and cmd)
DBF_DIR=DBF DATA_DIR=data DATABASE_URL=data/CMT.db python tools/sync_db.py

# 2. run the app
CMT_USERS=superadmin:change-me-now:superadmin \
  uvicorn app.main:app --app-dir src --port 8000
```

### Testing

```bash
python -m pytest tests/                     # app suite (parity harness excluded)
python -m pytest tests/parity -q            # parity baseline harness (standalone run)
python tools/run_gates.py --fast            # CI gate set (hosted-CI equivalent)
```

The two suites must run as separate pytest invocations: `tests/parity/`
seeds its own env and DB, and is de-collected from a plain `tests/` run.

## Schema and "migrations"

There is no migration framework. The SQLite schema is produced two ways:

1. **Business tables** — `tools/sync_db.py` recreates each table from the
   FoxPro field metadata found in the DBF files (wipe + rebuild, atomic via
   temp file + `os.replace`). A failed sync never corrupts the live DB.
2. **App tables** (`users`, `sessions`) — `src/app/db.py::init_schema()` runs
   on every startup of the default DB.

Schema drift is gated by `tests/test_schema_gate.py` against the committed
real-DB column snapshot (`tools/dump_real_schema.py`).

## Environment Variables

| Var | Default | Description |
|---|---|---|
| `DATABASE_URL` | `data/cmt.db` | Default SQLite file (auth + fallback company DB) |
| `DATA_DIR` | parent of `DATABASE_URL` | Where per-company SQLite DBs live (multi-company sync) |
| `DBF_DIR` | `DBF/` | Legacy DBF source directory (read-only) |
| `CMT_USERS` | *(none)* | Seed users, comma-separated `user:pass:role[:company]`. Roles: `superadmin`, `admin`, `management`, `staff`, `customer`. **Required** — no users, no login. |
| `CMT_COOKIE_SECURE` | *(off)* | Set `1` behind TLS to send `Secure` session cookies |
| `CMT_LANG` | `id` | Default language (`en`, `id`, `zh`) |
| `SYNC_TABLES` | *(none)* | Comma-separated table names to sync (overrides the 18-table default set) |
| `SYNC_ALL_TABLES` | *(none)* | `1` = sync every `.dbf` found (slow, auditing only) |
| `SYNC_LOG_JSON` | *(none)* | `1` = machine-readable sync log events |
| `SYNC_TIMEOUT_SECONDS` | `600` | Web-triggered sync subprocess timeout |

> `CMT_USERS` is the ONLY way to create users. Fresh deploys must set it,
> or nobody can log in. Example:
> `CMT_USERS=superadmin:change-me-now:superadmin,admin:another-strong-pw:admin`

## Roles

| Role | Access |
|---|---|
| `superadmin` | Everything |
| `admin` | Everything except user management |
| `management` | All data + trigger sync (`POST /sync`) |
| `staff` | All data, no sync |
| `customer` | Only own company's shipments/invoices (`customer_company` filter) |

## Routes

| Route | Auth | Notes |
|---|---|---|
| `GET`/`POST /login`, `POST /logout` | public / login | session cookie `cmt_session` (HttpOnly, Secure behind TLS); per-IP login throttle |
| `GET /` | login | dashboard |
| `GET /shipments`, `/shipments/detail` | login | Jinja2 pages |
| `GET /invoices`, `/invoices/detail` | login | |
| `GET /ledger`, `/ledger/detail` | login | general ledger |
| `GET /sales`, `/data-quality`, `/data-quality/detail` | login | |
| `GET /agents`, `/shippers`, `/consignees`, `/accounts` | login | F-28 reference listings (25/page) |
| `GET /account`, `/consignee` | login | 307 aliases to `/accounts`, `/consignees` |
| `GET /aging/ar`, `/aging/ap` | login | aging reports |
| `GET /performance`, `/rate-by-destination` | login | |
| `GET /users`, `POST /users/new`, `/users/{id}/edit` | admin+ | delete requires `superadmin` |
| `POST /sync` | management+ | trigger DBF sync |
| `POST /set-lang`, `POST /set-db` | public / login | i18n + company DB cookie |
| `GET /api/health` | public | liveness probe |
| `GET /api/summary`, `/api/sync-status` | login | JSON |
| `GET /api/reports/*` | login | JSON twins of the report pages |
| `GET /projects-jobs`, `/ap-payment`, `/ar-receipt`, `/statement-of-account`, `/gross-profit` | login | registered but **not implemented yet** — they return 500 (need the second-layer DBF ingest; see `docs/laravel-port-report.md`) |

## Operations

- **Manual sync:** `POST /sync` (web, management+) or
  `DBF_DIR=DBF DATA_DIR=data DATABASE_URL=data/CMT.db python tools/sync_db.py`
- **Sync JSON logs:** `SYNC_LOG_JSON=1 python tools/sync_db.py` emits
  `sync_start`, `table_synced`, `sync_fail`, `sync_complete` events.
- **Purge weak credentials:** `python tools/purge_weak_credentials.py`
  (report-only) / `--delete` to remove weak accounts.
- **Dependency audit:** `pip-audit -r src/requirements.txt` (`make audit`; `pip install pip-audit` first)
- **Gates:** `make gates-fast` (no real DB) / `make gates` (adds real-DB audits)
- **Deploy:** see [`DEPLOY.md`](DEPLOY.md)
- **Contributing:** see [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md)

`make help` lists every Makefile target (`up`, `sync`, `test`, `test-parity`,
`test-all`, `gates`, `gates-fast`, `production-audit`, `audit`, `lint`).
