<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;

class AddSecurityHeaders
{
    public function handle(Request $request, Closure $next)
    {
        $response = $next($request);

        $response->headers->set('X-Content-Type-Options', 'nosniff');
        $response->headers->set('X-Frame-Options', 'DENY');
        $response->headers->set('Referrer-Policy', 'no-referrer');
        // Same policy string as the Python reference (src/app/main.py
        // SecurityHeadersMiddleware). 'unsafe-inline' is required: the ported
        // Blade views carry inline onclick/style attributes.
        $response->headers->set('Content-Security-Policy',
            "default-src 'self' 'unsafe-inline'; "
            ."script-src 'self' 'unsafe-inline'; "
            ."style-src 'self' 'unsafe-inline'; "
            ."img-src 'self' data:; "
            ."connect-src 'self'"
        );
        $response->headers->remove('X-Powered-By');

        return $response;
    }
}
