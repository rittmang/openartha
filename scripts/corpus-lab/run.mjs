import assert from 'node:assert/strict';
import { mkdir, rename, rm, stat, writeFile } from 'node:fs/promises';
import { performance } from 'node:perf_hooks';
import { platform, arch } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { canonical, counts, createStore, exportDataset, importDatasets, integrityCheck, sha256 } from './model.mjs';
import { compressPortable, exportPortable, importPortable } from './portable.mjs';
import { compareModels, verifyChineseSearch, verifyDataset, verifyRelations, verifySources } from './verify.mjs';
import { acquireGitaSources, importGitaSources, verifyGitaRoundTrip } from './import-gita.mjs';
import { acquireAbrahamicSources, importAbrahamicSources } from './import-abrahamic.mjs';
import { acquireDiverseSources, importDiverseSources } from './import-diverse.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
process.chdir(root);
const directory = 'work/corpus-model';
await mkdir(directory, { recursive: true });
await mkdir('research/corpus-model', { recursive: true });
const log = (message) => process.stdout.write(`${message}\n`);
const started = performance.now();
if (process.argv.includes('--acquire') || process.argv.includes('--acquire-only')) {
  log('Acquiring pinned public source files; no remote database requests.');
  await acquireGitaSources();
  await acquireAbrahamicSources();
  await acquireDiverseSources();
  if (process.argv.includes('--acquire-only')) process.exit(0);
}
log('Importing existing Gita corpus and acquired editions offline.');
const datasets = [...await importGitaSources(), ...await importAbrahamicSources(), ...await importDiverseSources()];
const sourceEvidence = await verifySources(datasets);
const comparison = compareModels(datasets);
const inputDigests = datasets.map((dataset) => ({ id: dataset.id, checksum: sha256(canonical(dataset)), records: dataset.records.length }));
const building = `${directory}/reading.building.sqlite`;
await rm(building, { force: true });
const db = createStore(building);
const buildStarted = performance.now();
log(`Compiling ${datasets.length} datasets into six local SQLite tables.`);
importDatasets(db, datasets);
const buildMilliseconds = performance.now() - buildStarted;
const reports = [];
for (let index = 0; index < datasets.length; index++) {
  const dataset = datasets[index];
  const { report, restored } = verifyDataset(db, dataset);
  reports.push(report);
  // Drop the original after its exact comparison, so independent Gita checks
  // receive only data returned by the storage adapter.
  datasets[index] = restored;
  if ((index + 1) % 20 === 0 || index === datasets.length - 1) log(`Verified ${index + 1}/${datasets.length} datasets.`);
}
log('Reconstructing original Gita JSON/JSONL and SQL tables from stored records.');
const gita = await verifyGitaRoundTrip(datasets);
const relations = verifyRelations(db, datasets);
const chineseSearch = verifyChineseSearch(db, datasets);
integrityCheck(db);
const modelCounts = counts(db);
const sqliteVersion = db.prepare('SELECT sqlite_version() version').get().version;
const portablePath = `${directory}/reading.jsonl`;
log('Writing deterministic portable JSONL and rebuilding a second database from it.');
const portable = await exportPortable(db, portablePath);
const compressedPath = `${portablePath}.gz`;
const compressed = await compressPortable(portablePath, compressedPath);
const rebuiltPath = `${directory}/rebuilt.sqlite`;
await rm(rebuiltPath, { force: true });
const rebuilt = await importPortable(compressedPath, rebuiltPath, portable.sha256);
assert.deepEqual(rebuilt.counts, modelCounts);
for (const digest of inputDigests) {
  const restored = exportDataset(rebuilt.db, digest.id);
  assert.equal(sha256(canonical(restored)), digest.checksum, `Independent portable rebuild: ${digest.id}`);
}
rebuilt.db.close();
// Keep proof/rollback/history in the immutable archive; compile only the current
// reading surface into a separate hot index, without discarding archived data.
const coldRoles = new Set(['raw-source-representation', 'historical-reading-edition', 'derived-search-projections', 'migration-preservation']);
const current = datasets.filter((dataset) => !coldRoles.has(dataset.metadata?.role));
const currentPath = `${directory}/current-reading.sqlite`;
await rm(currentPath, { force: true });
const currentDb = createStore(currentPath);
const hotStarted = performance.now();
importDatasets(currentDb, current);
for (const dataset of current) assert.equal(sha256(canonical(exportDataset(currentDb, dataset.id))), sha256(canonical(dataset)), `Current projection parity: ${dataset.id}`);
const hotProjection = { datasets: current.length, counts: counts(currentDb), sqliteBytes: (await stat(currentPath)).size, buildAndVerifyMilliseconds: performance.now() - hotStarted, completeRevisionRoundTrips: true, excludedRoles: [...coldRoles] };
currentDb.close();
db.close();
await rename(building, `${directory}/reading.sqlite`);
comparison.candidates.find((candidate) => candidate.id === 'ordered-content-with-references').verdict = 'passes-tested-reading-core';
comparison.candidates.find((candidate) => candidate.id === 'ordered-content-with-references').evidence = { datasets: datasets.length, ...modelCounts, exactRoundTrips: reports.length, portableRebuild: 'passed' };
const manifest = {
  format: 'openartha-corpus-lab/1',
  offsetUnit: 'UTF-16 code units; original source bytes use SHA-256 separately',
  datasets: inputDigests,
  sources: sourceEvidence,
  portable: { path: portablePath, ...portable, compressed: { path: compressedPath, ...compressed } },
};
const releaseChecksum = sha256(canonical(manifest));
await writeFile(`${directory}/manifest.json`, `${JSON.stringify({ ...manifest, releaseChecksum }, null, 2)}\n`);
const sourceCatalog = datasets.map((dataset) => ({ id: dataset.id, workId: dataset.workId, title: dataset.title, tradition: dataset.tradition, language: dataset.language, kind: dataset.kind, source: dataset.source, records: dataset.records.length, coverage: dataset.metadata?.coverage ?? null }));
await writeFile('research/corpus-model/source-catalog.json', `${JSON.stringify(sourceCatalog, null, 2)}\n`);
const report = {
  status: 'passed', runAt: new Date().toISOString(), releaseChecksum,
  runtime: { node: process.version, sqlite: sqliteVersion, platform: platform(), architecture: arch() },
  counts: modelCounts, sourceFilesVerified: sourceEvidence.length,
  buildMilliseconds, totalMilliseconds: performance.now() - started,
  storage: { sqliteBytes: (await stat(`${directory}/reading.sqlite`)).size, portableJsonlBytes: portable.bytes, portableSha256: portable.sha256, compressedArchive: compressed, currentProjection: hotProjection },
  comparison, gita, relations, chineseSearch, datasets: reports,
  verification: { completeDatasetRoundTrips: true, allImportedReferencesResolved: true, perRecordOrderPreserved: true, portableSecondDatabaseRebuild: true, foreignKeyCheck: 'passed', sqliteIntegrity: 'passed' },
  limitations: [
    'This is the smallest tested reading core among the explicit candidate families, not a proof of a globally optimal universal scholarly schema.',
    'Complete imported editions/books have declared coverage; they do not cover every religion, canon, recension, manuscript, or language.',
    'Source import and structural preservation do not constitute independent expert verification of textual accuracy or new publication rights.',
    'Search is an exact Unicode substring scan baseline; production language-specific indexes and bounded cursor pagination remain future work.',
    'Rich manuscript/image/audio/apparatus semantics remain modular future tests; raw source preservation alone does not establish them.',
    'Local SQLite timings and file sizes do not establish remote PostgreSQL/PlanetScale or D1 performance, quota fit, storage size, or historical serving capacity.',
    'The existing $5 PlanetScale PostgreSQL database is an allowed storage candidate; this runner does not connect to it or establish its plan limits.',
    'No production data, app routes, database binding, account plan, or deployment was changed.',
  ],
};
await writeFile('research/corpus-model/results.json', `${JSON.stringify(report, null, 2)}\n`);
log(JSON.stringify({ status: report.status, datasets: datasets.length, ...modelCounts, sourceFilesVerified: report.sourceFilesVerified, gita: gita.status, report: 'research/corpus-model/results.json', totalSeconds: Math.round(report.totalMilliseconds / 1000) }, null, 2));
