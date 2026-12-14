<?php

namespace App\Http\Middleware;

use App\Support\CmtI18n;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Sets the framework locale from the cmt_lang cookie (Python i18n parity).
 * Unsupported values fall back to the configured default, never to a guess.
 */
class CmtLocale
{
    public function __construct(private CmtI18n $i18n)
    {
    }

    public function handle(Request $request, Closure $next): Response
    {
        $lang = $this->i18n->langFromCookie($request->cookie('cmt_lang'));
        app()->setLocale($lang === 'zh' ? 'zh_CN' : $lang);

        return $next($request);
    }
}
