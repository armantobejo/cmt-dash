# Sync Button — Location & Usage

**Status**: Published — 2026-11-27  
**Audience**: users with `superadmin`, `admin`, or `management` role

## What it does

The **Sync** button triggers a manual **DBF → SQLite** data sync from the legacy FoxPro system into the dashboard database (`POST /sync`). It runs the sync as a subprocess, refreshes the unified view and app tables, then returns a JSON result that renders inline on the page.

Sync is the same work done automatically by `tools/sync_db.py`; the button lets you trigger it on demand from the UI. It is read-only-safe — a failed sync never corrupts the live database (sync writes to a temp file then `os.replace`s).

## How it looks

![Sync button in header toolbar](sync-button.png)

*Header toolbar showing the Sync button (circular arrow icon, between sidebar toggle and sync result indicator) with its result area displaying "Sync OK" after a successful sync.*

## Where it is

Header toolbar, inside `.header-content` (left group), between the sidebar toggle (`#sidebar-toggle`) and the `#sync-result` indicator, under `header-sticky`.

```text
┌─────────────────────────────────────────────────────────────┐
│  [☰ sidebar]  [⟳ Sync]  [●●●]   [name ▾]  [logout]  [DB ▾]│
│                     ↑                                       │
│              button#sync-btn, class btn-outline-secondary   │
└─────────────────────────────────────────────────────────────┘
```

Template: `src/app/templates/base.html:104-109` — rendered inside a `POST /sync` form with CSRF token, guarded server-side by `{% if user and user.authenticated and user.role in ('superadmin','admin','management') %}`.

## Result area

Right of the button is `<div id="sync-result">`, which shows one of:

| State | Text shown | Meaning |
|-------|-----------|---------|
| `data-progress` | Syncing | Request in flight; button disabled |
| `data-ok` | ✓ Sync OK | Sync completed successfully |
| `data-denied` | Access denied | Your role is below `management` |
| `data-fail` | Failed: <detail> | Sync script returned non-200 or threw |
| `data-unknown` | unknown | Unexpected response |

After sync, the footer shows the last sync time (`<span id="sync-time">{{ sync_time }}</span>`, `base.html:174`).

## Who can use it

| Role | Sync button |
|------|-------------|
| `superadmin` | ✓ |
| `admin` | ✓ |
| `management` | ✓ |
| `staff` | ✗ (hidden server-side) |
| `customer` | ✗ (hidden server-side) |

Route `POST /sync` is independently guarded by `require_role("management")` in `src/app/main.py:843`, so the endpoint cannot be called directly by lower roles either.

## How to click it

1. Log in as `superadmin`, `admin`, or `management`.
2. Find **Sync** in the top header toolbar (circular arrow icon, between hamburger menu and sync result dot).
3. Click it. The label changes to "Syncing…" and the button disables while the request is in flight.
4. Watch the result area next to the button for ✓ Sync OK or an error message.

## No help menu yet

There is no help menu or help link in the current UI header (`base.html` has no help control). The article lives at `docs/sync-button.md` in the user docs tree. Add a header "?" link to this file when a help menu is introduced.