<?php

namespace App\Support\Panel;

use App\Support\CmtAuth;
use App\Support\CmtUser;
use Illuminate\Contracts\Auth\Guard;
use Illuminate\Http\Request;

/**
 * `cmt` auth guard: resolves the app's cmt_session cookie into a panel user.
 *
 * Exists so Filament's panel can authenticate against the same session the
 * dashboard uses — one login, no Eloquent user provider, no second credential
 * store. Implemented as a Guard (not StatefulGuard): the app never logs in
 * through Laravel's Auth facade, so attempt()/login() have no meaning here.
 */
class CmtGuard implements Guard
{
    private ?CmtPanelUser $user = null;

    private bool $resolved = false;

    public function __construct(
        private Request $request,
        private CmtAuth $auth,
    ) {
    }

    public function check(): bool
    {
        return $this->user() !== null;
    }

    public function guest(): bool
    {
        return ! $this->check();
    }

    public function user(): ?CmtPanelUser
    {
        if ($this->resolved) {
            return $this->user;
        }
        $this->resolved = true;

        $token = $this->request->cookie((string) config('cmt.session_cookie', 'cmt_session'));
        if (! is_string($token) || $token === '') {
            return $this->user = null;
        }

        $cmt = $this->auth->userForToken($token);

        return $this->user = $cmt instanceof CmtUser && $cmt->authenticated
            ? new CmtPanelUser($cmt)
            : null;
    }

    public function id(): ?string
    {
        return $this->user()?->getAuthIdentifier();
    }

    public function validate(array $credentials = []): bool
    {
        // Credentials are only ever verified by CmtAuth via POST /login.
        return false;
    }

    public function hasUser(): bool
    {
        return $this->user !== null;
    }

    public function setUser($user): static
    {
        $this->user = $user instanceof CmtPanelUser ? $user : null;
        $this->resolved = true;

        return $this;
    }
}
