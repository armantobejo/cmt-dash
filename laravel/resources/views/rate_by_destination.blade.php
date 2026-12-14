{{-- Baseline F-22 parity surface: static loading placeholder (rows = Loading…). --}}
@extends('layouts.cmt')

@section('content')
<h3>{{ $t('Rate by Destination') }}</h3>
<p class="text-muted-custom">{{ $t('Agent rates per destination from quotation register') }}</p>
<div class="row g-2 mb-3">
    <div class="col">{{ $t('Search') }}</div>
    <div class="col-auto">{{ $t('Apply') }}</div>
</div>
<table class="table table-sm">
    <thead><tr>
        <th>{{ $t('Agent Code') }}</th>
        <th>{{ $t('Agent Name') }}</th>
        <th>{{ $t('City Code') }}</th>
        <th>{{ $t('City Name') }}</th>
        <th>{{ $t('LCL (m³)') }}</th>
        <th>{{ $t('MIN') }}</th>
        <th>{{ $t('D20') }}</th>
        <th>{{ $t('D40') }}</th>
        <th>{{ $t('D40HQ') }}</th>
        <th>{{ $t('D45') }}</th>
    </tr></thead>
    <tbody><tr><td colspan="10">{{ $t('Loading…') }}</td></tr></tbody>
</table>
<div class="text-muted-custom">{{ $t('Rate unit: per container (LCL = per m³, MIN/D20/D40/D40HQ/D45 = per container)') }}</div>
<div>{{ $t('Previous') }}</div>
<div>{{ $t('Next') }}</div>
@endsection
