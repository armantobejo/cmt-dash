# :8000 image rebuild from HEAD — 2026-12-12 (task t_bd9e3a1b)

## What ran

`docker build -f src/Dockerfile` from a worktree at **merged HEAD `4b2a39e`**
(base `c6b470a` = main, merged with the CSRF lock branch `wt/t_ca3cc3bb` →
`fbd1af6` and the tenant-isolation branch `wt/t_62c3c91c` → `fd10cb2`).

| image tag | image id | created |
|---|---|---|
| `cmt-dash-dashboard:4b2a39e` (also `:latest`) | `sha256:ee57cda568358e310655e4f121fc60c0fd5589eb4542bbc19bfc326e6b4272b7` | 2026-12-12T14:57:46Z |
| `cmt-dash-dashboard:rollback-pre-gaps135` (previous) | `sha256:b2b6001e28eb25d96727c19efb4186e2c378bb0ad5996bc55186c2bc50f5a81a` | 2026-12-02T02:32:21Z |

The image carries `org.opencontainers.image.revision=4b2a39e` (build label) and
the container gets `GIT_SHA=4b2a39e`, so `docker inspect` answers the SHA
question — `/api/health` stays `{"status":"ok"}` with no build metadata.

## Deploy

Container `cmt-dash-dashboard-1` recreated on `cmt-dash-dashboard:4b2a39e`
(`--force-recreate`, project `cmt-dash`), mounts unchanged
(`D:/PROJECTS/cmt-dash/data` → `/data`, `D:/PROJECTS/cmt-dash/DBF` → `/data/dbf:ro`),
env preserved including `CMT_JOURNAL_MODE=DELETE` (Windows bind-mount WAL
workaround) and `CMT_USERS=admin:...:<role>`.

```bash
docker inspect cmt-dash-dashboard-1 \
  --format '{{.Config.Image}} {{index .Config.Labels "org.opencontainers.image.revision"}}'
# cmt-dash-dashboard:4b2a39e 4b2a39e
```

## Verification

- `docker ps`: `Up (healthy)`, `0.0.0.0:8000->8000/tcp`.
- `GET /api/health` → `{"status":"ok"}`.
- `/app/app/main.py` in the running container contains the CWE-601 fix
  (`resp = RedirectResponse(url="/", status_code=303)`, no Referer echo);
  sha256 `e74ab629d0eb4b0e8f1f39d54ca5f4e5b9601463c770c79161da92916d1d3d18`.
- `python docs/security/sc001_gate_8000.py http://127.0.0.1:8000 <pw> sc_cust '<pw>'`
  → **49/49 PASS, 0 FAIL** against the rebuilt build.
- `php -l` clean on all 12 changed `laravel/**.php` files at merged HEAD
  (the Laravel fixes only reach the image indirectly — the :8000 image ships
  `src/app` + `tools` only; Laravel is served by the `:8001` gate container).

## Acceptance deviation — 419 on `/set-db`

`:8000` serves the **FastAPI** dashboard (`uvicorn app.main:app`), so there is no
CSRF token machinery there and 419 is unreachable by design. A tokenless
`POST /set-db` returns **422** from FastAPI's `db_name: str = Form(...)`
validation — same rejection, different status. The 419 expectation belongs to the
Laravel tree (`laravel/routes/web.php`), where `fbd1af6` locks it with
`tests/Feature/CsrfTest.php`; that runs on the Laravel host, not in this image.
Treating 422 as the live-code proof would be wrong in the other direction, so the
live-code proof used here is the gate harness (49/49) plus the container's
`main.py` hash.

## Rollback (one command)

```bash
cd /d/PROJECTS/cmt-dash/.worktrees/t_bd9e3a1b \
  && CMT_USERS=admin:iDLOBVoxatYwC2Br:superadmin CMT_IMAGE=cmt-dash-dashboard:rollback-pre-gaps135 \
     docker compose -p cmt-dash -f docker-compose.image.yml up -d --no-build --force-recreate dashboard
```

`docker-compose.image.yml` (committed with this doc, commit `5ca1d97`) serves the
prebuilt tag with the same absolute volume paths and env as the live container —
only `CMT_IMAGE` changes. Same file with no `CMT_IMAGE` re-deploys the rebuild and
is a no-op when the container already runs that image (verified). The previous
image id (`b2b6001e28eb`, which is what :8000 served before this rebuild) is kept
under the `rollback-pre-gaps135` tag.
