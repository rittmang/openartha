import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { canonical, counts, createStore, importDatasets, resolveReference, sha256 } from './model.mjs';
import { verifyDataset } from './verify.mjs';

const directory = 'work/corpus-model/sources/ramayana-check';
const lock = JSON.parse(await readFile('scripts/corpus-lab/ramayana-sources.lock.json', 'utf8'));
await mkdir(directory, { recursive: true });
for (const source of lock) {
  const file = `${directory}/${source.file}`;
  let bytes;
  try { bytes = await readFile(file); }
  catch (error) {
    if (error.code !== 'ENOENT' || !process.argv.includes('--acquire')) throw error;
    const response = await fetch(source.url);
    assert.ok(response.ok, `Source download: ${source.file}`);
    bytes = Buffer.from(await response.arrayBuffer());
    assert.equal(sha256(bytes), source.sha256, `Acquired source checksum: ${source.file}`);
    await writeFile(file, bytes);
  }
  assert.equal(sha256(bytes), source.sha256, `Pinned source bytes: ${source.file}`);
}
const datasets = JSON.parse(execFileSync('python3', ['scripts/corpus-lab/parse-ramayana-check.py'], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 }));
const database = 'work/corpus-model/ramayana-check.sqlite';
await rm(database, { force: true });
const db = createStore(database);
let report;
try {
  importDatasets(db, datasets);
  const repeatedLines = db.prepare(`SELECT COUNT(*) n FROM (
    SELECT e.id FROM reference_entries e JOIN realizations z ON z.reference_id=e.id
    WHERE e.system='valmiki-gretil-line' GROUP BY e.id HAVING COUNT(*) > 1
  )`).get().n;
  assert.equal(repeatedLines, 0, 'Original repeated XML line IDs must retain distinct source-order addresses');
  const checks = [];
  for (const dataset of datasets) {
    const { restored, report: result } = verifyDataset(db, dataset);
    if (dataset.workId === 'ramcharitmanas') {
      const original = JSON.parse(await readFile(dataset.source.localPath, 'utf8'));
      const recovered = restored.records.map((record) => ({ ...record.metadata.original, content: record.text }));
      assert.equal(canonical(recovered), canonical(original), `Complete original JSON reconstruction: ${dataset.id}`);
    }
    checks.push(result);
  }
  const valmiki = datasets[0];
  assert.equal(resolveReference(db, { workId: valmiki.workId, editionId: valmiki.id, system: 'valmiki-gretil-critical', path: ['1', '1', '1'] }).parts[0].source_key, 'R_1.001.001');
  const bala = datasets[1];
  const suffixChecks = ['3(क)', '3(ख)'].map((label) => {
    const found = resolveReference(db, { workId: bala.workId, editionId: bala.id, system: 'manas-source-doha-or-soratha', path: ['1', label] });
    assert.equal(found.state, 'present');
    assert.equal(found.parts.length, 1);
    assert.ok(found.parts[0].text.includes(label));
    return { label, sourceKey: found.parts[0].source_key, utf16Start: found.parts[0].start_offset, utf16End: found.parts[0].end_offset };
  });
  assert.equal(suffixChecks[0].sourceKey, suffixChecks[1].sourceKey);
  assert.ok(suffixChecks[0].utf16End <= suffixChecks[1].utf16Start);
  report = {
    status: 'passed', checkedAt: new Date().toISOString(), schemaChanged: false, counts: counts(db),
    valmiki: { verseGroups: valmiki.records.length, ...valmiki.metadata, sourceHeaderXml: undefined },
    ramcharitmanas: { providedBlocks: datasets.slice(1).reduce((sum, dataset) => sum + dataset.records.length, 0),
      kandas: datasets.slice(1).map((dataset) => ({ id: dataset.id, blocks: dataset.records.length, ...dataset.metadata })), suffixChecks, originalJsonReconstruction: 'passed for all seven supplied files' },
    datasets: checks, sources: lock,
    limitations: [
      'Separate extension experiment; does not replace the original 118-dataset corpus report or assert that these editions were independently audited.',
      'Valmiki import is the complete supplied GRETIL critical-edition body, not all recensions or a 24,000-verse vulgate.',
      'Ramcharitmanas coverage is all supplied JSON records, not an independently verified complete text; source metadata/numbering has known defects.',
      'No new Ramayana translation/commentary was imported; their storage uses the previously tested independent revision/relation mechanism.',
      'Generic section selection remains a production reader feature; no app, live database, publication, or deployment changed.',
    ],
  };
} finally { db.close(); }
await writeFile('research/corpus-model/ramayana-results.json', `${JSON.stringify(report, null, 2)}\n`);
process.stdout.write(`${JSON.stringify({ status: report.status, schemaChanged: false, counts: report.counts, valmikiGroups: report.valmiki.verseGroups, manasProvidedBlocks: report.ramcharitmanas.providedBlocks, report: 'research/corpus-model/ramayana-results.json' }, null, 2)}\n`);
