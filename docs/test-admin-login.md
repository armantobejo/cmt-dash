# Admin dashboard login — restore and verify test access

## Root cause

`laravel/app/Support/CmtAuth.php::seedFromEnv()` returns immediately when
`config('cmt.users_env')` is empty. `config/cmt.php` reads that value from
`CMT_USERS`, but neither `laravel/.env` nor `laravel/.env.example` set it.
Result: no users in the default company DB; `POST /login` with the documented
admin credential re-renders the form (HTTP 200, "Username or password
incorrect") instead of redirecting to the dashboard. `ensureSchema()` creates
the `users`/`sessions` tables on demand, but an empty `users` table cannot
authenticate anyone.

## Fix

`laravel/.env.example` now sets the sole credential source:

```
CMT_USERS=admin:iDLOBVoxatYwC2Br:superadmin
```

This is the documented strong test credential (`admin` / `iDLOBVoxatYwC2Br`,
role `superadmin`). Weak/default entries (`admin:admin`,
`superadmin:superadmin`, username == password) remain rejected by
`isWeakCredential()`; no default account or production bypass was added.
Set the same value in the deployment environment (or `laravel/.env`) to seed
the account on first login.

## Regression test

`laravel/tests/Feature/CmtAuthTest.php::test_admin_can_login_via_cmt_users_env`

Run:

```bash
cd D:/PROJECTS/cmt-dash/laravel
php vendor/bin/phpunit tests/Feature/CmtAuthTest.php --filter test_admin_can_login_via_cmt_users_env
```

It seeds the documented credential through `CMT_USERS`, posts `/login`,
asserts a 302 redirect to `/` with a `cmt_session` cookie, then replays that
cookie to `GET /` and asserts the dashboard renders (HTTP 200). Negative
controls in the same file assert anonymous `GET /` still redirects to
`/login` (303) and weak credentials are still rejected.

## Manual verification (live HTTP)

1. Copy `laravel/.env.example` to `laravel/.env` (or set `CMT_USERS` in the
   environment) and generate an app key: `php artisan key:generate`.
2. Start the server: `php artisan serve --host=127.0.0.1 --port=8002`.
3. Get CSRF token and cookie jar:
   `curl -c cookies.txt http://127.0.0.1:8002/login`
   then extract `_token` from the HTML (`name="_token" value="..."`) or from
   the `XSRF-TOKEN` cookie (URL-decoded).
4. Log in:
   `curl -b cookies.txt -c cookies.txt -d "_token=<TOKEN>&username=admin&password=iDLOBVoxatYwC2Br" http://127.0.0.1:8002/login`
   Expect HTTP 302 with `Location: /` and a `cmt_session` cookie.
5. Follow through: `curl -b cookies.txt http://127.0.0.1:8002/` → HTTP 200
   dashboard. `curl -b cookies.txt http://127.0.0.1:8002/api/summary` → HTTP
   200 JSON; the same request **without** the cookie jar → HTTP 401
   `{"detail":"Unauthorized"}`.
6. Negative: repeat step 4 with `password=admin`. Expect HTTP 200 with the
   login form and no `cmt_session` cookie.

## Observed result

`php vendor/bin/phpunit tests/Feature/CmtAuthTest.php --filter
'test_admin_can_login_via_cmt_users_env|test_sc001_login_http_gate_rejects_defaults_accepts_strong|test_anonymous_home_redirects_to_login'`
→ `OK (3 tests, 18 assertions)`. Full `tests/Feature/CmtAuthTest.php` suite
also passes.
