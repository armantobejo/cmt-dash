<?php

namespace Tests\Feature;

use App\Support\CompanyConnectionFactory;
use App\Support\CompanyDbManager;
use App\Support\CmtAuth;
use Illuminate\Database\ConnectionResolverInterface;
use Illuminate\Support\Str;
use Tests\TestCase;

/**
 * GAPS.md #3 — tenant isolation (CWE-639).
 *
 * The tenant is the active company DB (the cmt_db cookie). These cases pin
 * the enforcement added in CompanyDbManager::isAuthorized() +
 * CmtTenantIsolation: an explicit cookie naming a tenant the caller is not
 * entitled to is rejected with 403 before the controller body runs (or
 * downgraded to the default on the public /set-db switcher), so no query ever
 * reaches a foreign company file.
 */
class TenantIsolationTest extends TestCase
{
    private string $dataDir;

    protected function setUp(): void
    {
        parent::setUp();

        $dir = storage_path('framework/testing/'.Str::random(10));
        if (! is_dir($dir)) {
            mkdir($dir, 0777, true);
        }
        $this->dataDir = $dir;
        config(['cmt.data_dir' => $dir]);
        config(['cmt.users_env' => '']);

        $factory = new CompanyConnectionFactory(
            resolver: $this->app->make(ConnectionResolverInterface::class),
            dataDir: $dir,
        );
        $this->app->instance(CompanyConnectionFactory::class, $factory);
        $this->app->instance(CmtAuth::class, new CmtAuth($factory));
        $this->app->instance(
            CompanyDbManager::class,
            new CompanyDbManager($dir, (string) config('cmt.default_db', 'CMT')),
        );

        foreach (['CMT', 'CME', 'CSM'] as $name) {
            $this->schema($dir.'/'.$name.'.db');
        }
    }

    /** Minimal business schema so an allowed page renders instead of 500. */
    private function schema(string $path): void
    {
        $pdo = new \PDO('sqlite:'.$path);
        $pdo->setAttribute(\PDO::ATTR_ERRMODE, \PDO::ERRMODE_EXCEPTION);
        $pdo->exec('CREATE TABLE UnifiedShipment (UNIK TEXT PRIMARY KEY, TYPETRAN TEXT, DATE TEXT,
            REFSHITMEN TEXT UNIQUE, KD_CONSIG TEXT, KD_SHIPPER TEXT, BLNO3 TEXT, SALES TEXT)');
        $pdo->exec('CREATE TABLE CONSIGNEE (KD_CONSIG TEXT PRIMARY KEY, NAME TEXT)');
        $pdo->exec('CREATE TABLE SHIPPER (KD_SHIPPER TEXT PRIMARY KEY, NAME TEXT)');
        $pdo->exec('CREATE TABLE INVOICE (K_INVOICE INTEGER, NOINVOICE TEXT, REFSHITMEN TEXT, EI TEXT,
            DATEOFISSU TEXT, SHIPPER TEXT, EXRATE REAL, GRAND_USD REAL, GRAND_RP REAL, BYR_USD REAL,
            BYR_RP REAL, PAY_USD REAL, PAY_IDR REAL, DIRPKAN REAL, DIUSDKAN REAL, LUNAS INTEGER, SALES TEXT)');
        $pdo->exec('CREATE TABLE OPRCOST (UOPRCOST TEXT PRIMARY KEY, REFSHITMEN TEXT, GRAND_USD REAL, GRAND_RP REAL)');
        $pdo->exec('CREATE TABLE VESSEL (KD_VESSEL TEXT PRIMARY KEY, NM_VESSEL TEXT)');
        $pdo->exec('CREATE TABLE DRCRFULL (REFSHITMEN TEXT PRIMARY KEY, TOTAL REAL, TOTAL_IDR REAL,
            BAYAR TEXT, BAYAR_IDR REAL, DIRPKAN REAL, DIUSDKAN REAL, PAY_USD REAL, PAY_IDR REAL)');
        $pdo->exec("INSERT INTO UnifiedShipment VALUES ('U1','I','2026-01-01','R1','C1','S1','BL1','SM1')");
        $pdo->exec("INSERT INTO CONSIGNEE VALUES ('C1','Trisco')");
        $pdo->exec("INSERT INTO SHIPPER VALUES ('S1','Trisco')");
        $pdo->exec("INSERT INTO INVOICE (K_INVOICE,NOINVOICE,REFSHITMEN,EI,DATEOFISSU,SHIPPER,EXRATE,
            GRAND_USD,GRAND_RP,BYR_USD,BYR_RP,PAY_USD,PAY_IDR,DIRPKAN,DIUSDKAN,LUNAS,SALES)
            VALUES (1,'INV-001','R1','E','2026-01-01','Trisco',1,100,100,0,0,0,0,100,100,1,'S1')");
        $pdo->exec("INSERT INTO OPRCOST VALUES ('O1','R1',10,10)");
        $pdo->exec("INSERT INTO VESSEL VALUES ('V1','Ship')");
        $pdo->exec("INSERT INTO DRCRFULL VALUES ('R1',100,100,'Y',100,100,100,0,0)");
    }

    /** Seed one user (role + company binding) and return its session token. */
    private function signIn(string $username, string $role, string $company = ''): string
    {
        config(['cmt.users_env' => $company === ''
            ? "{$username}:{$username}-pw:{$role}"
            : "{$username}:{$username}-pw:{$role}:{$company}"]);
        $this->app->make(CmtAuth::class)->seedFromEnv();

        return $this->post('/login', ['username' => $username, 'password' => "{$username}-pw"])
            ->assertStatus(302)
            ->getCookie('cmt_session', false)
            ->getValue();
    }

    // ── manager-level rule (single source of truth) ───────────────────────

    public function test_resolution_is_user_aware(): void
    {
        $manager = $this->app->make(CompanyDbManager::class);
        $anonymous = $this->app->make(\App\Support\CmtUser::class);
        $staff = new \App\Support\CmtUser('stf', 'Stf', 'staff', true);
        $bound = new \App\Support\CmtUser('cust', 'Cust', 'customer', true, 'CME');

        // No HTTP user (commands/capture/tests) stays unrestricted.
        $this->assertSame('CME', $manager->resolve('CME'));
        // Anonymous: only the default tenant.
        $this->assertSame('CMT', $manager->resolve('CME', $anonymous));
        // One login grants all companies (Python parity).
        $this->assertSame('CME', $manager->resolve('CME', $staff));
        // A company-bound user only reaches its own tenant.
        $this->assertSame('CME', $manager->resolve('CME', $bound));
        $this->assertSame('CMT', $manager->resolve('CSM', $bound));
    }

    // ── HTTP: foreign tenant rejected before the controller ───────────────

    public function test_anonymous_foreign_tenant_is_forbidden(): void
    {
        $this->withUnencryptedCookie('cmt_db', 'CME')
            ->get('/shipments')
            ->assertStatus(403);

        // The manager never selected the foreign file.
        $this->assertSame('CMT', $this->app->make(CompanyDbManager::class)->active());
    }

    public function test_login_page_is_reachable_with_a_foreign_cookie(): void
    {
        // Exempt route: a stale/foreign cookie must not lock the user out.
        $this->withUnencryptedCookie('cmt_db', 'CME')->get('/login')->assertOk();
    }

    public function test_customer_bound_to_another_tenant_is_forbidden(): void
    {
        $token = $this->signIn('cust', 'customer', 'CME');

        // Own/default tenant renders.
        $this->withUnencryptedCookie('cmt_session', $token)
            ->withUnencryptedCookie('cmt_db', 'CME')
            ->get('/shipments')
            ->assertOk();

        // Tenant A user asking for tenant B's resource -> 403.
        $this->withUnencryptedCookie('cmt_session', $token)
            ->withUnencryptedCookie('cmt_db', 'CSM')
            ->get('/shipments')
            ->assertStatus(403);
    }

    public function test_staff_may_switch_companies(): void
    {
        $token = $this->signIn('stf', 'staff');

        $this->withUnencryptedCookie('cmt_session', $token)
            ->withUnencryptedCookie('cmt_db', 'CME')
            ->get('/shipments')
            ->assertOk();
    }

    public function test_unknown_cookie_value_falls_back_instead_of_forbidding(): void
    {
        // Python parity: an invalid name is silently replaced by the default
        // (no 403), so a deleted company DB cannot hard-fail every page — the
        // request then just hits the login gate like any anonymous one.
        $this->withUnencryptedCookie('cmt_db', 'NOPE')
            ->get('/shipments')
            ->assertStatus(303)
            ->assertRedirect('/login');
        $this->assertSame('CMT', $this->app->make(CompanyDbManager::class)->active());
    }

    // ── /set-db: public (KG-3) but cannot escalate the tenant ────────────

    public function test_anonymous_switch_to_foreign_tenant_is_downgraded(): void
    {
        $response = $this->post('/set-db', ['db_name' => 'CME']);

        $response->assertStatus(303);
        $cookie = $response->getCookie('cmt_db', false);
        $this->assertNotNull($cookie);
        $this->assertSame('CMT', $cookie->getValue(), 'anonymous switch must not leave the default tenant');
    }

    public function test_bound_customer_can_switch_to_its_own_tenant_only(): void
    {
        $token = $this->signIn('cust', 'customer', 'CME');

        $own = $this->withUnencryptedCookie('cmt_session', $token)->post('/set-db', ['db_name' => 'CME']);
        $this->assertSame('CME', $own->getCookie('cmt_db', false)->getValue());

        $foreign = $this->withUnencryptedCookie('cmt_session', $token)->post('/set-db', ['db_name' => 'CSM']);
        $this->assertSame('CMT', $foreign->getCookie('cmt_db', false)->getValue());
    }

    // ── no unscoped tenant read left in the controllers ─────────────────

    public function test_controllers_never_read_the_raw_tenant_cookie(): void
    {
        $hits = [];
        $files = glob(app_path('Http/Controllers/*.php')) ?: [];
        foreach ($files as $file) {
            if (preg_match("/cookie\\('cmt_db'/", (string) file_get_contents($file)) === 1) {
                $hits[] = basename($file);
            }
        }

        $this->assertSame([], $hits, 'controllers must use CompanyDbManager::active(), not the raw cmt_db cookie');
    }
}
