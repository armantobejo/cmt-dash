<?php

namespace App\Http\Middleware;

use App\Support\CompanyDbManager;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Resolve the active company DB on every request.
 *
 * SC-001-R3: a server-side session selection (written by POST /set-db) wins
 * over the cmt_db cookie. The cookie remains the fallback for anonymous
 * requests (KG-3 capture parity) but can no longer redirect an authenticated
 * user to another tenant. Everything else (validity, fallback, availability)
 * is CompanyDbManager's job — this class only bridges HTTP to it.
 */
class ResolveCompanyDb
{
    public function __construct(
        protected CompanyDbManager $manager,
    ) {
    }

    public function handle(Request $request, Closure $next): Response
    {
        // Session (server-side, set by the gated POST /set-db) is authoritative.
        // A crafted cmt_db cookie must not override it. hasSession() keeps the
        // direct-unit-test path (a bare Request) working.
        $selected = $request->hasSession() ? $request->session()->get('cmt_db') : null;
        if (! is_string($selected) || $selected === '') {
            $selected = $request->cookie((string) config('cmt.db_cookie'));
        }
        $this->manager->resolve($selected);

        return $next($request);
    }
}
