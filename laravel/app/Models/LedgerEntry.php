<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

/**
 * General-ledger line written by POST /ledger.
 *
 * Lives on the default connection (sqlite `database/database.sqlite`) — it is
 * an application table, not one of the 19 FoxPro tables the per-company
 * connections expose.
 */
class LedgerEntry extends Model
{
    protected $table = 'gl_ledger_entries';

    protected $fillable = [
        'account_code',
        'debit',
        'credit',
        'reference',
        'transaction_date',
    ];

    protected function casts(): array
    {
        return [
            'debit' => 'decimal:2',
            'credit' => 'decimal:2',
            'transaction_date' => 'date',
        ];
    }
}
