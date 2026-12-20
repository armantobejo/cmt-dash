{{-- F-24 A/R receipts (/admin/report/ar-receipt) and F-25 A/P payments
     (/admin/report/ap-payment) — one shared table surface, kind-driven labels. --}}
@extends('layouts.cmt')

@section('content')
@php
    $isReceipt = $kind === 'receipt';
    $title = $isReceipt ? $t('A/R Receipts') : $t('A/P Payments');
    $counterpartyLabel = $isReceipt ? $t('Customer') : $t('Vendor');
    $emptyHeading = $isReceipt ? $t('No receipts found.') : $t('No payments found.');
    $url = $isReceipt ? '/admin/report/ar-receipt' : '/admin/report/ap-payment';
@endphp

<div class="row mb-3 align-items-center">
    <div class="col">
        <h3 class="mb-0">{{ $title }}</h3>
        <span class="text-body-secondary small">{{ $total }} {{ $t('results') }}</span>
    </div>
</div>

<div class="card">
    <div class="card-header px-3 py-2">
        <form method="get" action="{{ $url }}" class="d-flex gap-2">
            <div class="input-group input-group-sm" style="max-width:320px">
                <input type="text" name="q" class="form-control" placeholder="{{ $t('Search') }}…" value="{{ $search }}">
                <button class="btn btn-outline-secondary" type="submit"><i class="bi bi-search"></i></button>
            </div>
            <input type="hidden" name="sort" value="{{ $sort }}">
            <input type="hidden" name="dir" value="{{ $sort_dir }}">
        </form>
    </div>
    <div class="table-responsive">
        <table class="table table-hover mb-0">
            <thead>
                <tr>
                    <th>
                        <a href="{{ $url }}?q={{ $search }}&sort=date&dir={{ ($sort === 'date' && $sort_dir === 'desc') ? 'asc' : 'desc' }}" class="text-decoration-none text-body">
                            {{ $t('Date') }} @if($sort === 'date')<i class="bi bi-chevron-{{ $sort_dir === 'desc' ? 'down' : 'up' }} small"></i>@endif
                        </a>
                    </th>
                    <th>{{ $t('Row Type') }}</th>
                    <th>
                        <a href="{{ $url }}?q={{ $search }}&sort=customer&dir={{ ($sort === 'customer' && $sort_dir === 'desc') ? 'asc' : 'desc' }}" class="text-decoration-none text-body">
                            {{ $counterpartyLabel }} @if($sort === 'customer')<i class="bi bi-chevron-{{ $sort_dir === 'desc' ? 'down' : 'up' }} small"></i>@endif
                        </a>
                    </th>
                    <th>{{ $t('Agent') }}</th>
                    <th>{{ $t('Invoice No') }}</th>
                    <th>{{ $t('Reference No') }}</th>
                    <th class="text-end">
                        <a href="{{ $url }}?q={{ $search }}&sort=amount&dir={{ ($sort === 'amount' && $sort_dir === 'desc') ? 'asc' : 'desc' }}" class="text-decoration-none text-body">
                            {{ $t('Amount') }} @if($sort === 'amount')<i class="bi bi-chevron-{{ $sort_dir === 'desc' ? 'down' : 'up' }} small"></i>@endif
                        </a>
                    </th>
                    <th>
                        <a href="{{ $url }}?q={{ $search }}&sort=status&dir={{ ($sort === 'status' && $sort_dir === 'desc') ? 'asc' : 'desc' }}" class="text-decoration-none text-body">
                            {{ $t('Status') }} @if($sort === 'status')<i class="bi bi-chevron-{{ $sort_dir === 'desc' ? 'down' : 'up' }} small"></i>@endif
                        </a>
                    </th>
                    <th>{{ $t('Payment Method') }}</th>
                    <th>{{ $t('Notes') }}</th>
                </tr>
            </thead>
            <tbody>
                @forelse($rows as $row)
                <tr>
                    <td class="text-nowrap">{{ $row->date ?: '-' }}</td>
                    <td><span class="badge bg-secondary-subtle text-body">{{ $row->row_type_label ?: '-' }}</span></td>
                    <td>{{ ($row->customer ?? ($row->vendor ?? '')) ?: '-' }}</td>
                    <td>{{ $row->agent ?: '-' }}</td>
                    <td>{{ $row->invoice_no ?: '-' }}</td>
                    <td>{{ $row->reference_no ?: '-' }}</td>
                    <td class="text-end">{{ \App\Support\CmtMoney::format($row->amount ?? 0, ($row->currency ?? 'USD') === 'IDR' ? 'idr' : 'usd') ?: '-' }}</td>
                    <td><span class="badge {{ ($row->status ?? '') === 'settled' ? 'bg-success-subtle text-success' : 'bg-warning-subtle text-warning' }}">{{ $row->status_label ?: '-' }}</span></td>
                    <td><span class="badge bg-info-subtle text-info">{{ $row->payment_method ?: '-' }}</span></td>
                    <td>{{ $row->notes ?: '-' }}</td>
                </tr>
                @empty
                <tr><td colspan="10" class="text-center p-4 text-muted-custom">{{ $emptyHeading }}</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>

    @if($pages > 1)
    <div class="card-footer d-flex justify-content-between align-items-center py-2">
        <span class="small text-body-secondary">
            {{ $t('Page') }} {{ $page }} / {{ $pages }}
        </span>
        <nav>
            <ul class="pagination pagination-sm mb-0">
                @if($page > 1)
                <li class="page-item">
                    <a class="page-link" href="{{ $url }}?q={{ $search }}&sort={{ $sort }}&dir={{ $sort_dir }}&page={{ $page - 1 }}">&laquo;</a>
                </li>
                @endif
                @foreach($page_nums as $pn)
                <li class="page-item {{ $pn === $page ? 'active' : '' }}">
                    <a class="page-link" href="{{ $url }}?q={{ $search }}&sort={{ $sort }}&dir={{ $sort_dir }}&page={{ $pn }}">{{ $pn }}</a>
                </li>
                @endforeach
                @if($page < $pages)
                <li class="page-item">
                    <a class="page-link" href="{{ $url }}?q={{ $search }}&sort={{ $sort }}&dir={{ $sort_dir }}&page={{ $page + 1 }}">&raquo;</a>
                </li>
                @endif
            </ul>
        </nav>
    </div>
    @endif
</div>
@endsection
