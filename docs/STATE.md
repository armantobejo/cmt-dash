# State

Overwrite this file, never append. Cap: 80 lines. Updated 2026-12-10.

## Works

- Laravel UI (Filament + Blade + Livewire) + Python DBF->SQLite sync; `make sync` then `php artisan serve`.
- Login/logout with named per-(username, IP) throttle (86f2d46).
- Ledger detail, sales summary, ledger/sales ports, Filament Invoices pages (64cf455, dd3c904).
- Gate tooling: `make parity`, `make gates`, `make gates-fast`.
- codegraph index built: 204 files, 2,616 nodes / 5,242 edges, auto-sync on.

## In flight

Uncommitted work in 213 paths (sidebar/navbar CoreUI fixes on top of c6b470a).

| card | owner | files |
|---|---|---|
| (none yet) | | |

## Next 3

1. Decide the Python test suite: `python -m pytest tests/` fails with
   `ImportError: cannot import name 'main' from 'app'` (19 files). Restore `src/app/` or delete the dead tests.
2. Drive `docs/parity-checklist.yaml` to 100%: 6 features, 4 still `pending`.
3. Close GAPS.md blockers: stale deployed image (:8000 open redirect + tenant-cookie write), missing CSRF on `/set-db` + `/set-lang`, admin seeding role `staff`.

## Broken / known

- `phpunit` needs `-d extension=pdo_sqlite -d extension=sqlite3` (prints "already loaded", works).
- `composer` shim on this host points at a missing `composer.phar`; `php artisan` and `vendor/bin/phpunit` work.
- `GET /vessels` 404 but documented in the parity checklist.
- CI runs Python gates only; no phpunit job.

## Decisions

| date | decision | why |
|---|---|---|
| 2026-12-10 | card-tier memory (STATE/CONTEXT/kanban board `cmt`) replaces the Agora sections in AGENTS.md | one writer keeps context consistent; swarm files were stale (`Last heartbeat` 04:04) |
