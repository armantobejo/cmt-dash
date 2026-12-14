{{-- Port of shipment_detail.html — header, second-layer Manifest card,
     grouped line-item tables (Invoice / Operational Cost / DR-CN FCL+LCL)
     with source-table badges, and the empty state. --}}
@extends('layouts.cmt')

@section('content')
<div class="d-flex align-items-center justify-content-between mb-3">
    <div>
        <a href="/shipments" class="text-body-secondary text-decoration-none small"><i class="bi bi-arrow-left me-1"></i>{{ $t('Shipments') }}</a>
        <h3 class="mb-0 mt-1">{{ $ref }}</h3>
    </div>
    <div class="text-end">
        @if($detail['header']->KIND === 'I')
            <span class="badge badge-import">{{ $t('Import') }}</span>
        @elseif($detail['header']->KIND === 'E')
            <span class="badge badge-export">{{ $t('Export') }}</span>
        @elseif($detail['header']->KIND === 'D')
            <span class="badge badge-domestic">{{ $t('Domestic') }}</span>
        @else
            <span class="badge">{{ $detail['header']->KIND }}</span>
        @endif
    </div>
</div>

<div class="card mb-4">
    <div class="card-header d-flex justify-content-between align-items-center">
        <span class="fw-semibold">{{ $t('Manifest') }}</span>
        <span class="small text-body-secondary">{{ $t('Source table') }}: {{ $detail['manifest_source_table'] }}</span>
    </div>
    <div class="card-body">
        @if($detail['manifest_status'] === 'pending ingest')
        <p class="text-muted-custom mb-1">{{ $t('Status') }}: {{ $t('pending ingest') }}</p>
        <p class="small text-body-secondary mb-0">{{ $t('Blocking dependency') }}: {{ $detail['manifest_dependency'] }}</p>
        @elseif($detail['manifest_status'] === 'no rows')
        <p class="text-muted-custom mb-0">{{ $t('No manifest rows for this shipment.') }}</p>
        @else
        <div class="table-responsive">
            <table class="table table-sm table-hover mb-0">
                <thead><tr>
                    <th>{{ $t('Number') }}</th><th>{{ $t('Date') }}</th><th>{{ $t('Vessel') }}</th>
                    <th>{{ $t('Container') }}</th><th>{{ $t('Shipping Line') }}</th><th>{{ $t('Agent') }}</th>
                    <th>{{ $t('ETD') }}</th><th>{{ $t('ETA') }}</th><th>{{ $t('Terms') }}</th><th>{{ $t('Note') }}</th>
                </tr></thead>
                <tbody>
                @foreach($detail['manifest'] as $m)
                    <tr>
                        <td>{{ $m->NOMOR ?: '-' }}</td><td>{{ $m->DATE ?: '-' }}</td>
                        <td>{{ $m->VESSEL ?: '-' }}</td><td>{{ $m->CONTAINERN ?: '-' }}</td>
                        <td>{{ $m->SHIPPINGLI ?: '-' }}</td><td>{{ $m->AGENT ?: '-' }}</td>
                        <td>{{ $m->ETD_1 ?: '-' }}</td><td>{{ $m->ETA_1 ?: '-' }}</td>
                        <td>{{ $m->TERMS ?: '-' }}</td><td>{{ $m->NOTE ?: '-' }}</td>
                    </tr>
                @endforeach
                </tbody>
            </table>
        </div>
        @endif
    </div>
</div>

<div class="card mb-4">
    <div class="card-header fw-semibold d-flex justify-content-between align-items-center">
        <span>{{ $t('Shipment Info') }}</span>
        @if($detail['header']->GP_RP !== null)
        <span class="fs-6 {{ $detail['header']->GP_RP >= 0 ? 'text-success' : 'text-danger' }}">
            {{ $t('Gross Profit') }}: Rp {{ number_format((float) $detail['header']->GP_RP, 0, '.', ',') }}
        </span>
        @endif
    </div>
    <div class="card-body">
        <div class="row g-3">
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Customer') }}</div>
                <div>{{ $detail['header']->CUSTOMER ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Consignee') }}</div>
                <div>{{ $detail['header']->CONSIGNEE_NAME ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Shipper') }}</div>
                <div>{{ $detail['header']->SHIPPER_NAME ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Date') }}</div>
                <div>{{ $detail['header']->DATE ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('BL No') }}</div>
                <div>{{ $detail['header']->BLNO3 ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('House BL') }}</div>
                <div>{{ $detail['header']->BL_NO ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Master BL') }}</div>
                <div>{{ $detail['header']->MBL_NO ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Container') }}</div>
                <div>{{ $detail['header']->CONTAINERN ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Said to Contain') }}</div>
                <div>{{ $detail['header']->SAIDTOCONT ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Port of Load') }}</div>
                <div>{{ $detail['header']->PORTOFLOAD ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Port of Discharge') }}</div>
                <div>{{ $detail['header']->PORTOFDISC ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('ETD') }}</div>
                <div>{{ $detail['header']->ETD ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('ETA') }}</div>
                <div>{{ $detail['header']->ETA ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('ATA') }}</div>
                <div>{{ $detail['header']->ATA ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Vessel') }}</div>
                <div>@if($detail['header']->VESSEL_NAME){{ $detail['header']->VESSEL_NAME }}@if($detail['header']->EXVOYAGE) ({{ $detail['header']->EXVOYAGE }})@endif@else-@endif</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Agent') }}</div>
                <div>{{ $detail['header']->AGENT_NAME ?: '-' }}</div>
            </div>
            <div class="col-md-4">
                <div class="small text-body-secondary">{{ $t('Shipping Line') }}</div>
                <div>{{ $detail['header']->SHIPPINGMA ?: '-' }}</div>
            </div>
            @if($detail['header']->DESCRIPTION)
            <div class="col-12">
                <div class="small text-body-secondary">{{ $t('Description') }}</div>
                <div>{{ $detail['header']->DESCRIPTION }}</div>
            </div>
            @endif
        </div>
    </div>
</div>

@if(count($detail['invoices']))
<div class="card mb-4">
    <div class="card-header fw-semibold d-flex justify-content-between align-items-center">
        <span>{{ $t('Invoice (line)') }}</span>
        <span class="small text-body-secondary">{{ $t('Source table') }}: <code>INVOICE_R</code></span>
    </div>
    <div class="card-body p-0">
        @foreach($detail['invoices'] as $inv)
        @php
            $invItems = $detail['inv_items'][$inv->NOINVOICE] ?? [];
            $invTotal = ($inv->GRAND_USD !== null && $inv->GRAND_USD != 0 && $inv->EXRATE)
                ? ($inv->GRAND_USD * $inv->EXRATE)
                : $inv->GRAND_RP;
        @endphp
        <div class="border-bottom last-border-0 px-3 py-2">
            <div class="d-flex justify-content-between align-items-center mb-1">
                <div class="fw-semibold">{{ $inv->NOINVOICE }}</div>
                <span class="small text-body-secondary">{{ $inv->DATEOFISSU ?? '' }}{{ $inv->SHIPPER_CODE ? ' · '.$inv->SHIPPER_CODE : '' }}</span>
                @if($invTotal !== null)<div class="text-end">{{ \App\Support\CmtPy::scalar($invTotal) }}</div>@endif
            </div>
            @if(count($invItems))
            <table class="table table-sm mb-0">
                <thead><tr>
                    <th>{{ $t('Cost Type') }}</th><th>{{ $t('Description') }}</th><th>{{ $t('Currency') }}</th>
                    <th class="text-end">{{ $t('Qty') }}</th><th class="text-end">{{ $t('Unit Price') }}</th>
                    <th class="text-end">{{ $t('Amount') }}</th>
                </tr></thead>
                <tbody>
                @foreach($invItems as $item)
                    <tr>
                        <td>{{ $item->JENISCOST ?: '-' }}</td>
                        <td>{{ $item->DESCRIPTIO ?: '-' }}</td>
                        <td>{{ $item->CURRENCY ?: '-' }}</td>
                        <td class="text-end">{{ \App\Support\CmtPy::scalar($item->QTY) }}</td>
                        <td class="text-end">{{ \App\Support\CmtMoney::format($item->SELLING, $item->CURRENCY !== 'RP' ? 'usd' : 'idr') }}</td>
                        <td class="text-end">{{ \App\Support\CmtMoney::format($item->JUMLAH, $item->CURRENCY !== 'RP' ? 'usd' : 'idr') }}</td>
                    </tr>
                @endforeach
                </tbody>
            </table>
            @else
            <p class="text-muted-custom p-3 mb-0">{{ $t('No lines.') }}</p>
            @endif
        </div>
        @endforeach
    </div>
</div>
@else
<div class="card mb-4">
    <div class="card-header fw-semibold d-flex justify-content-between align-items-center">
        <span>{{ $t('Invoice (line)') }}</span>
        <span class="small text-body-secondary">{{ $t('Source table') }}: <code>INVOICE_R</code></span>
    </div>
    <div class="card-body p-0"><p class="text-muted-custom p-3 mb-0">{{ $t('No lines.') }}</p></div>
</div>
@endif

@if(count($detail['opr_headers']))
<div class="card mb-4">
    <div class="card-header fw-semibold d-flex justify-content-between align-items-center">
        <span>{{ $t('Operational Cost (line)') }}</span>
        <span class="small text-body-secondary">{{ $t('Source table') }}: <code>OPRCOST_R</code></span>
    </div>
    <div class="card-body p-0">
        @foreach($detail['opr_headers'] as $opr)
        @php
            $oprItems = $detail['opr_items'][$opr->UOPRCOST] ?? [];
            $oprTotal = ($opr->GRAND_USD !== null && $opr->GRAND_USD != 0 && $opr->EXRATE)
                ? ($opr->GRAND_USD * $opr->EXRATE)
                : $opr->GRAND_RP;
        @endphp
        <div class="border-bottom last-border-0 px-3 py-2">
            <div class="d-flex justify-content-between align-items-center mb-1">
                <div class="fw-semibold">{{ $opr->NOMOR ?: $opr->UOPRCOST }}</div>
                <span class="small text-body-secondary ms-2">{{ $opr->TANGGAL ?? '' }}</span>
                @if($oprTotal !== null)<div class="text-end">{{ \App\Support\CmtPy::scalar($oprTotal) }}</div>@endif
            </div>
            @if(count($oprItems))
            <table class="table table-sm mb-0">
                <thead><tr>
                    <th>{{ $t('Cost Type') }}</th><th>{{ $t('Description') }}</th><th>{{ $t('Currency') }}</th>
                    <th class="text-end">{{ $t('Qty') }}</th><th class="text-end">{{ $t('Rate') }}</th>
                    <th class="text-end">{{ $t('Amount') }}</th><th>{{ $t('Invoice No') }}</th>
                </tr></thead>
                <tbody>
                @foreach($oprItems as $item)
                    <tr>
                        <td>{{ $item->JENISCOST ?: '-' }}</td>
                        <td>{{ $item->DESCRIPTIO ?: '-' }}</td>
                        <td>{{ $item->CURRENCY ?: '-' }}</td>
                        <td class="text-end">{{ \App\Support\CmtPy::scalar($item->QTY) }}</td>
                        <td class="text-end">{{ \App\Support\CmtMoney::format($item->TSRATE, $item->CURRENCY !== 'RP' ? 'usd' : 'idr') }}</td>
                        <td class="text-end">{{ \App\Support\CmtMoney::format($item->JUMLAH, $item->CURRENCY !== 'RP' ? 'usd' : 'idr') }}</td>
                        <td>{{ $item->INVOICE_NO ?: '-' }}</td>
                    </tr>
                @endforeach
                </tbody>
            </table>
            @else
            <p class="text-muted-custom p-3 mb-0">{{ $t('No lines.') }}</p>
            @endif
        </div>
        @endforeach
    </div>
</div>
@else
<div class="card mb-4">
    <div class="card-header fw-semibold d-flex justify-content-between align-items-center">
        <span>{{ $t('Operational Cost (line)') }}</span>
        <span class="small text-body-secondary">{{ $t('Source table') }}: <code>OPRCOST_R</code></span>
    </div>
    <div class="card-body p-0"><p class="text-muted-custom p-3 mb-0">{{ $t('No lines.') }}</p></div>
</div>
@endif

<div class="card mb-4">
    <div class="card-header fw-semibold d-flex justify-content-between align-items-center">
        <span>{{ $t('DR/CN FCL (line)') }}</span>
        <span class="small text-body-secondary">{{ $t('Source table') }}: <code>DRCRFULL_R</code></span>
    </div>
    <div class="card-body p-0"><p class="text-muted-custom p-3 mb-0">{{ $t('No lines.') }}</p></div>
</div>

<div class="card mb-4">
    <div class="card-header fw-semibold d-flex justify-content-between align-items-center">
        <span>{{ $t('DR/CN LCL (line)') }}</span>
        <span class="small text-body-secondary">{{ $t('Source table') }}: <code>DRCRFULL_R</code></span>
    </div>
    <div class="card-body p-0"><p class="text-muted-custom p-3 mb-0">{{ $t('No lines.') }}</p></div>
</div>

@if(!count($detail['opr_headers']) && !count($detail['invoices']) && !count($detail['debit_notes']) && !count($detail['credit_notes']))
<div class="card mb-4">
    <div class="card-body text-center p-4 text-muted-custom">
        {{ $t('No detail data available.') }}
    </div>
</div>
@endif
@endsection
