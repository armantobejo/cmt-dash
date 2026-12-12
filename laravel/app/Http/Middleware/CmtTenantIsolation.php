<?php

namespace App\Http\Middleware;

use App\Support\CompanyDbManager;
use App\Support\CmtUser;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\JsonResponse;
use Symfony\Component\HttpFoundation\Response;

/**
 * Tenant isolation enforcement (GAPS.md #3, CWE-639).
 *
 * Runs after CmtSession so the per-request user is known, then re-resolves the
 * active company DB from the cmt_db cookie WITH that user: an entitled tenant
 * stays active, a valid-but-foreign one is downgraded to the default and the
 * request is rejected with 403 before any controller body runs. An invalid
 * cookie value keeps Python's silent-fallback behaviour (no 403) so a stale
 * cookie cannot lock a user out of the app.
 *
 * /login, /logout, /set-db, /set-lang are exempt: they own their own tenant
 * policy — the login page must stay reachable, and the switcher (public for
 * KG-3 parity) downgrades instead of rejecting.
 */
class CmtTenantIsolation
{
    public function __construct(
        protected CompanyDbManager $manager,
    ) {
    }

    public function handle(Request $request, Closure $next): Response
    {
        // Auth routes and the public switcher decide their own tenant policy.
        if ($request->is('login', 'logout', 'set-db', 'set-lang')) {
            return $next($request);
        }

        $user = $request->get('cmt_user') ?? app(CmtUser::class);
        $requested = $request->cookie((string) config('cmt.db_cookie'));

        // Idempotent: same call ResolveCompanyDb made, now user-aware. Sets
        // the active tenant to the default when the cookie asks for a
        // foreign one, so nothing downstream can query the other file.
        $active = $this->manager->resolve($requested, $user);

        if ($this->manager->isValidName((string) $requested) && $requested !== $active) {
            return new JsonResponse(['detail' => 'Forbidden: tenant mismatch'], 403);
        }

        return $next($request);
    }
}
