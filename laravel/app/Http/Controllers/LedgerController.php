<?php

namespace App\Http\Controllers;

use App\Models\LedgerEntry;
use App\Support\CmtQueries;
use App\Support\CmtUser;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\ValidationException;
use Illuminate\View\View;

/**
 * GL pages and the ledger write path (Python main.py ledger_* + POST /ledger).
 * Data comes from the active company DB; nothing here is hardcoded sample data.
 */
class LedgerController extends Controller
{
    public function __construct(
        private CmtQueries $queries,
        private CmtUser $user,
    ) {
    }

    /** GET /ledger — chart of accounts (Python queries.get_accounts). */
    public function accounts(Request $request): View
    {
        $search = (string) $request->query('q', '');
        $sort = (string) $request->query('sort', 'code');
        $sortDir = (string) $request->query('dir', 'asc');
        $typeFilter = (string) $request->query('type', '');

        $result = $this->queries->getAccounts(
            page: max((int) $request->query('page', 1), 1),
            perPage: (int) config('cmt.ledger_per_page', 50),
            search: $search,
            sort: $sort,
            sortDir: $sortDir,
            typeFilter: $typeFilter,
            companyFilter: $this->user->customerCompany,
        );

        return view('ledger', [
            'accounts' => $result['rows'],
            'search' => $search,
            'sort' => $sort,
            'sortDir' => $sortDir,
            'typeFilter' => $typeFilter,
            'active_page' => 'ledger',
        ]);
    }

    /** GET /ledger/detail — journal entries for one account; unknown code -> /ledger. */
    public function detail(Request $request): View|RedirectResponse
    {
        $k = (string) $request->query('k', '');
        if ($k === '') {
            return redirect('/ledger', 303);
        }

        $detail = $this->queries->getAccountDetail(
            kdAccount: $k,
            dateFrom: (string) $request->query('from', ''),
            dateTo: (string) $request->query('to', ''),
            page: max((int) $request->query('page', 1), 1),
            perPage: (int) config('cmt.ledger_per_page', 50),
            sort: (string) $request->query('sort', 'date'),
            sortDir: (string) $request->query('dir', 'desc'),
        );

        if ($detail === null) {
            return redirect('/ledger', 303);
        }

        $account = (array) $detail['account'];

        return view('ledger_detail', [
            'k' => $account['KD_ACCOUNT'],
            'name' => $account['NM_ACCOUNT'],
            'normal' => $account['SLD_NORMAL'],
            'active' => $account['ACTIVE'],
            'account_type' => $account['TYPE'],
            'rows' => array_map(fn ($row) => [
                'date' => (string) $row->TANGGAL,
                'modul' => (string) ($row->MODUL ?? ''),
                'ref' => (string) ($row->REF_NO ?? ''),
                'description' => (string) ($row->URAIAN ?? ''),
                'amount' => (float) $row->JUMLAH,
                'rate' => (float) ($row->EXRATE ?? 0),
                'currency' => (string) ($row->CURRENCY ?? ''),
                'dk' => (string) ($row->DK ?? ''),
            ], $detail['rows']),
            'total_entries' => $detail['total'],
            'debit' => $detail['debit'],
            'credit' => $detail['credit'],
            'date_from' => (string) $request->query('from', ''),
            'date_to' => (string) $request->query('to', ''),
            'search' => (string) $request->query('q', ''),
            'sort' => (string) $request->query('sort', 'date'),
            'sort_dir' => (string) $request->query('dir', 'desc'),
            'page' => $detail['page'],
            'pages' => $detail['pages'],
            'active_page' => 'ledger',
        ]);
    }

    /**
     * POST /ledger — append one ledger line (management+).
     *
     * JSON callers get the stored row (201) or a 422 `errors` map; HTML form
     * posts redirect back with the error bag, like every other form here.
     */
    public function entriesStore(Request $request): JsonResponse|RedirectResponse
    {
        $data = $request->validate([
            'account_code' => ['required', 'string', 'max:32'],
            'transaction_date' => ['required', 'date_format:Y-m-d'],
            'debit' => ['nullable', 'numeric', 'min:0'],
            'credit' => ['nullable', 'numeric', 'min:0'],
            'reference' => ['nullable', 'string', 'max:64'],
        ]);

        $debit = (float) ($data['debit'] ?? 0);
        $credit = (float) ($data['credit'] ?? 0);

        if ($debit <= 0 && $credit <= 0) {
            $message = 'At least one of debit or credit must be greater than zero.';
            throw ValidationException::withMessages([
                'debit' => [$message],
                'credit' => [$message],
            ]);
        }

        $entry = LedgerEntry::create([
            'account_code' => $data['account_code'],
            'transaction_date' => $data['transaction_date'],
            'debit' => $debit,
            'credit' => $credit,
            'reference' => $data['reference'] ?? null,
        ]);

        if (! $request->expectsJson()) {
            return redirect('/ledger', 303);
        }

        return response()->json([
            'id' => $entry->id,
            'account_code' => $entry->account_code,
            'debit' => $entry->debit,
            'credit' => $entry->credit,
            'reference' => $entry->reference,
            'transaction_date' => $entry->transaction_date->format('Y-m-d'),
        ], 201);
    }

    /** GET /ledger/entries — recent entries (management+). */
    public function entriesIndex(): JsonResponse
    {
        return response()->json(
            LedgerEntry::query()->orderByDesc('transaction_date')->limit(100)->get()
        );
    }

    /** GET /ledger/{id} — one entry (management+). */
    public function entriesShow(string $id): JsonResponse
    {
        return response()->json(LedgerEntry::query()->findOrFail((int) $id));
    }
}
