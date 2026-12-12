<?php

namespace App\Console\Commands;

use App\Parity\ParityActions;
use App\Parity\ParityDataset;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\File;

class ParityCapture extends Command
{
    /**
     * The name and signature of the console command.
     *
     * @var string
     */
    protected $signature = 'parity:capture
                            {--domain= : Run only one domain (e.g. apis, auth)}
                            {--role= : Run only one role-scoped case group (e.g. staff)}
                            {--output= : Output path (default storage/app/parity/laravel.json)}
                            {--dry-run : Validate dataset + seed without writing JSON}';

    /**
     * The console command description.
     *
     * @var string
     */
    protected $description = 'Capture P5 parity artifact for all 20 domains and 113 cases.';

    public function handle(): int
    {
        ParityDataset::build();

        $dataset = new ParityDataset();
        if ($option = $this->option('domain')) {
            $dataset = new ParityDataset([$option]);
        }
        $capture = new ParityActions();

        $all = $capture->capture($dataset);

        if ($option = $this->option('domain')) {
            if (! array_key_exists($option, $all)) {
                $this->error('unknown domain: ' . $option);

                return 1;
            }
            $all = [$option => $all[$option]];
        }

        $content = ParityActions::artifact($all);

        if ($this->option('dry-run')) {
            $this->info(json_encode($content, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));

            return 0;
        }

        $path = $this->option('output') ?? storage_path('app/parity/laravel.json');
        File::ensureDirectoryExists(dirname($path));
        File::put($path, json_encode($content, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION));

        $count = count($all);
        $cases = 0;
        foreach ($all as $domainCases) {
            $cases += is_array($domainCases) ? count($domainCases) : 0;
        }
        $this->line("Captured $count domain(s), $cases case(s) → {$path}");

        return 0;
    }
}
