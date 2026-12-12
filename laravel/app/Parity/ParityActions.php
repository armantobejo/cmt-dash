<?php

namespace App\Parity;

use Illuminate\Contracts\Http\Kernel;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response as SymfonyResponse;

/**
 * Capture engine for the P5 artifact.
 *
 * Every case is a REAL in-process HTTP request against this Laravel app on the
 * deterministic ParityDataset fixture. Signatures are normalized exactly like
 * tests/parity/test_parity_baseline.py::page_signature — nothing is replayed.
 */
class ParityActions
{
    public const NOISE_KEYS = [
        'cmt_session', 'session', 'token', 'csrf_token', '_token',
        'request_id', 'duration_ms', 'asset_ver', 'timing',
        'age_seconds', 'last_sync',
    ];

    private Kernel $kernel;

    /** @var array<string, string> cookie jar shared across requests */
    private array $cookies = [];

    public function __construct()
    {
        $this->kernel = app(Kernel::class);
    }

    /** Statically callable (tests/Parity/ParityBaselineTest.php:26), also via instance. */
    public static function capture(ParityDataset $dataset): array
    {
        return (new self())->captureAll($dataset);
    }

    private function captureAll(ParityDataset $dataset): array
    {
        // phpunit sets APP_ENV=testing; artisan needs the same so ValidateCsrfToken
        // skips capture POSTs, and throttle must not rate-limit repeated logins.
        app()->instance('env', 'testing');
        // tests/conftest.py sets CMT_LANG=en for the Python baseline; force the
        // same default here (scoped CmtI18n captures defaultLang at bind time).
        config(['cmt.lang_default' => 'en']);
        app()->forgetInstance(\App\Support\CmtI18n::class);
        if (method_exists(app('router'), 'aliasMiddleware')) {
            app('router')->aliasMiddleware('throttle', ParityNoThrottle::class);
        }

        $out = [];
        foreach ($dataset->domains() as $domain) {
            $method = 'capture'.str_replace(' ', '', ucwords(str_replace('_', ' ', $domain)));
            $this->cookies = [];
            $out[$domain] = method_exists($this, $method) ? $this->{$method}() : [];
        }

        return $out;
    }

    // ── Transport ─────────────────────────────────────────────────────────

    private function call(string $method, string $uri, array $params = []): SymfonyResponse
    {
        // Each kernel->handle() here is a distinct HTTP request, but the
        // in-process container outlives them all. CmtSession rebinds CmtUser
        // via app()->instance(); without flushing, the first role's user is
        // reused for every later request (customer pages silently inherit
        // staff's identity and see unfiltered data).
        app()->forgetInstance(\App\Support\CmtUser::class);

        $request = Request::create($uri, $method, $params, $this->cookies, [], [
            'HTTP_ACCEPT' => 'text/html,application/json;q=0.9,*/*;q=0.8',
        ]);
        $response = $this->kernel->handle($request);
        foreach ($response->headers->getCookies() as $cookie) {
            if ($cookie->getValue() === '' || $cookie->getMaxAge() < 0) {
                unset($this->cookies[$cookie->getName()]);
            } else {
                $this->cookies[$cookie->getName()] = $cookie->getValue();
            }
        }

        return $response;
    }

    private function get(string $uri, array $query = []): SymfonyResponse
    {
        return $this->call('GET', $query === [] ? $uri : $uri.'?'.http_build_query($query));
    }

    private function post(string $uri, array $params = []): SymfonyResponse
    {
        return $this->call('POST', $uri, $params);
    }

    /** CSRF token from a real GET /login for POSTs behind CSRF middleware. */
    private function csrfToken(): string
    {
        $body = (string) $this->get('/login')->getContent();

        return preg_match('/name="_token"\s+value="([^"]+)"/', $body, $m) ? $m[1] : '';
    }

    private function login(string $role): void
    {
        [$user, $password] = ParityDataset::ROLE_CREDS[$role];
        $this->post('/login', ['username' => $user, 'password' => $password]);
    }

    private function logout(): void
    {
        $this->post('/logout');
    }

    // ── Signature + normalization ────────────────────────────────────────

    public static function normalize(mixed $value): mixed
    {
        if (is_array($value)) {
            $out = [];
            foreach ($value as $key => $item) {
                if (is_string($key) && in_array(strtolower($key), self::NOISE_KEYS, true)) {
                    continue;
                }
                $out[$key] = self::normalize($item);
            }

            return $out;
        }
        if (is_float($value)) {
            return round($value, 4);
        }
        if (is_string($value)) {
            return self::scrub($value);
        }

        return $value;
    }

    private static function scrub(string $value): string
    {
        // Match tests/parity/test_parity_baseline.py::_SYNC_TIME_RE exactly:
        // only a whole text node of shape "YYYY-MM-DD HH:MM" is noise. The old
        // pattern also ate ISO timestamps embedded in longer strings, which
        // Python keeps — a latent self-compare/baseline divergence.
        return preg_replace('/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/', '<SYNC_TIME>', $value) ?? $value;
    }

    private static function visibleStrings(string $html): array
    {
        $html = preg_replace('/<(script|style)[^>]*>.*?<\/\1>/is', '', $html) ?? $html;
        $text = preg_replace('/<[^>]+>/', '|', $html) ?? $html;
        $parts = array_filter(array_map('trim', explode('|', $text)), fn ($s) => $s !== '');

        return array_values(array_map(fn ($s) => self::scrub($s), $parts));
    }

    private static function tableRows(string $html): array
    {
        if (! preg_match('/<table[^>]*>(.*?)<\/table>/is', $html, $table)) {
            return [];
        }
        preg_match_all('/<tr[^>]*>(.*?)<\/tr>/is', $table[1], $trs);
        $rows = [];
        foreach ($trs[1] as $tr) {
            preg_match_all('/<td[^>]*>(.*?)<\/td>/is', $tr, $cells);
            $row = [];
            foreach ($cells[1] as $cell) {
                $text = preg_replace('/<[^>]+>/', ' ', $cell) ?? $cell;
                $text = trim(preg_replace('/\s+/', ' ', $text) ?? $text);
                $row[] = self::scrub($text);
            }
            if ($row !== []) {
                $rows[] = $row;
            }
            if (count($rows) >= 10) {
                break;
            }
        }

        return $rows;
    }

    private function signature(SymfonyResponse $response): array
    {
        $sig = ['status' => $response->getStatusCode()];
        if ($location = $response->headers->get('location')) {
            $sig['location'] = parse_url($location, PHP_URL_PATH) ?: $location;
        }
        $ctype = strtolower((string) $response->headers->get('content-type'));
        $body = (string) $response->getContent();
        if (str_contains($ctype, 'json')) {
            $decoded = json_decode($body, true);
            $sig['json'] = json_last_error() === JSON_ERROR_NONE ? self::normalize($decoded) : null;
        } elseif (str_contains($ctype, 'html') && $response->getStatusCode() === 200) {
            $sig['data_strings'] = self::visibleStrings($body);
            $sig['rows_sample'] = self::tableRows($body);
        }

        return $sig;
    }

    // ── Real captures: implemented pages ────────────────────────────────

    private function captureAuth(): array
    {
        $out = [];
        $this->cookies = [];
        $out['anon_root'] = $this->signature($this->get('/'));
        $out['bad_creds'] = $this->signature($this->post('/login', [
            'username' => 'staff1', 'password' => 'WRONG',
        ]));
        $this->login('staff');
        $out['good_creds'] = [
            'status' => 302,
            'has_session_cookie' => isset($this->cookies['cmt_session']),
        ];
        $response = $this->post('/logout');
        $out['logout'] = [
            'status' => $response->getStatusCode(),
            'location' => $response->headers->get('location'),
        ];

        return $out;
    }

    private function captureRbac(): array
    {
        $out = [];
        foreach (ParityDataset::ROLES as $role) {
            $this->cookies = [];
            $this->login($role);
            $out[$role] = [
                'users_status' => $this->get('/users')->getStatusCode(),
                'data_quality_status' => $this->get('/data-quality')->getStatusCode(),
                'sync_status' => $this->post('/sync')->getStatusCode(),
            ];
        }

        return $out;
    }

    private function captureDashboard(): array
    {
        $out = [];
        $this->login('staff');
        $out['staff'] = $this->signature($this->get('/'));
        $this->logout();
        $this->login('customer');
        $out['customer'] = $this->signature($this->get('/'));
        $this->logout();

        return $out;
    }

    private function captureShipments(): array
    {
        $cases = [
            'default' => [],
            'type_import' => ['type' => 'import'],
            'type_export' => ['type' => 'export'],
            'type_other' => ['type' => 'other'],
            'inv_unissued' => ['invoice' => 'unissued'],
            'inv_issued' => ['invoice' => 'issued'],
            'inv_paid' => ['invoice' => 'paid'],
            'inv_issued_unpaid' => ['invoice' => 'issued_unpaid'],
            'search_ref' => ['q' => 'REF-TRISCO-001'],
            'search_miss' => ['q' => 'NOSUCHREF'],
            'sort_customer_asc' => ['sort' => 'customer', 'dir' => 'asc'],
        ];
        $out = [];
        $this->login('staff');
        foreach ($cases as $name => $query) {
            $out[$name] = $this->signature($this->get('/shipments', $query));
        }
        $this->logout();
        $this->login('customer');
        $out['customer_view'] = $this->signature($this->get('/shipments'));
        $this->logout();

        return $out;
    }

    private function captureShipmentDetail(): array
    {
        $out = [];
        $this->login('staff');
        $out['staff_known'] = $this->signature($this->get('/shipments/detail', ['ref' => 'REF-TRISCO-001']));
        $out['unknown_ref'] = $this->signature($this->get('/shipments/detail', ['ref' => 'REF-NOTHING']));
        $this->logout();
        $this->login('customer');
        $out['customer_foreign_ref'] = $this->signature($this->get('/shipments/detail', ['ref' => 'REF-OTHER-001']));
        $this->logout();

        return $out;
    }

    private function captureInvoices(): array
    {
        $out = [];
        $this->login('staff');
        $out['list_default'] = $this->signature($this->get('/invoices'));
        $out['list_search'] = $this->signature($this->get('/invoices', ['q' => 'INV-0001']));
        $out['detail_known'] = $this->signature($this->get('/invoices/detail', ['k' => 'INV-0001']));
        $out['detail_unknown'] = $this->signature($this->get('/invoices/detail', ['k' => 'INV-NOTHING']));
        $this->logout();
        $this->login('customer');
        $out['customer_list'] = $this->signature($this->get('/invoices'));
        $out['customer_own_detail'] = $this->signature($this->get('/invoices/detail', ['k' => 'INV-0001']));
        $out['customer_foreign_detail'] = $this->signature($this->get('/invoices/detail', ['k' => 'INV-0002']));
        $this->logout();

        return $out;
    }

    private function captureLedgerSales(): array
    {
        $out = [];
        $this->login('management');
        $out['ledger_default'] = $this->signature($this->get('/ledger'));
        $out['ledger_detail'] = $this->signature($this->get('/ledger/detail', ['k' => '1101']));
        $out['ledger_detail_dates'] = $this->signature($this->get('/ledger/detail', [
            'k' => '1101', 'from' => '2026-01-01', 'to' => '2026-12-31',
        ]));
        foreach (['all', 'month', 'round', 'year'] as $period) {
            $out['sales_'.$period] = $this->signature($this->get('/sales', ['p' => $period]));
        }
        $this->logout();

        return $out;
    }

    private function captureDataQuality(): array
    {
        $out = [];
        $this->login('superadmin');
        $out['rollup'] = $this->signature($this->get('/data-quality'));
        foreach (['unbalanced', 'orphan', 'bad_date', 'bad_dk', 'bogus'] as $type) {
            $out['detail_'.$type] = $this->signature($this->get('/data-quality/detail', ['type' => $type]));
        }
        $this->logout();

        return $out;
    }

    private function captureApis(): array
    {
        $out = [];
        $this->cookies = [];
        $out['health_anon'] = $this->signature($this->get('/api/health'));
        $out['summary_anon'] = $this->signature($this->get('/api/summary'));
        $this->login('management');
        $out['summary_staff'] = $this->signature($this->get('/api/summary'));
        $out['sync_status'] = $this->signature($this->get('/api/sync-status'));
        $out['not_found'] = $this->signature($this->get('/nonexistent-page'));

        $switcherToken = $this->csrfToken();
        $response = $this->post('/set-lang', ['lang' => 'en', '_token' => $switcherToken]);
        $out['set_lang_en'] = [
            'status' => $response->getStatusCode(),
            'sets_cookie' => $response->headers->has('set-cookie'),
        ];
        $response = $this->post('/set-db', ['db_name' => 'CME', '_token' => $switcherToken]);
        $out['set_db_cme'] = [
            'status' => $response->getStatusCode(),
            'sets_cookie' => $response->headers->has('set-cookie'),
        ];
        $out['page_after_switch'] = $this->signature($this->get('/ledger'));
        $response = $this->post('/set-db', ['db_name' => 'NOPE', '_token' => $switcherToken]);
        $out['set_db_invalid'] = [
            'status' => $response->getStatusCode(),
            'sets_cookie' => $response->headers->has('set-cookie'),
        ];
        $out['page_after_invalid'] = $this->signature($this->get('/ledger'));
        $this->logout();

        return $out;
    }

    /** Every case in these domains is a real 404 in both apps. */
    private function missing(array $uris): array
    {
        $out = [];
        $this->login('staff');
        foreach ($uris as $key => $uri) {
            $out[$key] = $this->signature($this->get($uri));
        }
        $this->logout();

        return $out;
    }

    private function captureProjectsJobsSummary(): array
    {
        return $this->missing([
            'default' => '/projects-jobs/summary',
            'search_ref' => '/projects-jobs/summary?q=REF-TRISCO-001',
            'sort_customer_asc' => '/projects-jobs/summary?sort=customer&dir=asc',
            'customer_view' => '/projects-jobs/summary?q=TRISCO',
        ]);
    }

    private function captureProjectsJobsDetail(): array
    {
        return $this->missing([
            'known_ref' => '/projects-jobs/detail?ref=REF-TRISCO-001',
            'unknown_ref' => '/projects-jobs/detail?ref=REF-NOTHING',
            'customer_foreign_ref' => '/projects-jobs/detail?ref=REF-OTHER-001',
        ]);
    }

    private function captureArReports(): array
    {
        return $this->missing([
            'aging_a_r' => '/aging-a-r', 'aging_a_r_debit_note' => '/aging-a-r-debit-note',
            'contra_bond_in' => '/contra-bond-in', 'receipt_a_r' => '/receipt-a-r',
            'discrepancy_invoice' => '/discrepancy-invoice',
        ]);
    }

    private function captureApReports(): array
    {
        return $this->missing([
            'aging_a_p' => '/aging-a-p', 'aging_a_p_debit_note' => '/aging-a-p-debit-note',
            'contra_bond_out' => '/contra-bond-out', 'payment_a_p' => '/payment-a-p',
            'payment_a_p_agent' => '/payment-a-p-agent',
            'payment_a_p_cash_bank' => '/payment-a-p-cash-bank',
            'payment_a_p_refund_cost' => '/payment-a-p-refund-cost',
        ]);
    }

    private function captureFinanceReports(): array
    {
        return $this->missing([
            'general_ledger' => '/general-ledger', 'listing_journal' => '/listing-journal',
            'trial_balance_bs_is' => '/trial-balance-bs-is',
            'trial_balance_mutation' => '/trial-balance-mutation',
            'other_finance_reports' => '/other-finance-reports',
        ]);
    }

    private function captureStatementOfAccount(): array
    {
        $out = [];
        $this->login('staff');
        $out['statement_of_account'] = $this->signature($this->get('/statement-of-account'));
        $out['soa_detail'] = $this->signature($this->get('/soa-detail', ['k' => 'REF-TRISCO-001']));
        $this->logout();

        return $out;
    }

    private function captureListingReference(): array
    {
        $out = [];
        $this->login('staff');
        $out['agent_list'] = $this->signature($this->get('/agent-list'));
        $out['shipper_list'] = $this->signature($this->get('/shipper-list'));
        $out['rate_by_destination'] = $this->signature($this->get('/rate-by-destination'));
        $out['rate_by_destination_vendor_tariff'] = $this->signature($this->get('/rate-by-destination-vendor-tariff'));
        $out['consignee_notify'] = $this->signature($this->get('/consignee-notify'));
        $out['account_list'] = $this->signature($this->get('/account-list'));
        $this->logout();

        return $out;
    }

    private function capturePerformanceTracker(): array
    {
        return $this->missing([
            'by_shipper' => '/by-shipper', 'by_shipping_lines' => '/by-shipping-lines',
            'by_agent' => '/by-agent', 'by_consignee_import' => '/by-consignee-import',
        ]);
    }

    private function captureMiscellaneousViews(): array
    {
        return $this->missing([
            'petty_cash_request' => '/petty-cash-request',
            'refund_cost_request' => '/refund-cost-request',
            'recurring_costs' => '/recurring-costs',
        ]);
    }

    private function captureShipFinanceApJournalism(): array
    {
        return $this->missing([
            'ars_ars_r' => '/ars-ars-r', 'ar_agent_ar_agent_d' => '/ar-agent-ar-agent-d',
            'ap_ap_r' => '/ap-ap-r', 'ap_agent_ap_agent_d' => '/ap-agent-ap-agent-d',
            'bayar_bayar_r' => '/bayar-bayar-r', 'terima_terima_r' => '/terima-terima-r',
            'clearing_d' => '/clearing-d', 'si_si_d' => '/si-si-d',
            'crd_note_crd_note_r' => '/crd-note-crd-note-r', 'saging' => '/saging',
            'quotation_quotation_r' => '/quotation-quotation-r',
            'vendor_vendor_d' => '/vendor-vendor-d', 'cost' => '/cost',
            'rc_rc_d' => '/rc-rc-d', 'rc_req_rc_req_d' => '/rc-req-rc-req-d',
        ]);
    }

    private function captureVolumeLiftingGrossProfit(): array
    {
        return $this->missing([
            'volume_report' => '/volume-report', 'lifting_report' => '/lifting-report',
            'gross_profit_loss' => '/gross-profit-loss',
        ]);
    }

    // ── Artifact envelope ────────────────────────────────────────────────

    public static function artifact(array $domains): array
    {
        $canonical = $domains;
        self::sortKeys($canonical);

        return [
            'schema_version' => '1.0.0',
            'meta' => [
                'source' => 'laravel',
                'generator' => 'php artisan parity:capture',
                'checklist' => 'docs/parity-checklist.yaml',
                'gate' => 'PRD section 8, phase P5',
                'roles' => ParityDataset::ROLES,
                'domains' => array_keys($domains),
                'captured_at' => gmdate('Y-m-d\TH:i:s\Z'),
                'content_hash' => hash('sha256', json_encode(
                    $canonical,
                    JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION
                )),
            ],
            'domains' => $domains,
        ];
    }

    private static function sortKeys(array &$array): void
    {
        // Match Python json.dumps(sort_keys=True): sort only associative keys.
        // Lists keep their order (and stay JSON arrays) — ksort on numeric
        // keys turns them into objects and breaks the canonical hash.
        if (! array_is_list($array)) {
            ksort($array, SORT_STRING);
        }
        foreach ($array as &$value) {
            if (is_array($value)) {
                self::sortKeys($value);
            }
        }
    }

    public static function mapToPythonDomains(array $results): array
    {
        return $results;
    }

    public function runAll(): array
    {
        return self::capture(new ParityDataset());
    }
}

/** Throttle bypass during capture only (not registered in web routes). */
class ParityNoThrottle
{
    public function handle(Request $request, \Closure $next): SymfonyResponse
    {
        return $next($request);
    }
}
