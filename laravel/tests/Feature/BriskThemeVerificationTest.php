<?php

namespace Tests\Feature;

use Tests\TestCase;

class BriskThemeVerificationTest extends TestCase
{
    public function test_admin_login_page_includes_theme_css(): void
    {
        $response = $this->get('/admin/login');
        $response->assertStatus(200);
        $html = $response->getContent();

        // Kumbh Sans font is loaded (BriskTheme::fontConfiguration())
        $this->assertStringContainsString('Kumbh Sans', $html, 'Missing Kumbh Sans font reference');

        // Theme stylesheet is linked from the Filament panel
        $this->assertMatchesRegularExpression(
            '/theme\.css|theme-[A-Za-z0-9_-]+\.css/',
            $html,
            'Theme stylesheet not linked on admin login page'
        );
    }

    public function test_built_theme_css_contains_brisk_tokens(): void
    {
        $manifest = json_decode(file_get_contents(public_path('build/manifest.json')), true);
        $this->assertArrayHasKey(
            'resources/css/filament/admin/theme.css',
            $manifest,
            'theme.css entry missing from Vite manifest'
        );

        $cssPath = public_path('build/'.$manifest['resources/css/filament/admin/theme.css']['file']);
        $css = file_get_contents($cssPath);

        // Brisk spec tokens compiled into theme CSS
        $this->assertStringContainsString('var(--radius-3xl)', $css, 'rounded-3xl (--radius-3xl) not compiled into theme CSS');
        $this->assertStringContainsString('border-radius:2147483647px', $css, 'rounded-full not compiled into theme CSS');
        $this->assertStringContainsString('.fi-input-wrp', $css, 'Brisk form input partial missing');
        $this->assertStringContainsString('.fi-badge', $css, 'Brisk badge partial missing');
        $this->assertStringContainsString('.fi-modal-window{border-radius:var(--radius-3xl)}', $css, 'Brisk modal rounding missing');
        $this->assertStringContainsString('--text', $css, 'dark-mode --text custom property missing');
        $this->assertStringContainsString('--dark-text', $css, 'dark-mode --dark-text custom property missing');
        $this->assertStringContainsString('--bg', $css, 'dark-mode --bg custom property missing');
    }
}