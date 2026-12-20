<?php

namespace App\Support\Panel;

use App\Support\CmtUser;
use Filament\Models\Contracts\FilamentUser;
use Filament\Models\Contracts\HasAvatar;
use Filament\Models\Contracts\HasName;
use Filament\Panel;
use Illuminate\Contracts\Auth\Authenticatable;

/**
 * Filament panel user backed by the app's own CmtUser DTO.
 *
 * The panel does not own a users table: it authenticates against the same
 * cmt_session cookie the rest of the app uses (see CmtGuard), so this class is
 * only the adapter Filament needs for display and panel access.
 */
class CmtPanelUser implements Authenticatable, FilamentUser, HasAvatar, HasName
{
    public function __construct(public readonly CmtUser $cmt)
    {
    }

    /** Panel access mirrors the app: any authenticated session may enter. */
    public function canAccessPanel(Panel $panel): bool
    {
        return $this->cmt->authenticated;
    }

    public function getFilamentName(): string
    {
        return $this->cmt->displayName !== '' ? $this->cmt->displayName : $this->cmt->username;
    }

    /** Inline SVG avatar: the app ships no uploads, and a remote URL would leak the username to a third party. */
    public function getFilamentAvatarUrl(): ?string
    {
        $initial = mb_strtoupper(mb_substr($this->getFilamentName(), 0, 1));
        $svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
            .'<rect width="32" height="32" fill="#495057"/>'
            .'<text x="16" y="22" font-family="sans-serif" font-size="16" fill="#fff" text-anchor="middle">'
            .$initial.'</text></svg>';

        return 'data:image/svg+xml;base64,'.base64_encode($svg);
    }

    /** No broadcast layer configured: returning null keeps Filament from subscribing. */
    public function receivesBroadcastNotificationsOn(): ?string
    {
        return null;
    }

    // ── Authenticatable ──────────────────────────────────────────────────

    public function getAuthIdentifierName(): string
    {
        return 'username';
    }

    public function getAuthIdentifier(): string
    {
        return $this->cmt->username;
    }

    public function getAuthPassword(): string
    {
        // Never populated: credentials are verified by CmtAuth before this DTO exists.
        return '';
    }

    public function getAuthPasswordName(): string
    {
        return 'password';
    }

    public function getRememberToken(): ?string
    {
        return null;
    }

    public function setRememberToken($value): void
    {
    }

    public function getRememberTokenName(): ?string
    {
        return null;
    }

    public function getAuthIdentifierForSession(): string
    {
        return $this->cmt->username;
    }
}
