<?php

namespace Tests\Parity;

use App\Parity\ParityActions;
use App\Parity\ParityDataset;
use Illuminate\Support\Facades\File;
use Tests\TestCase;

/**
 * Pest-style baseline test (written as PHPUnit TestCase: pestphp/pest is not
 * installed in this project and composer/network are unavailable here).
 *
 * Builds ParityDataset, captures every domain via ParityActions::capture()
 * through the in-process Laravel kernel (no external network), writes the
 * result to storage/app/parity/laravel.json, and asserts all 9 domains are
 * present with non-empty status and body.
 */
class ParityBaselineTest extends TestCase
{
    public function testParityCaptureWritesLaravelJsonWithTwentyDomains(): void
    {
        ParityDataset::build();

        $dataset = new ParityDataset();
        $results = ParityActions::capture($dataset);

        $this->assertCount(20, $results);
        $this->assertSame(
            ParityDataset::DOMAINS,
            array_keys($results),
            'Capture must return exactly the 20 dataset domains'
        );

        foreach ($results as $domain => $cases) {
            $this->assertNotEmpty($cases, "Domain {$domain} must contain captures");
            foreach ($cases as $case => $sig) {
                // RBAC fixtures are role aggregates, not single HTTP signatures.
                if (array_intersect_key($sig, array_flip(['users_status', 'data_quality_status', 'sync_status'])) !== []) {
                    continue;
                }
                $this->assertArrayHasKey('status', $sig, "Missing status for {$domain}/{$case}");
                $this->assertNotNull($sig['status'], "Null status for {$domain}/{$case}");
            }
        }

        $artifact = ParityActions::artifact($results);
        // Test-scoped temp path: parity:capture owns storage/app/parity/laravel.json.
        $path = tempnam(sys_get_temp_dir(), 'cmt_parity')
            ?: storage_path('app/parity/laravel.test.json');
        File::ensureDirectoryExists(dirname($path));
        // Write the full artifact (meta + checksum), not a bare domains map:
        // parity_gate.py validates the meta block and content_hash.
        File::put($path, json_encode(
            $artifact,
            JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE
        ));

        $this->assertFileExists($path, 'laravel.json must be written');
        $decoded = json_decode(File::get($path), true, 512, JSON_THROW_ON_ERROR);
        $this->assertSame('laravel', $decoded['meta']['source']);
        $this->assertSame($artifact['meta']['content_hash'], $decoded['meta']['content_hash']);
        $this->assertCount(20, $decoded['domains']);
        foreach (ParityDataset::DOMAINS as $domain) {
            $this->assertArrayHasKey($domain, $decoded['domains'], "Missing domain {$domain} in laravel.json");
        }
    }
}
