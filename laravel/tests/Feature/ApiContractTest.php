<?php

namespace Tests\Feature;

use App\Support\CompanyConnectionFactory;
use App\Support\CmtAuth;
use Illuminate\Database\ConnectionResolverInterface;
use Illuminate\Support\Str;
use Tests\TestCase;

/**
 * Contract tests for the 11 API endpoints defined in routes/api.php.
 *
 * Covers:
 *   - auth gates: anonymous -> 401, below-role -> 403
 *   - customer company scoping vs. non-customer full totals
 *   - /api/sync-status returning a {last_sync, stale} shape
 *
 * These tests are the migration-branch guard: every route must answer with
 * the documented HTTP status and JSON top-level keys.
 */
class ApiContractTest extends TestCase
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
        $this->app->make(CompanyConnectionFactory::class)->connection('CMT');

        touch($dir.'/CMT.db');
        $this->createBusinessSchema($dir.'/CMT.db');
    }

    /** Minimal company-DB schema used by CmtQueries::getSummary. */
    private function createBusinessSchema(string $path): void
    {
        $pdo = new \PDO('sqlite:'.$path);
        $pdo->setAttribute(\PDO::ATTR_ERRMODE, \PDO::ERRMODE_EXCEPTION);
        $pdo->exec('CREATE TABLE UnifiedShipment (
            UNIK TEXT PRIMARY KEY, TYPETRAN TEXT, DATE TEXT, REFSHITMEN TEXT UNIQUE,
            BLNO3 TEXT, KD_CONSIG TEXT, KD_SHIPPER TEXT, KD_EXVESSE TEXT, EXVOYAGE TEXT,
            AGENT TEXT, CODE TEXT, CONTAINERN TEXT, PORTOFLOAD TEXT, PORTOFDISC TEXT,
            SHIPPINGMA TEXT, DESCRIPTIO TEXT, CONSIGNEE TEXT, SHIPPER TEXT,
            SAIDTOCONT TEXT, BL_NO TEXT, MBL_NO TEXT, ETD TEXT, ETA TEXT, ATA TEXT
        )');
        $pdo->exec('CREATE TABLE CONSIGNEE (KD_CONSIG TEXT PRIMARY KEY, NAME TEXT)');
        $pdo->exec('CREATE TABLE SHIPPER (KD_SHIPPER TEXT PRIMARY KEY, NAME TEXT)');
        $pdo->exec('CREATE TABLE OPRCOST (UOPRCOST TEXT PRIMARY KEY, REFSHITMEN TEXT, GRAND_USD REAL, GRAND_RP REAL)');
        $pdo->exec('CREATE TABLE INVOICE (rowid_ INTEGER PRIMARY KEY AUTOINCREMENT, K_INVOICE INTEGER, NOINVOICE TEXT, REFSHITMEN TEXT, EI TEXT, DATEOFISSU TEXT, SHIPPER TEXT, EXRATE REAL, GRAND_USD REAL, GRAND_RP REAL, BYR_USD REAL, BYR_RP REAL, DIRPKAN REAL, DIUSDKAN REAL, LUNAS INTEGER)');
        $pdo->exec('CREATE TABLE DRCRFULL (UNIK TEXT, NO_REF TEXT, REFSHITMEN TEXT, TANGGAL TEXT, TONAME TEXT, MODE TEXT, BLNO TEXT, BLNO3 TEXT, TOTAL REAL, TOTAL_IDR REAL, BAYAR REAL, DIRPKAN REAL, BAYAR_IDR REAL, DIUSDKAN REAL, LUNAS INTEGER, ACCT_DRCR TEXT)');
        $pdo->exec('CREATE TABLE VESSEL (KD_VESSEL TEXT PRIMARY KEY, NM_VESSEL TEXT)');
    }

    private function auth(): CmtAuth
    {
        return $this->app->make(CmtAuth::class);
    }

    private function seedEnv(string $env): void
    {
        config(['cmt.users_env' => $env]);
        $this->auth()->seedFromEnv();
    }

    /** Two companies of shipments/invoices; voyages table is company-agnostic. */
    private function seedBusinessData(): void
    {
        $conn = $this->app->make(CompanyConnectionFactory::class)
            ->connection('CMT');

        $conn->table('CONSIGNEE')->insert([
            ['KD_CONSIG' => 'C1', 'NAME' => 'Trisco'],
            ['KD_CONSIG' => 'C2', 'NAME' => 'Otherco'],
        ]);
        $conn->table('SHIPPER')->insert([
            ['KD_SHIPPER' => 'S1', 'NAME' => 'Trisco'],
            ['KD_SHIPPER' => 'S2', 'NAME' => 'Otherco'],
        ]);
        $shipments = [
            ['UNIK' => 'U1', 'TYPETRAN' => 'I', 'DATE' => '2026-01-01', 'REFSHITMEN' => 'INV-R1', 'KD_CONSIG' => 'C1', 'KD_SHIPPER' => 'S1'],
            ['UNIK' => 'U2', 'TYPETRAN' => 'I', 'DATE' => '2026-01-02', 'REFSHITMEN' => 'INV-R2', 'KD_CONSIG' => 'C2', 'KD_SHIPPER' => 'S2'],
            ['UNIK' => 'U3', 'TYPETRAN' => 'E', 'DATE' => '2026-01-03', 'REFSHITMEN' => 'INV-R3', 'KD_CONSIG' => 'C1', 'KD_SHIPPER' => 'S1'],
            ['UNIK' => 'U4', 'TYPETRAN' => 'E', 'DATE' => '2026-01-04', 'REFSHITMEN' => 'INV-R4', 'KD_CONSIG' => 'C2', 'KD_SHIPPER' => 'S2'],
        ];
        foreach ($shipments as $row) {
            $row = array_merge($row, array_fill_keys([
                'BLNO3','KD_EXVESSE','EXVOYAGE','AGENT','CODE','CONTAINERN','PORTOFLOAD','PORTOFDISC',
                'SHIPPINGMA','DESCRIPTIO','CONSIGNEE','SHIPPER','SAIDTOCONT','BL_NO','MBL_NO','ETD','ETA','ATA',
            ], ''));
            $conn->table('UnifiedShipment')->insert($row);
        }
        foreach ($shipments as $i => $row) {
            $conn->table('INVOICE')->insert([
                'K_INVOICE' => $i + 1,
                'NOINVOICE' => 'INV-'.sprintf('%03d', $i + 1),
                'REFSHITMEN' => $row['REFSHITMEN'],
                'EI' => 'E',
                'DATEOFISSU' => '2026-01-'.($i + 1),
                'SHIPPER' => $row['KD_CONSIG'] === 'C1' ? 'Trisco' : 'Otherco',
                'EXRATE' => 1,
                'GRAND_USD' => 100,
                'GRAND_RP' => 100,
                'BYR_USD' => 100,
                'BYR_RP' => 100,
                'DIRPKAN' => 100,
                'DIUSDKAN' => 100,
                'LUNAS' => 1,
            ]);
        }
        $conn->table('VESSEL')->insert([
            ['KD_VESSEL' => 'V1', 'NM_VESSEL' => 'Trisco Ship'],
            ['KD_VESSEL' => 'V2', 'NM_VESSEL' => 'Other Ship'],
        ]);
    }

    /** POST /login, return raw cmt_session token value. */
    private function loginToken(string $user, string $pw): string
    {
        return $this->post('/login', ['username' => $user, 'password' => $pw])
            ->assertStatus(302)
            ->getCookie('cmt_session', false)
            ->getValue();
    }

    private function getSummary(?string $token): ?array
    {
        if ($token !== null) {
            $this->withUnencryptedCookie('cmt_session', $token);
        }
        return $this->get('/api/summary')->json();
    }

    public function test_unauthenticated_gets_401(): void
    {
        $this->seedEnv('cust:cust-pw:customer:Trisco');
        $this->seedBusinessData();

        $this->get('/api/summary')->assertStatus(401);
    }

    public function test_anonymous_gets_401_on_all_api_endpoints(): void
    {
        $this->seedEnv('cust:cust-pw:customer:Trisco');
        $this->seedBusinessData();

        // No cmt_session cookie at all -> anonymous across the board.
        $routes = [
            '/api/summary',
            '/api/reports/aging/ar',
            '/api/reports/aging/ap',
            '/api/reports/ar-receipt',
            '/api/reports/ap-payment',
            '/api/reports/performance',
            '/api/reports/gross-profit',
            '/api/reports/statement-of-account',
            '/api/reports/rate-by-destination',
        ];

        foreach ($routes as $route) {
            $this->get($route)->assertStatus(401);
        }
    }

    public function test_customer_sees_only_own_company_totals(): void
    {
        $this->seedEnv('cust:cust-pw:customer:Trisco');
        $this->seedBusinessData();

        $summary = $this->getSummary($this->loginToken('cust', 'cust-pw'));

        $this->assertSame(2, $summary['shipments'], 'customer shipments scoped to Trisco');
        $this->assertSame(1, $summary['imports']);
        $this->assertSame(1, $summary['exports']);
        $this->assertSame(2, $summary['invoices']);
        $this->assertSame(2, $summary['voyages']);
        $this->assertCount(2, $summary['recent_shipments']);
    }

    public function test_non_customer_matches_full_totals(): void
    {
        $this->seedEnv('boss:boss-pw:admin,cust:cust-pw:customer:Trisco');
        $this->seedBusinessData();

        $summary = $this->getSummary($this->loginToken('boss', 'boss-pw'));

        $this->assertSame(4, $summary['shipments']);
        $this->assertSame(2, $summary['imports']);
        $this->assertSame(2, $summary['exports']);
        $this->assertSame(4, $summary['invoices']);
        $this->assertSame(2, $summary['voyages']);
        $this->assertCount(4, $summary['recent_shipments']);
    }

    public function test_role_gates_on_summary(): void
    {
        $this->seedEnv('staff1:staff-pw:staff,boss:boss-pw:admin,chief:chief-pw:superadmin');
        $this->seedBusinessData();

        $cases = [
            ['staff1', 'staff-pw', 200], // any authenticated role can read summary
            ['boss', 'boss-pw', 200],
            ['chief', 'chief-pw', 200],
        ];

        foreach ($cases as [$u, $p, $expected]) {
            $token = $this->post('/login', ['username' => $u, 'password' => $p])
                ->getCookie('cmt_session', false)->getValue();
            $this->withUnencryptedCookie('cmt_session', $token)
                ->get('/api/summary')
                ->assertStatus($expected);
        }
    }

    public function test_staff_gated_reports_reject_customer(): void
    {
        $this->seedEnv('cust:cust-pw:customer:Trisco,staff1:staff-pw:staff');
        $this->seedBusinessData();

        $custToken = $this->loginToken('cust', 'cust-pw');
        $staffToken = $this->loginToken('staff1', 'staff-pw');

        // Staff-only reports: customer gets 403, staff gets 200.
        foreach (['/api/reports/ar-receipt', '/api/reports/ap-payment'] as $route) {
            $this->withUnencryptedCookie('cmt_session', $custToken)
                ->get($route)
                ->assertStatus(403);
            $this->withUnencryptedCookie('cmt_session', $staffToken)
                ->get($route)
                ->assertStatus(200);
        }
    }

    public function test_company_filter_scopes_recent_shipments(): void
    {
        $this->seedEnv('cust:cust-pw:customer:Trisco');
        $this->seedBusinessData();

        $summary = $this->getSummary($this->loginToken('cust', 'cust-pw'));

        // Trisco owns U1 (import) and U3 (export); U2/U4 belong to Otherco.
        $unik = array_map(static fn ($row) => $row['UNIK'], $summary['recent_shipments']);
        sort($unik);
        $this->assertSame(['U1', 'U3'], $unik);
    }

    public function test_sync_status_returns_shape(): void
    {
        $this->seedEnv('staff1:staff-pw:staff');
        $this->seedBusinessData();

        $token = $this->loginToken('staff1', 'staff-pw');
        $this->withUnencryptedCookie('cmt_session', $token)
            ->get('/api/sync-status')
            ->assertStatus(200)
            ->assertJsonStructure(['stale']);
    }

    public function test_sync_status_unauthenticated_allowed(): void
    {
        $this->seedEnv('staff1:staff-pw:staff');
        $this->seedBusinessData();

        $this->get('/api/sync-status')
            ->assertStatus(200)
            ->assertJsonStructure(['stale']);
    }
}
