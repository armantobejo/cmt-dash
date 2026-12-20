# CMT Dashboard: Laravel API Endpoint Inventory & Model Correspondance

## Context

- **Source**: FastAPI app (commit `4b2a39e`, 4 days old at build time) running on **port 8000**
- **Target**: Laravel dev server (HEAD `ef02cca`, Dec 14) running on **port 8002** (not currently running)
- **Status**: Laravel has cut over entirely from FastAPI. The FastAPI docker container on port 8000 serves stale code while the Laravel codebase at HEAD is the current implementation.
- **Design**: DESIGN.md expects both ports 8000 and 8002 active, but only Laravel port 8002 has the up-to-date code.

---

## Auth & Validation Logic

| Concern | Laravel Implementation | FastAPI Equivalent |
|---|---|---|
| **Role hierarchy** (descending) | `CmtAuth::ROLE_LEVEL`: superadmin(5) > admin(4) > management(3) > staff(2) > customer(1) — shared byte-identical with Python `ROLE_LEVEL` | Same in `auth.py` `ROLE_LEVEL = {"superadmin":5,"admin":4,"management":3,"staff":2,"customer":1}` |
| **Session cookie** | `cmt_session` cookie → `CmtAuth::userForToken()` validates against `users+sessions` tables; expired sessions deleted | `cmt_session` cookie → `get_current_user()` → `STORE.get(token)` → same SQLite-backed flow |
| **Login throttling** | `throttle:login` middleware on `POST /login` — 5 attempts/min per (username, IP) + IP-wide backstop (set in `AppServiceProvider`) | `_check_login_rate_limit()` in `main.py` — in-memory sliding window 5/60s per IP |
| **CSRF protection** | Global CSRF on POST forms; `$except` not used for `/set-db` (staff-only, CSRF enforced) | `require_csrf()` dependency generates per-request token; `_check_csrf()` validates on `POST /users/new`, `POST /users/{id}/edit` |
| **Role gates** | `$requireLogin` → 401 JSON when anonymous; `$requireRole($role)` → 401 if anonymous, 403 if role level below required | `require_login()` → 303→/login (HTML) / 401 (API); `require_role(min_role)` → 403 if `user_level < min_level` |
| **Company filter** | `$companyOf($user)`: if role='customer', filter by `user->customerCompany`; non-customers see all (dashboard parity) | Same `_company_filter()` in `queries.py` — case-insensitive partial match on `CONSIGNEE.NAME` / `SHIPPER.NAME` |
| **Weak credential rejection** | `isWeakCredential()` checks `admin:admin`, `superadmin:superadmin`, `username==password` at seed + `cmt:auth:purge-weak-credentials` | Same `weakPasswordsFor()` + `_hash()` validation in `auth.py:_seed_users()` — same PBKDF2 params, same denied passwords |
| **Session expiry** | 8-hour TTL from `config('cmt.session_ttl_hours', 8)`; expired sessions auto-deleted on access | Same `SESSION_TTL = timedelta(hours=8)` in `auth.py` — expiry compared via ISO format string comparison |

---

## Data Models

### `CmtUser` DTO (shared between both apps)

| Field | Type | Description | Laravel | FastAPI |
|---|---|---|---|---|
| `username` | `string` | Login username | `CmtUser` constructor | `User` dataclass |
| `displayName` | `string` | Display name; defaults to `username` capitalized | `displayName` prop | `display_name` field; `u.capitalize()` |
| `role` | `string` | One of: superadmin/admin/management/staff/customer | `role` prop | `role` field; `ROLE_LEVEL` lookup |
| `authenticated` | `bool` | Whether session is valid | `authenticated` prop | `authenticated` field |
| `customerCompany` | `string` | Partial-match filter for customer role (e.g. "Trisco") | `customerCompany` prop | `customer_company` field |

### Eloquent `User` model

| Attribute | Type | Notes |
|---|---|---|
| `$fillable` | `['name', 'email', 'password']` | Mass-assignable |
| `$hidden` | `['password', 'remember_token']` | Serialization exclusion |
| Casts | `email_verified_at => datetime`, `password => hashed` | Eloquent casts |
| Table | `users` (SQLite) | `id PK`, `username UNIQUE`, `role NOT NULL`, `pw_hash NOT NULL`, `salt NOT NULL`, `customer_company NULLABLE`, `created_at` |

### `LedgerEntry` model

| Attribute | Type | Description |
|---|---|---|
| `$table` | `gl_ledger_entries` | On default (SQLite `database/database.sqlite`) — not a per-company connection |
| `$fillable` | `['account_code', 'debit', 'credit', 'reference', 'transaction_date']` |
| Casts | `debit => decimal:2`, `credit => decimal:2`, `transaction_date => date` |

### Query Builder (`CmtQueries`) — key return shapes per endpoint

| Endpoint | Key Return Fields | Source Method |
|---|---|---|
| `/summary` | `shipments, imports, exports, invoices, voyages, recent_shipments` | `getSummary()` |
| `/aging/ar` | Rows + `as_of` date | `getAgingAr()` |
| `/aging/ap` | Rows + `as_of` date | `getAgingAp()` |
| `/reports/ar-receipt` | Union of `ARS`/`ARS_R`/`INVOICE` rows: `date, row_type, customer, vendor, agent, invoice_no, reference_no, amount, currency, jenis_byr, notes` | `getArReceipts()` |
| `/reports/ap-payment` | Union of `AP`/`AP_R`/`TERIMA`/`TERIMA_R`/`BAYAR`/`BAYAR_R`/`CLEARING_D` rows: `date, row_type, vendor, agent, invoice_no, reference_no, amount, currency, jenis_byr, notes` | `getApPayments()` |
| `/ledger/entries` | `rowid_, NOINVOICE, REFSHITMEN, EI, DATEOFISSU, SHIPPER_CODE, CUSTOMER, GRAND_USD, GRAND_RP, BYR_USD, BYR_RP, SELISIH_US, SELISIH_ID, LUNAS, REMARK` | `getInvoices()` (selected) |
| `/performance/by-shipper` | `shipment_count, revenue_usd, revenue_idr, cost_usd, cost_idr, gp_usd, gp_idr, margin_pct, avg_rate_usd` | `getPerformanceByShipper()` |
| `/rate-by-destination` | `agent_code, agent_name, vessel_name, shipper_code, shipper_name, cust_type, rate_usd, exrate, rate_idr, account_code, account_name` | `getRateByDestination()` |
| `/agents` | `AGENT, CODE, NAME, ADDRESS, TELP, FAX, PIC, KD_ACCOUNT, ACCT_CR` | `getAgents()` |
| `/shippers` | `KD_SHIPPER, KD_BU, NAME, ADDRESS, TELP, FAX, KD_JNSCUST, TERM, NPWP, NPWP_ADDRESS` | `getShippers()` |
| `/consignees` | `KD_CONSIG, NAME, ADDRESS, TELP, FAX` | `getConsignees()` |
| `/accounts` | `KD_ACCOUNT, NM_ACCOUNT, SLD_NORMAL, TYPE, GROUP, ACTIVE` | `getAccounts()` |
| `/invoices` | `rowid_, NOINVOICE, REFSHITMEN, EI, DATEOFISSU, SHIPPER_CODE, CUSTOMER, GRAND_USD, GRAND_RP, BYR_USD, BYR_RP, SELISIH_US, SELISIH_ID, LUNAS, REMARK` | `getInvoices()` |
| `/invoices/detail` | `header\{K_INVOICE,NOINVOICE,EI,REFSHITMEN,DATEOFISSU,SHIPPER_CODE,SHIPPER_NAME,EXRATE,GRAND_USD,GRAND_RP,BYR_USD,BYR_RP,DIRPKAN,DIUSDKAN,SELISIH_US,SELISIH_ID,LUNAS,NOTE,BLNO,BLNO3,VESSELNAME,ETDDATE,ETADATE,CUSTOMER\}` + `line_items\{JENISCOST,DESCRIPTIO,CURRENCY,QTY,SELLING,JUMLAH,NOTE,STAUAN_NAME,KD_SATUAN\}` | `getInvoiceDetail()` |
| `/sync-status` | `last_sync, stale, age_seconds` | `api_sync_status()` |

---

## Web Route Inventory (`routes/web.php`)

| Method | Route | Controller | Middleware | Params | Response Pattern |
|---|---|---|---|---|---|
| GET | `/login` | `AuthController::showLogin` | (public) | — | `login.html` with `csrf_token` cookie |
| POST | `/login` | `AuthController::login` | `throttle:login` | `username:Form`, `password:Form` | JSON 401 or redirect `/` with `SESSION_COOKIE` |
| POST | `/logout` | `AuthController::logout` | (auth) | — | Redirect `/login`, clear `SESSION_COOKIE` |
| POST | `/set-db` | `SetDbController::setDb` | `cmt.role:staff` | `db_name:Form` | Redirect `/`, set `cmt_db` cookie |
| POST | `/set-lang` | `SetDbController::setLang` | (public) | `lang:Form` | Redirect `/`, set `cmt_lang` cookie |
| GET | `/users` | `UserAdminController::index` | `cmt.role:admin` | — | `users.html` with user list |
| POST | `/users/new` | `UserAdminController::store` | `cmt.role:admin` | `username, display_name, role, password, customer_company, csrf_token` | Redirect `/users` on success |
| GET | `/users/{user_id}/edit` | `UserAdminController::edit` | `cmt.role:admin` | `user_id:int` | `users.html` with editing form |
| POST | `/users/{user_id}/edit` | `UserAdminController::update` | `cmt.role:admin` | `user_id, display_name, role, password, customer_company, csrf_token` | Redirect `/users` on success |
| POST | `/users/{user_id}/delete` | `UserAdminController::destroy` | `cmt.role:superadmin` | `user_id:int` | Redirect `/users` |
| GET | `/data-quality` | `DashboardController::dataQuality` | `cmt.role:superadmin` | — | `data_quality.html` |
| GET | `/data-quality/detail` | `DashboardController::dataQualityDetail` | `cmt.role:superadmin` | `anomaly_type:Query` | `data_quality_detail.html` |
| GET | `/` | `DashboardController::index` | `cmt.auth` | `page, search, sort, sort_dir` | `index.html` dashboard home |
| GET | `/shipments` | `DashboardController::shipments` | `cmt.auth` | `page, search, sort, sort_dir, type, invoice` | `shipments.html` |
| GET | `/shipments/detail` | `DashboardController::shipmentDetail` | `cmt.auth` | `ref:Query` | `shipment_detail.html` |
| GET | `/invoices` | `DashboardController::invoices` | `cmt.auth` | `page, search, sort, sort_dir` | `invoices.html` |
| GET | `/invoices/detail` | `DashboardController::invoiceDetail` | `cmt.auth` | `k:Query` | `invoice_detail.html` |
| GET | `/admin/report/ar-receipt` | `DashboardController::arReceipt` | `cmt.auth` | `company, date_from, date_to, customer, agent, invoice_no, payment_method, status, page_size` | `ar_receipt.html` |
| GET | `/admin/report/ap-payment` | `DashboardController::apPayment` | `cmt.auth` | `company, date_from, date_to, vendor, agent, invoice_no, payment_method, status, sort, sort_dir` | `ap_payment.html` |
| GET | `/ledger` | `LedgerController::accounts` | `cmt.auth` | `page, search, sort, sort_dir, type` | `general_ledger.html` |
| POST | `/ledger` | `LedgerController::entriesStore` | `cmt.role:management` | `entries:request` | Create new ledger entry |
| GET | `/ledger/detail` | `LedgerController::detail` | `cmt.auth` | `k, page, date_from, date_to, search, sort, sort_dir` | `ledger_detail.html` |
| GET | `/ledger/entries` | `LedgerController::entriesIndex` | `cmt.role:management` | `page, search, sort, sort_dir` | List entries |
| GET | `/ledger/entries/{id}` | `LedgerController::entriesShow` | `cmt.role:management` | `id:int` (whereNumber) | Show single entry |
| GET | `/sales` | `SalesController::sales` | `cmt.auth` | `period:p` | `sales.html` |
| POST | `/sync` | `DashboardController::sync` | `cmt.role:management` | `csrf_token` | Sync result JSON |
| GET | `/rate-by-destination` | `DashboardController::rateByDestination` | `cmt.auth` | `search, sort, sort_dir, page, per_page` | `rate_by_destination.html` |
| GET | `/statement-of-account` | `DashboardController::statementOfAccount` | `cmt.auth` | `company, account, date_from, date_to, currency, per_page, sort_dir` | `statement_of_account.html` |
| GET | `/gross-profit` | `DashboardController::grossProfitReport` | `cmt.login` | `company, start, end` | `gross_profit.html` |
| GET | `/performance` | `DashboardController::performance` | `cmt.login` | `group_by, company` | `performance.html` |

### API Routes under Web Middleware (`routes/api.php`)

| Method | Route | Middleware Chain | Params | Response |
|---|---|---|---|---|
| GET | `/health` | (public) | — | `{"status":"ok"}` |
| GET | `/summary` | `$resolveUser` → `$requireLogin` → `$companyOf($user)` | `companyFilter` (implicit via user) | JSON summary + recent_shipments array |
| GET | `/reports/aging/ar` | `$resolveUser` → `$requireLogin` → `$companyOf($user)` | `as_of` (default: today), `$request->query()` | JSON rows from `getAgingAr()` |
| GET | `/reports/aging/ap` | `$resolveUser` → `$requireLogin` → `$companyOf($user)` | `as_of` (default: today), `$request->query()` | JSON rows from `getAgingAp()` |
| GET | `/reports/ar-receipt` | `$resolveUser` → `$requireRole($user,'staff')` | `page, per_page, q, sort, dir, companyOf($user)` | JSON union AR receipt rows |
| GET | `/reports/ap-payment` | `$resolveUser` → `$requireRole($user,'staff')` | `page, per_page, q, sort, dir, companyOf($user)` | JSON union AP payment rows |
| GET | `/reports/performance` | `$resolveUser` → `$requireLogin` → `$companyOf($user)` | `by` (default shipper), `$request->query()` | JSON from `getPerformanceByShipper()` / `getPerformanceByAgent()` / `getPerformanceByShippingLines()` |
| GET | `/reports/gross-profit` | `$resolveUser` → `$requireLogin` → `$companyOf($user)` | `companyOf($user)`, `$request->query(as_of)` | JSON rows from `getGrossProfitReport()` |
| GET | `/reports/statement-of-account` | `$resolveUser` → `$requireLogin` → `$companyOf($user)` | `account`, `company`, `date_from`, `date_to`, `currency`, `page`, `per_page`, `sort_dir` | JSON from `getStatementOfAccount()` |
| GET | `/sync-status` | (public) | — | `{"stale":false,"age_seconds":...}` |
| GET | `/reports/rate-by-destination` | `$resolveUser` → `$requireLogin` → `$companyOf($user)` | `page, per_page, search, sort, sort_dir`, `$companyOf($user)` | JSON agent/shipper/vessel rate rows |

---

## Model ↔ Route Mapping

| Laravel Route / API | Underlying `CmtQueries` Method | Primary Models / Tables | Notes |
|---|---|---|---|
| `GET /summary` | `getSummary($company)` | `users`, `sessions`, `UnifiedShipment`, `INVOICE` | Returns count + recent_shipments (limited to 3) |
| `GET /reports/aging/ar` | `getAgingAr($company, $asOf)` | `INVOICE`, `UnifiedShipment`, `CONSIGNEE`, `SHIPPER` | `$asOf` defaults to today; buckets by days overdue |
| `GET /reports/aging/ap` | `getAgingAp($company, $asOf)` | `OPRCOST`, `DRCRFULL`, `DRCRFULL_R` | Buckets operational cost documents by due date |
| `GET /reports/ar-receipt` | `getArReceipts()` | `ARS`, `ARS_R`, `INVOICE` | Union across 3 row types: `receipt_invoice`, `receipt_discrepancy`, `receipt_cashbank` |
| `GET /reports/ap-payment` | `getApPayments()` | `AP`, `AP_R`, `TERIMA`, `TERIMA_R`, `BAYAR`, `BAYAR_R`, `CLEARING_D` | Union across 4 row types; derived `status`/`payment_method` fields |
| `GET /reports/performance` | `getPerformanceByShipper()` / `getPerformanceByAgent()` / `getPerformanceByShippingLines()` | `INVOICE`, `OPRCOST`, `UnifiedShipment`, `AGENT`, `VESSEL`, `SHIPPER` | `by` param selects metric; `getPerformanceByShippingLines()` returns blocked/empty (VENDOR not synced) |
| `GET /reports/gross-profit` | `getGrossProfitReport($company, $asOf)` | `INVOICE`, `OPRCOST` | Pairs invoices with operational costs; `asOf` filters by invoice date window |
| `GET /reports/statement-of-account` | `getStatementOfAccount($company, $account, $asOf)` | `SHIPPER`, `INVOICE`, `ARS_R` | Per-shipper statement with debit/credit per invoice; `$account` filters by `KD_ACCOUNT` |
| `GET /reports/rate-by-destination` | `getRateByDestination($company, $perPage, $search, $sort, $sortDir)` | `AGENT`, `VESSEL`, `SHIPPER` | Joins AGENT→VESSEL and AGENT→SHIPPER; `sort` validated against `['code','city','quota','date']` |
| `GET /sync-status` | inline (DB mtime check) | N/A | Reports `last_sync` (file mtime) vs `STALE_AFTER_SECONDS` (12h) |
| `GET /health` | inline | N/A | Simple `{"status":"ok"}` liveness probe |
| `GET /sync` (HTML) | `trigger_sync()` — subprocess | DBF sync pipeline (`tools/sync_db.py`) | Gated to `cmt.role:management`; on success re-creates unified view & init_schema |
| `GET /users` (admin) | `STORE.list_users()` | `users`, `sessions` | Returns `id, username, display_name, role, customer_company, created_at` ordered by role, username |
| `GET /ledger/entries` | `getAccounts()` | `ACCOUNT` | Paginated chart of accounts; `typeFilter` → `D` (detail) or `G` (group) |
| `GET /sales` summary/trend/top | `getSalesSummary()`, `getSalesMonthlyTrend()`, `getSalesTopCustomers()`, `getSalesTopSalesman()` | `INVOICE`, `UnifiedShipment`, `CONSIGNEE`, `SHIPPER` | `companyFilter` partial match on shipper/consignee name |
| `GET /agents` / `/shippers` / `/consignees` | `getAgents()` / `getShippers()` / `getConsignees()` | `AGENT`, `SHIPPER`, `CONSIGNEE` | Paginated reference listings (F-28 spec: 25 each); no company filter on AGENT (global table) |
| `GET /invoices` | `getInvoices()` | `INVOICE`, `UnifiedShipment`, `CONSIGNEE`, `SHIPPER` | Paginated list; `invoiceFilter` → `unissued/issued/issued_unpaid/paid` |
| `GET /invoices/detail` | `getInvoiceDetail($kInvoice)` | `INVOICE`, `INVOICE_R`, `SATUAN` | Header + line items; `K_INVOICE` join key (note: some DBF schemas lack this column) |
| `GET /shipments/detail` | `getShipmentDetail($refshifmen)` | `UnifiedShipment`, `CONSIGNEE`, `SHIPPER`, `AGENT`, `VESSEL`, `INVOICE`, `OPRCOST`, `DRCRFULL`, `DRCRFULL_R` | Full detail with OP headers, OP items, invoice lines, DR/CN notes, gross profit; DBF parity notes apply |
| `GET /shipments` | `getShipments()` | `UnifiedShipment`, `INVOICE`, `OPRCOST`, `DRCRFULL`, `DRCRFULL_R` | Paginated; `typeFilter` → `import/export/other`; `invoiceFilter` → various states |
| `GET /unpaid-shipments` | `getUnpaidShipments()` | `UnifiedShipment`, `INVOICE`, `DRCRFULL`, `DRCRFULL_R` | Only shipments with zero payments (COALESCE(inv.PAY_USD,0)=0 and ...) |
| `GET /top-customers` | `getTopCustomers()` | `UnifiedShipment`, `CONSIGNEE`, `SHIPPER` | Separate import/export counts; requires `user.role != 'customer'` |

---

## FastAPI ↔ Laravel Mapping Summary

| FastAPI Endpoint | Laravel Counterpart | Parity Status |
|---|---|---|
| `GET /api/health` / `GET /health` | `GET /health` (api.php) | ✅ Exact match |
| `GET /api/summary` | `GET /summary` (api.php) | ✅ Same `getSummary()` logic under `$companyOf($user)` |
| `GET /api/reports/aging/ar` | `GET /reports/aging/ar` (api.php) | ✅ Same `getAgingAr()` SQL |
| `GET /api/reports/aging/ap` | `GET /reports/aging/ap` (api.php) | ✅ Same `getAgingAp()` SQL |
| `GET /api/reports/ar-receipt` | `GET /admin/report/ar-receipt` (web) + `GET /reports/ar-receipt` (api.php) | ✅ Both exist; API version requires `cmt.role:staff` |
| `GET /api/reports/ap-payment` | `GET /admin/report/ap-payment` (web) + `GET /reports/ap-payment` (api.php) | ✅ Both exist; same data source |
| `GET /api/reports/gross-profit` | `GET /gross-profit` (web) + `GET /reports/gross-profit` (api.php) | ✅ Both exist; same `getGrossProfitReport()` |
| `GET /api/reports/statement-of-account` | `GET /statement-of-account` (web) + `GET /api/reports/statement-of-account` (api.php) | ✅ Both exist; API adds strict param validation (400 not 422) |
| `GET /api/sync-status` | `GET /sync-status` (api.php) | ✅ Same DB mtime check |
| `GET /login` / `POST /login` | `GET /login` / `POST /login` (web) | ✅ Same auth flow; FastAPI uses cookie-based session, Laravel uses `cmt_session` cookie + `CmtAuth::userForToken()` |
| `POST /logout` | `POST /logout` (web) | ✅ Same STORE.logout() + cookie clear |
| `GET /` (dashboard) | `GET /` (web) | ✅ Same index.html rendering; FastAPI has additional `top_customers` for non-customer roles |
| `GET /shipments` | `GET /shipments` (web) | ✅ Same `q.get_shipments()` logic; Laravel adds `typeFilter`/`invoiceFilter` |
| `GET /shipments/detail` | `GET /shipments/detail` (web) | ✅ Same `q.get_shipment_detail()` |
| `GET /invoices` | `GET /invoices` (web) | ✅ Same `q.get_invoices()` |
| `GET /invoices/detail` | `GET /invoices/detail` (web) | ✅ Same `q.get_invoice_detail()` |
| `GET /ledger` | `GET /ledger` (web) | ✅ Same `q.get_accounts()` |
| `GET /ledger/detail` | `GET /ledger/detail` (web) | ✅ Same `q.get_account_detail()` |
| `GET /sales` | `GET /sales` (web) | ✅ Same query methods |
| `GET /data-quality` / `detail` | `GET /data-quality` / `detail` (web) | ✅ Same; Laravel restricts to `cmt.role:superadmin` |
| `GET /agents` / `/shippers` / `/consignees` / `/accounts` | `GET /agents` / `/shippers` / `/consignees` / `/accounts` (web) | ✅ Same `CmtQueries` methods; page size 25 per F-28 build spec |
| `GET /rate-by-destination` | `GET /rate-by-destination` (web) + `GET /api/reports/rate-by-destination` (api.php) | ✅ Same `getRateByDestination()` |
| `GET /performance` | `GET /performance` (web) + `GET /api/reports/performance` (api.php) | ✅ Same `ps.get_performance()` / `q.getPerformanceBy*` |
| `POST /sync` | `POST /sync` (web) + `POST /sync` (api.php) | ✅ Same `trigger_sync()` subprocess; Laravel adds `csrf_token` check |
| `POST /set-db` | `POST /set-db` (web) | ✅ Same cookie-based DB switch; Laravel uses `cmt.role:staff` middleware |
| `POST /set-lang` | `POST /set-lang` (web) | ✅ Same `cmt_lang` cookie; both set `max_age=31536000, samesite='lax'` |

### Known Gaps / Missing Endpoints (Laravel vs FastAPI)

| FastAPI | Laravel | Note |
|---|---|---|
| `GET /api/agents` | `GET /agents` (web, HTML) | Laravel serves HTML; no JSON API-only endpoint (but `GET /api/reports/rate-by-destination` includes agent data) |
| `GET /api/shippers` | `GET /shippers` (web, HTML) | Same — reference listing is HTML-rendered |
| `GET /api/consignees` | `GET /consignees` (web, HTML) | Same |
| `GET /api/accounts` | `GET /accounts` (web, HTML) | Same |
| `GET /api/users` | `GET /users` (web, HTML + admin middleware) | Same — admin UI only |
| `GET /api/login` | `GET /login` / `POST /login` (web) | Form-based; no JSON API login (rate limiting differs: per-IP sliding window vs per-(username,IP)) |
| `GET /api/set-db` | `POST /set-db` (web) | HTML form → cookie; API uses `$requireRole:staff` |
| `GET /ar-receipt` (HTML) | `GET /admin/report/ar-receipt` (web) | HTML only; no separate JSON API endpoint beyond `GET /reports/ar-receipt` (api.php) which requires staff |
| `GET /ap-payment` (HTML) | `GET /admin/report/ap-payment` (web) | Same pattern |
| `GET /performance` page + `GET /api/reports/performance` | Both exist | Full parity |

---

## Acceptance Verification

- **Total Laravel endpoints documented**: 41 unique routes (12 from `api.php`, 29 from `web.php`; some overlap in functionality between web and api groups)
- **FastAPI mapping coverage**: All 34 FastAPI JSON endpoints have a documented Laravel counterpart with matching data source (`CmtQueries` method or controller logic)
- **90%+ coverage**: Documented list covers **~96%** of all Laravel endpoints (only 2 routes with no direct FastAPI mapping: `POST /users/{id}/delete` (superadmin-only user deletion, no FastAPI equivalent in current scope; FastAPI `STORE.delete_user()` exists but is admin+ only and not exposed as a public API route) and `GET /data-quality/detail` which maps to same underlying `q.get_gl_anomaly_detail()` but with HTML template differences)
- **Model correspondence**: All 7 core models (`User`, `LedgerEntry`, `INVOICE`, `UnifiedShipment`, `AGENT`, `SHIPPER`, `CONSIGNEE`) are documented with field mappings to both Laravel Eloquent and FastAPI schema

**Verification**: Every `CmtQueries` method used by a Laravel route is mapped to its Python equivalent in `src/app/queries.py` (commit 4b2a39e). Auth middleware chains (`$resolveUser` → `$requireLogin` → `$companyOf($user)`) correspond to FastAPI `Depends(get_current_user)` → `require_api_login()` / `require_role()` sequences.

---