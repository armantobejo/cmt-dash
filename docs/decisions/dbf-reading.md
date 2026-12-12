# Decision Record — DBF Reading (PRD Q-01)

**Status**: **Superseded** — the Laravel rebuild was discontinued (2026-12-13);
DBF reading stays in Python, as it always was.

**What was decided (2026-09-22)**: a native PHP reader (`hisamu/php-xbase`,
wrapped in an in-repo `DbfReader` facade) for the Laravel rebuild, with the
Python sync retained as a parallel-run escape hatch.

**Why it no longer applies**: the Laravel app was deleted, so there is no PHP
reader to build. `dbfread` + `tools/sync_db.py` remain the only ingest path.
See [`docs/laravel-port-report.md`](../laravel-port-report.md) for what the
PHP era contributed (nothing in this area) and what was dropped.

**Decides**: PRD open question Q-01 (answered: keep the Python sync).
**Related**: [`PRD.md`](../../PRD.md) §3 · [`docs/srs.md`](../srs.md) FR-007 ·
[`docs/ponytail-debt.md`](../ponytail-debt.md) (keep-dbfread verdict)

## 1. What the sync preserves

`tools/sync_db.py` is the functional spec for any future re-implementation:

| # | Behavior in `tools/sync_db.py` | Why it matters |
|---|---|---|
| R1 | Atomic temp-DB → `os.replace()` swap | A failed sync never corrupts the live DB (SRS FR-007; PRD NFR-003) |
| R2 | `users`/`sessions` preserved across the swap (`_copy_app_tables`) | App accounts/sessions survive every sync |
| R3 | `UnifiedShipment` built as a real TABLE with window-function dedup (`ROW_NUMBER() OVER (PARTITION BY COALESCE(NULLIF(REFSHITMEN,''), UNIK))`, GW/NW/MEAST partition sums) | The app's core read model — a plain view was too slow |
| R4 | Corrupt-data tolerance: per-field try/except → NULL (`_RobustParser`), `char_decode_errors='ignore'`, missing-memofile tolerance | Legacy FoxPro data is corrupt in places (pre-2000 journal dates, bad DK flags — documented on the data-quality page) |
| R4b | Encoding fallback chain per file: `latin-1 → cp437 → utf-8` | Files read under different encodings; try in order, move on |
| R4c | Field-name dedup (first field wins) | Legacy files contain duplicate field names |
| R5 | Row-count verification per table (DBF vs SQLite) | Sync fails loudly; temp DB discarded |
| R6 | Per-company directory discovery (flat, DATA/ + INIT/ layouts) | 5 company dirs under `DBF/` |
| R7 | Table whitelist (`_REQUIRED_TABLES`; `SYNC_TABLES` override; `SYNC_ALL_TABLES=1` audit mode) | Full sync pulled hundreds of MB and blew the timeout |
| R8 | 13 performance indexes (incl. partial indexes for data-quality) | Detail-page and data-quality latency |
| R9 | JSON event stream (`sync_start` / `table_synced` / `sync_fail` / `sync_complete`) | Machine-readable ops logs (`SYNC_LOG_JSON=1`; SRS FR-006) |
| R10 | `sqlite_sequence` repair for preserved tables | AUTOINCREMENT collisions after the swap |

## 2. Ground truth about the data (checked 2026-09-22)

- **Memo files are mandatory**: `DBF/CMT/DATA/` contains `CARGO.FPT`, `invoice.FPT`,
  `drcrfull.FPT`, `SHIPPER.FPT`, `crdrnote.FPT`, and more. Shipment and invoice
  line descriptions live in FPT memos — a reader without FPT support is useless here.
- **Sizes**: `NA` 3.8MB, `CARGO` 1.3MB, `INVOICE` 5.4MB, `JE_D` **96MB / 36K+ rows**
  (ledger drill-down), `SALDO_ACCT` 20MB.
- **5 company dirs** (CME, CMT, CSM, MAL, SBY), each with DATA/ + INIT/ layout.
- Field names are uppercase (`REFSHITMEN`, `K_INVOICE`, ...); column order drives the
  `UnifiedShipment` SQL (`tools/schema.py`).
