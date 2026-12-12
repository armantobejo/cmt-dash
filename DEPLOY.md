# Deploy — CMT Dashboard (Python + FastAPI)

Single deployable unit: the FastAPI app in `src/app/`, image built from
`src/Dockerfile` (python:3.11-slim, deps pinned in `src/requirements.lock`).
The DBF → SQLite sync ships as its own one-shot image (`tools/Dockerfile`).
There is no PHP/Laravel service to deploy.

## 1. Pre-deploy gates (must be green)

```bash
python -m pip install -r src/requirements.txt -r src/requirements-dev.txt
python -m pytest tests/ --ignore=tests/parity   # app suite
python -m pytest tests/parity -q                # parity baseline harness
python tools/run_gates.py --fast                # CI gate set (no real DB needed)
python tools/run_gates.py                       # + real-DB audits, needs data/*.db
```

CI (`.github/workflows/gates.yml`) runs `tools/run_gates.py --fast` on every
push to `main`/`feat/**` and on pull requests; the nightly scheduled run also
executes the real-DB audits.

## 2. Build and roll out

```bash
# app image
docker build -f src/Dockerfile -t cmt-dash-dashboard:<rev> .

# or the two-service compose stack (dashboard + one-off sync)
CMT_USERS=superadmin:<strong-pw>:superadmin docker compose up -d --build
```

Required runtime env for the container:

| Var | Value in production |
|---|---|
| `DATABASE_URL` | `/data/CMT.db` |
| `DATA_DIR` | `/data` (per-company SQLite DBs) |
| `DBF_DIR` | `/data/dbf` (read-only bind of the legacy data) |
| `CMT_USERS` | seed users `user:pass:role[:company]` — **required** |
| `CMT_COOKIE_SECURE` | `1` behind TLS |

## 3. Refresh the SQLite data

```bash
# one-off sync (the compose `sync` service does the same on `up`)
docker compose run --rm sync
# or on the host, with the app's own env:
DBF_DIR=/data/dbf DATA_DIR=/data DATABASE_URL=/data/CMT.db python tools/sync_db.py
```

Sync wipes and rebuilds every synced table from the DBF field metadata, so a
schema change in the legacy system lands on the next sync. A failed sync never
overwrites the live DB (temp file + `os.replace`).

## 4. Post-deploy: purge weak credentials (SC-001)

```bash
# report only — safe, run first
DATABASE_URL=/data/CMT.db python tools/purge_weak_credentials.py

# delete the weak accounts and their sessions (run once per upgraded DB)
DATABASE_URL=/data/CMT.db python tools/purge_weak_credentials.py --delete
```

`CMT_USERS` seeding writes the strong password you supply; the purge is what
cleans pre-existing weak rows (`admin:admin`, `username == password`, empty
passwords). Weak values can never be re-seeded, so `--delete` is irreversible
unless you restore the DB from backup.

## 5. Post-deploy verification

```bash
curl -fsS http://127.0.0.1:8000/api/health                       # 200, public
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/login   # 200
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/        # 303 -> /login
DATABASE_URL=/data/CMT.db python -m pytest tests/test_weak_credentials.py -q
```

Checklist:

- [ ] CI gates green on the deployed rev (`gates.yml`)
- [ ] `/api/health` returns 200
- [ ] Login works for a strong-password account
- [ ] `tools/purge_weak_credentials.py` report-only shows the expected weak rows
- [ ] Login is throttled per (username, IP) — 429 after repeated failures
- [ ] `POST /sync` (management+) refreshes the DB; `GET /api/sync-status` shows a fresh timestamp

## 6. Rollback

```bash
git revert <deploy-commit> && git push origin main    # CI rebuilds the previous rev
docker compose up -d --build                          # or redeploy the previous image tag
```

Data rollback: the sync is idempotent and rebuilds from `DBF_DIR`, so running
the previous rev's sync restores the previous schema/data. The purge is the
only destructive step: after `--delete`, weak accounts must be recreated from
a DB backup (they cannot be re-seeded).

## 7. Historical note

Deploy steps for the discontinued Laravel build (`php artisan …`, phpunit
against `laravel/`) no longer apply — that tree was deleted. The PHP-era
behaviours that still matter (weak-credential purge, F-28 listing columns,
i18n catalogs) are ported and listed in
[`docs/laravel-port-report.md`](docs/laravel-port-report.md).
