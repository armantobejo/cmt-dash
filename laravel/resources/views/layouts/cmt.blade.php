{{-- Byte-exact port of base.html: CoreUI dark chrome, sync button for
     management+ only, DB dropdown when >1 DB, language dropdown, theme
     toggle, and the footer with the DB-mtime sync time. Text nodes must
     match the Jinja templates so the parity captures align. --}}
<!DOCTYPE html>
<html lang="{{ $_lang }}" data-coreui-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CMT Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/@coreui/coreui@5.1.2/dist/css/coreui.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
</head>
<body>
    <div class="sidebar sidebar-dark sidebar-narrow bg-dark border-end" id="sidebar">
        <div class="sidebar-header px-3 py-3 d-flex align-items-center">
            <i class="bi bi-box-seam fs-4 me-2 text-info"></i>
            <h6 class="m-0 fw-semibold">CMT Dash</h6>
        </div>
        <ul class="sidebar-nav">
            @if($user->authenticated)
                <li class="nav-item"><a href="/" class="nav-link {{ $active_page === 'home' ? 'active' : '' }}" title="{{ $t('Home Dashboard') }}"><i class="nav-icon bi bi-grid-1x2-fill"></i> <span>{{ $t('Home Dashboard') }}</span></a></li>
                <li class="nav-item"><a href="/sales" class="nav-link {{ $active_page === 'sales' ? 'active' : '' }}" title="{{ $t('Sales') }}"><i class="nav-icon bi bi-graph-up"></i> <span>{{ $t('Sales') }}</span></a></li>
                <li class="nav-item"><a href="/shipments" class="nav-link {{ $active_page === 'shipments' ? 'active' : '' }}" title="{{ $t('Shipments') }}"><i class="nav-icon bi bi-truck"></i> <span>{{ $t('Shipments') }}</span></a></li>
                <li class="nav-item"><a href="/projects-jobs" class="nav-link {{ $active_page === 'projects_jobs' ? 'active' : '' }}" title="{{ $t('Projects/Jobs') }}"><i class="nav-icon bi bi-folder2-open"></i> <span>{{ $t('Projects/Jobs') }}</span></a></li>
                <li class="nav-group {{ in_array($active_page, ['agents','shippers','consignees','accounts']) ? 'show' : '' }}">
                    <a class="nav-group-toggle" href="#"><i class="nav-icon bi bi-list-ul"></i><span>{{ $t('Reference Data') }}</span></a>
                    <ul class="nav-group-items collapse {{ in_array($active_page, ['agents','shippers','consignees','accounts']) ? 'show' : '' }}">
                        <li class="nav-item"><a href="/agents" class="nav-link {{ $active_page === 'agents' ? 'active' : '' }}" title="{{ $t('List Agent') }}"><i class="nav-icon bi bi-person-badge"></i> <span>{{ $t('List Agent') }}</span></a></li>
                        <li class="nav-item"><a href="/shippers" class="nav-link {{ $active_page === 'shippers' ? 'active' : '' }}" title="{{ $t('List Shipper/ Forwarder') }}"><i class="nav-icon bi bi-truck-front"></i> <span>{{ $t('List Shipper/ Forwarder') }}</span></a></li>
                        <li class="nav-item"><a href="/consignees" class="nav-link {{ $active_page === 'consignees' ? 'active' : '' }}" title="{{ $t('List Consignee/ Notify') }}"><i class="nav-icon bi bi-person-lines-fill"></i> <span>{{ $t('List Consignee/ Notify') }}</span></a></li>
                        <li class="nav-item"><a href="/accounts" class="nav-link {{ $active_page === 'accounts' ? 'active' : '' }}" title="{{ $t('List Account') }}"><i class="nav-icon bi bi-journal-text"></i> <span>{{ $t('List Account') }}</span></a></li>
                    </ul>
                </li>
                <li class="nav-group {{ in_array($active_page, ['invoices','ledger','ar_receipt','ap_payment','statement_of_account']) ? 'show' : '' }}">
                    <a class="nav-group-toggle" href="#"><i class="nav-icon bi bi-cash-stack"></i><span>{{ $t('Accounting & Finance') }}</span></a>
                    <ul class="nav-group-items collapse {{ in_array($active_page, ['invoices','ledger','ar_receipt','ap_payment','statement_of_account']) ? 'show' : '' }}">
                        <li class="nav-item"><a href="/aging/ar" class="nav-link {{ $active_page === 'ar_aging' ? 'active' : '' }}" title="{{ $t('A/R Aging') }}"><i class="nav-icon bi bi-clock-history"></i> <span>{{ $t('A/R Aging') }}</span></a></li>
                        <li class="nav-item"><a href="/aging/ap" class="nav-link {{ $active_page === 'ap_aging' ? 'active' : '' }}" title="{{ $t('A/P Aging') }}"><i class="nav-icon bi bi-clock-history"></i> <span>{{ $t('A/P Aging') }}</span></a></li>
                        <li class="nav-item"><a href="/ar-receipt" class="nav-link {{ $active_page === 'ar_receipt' ? 'active' : '' }}" title="{{ $t('A/R Receipt') }}"><i class="nav-icon bi bi-receipt"></i> <span>{{ $t('A/R Receipt') }}</span></a></li>
                        <li class="nav-item"><a href="/ap-payment" class="nav-link {{ $active_page === 'ap_payment' ? 'active' : '' }}" title="{{ $t('A/P Payment') }}"><i class="nav-icon bi bi-cash-stack"></i> <span>{{ $t('A/P Payment') }}</span></a></li>
                        <li class="nav-item"><a href="/statement-of-account" class="nav-link {{ $active_page === 'statement_of_account' ? 'active' : '' }}" title="{{ $t('Statement of Account') }}"><i class="nav-icon bi bi-file-earmark-text"></i> <span>{{ $t('Statement of Account') }}</span></a></li>
                        <li class="nav-item"><a href="/ledger" class="nav-link {{ $active_page === 'ledger' ? 'active' : '' }}" title="{{ $t('Ledger') }}"><i class="nav-icon bi bi-journal-bookmark"></i> <span>{{ $t('Ledger') }}</span></a></li>
                    </ul>
                </li>
                <li class="nav-group {{ in_array($active_page, ['performance','gross_profit','rate_by_destination']) ? 'show' : '' }}">
                    <a class="nav-group-toggle" href="#"><i class="nav-icon bi bi-bar-chart"></i><span>{{ $t('Reports') }}</span></a>
                    <ul class="nav-group-items collapse {{ in_array($active_page, ['performance','gross_profit','rate_by_destination']) ? 'show' : '' }}">
                        <li class="nav-item"><a href="/performance" class="nav-link {{ $active_page === 'performance' ? 'active' : '' }}" title="{{ $t('Performance Tracker') }}"><i class="nav-icon bi bi-graph-up-arrow"></i> <span>{{ $t('Performance Tracker') }}</span></a></li>
                        <li class="nav-item"><a href="/gross-profit" class="nav-link {{ $active_page === 'gross_profit' ? 'active' : '' }}" title="{{ $t('Gross Profit & Loss') }}"><i class="nav-icon bi bi-cash-stack"></i> <span>{{ $t('Gross Profit & Loss') }}</span></a></li>
                        <li class="nav-item"><a href="/rate-by-destination" class="nav-link {{ $active_page === 'rate_by_destination' ? 'active' : '' }}" title="{{ $t('Rate by Destination') }}"><i class="nav-icon bi bi-geo-alt"></i> <span>{{ $t('Rate by Destination') }}</span></a></li>
                    </ul>
                </li>
                @if(in_array($user->role, ['superadmin','admin']))
                <li class="nav-group {{ in_array($active_page, ['admin','users','data_quality']) ? 'show' : '' }}">
                    <a class="nav-group-toggle" href="#"><i class="nav-icon bi bi-gear"></i><span>{{ $t('Admin') }}</span></a>
                    <ul class="nav-group-items collapse {{ in_array($active_page, ['users','data_quality']) ? 'show' : '' }}">
                        <li class="nav-item"><a href="/users" class="nav-link {{ $active_page === 'users' ? 'active' : '' }}" title="{{ $t('Users') }}"><i class="nav-icon bi bi-people"></i> <span>{{ $t('Users') }}</span></a></li>
                        <li class="nav-item"><a href="/data-quality" class="nav-link {{ $active_page === 'data_quality' ? 'active' : '' }}" title="{{ $t('Data Quality') }}"><i class="nav-icon bi bi-clipboard-check"></i> <span>{{ $t('Data Quality') }}</span></a></li>
                    </ul>
                </li>
                @endif
            @endif
        </ul>
    </div>
    <div class="wrapper" id="main-content">
        <header class="header header-sticky mb-3 border-bottom">
            <div class="container-fluid px-3 px-md-4">
                <div class="header-content d-flex align-items-center justify-content-between py-2">
                    <div class="d-flex align-items-center gap-2">
                        <button class="header-toggler" id="sidebar-toggle" type="button" aria-label="Toggle navigation">
                            <i class="bi bi-list fs-5"></i>
                        </button>
                        @if($user->authenticated && in_array($user->role, ['superadmin','admin','management']))
                        <form method="post" action="/sync" class="m-0">
                            @csrf
                            <button id="sync-btn" type="submit" class="btn btn-sm btn-outline-secondary">
                                <i class="bi bi-arrow-repeat me-1"></i><span id="sync-btn-label">{{ $t('Sync') }}</span>
                            </button>
                        </form>
                        <div id="sync-result" class="small ms-2"
                             data-progress="{{ $t('Syncing') }}"
                             data-ok="{{ $t('Sync OK') }}"
                             data-denied="{{ $t('Access denied') }}"
                             data-fail="{{ $t('Failed') }}"
                             data-unknown="{{ $t('unknown') }}">
                        </div>
                        @endif
                    </div>
                    <div class="d-flex align-items-center gap-2">
                        @if($user->authenticated)
                            <span class="small text-body-secondary">{{ $user->displayName }}</span>
                            <form method="post" action="/logout" class="m-0">
                                @csrf
                                <button type="submit" class="btn btn-sm btn-outline-secondary" title="{{ $t('Logout') }}">
                                    <i class="bi bi-box-arrow-right" aria-label="Logout"></i>
                                </button>
                           </form>
                        @else
                            <a href="/login" class="btn btn-sm btn-primary">{{ $t('Login') }}</a>
                        @endif
                        @if($available_dbs->count() > 1)
                        <div class="dropdown">
                            <button class="btn btn-sm btn-outline-info dropdown-toggle" type="button" data-bs-toggle="dropdown" aria-expanded="false">
                                <i class="bi bi-database me-1"></i>{{ $active_db_name }}
                           </button>
                            <ul class="dropdown-menu dropdown-menu-end">
                                @foreach($available_dbs as $db)
                                <li>
                                    <form method="post" action="/set-db" class="m-0">
                                        @csrf
                                        <input type="hidden" name="db_name" value="{{ $db }}">
                                        <button class="dropdown-item {{ $db === $active_db_name ? 'active' : '' }}" type="submit">
                                            <i class="bi bi-database{{ $db === $active_db_name ? '-check' : '' }} me-1"></i>{{ $db }}
                                        </button>
                                   </form>
                               </li>
                                @endforeach
                           </ul>
                       </div>
                       @endif
                        <div class="dropdown">
                            <button class="btn btn-sm btn-outline-secondary dropdown-toggle" type="button" data-bs-toggle="dropdown" aria-expanded="false">
                                {{ ['id' => 'ID', 'en' => 'EN', 'zh' => 'ZH'][$_lang] }}
                           </button>
                            <ul class="dropdown-menu dropdown-menu-end">
                                @foreach(['id' => 'Bahasa Indonesia', 'en' => 'English', 'zh' => '中文'] as $code => $label)
                                <li>
                                    <form method="post" action="/set-lang" class="m-0">
                                        @csrf
                                        <input type="hidden" name="lang" value="{{ $code }}">
                                        <button class="dropdown-item {{ $code === $_lang ? 'active' : '' }}" type="submit">{{ $label }}</button>
                                   </form>
                               </li>
                                @endforeach
                           </ul>
                       </div>
                        <button id="theme-toggle" class="btn btn-sm btn-outline-secondary" type="button">{{ $t('Light') }}</button>
                    </div>
                </div>
            </div>
        </header>
        <div class="body flex-grow-1 px-3 px-md-4 py-3">
            @yield('content')
        </div>
        <footer class="footer px-3 px-md-4 py-3 small text-body-secondary border-top mt-auto">
            {{ $t('Data synced from FoxPro system') }} • <span id="sync-time">{{ $sync_time }}</span>
       </footer>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/@coreui/coreui@5.1.2/dist/js/coreui.bundle.min.js"></script>
</body>
</html>
