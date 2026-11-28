#!/usr/bin/env python3
"""Capacity arithmetic from completed local evidence; no network or provisioning."""
from datetime import datetime, timezone
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research/corpus-model/scale-1000'


def main():
    bible = json.loads((OUT / 'bible-measurements.json').read_text())
    postgres = json.loads((OUT / 'postgres-capacity.json').read_text())
    delivery = json.loads((OUT / 'delivery-verification.json').read_text())
    assert bible['fieldRoundTrip'] == 'passed'
    assert postgres['status'] == delivery['status'] == 'passed'
    assert postgres['disposableClusterRemoved'] and delivery['localRuntimeDisposed']
    assert len({stage['workerSha256'] for stage in delivery['scales']}) == 1
    assert all(stage['allLookupsIndexed'] for stage in postgres['stages'])

    # One schema/manifest file in addition to body chunks and split indexes.
    # Original snapshotFilesPerWork counts its oversized index as one file;
    # this calculation actually accounts for the 25 MiB per-asset limit.
    bounded_files = len(bible['chunks']) + math.ceil(bible['recordIndexBytes'] / bible['chunkLimitBytes']) + 1
    stages = []
    for count in [1, 10, 100, 1000]:
        pg = postgres['actualBibleTotalBytes'] * count
        snapshot = bible['snapshotBytes'] * count
        compressed = bible['snapshotGzipBytes'] * count
        nav = bible['navigationReferenceEntries'] * count
        chapters = bible['chapters'] * count
        stage = {
            'works': count,
            'measurement': 'actual full-body import' if count == 1 else 'full-body storage projection',
            'postgresBytesBeforeHeadroom': pg,
            'postgresRows': bible['totalRows'] * count,
            'canonicalVerses': bible['canonicalReferences'] * count,
            'navigationReferences': nav,
            'fullSnapshotBytes': snapshot,
            'fullSnapshotGzipBytes': compressed,
            'boundedSnapshotStaticFiles': bounded_files * count,
            'boundedSnapshotStaticFilesWithAppReserve': bounded_files * count + 1000,
            'boundedSnapshotFitsStaticAssetCountWithReserve': bounded_files * count + 1000 <= 20000,
            'oneFilePerCanonicalVerseFitsStaticAssetCount': bible['canonicalReferences'] * count <= 20000,
            'oneObjectPerChapterLowerBound': chapters,
            'oneObjectPerNavigationReference': nav,
            'workerPrototypeBytes': delivery['workerBytes'],
            'r2GzipFullSnapshotStorageUsdPerMonth': round(math.ceil(max(0, compressed / 1e9 - 10)) * 0.015, 3),
            'r2RawFullSnapshotStorageUsdPerMonth': round(math.ceil(max(0, snapshot / 1e9 - 10)) * 0.015, 3),
            'r2OneObjectPerChapterInitialPutUsdLowerBound': round(math.ceil(max(0, chapters - 1e6) / 1e6) * 4.5, 2),
            'r2OneObjectPerNavReferenceInitialPutUsdLowerBound': round(math.ceil(max(0, nav - 1e6) / 1e6) * 4.5, 2),
        }
        stages.append(stage)
    report = {
        'status': 'passed', 'generatedAt': datetime.now(timezone.utc).isoformat(),
        'basis': 'One complete current Bible collection, including 26 revisions and all six-table fields; equal-size multiplication, not 1,000 distinct imports',
        'units': 'Bytes exact; GB decimal (1e9), GiB binary (2**30); indicative USD prices, no taxes',
        'stages': stages,
        'freeWorkerLimits': {'dynamicInvocationsPerDayPerAccount': 100000, 'cpuMsPerRequest': 10,
                             'memoryBytesPerIsolate': 128 * 1024**2, 'uncompressedBundleBytes': 64 * 1024**2,
                             'staticFilesPerVersion': 20000, 'bytesPerStaticFile': 25 * 1024**2},
        'snapshotIndex': {'originalRawBytes': bible['recordIndexBytes'], 'originalExceedsStaticAssetSize': bible['recordIndexBytes'] > 25 * 1024**2,
                          'bodyFiles': len(bible['chunks']), 'indexFilesAt16MiB': math.ceil(bible['recordIndexBytes'] / bible['chunkLimitBytes']),
                          'boundedFilesPerWorkIncludingManifest': bounded_files,
                          'capacityArchiveOnly': True, 'rangeRequestsSupportedByWorkersStaticAssets': False},
        'storageCapacity': {'publicPs5IncludedStartingGiB': 10, 'actualAccountInspected': False,
                            'existingProjectOperationalImportLimitGiB': 2,
                            'projected1000WorksGiBBeforeHeadroom': stages[-1]['postgresBytesBeforeHeadroom'] / 1024**3,
                            'illustrativeVolumeBytesAt50PercentOccupancy': stages[-1]['postgresBytesBeforeHeadroom'] * 2,
                            'sharedUnspammedAndSearchAndBackupsIncluded': False},
        'pricingAssumptions': [
            'R2 Standard, one release retained for an entire month, all free allowances unused elsewhere; no services provisioned',
            'Storage costs apply to the measured snapshot representation only, not HTML, additional delivery JSON, source archives, historical releases, PostgreSQL, backups or reads',
            'Gzip storage cost requires storing compressed bytes; HTTP compression of an uncompressed object does not reduce stored capacity',
            'PUT comparisons are hypothetical one-object mappings; chapter count is a lower bound before byte splitting, manifests, commentary and metadata',
            'R2 rounds billable storage GB-month and request-million units up; future/actual bills depend on provider pricing and total account usage',
        ],
        'traffic': {'ordinaryReadingRecommendation': 'Static app assets plus direct custom-domain R2/CDN requests to bounded published JSON; no per-reading Worker invocation',
                    'proxyAlternativeDailyRequestCeilingBeforeOtherUsage': 100000,
                    'dynamicCacheHitsStillCountAsWorkerInvocations': True,
                    'r2OriginReadsIncludedPerMonthAccountWide': 10000000,
                    'unlimitedDynamicTrafficClaim': False},
        'notVerified': ['Production Free CPU/memory', 'Concurrent PS-5 serving or export throughput',
                        'All 538.5 million body rows imported simultaneously', 'Full-text/cross-corpus search and arbitrary API loads',
                        'Full production HTML/JSON export size and publication time', 'Static SPA migration/SEO acceptance and production CDN settings'],
    }
    assert stages[-1]['postgresRows'] == 538502000
    assert stages[-1]['navigationReferences'] == 37671000
    assert not stages[-1]['boundedSnapshotFitsStaticAssetCountWithReserve']
    assert stages[-1]['postgresBytesBeforeHeadroom'] > 10 * 1024**3
    (OUT / 'capacity-model.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(stages[-1], indent=2))


if __name__ == '__main__':
    main()
