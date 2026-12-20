<?php

namespace App\Providers\Filament;

use App\Filament\Pages\Account;
use App\Filament\Pages\Agent;
use App\Filament\Pages\Consignee;
use App\Filament\Pages\Invoices;
use App\Filament\Pages\Shipper;
use App\Http\Middleware\CmtRole;
use App\Http\Middleware\CmtSession;
use Filament\Panel;
use Filament\PanelProvider;
use Illuminate\Support\ServiceProvider;
use Filafly\Themes\Brisk\BriskTheme;

class AdminPanelProvider extends PanelProvider
{
    public function panel(Panel $panel): Panel
    {
        $panel->id('admin')
            ->path('admin')
            ->login()
            ->registration()
            ->passwordReset()
            ->middleware([CmtSession::class, CmtRole::class])
            ->viteTheme('resources/css/filament/admin/theme.css')
            ->plugin(BriskTheme::make());

        $panel->pages([
            Account::class,
            Agent::class,
            Consignee::class,
            Invoices::class,
            Shipper::class,
        ]);

        return $panel;
    }

    protected function registerResources(Panel $panel): void
    {
        $panel->resources([]);
    }

    protected function registerFilters(Panel $panel): void
    {
        //
    }

    protected function registerCommands(Panel $panel): void
    {
        //
    }
}
