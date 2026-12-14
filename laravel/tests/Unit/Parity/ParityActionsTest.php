<?php

namespace Tests\Unit\Parity;

use App\Parity\ParityActions;
use App\Parity\ParityConstants;
use App\Parity\ParityDataset;
use Tests\TestCase;

/**
 * Unit tests for ParityActions::capture() response capture.
 * Mirrors Python tests/parity/parity_actions.py capture helpers.
 */
class ParityActionsTest extends TestCase
{
    public function testCaptureReturnsEntryPerDomainWithSignatureCases(): void
    {
        ParityDataset::build();
        $results = ParityActions::capture(new ParityDataset());
        $this->assertIsArray($results);
        $this->assertCount(20, $results);
        $this->assertSame(
            ParityConstants::DOMAINS,
            array_keys($results),
        );

        foreach ($results as $domain => $cases) {
            $this->assertIsArray($cases, "Entry for {$domain} must be an array");
            $this->assertNotEmpty($cases, "Entry for {$domain} must contain cases");

            foreach ($cases as $case => $sig) {
                // RBAC fixtures are role aggregates, not single HTTP signatures.
                if (array_intersect_key($sig, array_flip(['users_status', 'data_quality_status', 'sync_status'])) !== []) {
                    continue;
                }
                $this->assertIsArray($sig);
                $this->assertArrayHasKey('status', $sig);
                $this->assertNotNull($sig['status'], "Null status for {$domain}/{$case}");
                $this->assertTrue(is_int($sig['status']), "Status must be int for {$domain}/{$case}");
            }
        }
    }

    public function testUnknownDomainRecordsEmptyCaseMapAndDoesNotCrash(): void
    {
        ParityDataset::build();
        $results = ParityActions::capture(new ParityDataset(['auth', 'nope', 'apis']));

        $this->assertIsArray($results);
        $this->assertCount(3, $results);

        // Known domains still capture normally
        $this->assertNotEmpty($results['auth']);
        $this->assertNotEmpty($results['apis']);

        // Unknown domain: no capture method, so an empty case map, no crash
        $this->assertSame([], $results['nope']);
    }

    public function testDomainFilterLimitsCapture(): void
    {
        $results = ParityActions::capture(new ParityDataset(['auth']));
        $this->assertIsArray($results);
        $this->assertSame(['auth'], array_keys($results));
        $this->assertNotEmpty($results['auth']);
    }
}
