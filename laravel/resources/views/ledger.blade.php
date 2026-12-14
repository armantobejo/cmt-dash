{{-- Port of general_ledger.html — chart of accounts with sortable headers.
     Sort/sort_dir defaults supplied by LedgerController (code/asc). --}}
@extends('layouts.cmt')

@section('content')
<div class="row mb-3 align-items-center">
    <div class="col">
        <h3 class="mb-0">{{ $t('Chart of Accounts') }}</h3>
        <span class="text-body-secondary small">{{ count($accounts) }} {{ $t('accounts') }}</span>
    </div>
</div>

<div class="card">
    <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">
        <span>{{ $t('Accounts') }}</span>
        <form method="get" action="/ledger" class="d-flex gap-2 m-0">
            <select name="type" class="form-select form-select-sm" style="width:auto" onchange="this.form.submit()">
                <option value="" @if($typeFilter === '') selected @endif>{{ $t('All Types') }}</option>
                <option value="detail" @if($typeFilter === 'detail') selected @endif>{{ $t('Detail') }}</option>
                <option value="group" @if($typeFilter === 'group') selected @endif>{{ $t('Group') }}</option>
            </select>
            <input type="hidden" name="sort" value="{{ $sort }}">
            <input type="hidden" name="dir" value="{{ $sortDir }}">
            <div class="input-group input-group-sm" style="max-width:260px">
                <input type="text" name="q" class="form-control" placeholder="{{ $t('Search code or name') }}…" value="{{ $search }}">
                <button class="btn btn-outline-secondary" type="submit"><i class="bi bi-search"></i></button>
            </div>
        </form>
    </div>
    <div class="table-responsive">
        <table class="table table-hover mb-0">
            <thead>
                <tr>
                    @foreach([['code', $t('Code')], ['name', $t('Name')], ['type', $t('Type')], ['balance', $t('Normal Bal')]] as [$key, $label])
                        @php $nextDir = ($sort === $key && $sortDir === 'desc') ? 'asc' : 'desc'; @endphp
                        <th>
                            <a href="?q={{ urlencode($search) }}&sort={{ $key }}&dir={{ $nextDir }}@if($typeFilter)&type={{ $typeFilter }}@endif" class="text-decoration-none text-body">
                                {{ $label }}
                                @if($sort === $key)<i class="bi bi-chevron-{{ $sortDir === 'desc' ? 'down' : 'up' }} small"></i>@endif
                            </a>
                        </th>
                    @endforeach
                    <th class="text-center">{{ $t('Active') }}</th>
                </tr>
            </thead>
            <tbody>
                @foreach($accounts as $acct)
                @php $isGroup = ($acct['TYPE'] ?? '') === 'G'; $code = $acct['KD_ACCOUNT']; @endphp
                <tr style="cursor:pointer">
                    <td class="font-monospace"><a href="/ledger/detail?k={{ urlencode($code) }}" class="text-decoration-none">{{ $code }}</a></td>
                    <td>{{ ($acct['NM_ACCOUNT'] ?? '') ?: '-' }}</td>
                    <td><span class="badge {{ $isGroup ? 'bg-secondary-subtle text-secondary' : 'bg-info-subtle text-info' }}">{{ $t($isGroup ? 'Group' : 'Detail') }}</span></td>
                    <td>{{ ($acct['SLD_NORMAL'] ?? '') ?: '-' }}</td>
                    <td class="text-center"><span class="badge {{ ($acct['ACTIVE'] ?? '') === 'Y' ? 'bg-success-subtle text-success' : 'bg-danger-subtle text-danger' }}">{{ $t(($acct['ACTIVE'] ?? '') === 'Y' ? 'Active' : 'Inactive') }}</span></td>
                </tr>
                @endforeach
                @if(count($accounts) === 0)
                <tr><td colspan="5" class="text-center text-body-secondary py-4">{{ $t('No accounts found.') }}</td></tr>
                @endif
            </tbody>
        </table>
    </div>
</div>
@endsection
