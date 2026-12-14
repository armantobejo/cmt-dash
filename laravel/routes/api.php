<?php

use App\Support\CmtAuth;
use App\Support\CmtQueries;
use App\Support\CmtUser;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::middleware('web')->group(function () {
    Route::get('/health', fn () => response()->json(['status' => 'ok']));

    /** Resolve authenticated user from cmt_session cookie, or null. */
    $resolveUser = static function (Request $request): ?CmtUser {
        $token = $request->cookie('cmt_session');
        return is_string($token) && $token !== ''
            ? app(CmtAuth::class)->userForToken($token)
            : null;
    };

    /** API login gate: 401 JSON when anonymous. */
    $requireLogin = static function (?CmtUser $user) {
        return $user === null
            ? response()->json(['detail' => 'Unauthorized'], 401)
            : null;
    };

    /** API role gate: 401 if anonymous, 403 if role below required level. */
    $requireRole = static function (?CmtUser $user, string $role) use ($requireLogin) {
        if (($deny = $requireLogin($user)) !== null) {
            return $deny;
        }
        $need = CmtAuth::ROLE_LEVEL[$role] ?? 0;
        $have = CmtAuth::ROLE_LEVEL[$user->role] ?? 0;
        return $have >= $need
            ? null
            : response()->json(['detail' => 'Forbidden'], 403);
    };

    /** Customer-scoped company filter; non-customers see all (dashboard parity). */
    $companyOf = static fn (CmtUser $user): string => $user->role === 'customer' ? $user->customerCompany : '';

    Route::get('/summary', function (Request $request) use ($resolveUser, $requireLogin, $companyOf) {
        $user = $resolveUser($request);
        if (($deny = $requireLogin($user)) !== null) {
            return $deny;
        }

        $queries = app(CmtQueries::class);
        $company = $companyOf($user);
        $summary = $queries->getSummary($company);
        $rows = array_map(static fn ($row) => (array) $row, $queries->getRecentShipments(3, $company));

        return response()->json($summary + ['recent_shipments' => $rows], 200, [], JSON_PRESERVE_ZERO_FRACTION);
    });

    Route::get('/reports/aging/ar', function (Request $request) use ($resolveUser, $requireLogin, $companyOf) {
        $user = $resolveUser($request);
        if (($deny = $requireLogin($user)) !== null) {
            return $deny;
        }
        return response()->json(app(CmtQueries::class)->getAgingAr(
            $companyOf($user),
            (string) $request->query('as_of', 'today'),
        ), 200, [], JSON_PRESERVE_ZERO_FRACTION);
    });

    Route::get('/reports/aging/ap', function (Request $request) use ($resolveUser, $requireLogin, $companyOf) {
        $user = $resolveUser($request);
        if (($deny = $requireLogin($user)) !== null) {
            return $deny;
        }
        return response()->json(app(CmtQueries::class)->getAgingAp(
            $companyOf($user),
            (string) $request->query('as_of', 'today'),
        ), 200, [], JSON_PRESERVE_ZERO_FRACTION);
    });

    Route::get('/reports/ar-receipt', function (Request $request) use ($resolveUser, $requireRole, $companyOf) {
        $user = $resolveUser($request);
        if (($deny = $requireRole($user, 'staff')) !== null) {
            return $deny;
        }
        return response()->json(app(CmtQueries::class)->getArReceipts(
            (int) $request->query('page', 1),
            (int) $request->query('per_page', 50),
            (string) $request->query('q', ''),
            (string) $request->query('sort', 'date'),
            (string) $request->query('dir', 'desc'),
            $companyOf($user),
        ), 200, [], JSON_PRESERVE_ZERO_FRACTION);
    });

    Route::get('/reports/ap-payment', function (Request $request) use ($resolveUser, $requireRole, $companyOf) {
        $user = $resolveUser($request);
        if (($deny = $requireRole($user, 'staff')) !== null) {
            return $deny;
        }
        return response()->json(app(CmtQueries::class)->getApPayments(
            (int) $request->query('page', 1),
            (int) $request->query('per_page', 50),
            (string) $request->query('q', ''),
            (string) $request->query('sort', 'date'),
            (string) $request->query('dir', 'desc'),
            $companyOf($user),
        ), 200, [], JSON_PRESERVE_ZERO_FRACTION);
    });

    Route::get('/reports/performance', function (Request $request) use ($resolveUser, $requireLogin, $companyOf) {
        $user = $resolveUser($request);
        if (($deny = $requireLogin($user)) !== null) {
            return $deny;
        }
        $by = (string) $request->query('by', 'shipper');
        $queries = app(CmtQueries::class);
        $method = match ($by) {
            'agent' => 'getPerformanceByAgent',
            'consignee' => 'getPerformanceByConsigneeImport',
            'shipping_lines', 'shippingline' => 'getPerformanceByShippingLines',
            default => 'getPerformanceByShipper',
        };
        $result = $queries->{$method}(
            (int) $request->query('page', 1),
            (int) $request->query('per_page', 50),
            (string) $request->query('q', ''),
            (string) $request->query('sort', 'date'),
            (string) $request->query('dir', 'desc'),
            $companyOf($user),
        );
        return response()->json($result, 200, [], JSON_PRESERVE_ZERO_FRACTION);
    });

    Route::get('/reports/gross-profit', function (Request $request) use ($resolveUser, $requireLogin, $companyOf) {
        $user = $resolveUser($request);
        if (($deny = $requireLogin($user)) !== null) {
            return $deny;
        }
        return response()->json(app(CmtQueries::class)->getGrossProfitReport(
            $companyOf($user),
            (string) $request->query('as_of', 'all'),
        ), 200, [], JSON_PRESERVE_ZERO_FRACTION);
    });

    Route::get('/reports/statement-of-account', function (Request $request) use ($resolveUser, $requireLogin, $companyOf) {
        $user = $resolveUser($request);
        if (($deny = $requireLogin($user)) !== null) {
            return $deny;
        }
        return response()->json(app(CmtQueries::class)->getStatementOfAccount(
            $companyOf($user),
            (string) $request->query('account', ''),
            (string) $request->query('as_of', ''),
        ), 200, [], JSON_PRESERVE_ZERO_FRACTION);
    });

    Route::get('/reports/rate-by-destination', function (Request $request) use ($resolveUser, $requireLogin, $companyOf) {
        $user = $resolveUser($request);
        if (($deny = $requireLogin($user)) !== null) {
            return $deny;
        }
        return response()->json(app(CmtQueries::class)->getRateByDestination(
            $companyOf($user),
            (int) $request->query('per_page', 50),
            (string) $request->query('q', ''),
            (string) $request->query('sort', 'rate'),
            (string) $request->query('dir', 'desc'),
            (string) $request->query('as_of', 'all'),
        ), 200, [], JSON_PRESERVE_ZERO_FRACTION);
    });

    Route::get('/sync-status', function (Request $request) {
        return response()->json(['stale' => false]);
    });
});
