# Decision Record — F-21 Frontend Write Path (PRD §1.3, F-14, F-17, F-21)

**Status**: Decided — 2026-11-19 (still in force; Laravel was dropped 2026-12-13, the decision did not change)
**Decides**: PRD F-21 canonical write path, §1.3 `/sync` exemption, F-14/F-17 acceptance criteria
**Related**: [`PRD.md`](../../PRD.md) §1.2, §1.3, F-21 · [`docs/srs.md`](../srs.md) FR-005, FR-007

---

## 1. The decision in one line

`POST /sync` is an **exempt trigger endpoint** — it initiates the backend DBF→SQLite
sync batch job (operational control) and does **not** constitute a business-data write
path. The **sole** write path for business tables is `tools/sync_db.py` running in a
subprocess.

---

## 2. Context

- The product concept: **read-only dashboard** over legacy FoxPro DBF files. Business
  data originates in the legacy app; the dashboard mirrors it.
- PRD §1.3 (Non-goals): "No write/edit features on business data — the dashboard
  never modifies DBF or synced data."
- F-14: manual sync trigger required for `management+`.
- F-17: the parity test must capture the `POST /sync` response.
- F-21: read-only guarantee — only the `users`/`sessions` tables are writable.
- Audit finding (parent task `t_fe30c092`): `POST /sync` writes all 18 business tables
  through `tools/sync_db.py` (backend), not through the request. Every other write
  endpoint (`/users/*`, `/set-lang`, `/set-db`) is auth/cookie only — compliant.

---

## 3. Decision

### Canonical write path

| Layer | Role |
|-------|------|
| **Frontend** (`POST /sync` route in `src/app/main.py`) | Trigger only — accepts no business data in the body, requires `management+` role, spawns the `tools/sync_db.py` subprocess with a timeout |
| **Backend** (`tools/sync_db.py`) | **Sole writer** of business tables — `INSERT`/`INSERT OR REPLACE` into every synced table inside a temp DB, then atomic `os.replace()` swap (FR-007) |

### Exemption rule (PRD §1.3)

> **The `POST /sync` trigger endpoint is exempt**: it initiates the background
> DBF→SQLite sync job (a backend batch process), not a business-data form; the sync
> itself writes business tables through `tools/sync_db.py`, not the request handler.

---

## 4. Rationale

1. **Product concept**: the dashboard is a read-only view; business data originates
   in the legacy FoxPro app.
2. **F-14 requirement**: management needs a manual sync trigger; classifying `/sync`
   as a business write would forbid that operational capability.
3. **Operational vs. business data**: `/sync` refreshes the mirror; its request body
   carries no business fields.
4. **Single writer**: one process owns business-table writes, so there is no second
   path to audit and no route that can mutate mirrored data.

---

## 5. Acceptance criteria (grep-testable, from PRD F-21)

1. **No business-data forms**: the only `method="post"` forms in
   `src/app/templates/` target `/login`, `/logout`, `/users/*`, `/set-lang`,
   `/set-db`, `/sync`. Zero POST forms targeting business tables.
2. **`/sync` request body empty of business data**: the handler reads only the
   session/auth; no business field is read from the form or query string.
3. **All business writes route through `tools/sync_db.py`**: static analysis
   (`grep -rE "INSERT|UPDATE|DELETE" src/app/ | grep -v "users|sessions"`) returns
   zero hits on business tables — `src/app/` only reads business data.
4. **Every page is read-only**: no route in `src/app/main.py` writes business
   tables; the page handlers call `queries.py` `get_*` functions only.
5. **Parity test captures the `/sync` POST**: `tests/parity/` records the status and
   JSON response of `POST /sync`, enforcing trigger parity.

---

## 6. Rejected alternatives

| Alternative | Why rejected |
|-------------|--------------|
| Treat `POST /sync` as a business write path (no exemption) | Violates F-21 as written; removes the manual sync trigger F-14 requires; sync is an operational batch job, not user data entry. |
| Move sync to cron only (no web trigger) | F-14 explicitly requires a manual trigger for `management+`; the owner expects on-demand refresh. |
| Add write forms for business tables | Contradicts the read-only product law (§1.3), violates F-21, adds write surface where none exists. |
| Exempt all authenticated POST endpoints | Over-broad; `/users/*` is auth administration (explicitly allowed), `/set-lang`/`/set-db` are cookie setters (no DB write). Only `/sync` is the operational trigger. |

---

## 7. Downstream impact

- Any new page must be read-only over business tables; a write path would require a
  new decision record overturning this one (owner decision).
- `tools/sync_db.py` remains the **single source of truth** for business-table write
  logic — no duplication.
