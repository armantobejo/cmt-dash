<?php

namespace Tests\Feature;

use Tests\TestCase;

/**
 * GAPS.md #1 (SC-001 vuln-0003, CWE-639): the tenant DB switcher must not be
 * drivable cross-site. Tokenless POST /set-db and /set-lang must die with 419;
 * a tokened POST must still work.
 *
 * Laravel's VerifyCsrfToken skips validation while `runningUnitTests()` is true,
 * so every test here flips the app env first — otherwise a bare POST returns
 * 303 no matter how the routes are wired and this suite would prove nothing.
 */
class CsrfTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();

        // Defeat VerifyCsrfToken::runningUnitTests() (app env === 'testing').
        $this->app['env'] = 'local';
    }

    public function test_set_db_without_token_is_rejected(): void
    {
        $this->post('/set-db', ['db_name' => 'CMT'])->assertStatus(419);
    }

    public function test_set_lang_without_token_is_rejected(): void
    {
        $this->post('/set-lang', ['lang' => 'en'])->assertStatus(419);
    }

    public function test_set_db_with_valid_token_still_switches(): void
    {
        $this->get('/login');  // start a session so a token exists to send

        $response = $this->post('/set-db', [
            'db_name' => 'CMT',
            '_token' => $this->app['session']->token(),
        ]);

        $response->assertStatus(303);
        $this->assertNotNull(
            $response->getCookie('cmt_db', false),
            'tokened switch must still set the cmt_db cookie'
        );
    }
}
