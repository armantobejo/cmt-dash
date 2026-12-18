# FastAPI/uvicorn reversal verification (task t_08fa0699)

## Finding

Safely reversing the Laravel cutover back to FastAPI/uvicorn **is supported and verified low-risk**.

The Laravel cutover landed in commit `ef02cca` ("feat!: cut over from FastAPI to Laravel"). That commit deleted the entire FastAPI app under `src/` and added the Laravel app under `laravel/`. The pre-cutover state lives at commit `6a173f4`.

## Reversal method

`git revert ef02cca` restores the pre-cutover tree exactly.

## Verification performed in this worktree

1. `git revert --no-commit ef02cca` — exit code 0, no conflicts, staged cleanly.
2. `git write-tree` (staged revert) == `6a173f4^{tree}`:
   `3ec9e4017fe68d0a0011c602a1146da9c3a9b399`
   → byte-exact restoration of the FastAPI state (108 files, +9595 / −2402 reversed).

## State after reversal (verified contents at 6a173f4)

- `src/app/main.py` — FastAPI entry point (`uvicorn app.main:app`)
- `src/app/auth.py` — session cookie auth, roles, login rate limiter
- `src/app/db.py`, `src/app/queries.py`, `src/app/sync.py` — SQLite + DBF sync
- `src/app/middleware.py` — `RequestLogMiddleware`
- `src/app/static/` (CoreUI), `src/app/templates/` (Jinja2), `src/app/translations/`
- `src/Dockerfile` — `EXPOSE 8000`, `CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]`
- `src/requirements.txt` — fastapi>=0.141.0, uvicorn>=0.29.0, jinja2, httpx, dbfread, python-multipart, aiofiles, jsonschema
- `docker-compose.yml` — dashboard service on `0.0.0.0:8000`, healthcheck on `/api/health`

## Child-task context (FastAPI rebuild already in progress)

- t_44194499 — FastAPI project skeleton; uvicorn port 8010 verified; `/api/health` returns `{"status":"ok"}`, Swagger UI at `/docs`
- t_fd2ba6c4 — login endpoint migrated to FastAPI (pydantic validation, SQLAlchemy, JWT tokens)
- t_18a48e21 — 10/10 pytest tests pass vs FastAPI ASGI app on real SQLite DB; coverage 90.04% ≥ 85% threshold
- t_0bfefee8 — all 41 Laravel endpoints documented with FastAPI mappings

## Risk notes

- Revert restores `src/` exactly as at `6a173f4`; any post-6a173f4 FastAPI fixes not yet merged in (e.g. `wt/t_177b5a70`, `wt/t_f6d6fc19`) need cherry-pick after revert.
- Laravel-specific migrations and tests under `laravel/` added by ef02cca are removed; pre-existing `laravel/` config files (if any at 6a173f4) remain.
- Port: uvicorn default 8000 may conflict with an existing Laravel dev server — use 8010 per child task t_44194499 if occupied.
- Legacy `tests/conftest.py` targets removed Laravel-era schema ("no such table: NA"); new FastAPI tests use `--noconftest` with env vars set before app import (see t_18a48e21).

## Command

```bash
cd D:\PROJECTS\cmt-dash
git revert --no-commit ef02cca   # staged, tree == 6a173f4 exactly
git commit -m "feat!: revert FastAPI-to-Laravel cutover"
git push origin wt/t_08fa0699   # target branch
```

After commit, run `uvicorn src.app.main:app --port 8000` (or 8010) from repo root, with `DATABASE_URL=/data/CMT.db` and `CMT_USERS`/`CMT_COOKIE_SECURE` set.
