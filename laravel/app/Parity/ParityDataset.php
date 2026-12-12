<?php

namespace App\Parity;

use App\Support\CmtAuth;
use App\Support\Dbf\UnifiedShipmentSql;
use Illuminate\Database\ConnectionResolverInterface;
use Illuminate\Support\Facades\DB;
use PDO;

/**
 * Port of Python `tests/parity/parity_dataset.py` — the deterministic fixture
 * both apps capture against: CMT + CME company DBs, REF-TRISCO-001/002,
 * REF-OTHER-001, INV-0001/0002, account 1101, JE-BADDATE-1.
 *
 * Laravel side: builds an isolated `storage/app/parity/data/` directory,
 * seeds CMT.db (from the tracked database.sqlite template) with the five
 * Python-equivalent role users/sessions plus a CME.db GL-only fixture, then
 * rebinds the app's company connections to that directory so every capture
 * query reads exactly the dataset the Python baseline used.
 */
class ParityDataset
{
    public const DOMAINS = [
        'shipments', 'shipment_detail',
        'invoices', 'ledger_sales',
        'data_quality', 'auth',
        'rbac', 'dashboard', 'apis',
        'projects_jobs_summary', 'projects_jobs_detail',
        'ar_reports', 'ap_reports', 'finance_reports',
        'statement_of_account', 'listing_reference',
        'performance_tracker', 'miscellaneous_views',
        'ship_finance_ap_journalism', 'volume_lifting_gross_profit',
    ];

    public const ROLES = ['superadmin', 'admin', 'management', 'staff', 'customer'];

    public const ROLE_CREDS = [
        'superadmin' => ['root', 'root-pw'],
        'admin'      => ['admin1', 'admin-pw'],
        'management' => ['manager1', 'mgmt-pw'],
        'staff'      => ['staff1', 'staff-pw'],
        'customer'   => ['cust1', 'cust-pw'],
    ];

    public const CUSTOMER = 'TRISCO';
    public const OTHER = 'MAERSK LINE';

    private array $domains;

    public function __construct(array $domains = [])
    {
        $this->domains = $domains ?: self::DOMAINS;
    }

    public function domains(): array
    {
        return $this->domains;
    }

    public static function roles(): array
    {
        return self::ROLES;
    }

    public static function roleCreds(): array
    {
        return self::ROLE_CREDS;
    }

    /** Build the deterministic fixture and point the app at it. */
    public static function build(): void
    {
        $dir = self::fixtureDir();
        if (! is_dir($dir)) {
            mkdir($dir, 0777, true);
        }

        $cmtDb = $dir . '/CMT.db';
        // Rebuild from the verbatim Python parity_dataset.py fixture on every
        // capture: the old database.sqlite template carried extra shipment/
        // invoice rows, which made Laravel render more data than the baseline.
        if (file_exists($cmtDb)) {
            unlink($cmtDb);
        }
        $pdo = new PDO('sqlite:' . $cmtDb);
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        self::createParityTables($pdo);
        self::seedBusiness($pdo);

        $pdo->exec('CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            display_name TEXT,
            role TEXT NOT NULL,
            pw_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            customer_company TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime(\'now\'))
        )');
        $pdo->exec('CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime(\'now\')),
            expires_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )');

        $pdo->beginTransaction();
        foreach (self::ROLE_CREDS as $role => $creds) {
            [$username, $password] = $creds;
            // Python's parity user is `cust1:...:customer:Trisco` (mixed case),
            // while the fixture rows carry TRISCO. The case-sensitive customer
            // filter therefore matches nothing on the Python side — preserve
            // that as-is asymmetry in the baseline instead of "fixing" it.
            $company = $role === 'customer' ? 'Trisco' : null;
            $find = $pdo->prepare('SELECT id FROM users WHERE username = ?');
            $find->execute([$username]);
            $userId = $find->fetchColumn();
            if ($userId !== false) {
                $pdo->prepare('UPDATE users SET customer_company = ? WHERE id = ?')->execute([$company, $userId]);
            }
            if ($userId === false) {
                $salt = 'parity-suite-fixture-salt';
                $stmt = $pdo->prepare('INSERT INTO users (username, display_name, role, pw_hash, salt, customer_company) VALUES (?, ?, ?, ?, ?, ?)');
                $stmt->execute([
                    $username,
                    CmtAuth::capitalize($username),
                    $role,
                    CmtAuth::hashPw($password, $salt),
                    $salt,
                    $company,
                ]);
                $userId = $pdo->lastInsertId();
            }
            $pdo->prepare('INSERT OR REPLACE INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)')
                ->execute(['parity-' . $role, $userId, CmtAuth::expiryFromNow()]);
        }
        $pdo->commit();

        // The bundled fixture view exposes DATE_NA/DATE_CARGO (FULL OUTER JOIN
        // shape), but CmtQueries reads plain u.DATE/u.REFSHITMEN/u.GW — Python's
        // tools/schema.py::_unified_select_sql shape. Rebuild from the verbatim
        // PHP port so every u.DATE query stops 500-ing during capture.
        $pdo->exec('DROP VIEW IF EXISTS UnifiedShipment');
        $pdo->exec('DROP TABLE IF EXISTS UnifiedShipment');
        $pdo->exec('CREATE VIEW UnifiedShipment AS '.UnifiedShipmentSql::unifiedSelectSql(['NA', 'CARGO']));

        self::seedCme($dir . '/CME.db');

        // Force all config-derived singletons + company connection registry to
        // re-resolve with the fixture directory (AppServiceProvider binds before
        // this command runs, so drop the previously registered cmt_* connections).
        config(['cmt.data_dir' => $dir]);
        config(['cmt.users_env' => '']);
        config(['cmt.default_db' => 'CMT']);
        $conns = config('database.connections');
        unset($conns['cmt_CMT'], $conns['cmt_CME']);
        config(['database.connections' => $conns]);

        // The web group's StartSession would otherwise hit the production
        // `sessions` table on the default sqlite connection (not seeded in
        // the fixture). Captures are stateless; array driver is deterministic.
        config(['session.driver' => 'array']);

        app()->forgetInstance(\App\Support\CompanyConnectionFactory::class);
        app()->forgetInstance(CmtAuth::class);
        app()->forgetInstance(\App\Support\CompanyDbManager::class);
        DB::purge('cmt_CMT');
        DB::purge('cmt_CME');
    }

    /** Verbatim port of Python `parity_dataset.py::_base_tables`. */
    private static function createParityTables(PDO $pdo): void
    {
        $schemas = [
            'NA' => 'UNIK SALES THN BLNO3 DATE REFSHITMEN AGENT CODE KD_CONSIG CONSIGNEE CONTAINERN DIMENSI GODOWN PORTOFLOAD CITY_DISCH PORTOFDISC KD_SHIPPER SHIPPER KD_NOTIFY NOTIFYPART SHIPPINGMA GW NW MEAST MEAST_SAT SAIDTOCONT KD_SATUAN PREPAID OPR PRINT PRINTDATE READO BL_NO MBL_NO KD_EXVESSE EXVOYAGE ETA ENTRY PBM CONS_NOTI CITY_FROM DESCRIPTIO TOT_EUR TOT_USD TOT_IDR',
            'CARGO' => 'UNIK SALES THN BLNO3 DATE REFSHITMEN AGENT CODE KD_CONSIG CONSIGNEE CONTAINERN DIMENSI GODOWN PORTOFLOAD CITY_DISCH PORTOFDISC KD_SHIPPER SHIPPER KD_NOTIFY NOTIFYPART SHIPPINGMA GW NW MEAST MEAST_SAT SAIDTOCONT KD_SATUAN PREPAID OPR PRINT PRINTDATE READO TYPETRAN ETDSIN ETADES ARRIVAL_TI',
            'VESSEL' => 'KD_VESSEL NM_VESSEL',
            'CONSIGNEE' => 'KD_CONSIG NAME',
            'SHIPPER' => 'KD_SHIPPER NAME',
            'AGENT' => 'AGENT CODE NAME',
            'OPRCOST' => 'UOPRCOST REFSHITMEN NOMOR TANGGAL EXRATE GRAND_USD GRAND_RP',
            'OPRCOST_R' => 'UOPRCOST JENISCOST DESCRIPTIO CURRENCY QTY TSRATE JUMLAH INVOICE_NO INV_TGL KETERANGAN',
            'INVOICE' => 'UNIK K_INVOICE NOINVOICE REFSHITMEN EI DATEOFISSU SHIPPER EXRATE GRAND_USD GRAND_RP BYR_USD BYR_RP SELISIH_US SELISIH_ID LUNAS REMARK DIRPKAN DIUSDKAN NOTEINV BLNO BLNO3 PORTOFLOAD PORTOFDISC VESSELNAME ETDDATE ETADATE',
            'INVOICE_R' => 'NOINVOICE K_INVOICE NO JENISCOST DESCRIPTIO CURRENCY QTY SELLING JUMLAH NOTE KD_SATUAN',
            'SATUAN' => 'KD_SATUAN SATUAN',
            'DRCRFULL' => 'UNIK NO_REF REFSHITMEN TANGGAL TONAME MODE BLNO BLNO3 TOTAL TOTAL_IDR BAYAR DIRPKAN BAYAR_IDR DIUSDKAN LUNAS ACCT_DRCR',
            'DRCRFULL_R' => 'UNIK JENISCOST DESCRIPTIO CURRENCY QTY UNITPRICE JUMLAH',
            'ACCOUNT' => 'KD_ACCOUNT NM_ACCOUNT SLD_NORMAL TYPE GROUP ACTIVE',
            'JE' => 'UJE TANGGAL REF_NO KETERANGAN MODUL TOT_DR TOT_CR',
            'JE_D' => 'UJE KD_ACCOUNT URAIAN JUMLAH DK CURRENCY EXRATE MODUL',
        ];
        $real = [
            'NA' => ['GW', 'NW', 'MEAST', 'TOT_EUR', 'TOT_USD', 'TOT_IDR'],
            'OPRCOST' => ['EXRATE', 'GRAND_USD', 'GRAND_RP'],
            'OPRCOST_R' => ['QTY', 'TSRATE', 'JUMLAH'],
            'INVOICE' => ['EXRATE', 'GRAND_USD', 'GRAND_RP', 'BYR_USD', 'BYR_RP', 'SELISIH_US', 'SELISIH_ID', 'DIRPKAN', 'DIUSDKAN'],
            'INVOICE_R' => ['NO', 'QTY', 'SELLING', 'JUMLAH'],
            'DRCRFULL' => ['TOTAL', 'TOTAL_IDR', 'BAYAR', 'DIRPKAN', 'BAYAR_IDR', 'DIUSDKAN'],
            'DRCRFULL_R' => ['QTY', 'UNITPRICE', 'JUMLAH'],
            'JE' => ['TOT_DR', 'TOT_CR'],
            'JE_D' => ['JUMLAH', 'EXRATE'],
        ];
        foreach ($schemas as $table => $columns) {
            $defs = ['"rowid_" INTEGER PRIMARY KEY'];
            foreach (explode(' ', $columns) as $column) {
                $defs[] = '"' . $column . '" ' . (in_array($column, $real[$table] ?? [], true) ? 'REAL' : 'TEXT');
            }
            $pdo->exec('DROP TABLE IF EXISTS "' . $table . '"');
            $pdo->exec('CREATE TABLE "' . $table . '" (' . implode(', ', $defs) . ')');
        }
    }

    /** Verbatim row-for-row port of Python `parity_dataset.py::_seed_business`. */
    private static function seedBusiness(PDO $pdo): void
    {
        $ref = 'REF-TRISCO-001';
        $ref2 = 'REF-TRISCO-002';
        $ref3 = 'REF-OTHER-001';
        $invoice = 'INV-0001';
        $invoiceForeign = 'INV-0002';
        $account = '1101';

        self::insertRows($pdo, 'NA', [[
            'UNIK' => 'U1', 'SALES' => 'S001', 'THN' => '2026', 'BLNO3' => 'BL-001',
            'DATE' => '2026-03-15', 'REFSHITMEN' => $ref, 'AGENT' => 'AG1', 'CODE' => 'C01',
            'KD_CONSIG' => 'C1', 'CONSIGNEE' => self::CUSTOMER, 'CONTAINERN' => '1x20',
            'DIMENSI' => '20FT', 'GODOWN' => 'GDN1', 'PORTOFLOAD' => 'SIN',
            'CITY_DISCH' => 'ID-JKT', 'PORTOFDISC' => 'JKT', 'KD_SHIPPER' => 'S1',
            'SHIPPER' => self::OTHER, 'KD_NOTIFY' => 'N1', 'NOTIFYPART' => 'NP1',
            'SHIPPINGMA' => 'EVERGREEN', 'GW' => 10.0, 'NW' => 8.0, 'MEAST' => 12.0,
            'MEAST_SAT' => 'CBM', 'SAIDTOCONT' => 'SAID', 'KD_SATUAN' => 'SAT1',
            'PREPAID' => 'PP', 'OPR' => 'O1', 'PRINT' => 'Y', 'PRINTDATE' => '2026-03-01',
            'READO' => '0', 'DESCRIPTIO' => 'Gen cargo', 'TOT_EUR' => 0.0,
            'TOT_USD' => 1000.0, 'TOT_IDR' => 15000000.0,
        ]]);
        foreach ([
            ['U2', 'S002', '2026', 'BL-002', '2026-04-20', $ref2, 'AG1', 'C01', 'C2', 'PT MAJU JAYA',
             '1x40', '40FT', 'GDN1', 'JKT', '', 'SIN', 'S1', self::CUSTOMER, 'N1', 'NP1',
             'EVERGREEN', 5.0, 4.0, 6.0, 'CBM', 'SAID', 'SAT1', 'CC', 'O2', 'N', '', '0',
             'E', null, null, null],
            ['U3', 'S003', '2026', 'BL-003', '2026-05-05', $ref3, 'AG2', 'C02', 'C3', self::OTHER,
             '1x20', '20FT', 'GDN2', 'SIN', '', 'NLRTM', 'S2', 'PT Sumber Rejeki', 'N2', 'NP2',
             'MAERSK', 8.0, 7.0, 9.0, 'CBM', 'SAID', 'SAT1', 'CC', 'O3', 'N', '', '0',
             'E', null, null, null],
        ] as $row) {
            self::insertRows($pdo, 'CARGO', [array_combine(explode(' ', self::CARGO_COLUMNS), $row)]);
        }
        self::insertRows($pdo, 'CONSIGNEE', [
            ['KD_CONSIG' => 'C1', 'NAME' => self::CUSTOMER],
            ['KD_CONSIG' => 'C2', 'NAME' => 'PT MAJU JAYA'],
            ['KD_CONSIG' => 'C3', 'NAME' => self::OTHER],
        ]);
        self::insertRows($pdo, 'SHIPPER', [
            ['KD_SHIPPER' => 'S1', 'NAME' => self::OTHER],
            ['KD_SHIPPER' => 'S2', 'NAME' => 'PT Sumber Rejeki'],
        ]);
        self::insertRows($pdo, 'AGENT', [
            ['AGENT' => 'AG1', 'CODE' => 'C01', 'NAME' => 'Evergreen Agent'],
            ['AGENT' => 'AG2', 'CODE' => 'C02', 'NAME' => 'Maersk Agent'],
        ]);
        self::insertRows($pdo, 'VESSEL', [['KD_VESSEL' => 'KV1', 'NM_VESSEL' => 'MV OCEAN STAR']]);
        self::insertRows($pdo, 'OPRCOST', [[
            'UOPRCOST' => 'O1', 'REFSHITMEN' => $ref, 'NOMOR' => 'OPR-1',
            'TANGGAL' => '2026-03-16', 'EXRATE' => 15000.0, 'GRAND_USD' => 200.0, 'GRAND_RP' => 3000000.0,
        ]]);
        self::insertRows($pdo, 'OPRCOST_R', [[
            'UOPRCOST' => 'O1', 'JENISCOST' => 'THC', 'DESCRIPTIO' => 'Terminal handling',
            'CURRENCY' => 'USD', 'QTY' => 1.0, 'TSRATE' => 200.0, 'JUMLAH' => 200.0,
            'INVOICE_NO' => 'TI-1', 'INV_TGL' => '2026-03-16', 'KETERANGAN' => 'THC fee',
        ]]);
        $invoiceRow = static function (string $unik, string $no, string $ref, string $ei,
            string $date, string $shipper, float $usd, float $rp, float $paidUsd,
            float $paidRp, int $lunas, string $remark, ?string $note, string $vessel): array {
            return [
                'UNIK' => $unik, 'K_INVOICE' => $no, 'NOINVOICE' => $no, 'REFSHITMEN' => $ref,
                'EI' => $ei, 'DATEOFISSU' => $date, 'SHIPPER' => $shipper, 'EXRATE' => 15000.0,
                'GRAND_USD' => $usd, 'GRAND_RP' => $rp, 'BYR_USD' => $paidUsd, 'BYR_RP' => $paidRp,
                'SELISIH_US' => 0.0, 'SELISIH_ID' => 0.0, 'LUNAS' => $lunas, 'REMARK' => $remark,
                'DIRPKAN' => 0.0, 'DIUSDKAN' => 0.0, 'NOTEINV' => $note,
                'BLNO' => $ei === 'I' ? 'BL-001' : 'BL-003', 'BLNO3' => $ei === 'I' ? 'BL-001' : 'BL-003',
                'PORTOFLOAD' => 'SIN', 'PORTOFDISC' => $ei === 'I' ? 'JKT' : 'NLRTM',
                'VESSELNAME' => $vessel,
                'ETDDATE' => $ei === 'I' ? '2026-03-15' : '2026-05-05',
                'ETADATE' => $ei === 'I' ? '2026-03-20' : '2026-05-25',
            ];
        };
        self::insertRows($pdo, 'INVOICE', [
            $invoiceRow('I1', $invoice, $ref, 'I', '2026-03-18', 'S1', 1200.0, 18000000.0, 1200.0, 18000000.0, 1, 'paid in full', 'cust note', 'MV OCEAN STAR'),
            $invoiceRow('I2', $invoiceForeign, $ref3, 'E', '2026-05-06', 'S2', 90.0, 1350000.0, 0.0, 0.0, 0, '', null, 'MAERSK ATLANTIC'),
        ]);
        self::insertRows($pdo, 'INVOICE_R', [
            ['NOINVOICE' => $invoice, 'K_INVOICE' => $invoice, 'NO' => 1.0, 'JENISCOST' => 'FREIGHT',
             'DESCRIPTIO' => 'Ocean freight', 'CURRENCY' => 'USD', 'QTY' => 1.0, 'SELLING' => 1200.0,
             'JUMLAH' => 1200.0, 'NOTE' => 'freight', 'KD_SATUAN' => 'SAT1'],
            ['NOINVOICE' => $invoiceForeign, 'K_INVOICE' => $invoiceForeign, 'NO' => 1.0,
             'JENISCOST' => 'DOC FEE', 'DESCRIPTIO' => 'Documentation', 'CURRENCY' => 'USD',
             'QTY' => 1.0, 'SELLING' => 30.0, 'JUMLAH' => 30.0, 'NOTE' => 'doc fee', 'KD_SATUAN' => null],
        ]);
        self::insertRows($pdo, 'SATUAN', [['KD_SATUAN' => 'SAT1', 'SATUAN' => 'CBM']]);
        self::insertRows($pdo, 'DRCRFULL', [[
            'UNIK' => 'D1', 'NO_REF' => 'DN-1', 'REFSHITMEN' => $ref, 'TANGGAL' => '2026-03-20',
            'TONAME' => self::CUSTOMER, 'MODE' => 'DN', 'BLNO' => 'BL-001', 'BLNO3' => 'BL-001',
            'TOTAL' => 50.0, 'TOTAL_IDR' => 750000.0, 'BAYAR' => 0.0, 'DIRPKAN' => 0.0,
            'BAYAR_IDR' => 0.0, 'DIUSDKAN' => 0.0, 'LUNAS' => 0, 'ACCT_DRCR' => '',
        ]]);
        self::insertRows($pdo, 'DRCRFULL_R', [[
            'UNIK' => 'D1', 'JENISCOST' => 'FEE', 'DESCRIPTIO' => 'Doc fee', 'CURRENCY' => 'USD',
            'QTY' => 1.0, 'UNITPRICE' => 50.0, 'JUMLAH' => 50.0,
        ]]);
        self::insertRows($pdo, 'ACCOUNT', [
            ['KD_ACCOUNT' => $account, 'NM_ACCOUNT' => 'CASH IN BANK', 'SLD_NORMAL' => 'D', 'TYPE' => 'D', 'GROUP' => '1', 'ACTIVE' => '1'],
            ['KD_ACCOUNT' => '9999', 'NM_ACCOUNT' => 'SUSPENSE', 'SLD_NORMAL' => 'D', 'TYPE' => 'D', 'GROUP' => '1', 'ACTIVE' => '1'],
            ['KD_ACCOUNT' => '4000', 'NM_ACCOUNT' => 'REVENUE', 'SLD_NORMAL' => 'K', 'TYPE' => 'G', 'GROUP' => '4', 'ACTIVE' => '1'],
        ]);
        self::insertRows($pdo, 'JE', [
            ['UJE' => 'J1', 'TANGGAL' => '2026-02-01', 'REF_NO' => 'JV-001', 'KETERANGAN' => 'Opening', 'MODUL' => 'GL', 'TOT_DR' => 5000000.0, 'TOT_CR' => 5000000.0],
            ['UJE' => 'J2', 'TANGGAL' => '2026-02-02', 'REF_NO' => 'JV-002', 'KETERANGAN' => 'Off by 1', 'MODUL' => 'GL', 'TOT_DR' => 100.0, 'TOT_CR' => 99.0],
            ['UJE' => 'J3', 'TANGGAL' => '1999-12-31', 'REF_NO' => 'JE-BADDATE-1', 'KETERANGAN' => 'Legacy date', 'MODUL' => 'GL', 'TOT_DR' => 10.0, 'TOT_CR' => 10.0],
        ]);
        self::insertRows($pdo, 'JE_D', [
            ['UJE' => 'J1', 'KD_ACCOUNT' => $account, 'URAIAN' => 'Deposit', 'JUMLAH' => 5000000.0, 'DK' => 'D', 'CURRENCY' => 'RP', 'EXRATE' => null, 'MODUL' => 'GL'],
            ['UJE' => 'J1', 'KD_ACCOUNT' => '4000', 'URAIAN' => 'Revenue', 'JUMLAH' => 5000000.0, 'DK' => 'K', 'CURRENCY' => 'RP', 'EXRATE' => null, 'MODUL' => 'GL'],
            ['UJE' => 'J2', 'KD_ACCOUNT' => $account, 'URAIAN' => 'Dr side', 'JUMLAH' => 100.0, 'DK' => 'D', 'CURRENCY' => 'USD', 'EXRATE' => 15000.0, 'MODUL' => 'GL'],
            ['UJE' => 'J2', 'KD_ACCOUNT' => '9999', 'URAIAN' => 'Cr side', 'JUMLAH' => 99.0, 'DK' => 'K', 'CURRENCY' => 'USD', 'EXRATE' => 15000.0, 'MODUL' => 'GL'],
            ['UJE' => 'J3', 'KD_ACCOUNT' => '9999', 'URAIAN' => 'Bad date entry', 'JUMLAH' => 10.0, 'DK' => 'X', 'CURRENCY' => 'RP', 'EXRATE' => null, 'MODUL' => 'GL'],
        ]);
    }

    private const CARGO_COLUMNS = 'UNIK SALES THN BLNO3 DATE REFSHITMEN AGENT CODE KD_CONSIG CONSIGNEE CONTAINERN DIMENSI GODOWN PORTOFLOAD CITY_DISCH PORTOFDISC KD_SHIPPER SHIPPER KD_NOTIFY NOTIFYPART SHIPPINGMA GW NW MEAST MEAST_SAT SAIDTOCONT KD_SATUAN PREPAID OPR PRINT PRINTDATE READO TYPETRAN ETDSIN ETADES ARRIVAL_TI';

    /** Insert associative rows; the first row's keys define the column order. */
    private static function insertRows(PDO $pdo, string $table, array $rows): void
    {
        if ($rows === []) {
            return;
        }
        $columns = array_keys($rows[0]);
        $sql = 'INSERT INTO "' . $table . '" (' .
            implode(', ', array_map(fn (string $c): string => '"' . $c . '"', $columns)) .
            ') VALUES (' . implode(', ', array_fill(0, count($columns), '?')) . ')';
        $stmt = $pdo->prepare($sql);
        foreach ($rows as $row) {
            $stmt->execute(array_values($row));
        }
    }

    /** CME.db: GL-only fixture for /set-db parity (Python `_seed_gl_only`). */
    private static function seedCme(string $path): void
    {
        if (file_exists($path)) {
            return;
        }
        $pdo = new PDO('sqlite:' . $path);
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);

        $schema = [
            'ACCOUNT' => ['KD_ACCOUNT', 'NM_ACCOUNT', 'SLD_NORMAL', 'TYPE', 'GROUP', 'ACTIVE'],
            'JE' => ['UJE', 'TANGGAL', 'REF_NO', 'KETERANGAN', 'MODUL', 'TOT_DR', 'TOT_CR'],
            'JE_D' => ['UJE', 'KD_ACCOUNT', 'URAIAN', 'JUMLAH', 'DK', 'CURRENCY', 'EXRATE'],
        ];
        foreach ($schema as $table => $columns) {
            $pdo->exec('CREATE TABLE IF NOT EXISTS "' . $table . '" (' .
                implode(', ', array_map(fn ($c) => '"' . $c . '" TEXT', $columns)) . ')');
        }
        $insert = function (string $table, array $row) use ($pdo): void {
            $sql = 'INSERT INTO "' . $table . '" (' .
                implode(', ', array_map(fn ($c) => '"' . $c . '"', array_keys($row))) . ') VALUES (' .
                implode(', ', array_fill(0, count($row), '?')) . ')';
            $pdo->prepare($sql)->execute(array_values($row));
        };
        $pdo->beginTransaction();
        $insert('ACCOUNT', ['KD_ACCOUNT' => '1101', 'NM_ACCOUNT' => 'CME CASH', 'SLD_NORMAL' => 'D', 'TYPE' => 'D', 'GROUP' => '1', 'ACTIVE' => '1']);
        $insert('JE', ['UJE' => 'K1', 'TANGGAL' => '2026-01-15', 'REF_NO' => 'CME-1', 'KETERANGAN' => 'CME opening', 'MODUL' => 'GL', 'TOT_DR' => '1000.0', 'TOT_CR' => '1000.0']);
        $insert('JE_D', ['UJE' => 'K1', 'KD_ACCOUNT' => '1101', 'URAIAN' => 'CME line', 'JUMLAH' => '1000.0', 'DK' => 'D', 'CURRENCY' => 'RP', 'EXRATE' => null]);
        $pdo->commit();
    }

    public static function fixtureDir(): string
    {
        return storage_path('app/parity/data');
    }
}
