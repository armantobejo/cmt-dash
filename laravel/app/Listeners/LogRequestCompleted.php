<?php

namespace App\Listeners;

use App\Support\CmtAuth;
use App\Support\CmtUser;
use Illuminate\Foundation\Http\Events\RequestHandled;
use Illuminate\Support\Facades\Log;

class LogRequestCompleted
{
    public function __construct(private mixed $auth)
    {
    }

    public function handle(RequestHandled $event): void
    {
        $request = $event->request;
        $response = $event->response;

        $username = '';
        $user = $request->attributes->get('cmt_user');
        if (! $user instanceof CmtUser) {
            // Direct (non-middleware) dispatch: resolve the cookie session so
            // the access log still names the user.
            $token = (string) $request->cookie((string) config('cmt.session_cookie', 'cmt_session'));
            $user = $token !== '' && $this->auth instanceof CmtAuth
                ? $this->auth->userForToken($token)
                : null;
        }
        $username = $user?->username ?? '';

        $channels = config('logging.channels');
        Log::build($channels['cmt.access'])->debug('request', [
            'event' => 'request',
            'request_id' => $request->attributes->get('cmt_request_id', ''),
            'method' => $request->getMethod(),
            'path' => $request->getPathInfo(),
            'status' => $response->getStatusCode(),
            'duration_ms' => $request->attributes->get('cmt_request_start', 0) > 0
                ? round((microtime(true) - $request->attributes->get('cmt_request_start')) * 1000, 2)
                : 0,
            'username' => $username,
        ]);
    }
}
