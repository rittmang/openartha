// Reconstruct from returned PostgreSQL fields, never from an expected text copy.
// Network/D1 credentials are neither read nor accepted by this verifier.
import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { DatabaseSync } from 'node:sqlite';
import { importPortable } from '../corpus-lab/portable.mjs';
import { canonical, exportDataset } from '../corpus-lab/model.mjs';
import { verifyGitaRoundTrip } from '../corpus-lab/import-gita.mjs';

const [portable, target] = process.argv.slice(2);
if (!portable || !target) throw new Error('Usage: verify-expanded.mjs <returned portable.jsonl> <new local SQLite path>');
const release = JSON.parse(await readFile('work/corpus-postgres/expanded/union/release.json', 'utf8'));
const { db, counts } = await importPortable(portable, target, release.portableSha256);
const originals = ['work/corpus-model/reading.sqlite', 'work/corpus-model/ramayana-check.sqlite']
  .map((file) => new DatabaseSync(file, { readOnly: true }));
try {
  assert.deepEqual(counts, release.counts);
  const datasets = db.prepare('SELECT edition_id,id,work_id FROM revisions ORDER BY id').all()
    .map((row) => ({ work: row.work_id, dataset: exportDataset(db, row.edition_id, row.id) }));
  const extra = [];
  for (const original of originals) {
    for (const row of original.prepare("SELECT edition_id,id FROM revisions WHERE work_id<>'gita' ORDER BY id").all()) {
      const actual = datasets.find((d) => d.dataset.id === row.edition_id).dataset;
      assert.equal(canonical(actual), canonical(exportDataset(original, row.edition_id, row.id)), `Exact original dataset: ${row.edition_id}`);
      extra.push({ id: row.edition_id, records: actual.records.length, checksumVerified: true, exactReconstruction: true });
    }
  }
  // Reparse the pinned originals as well as comparing the frozen projection.
  const ramayana = JSON.parse(execFileSync('python3', ['scripts/corpus-lab/parse-ramayana-check.py'], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 }));
  for (const expected of ramayana) {
    const actual = datasets.find((d) => d.dataset.id === expected.id).dataset;
    assert.equal(canonical(actual), canonical(expected), `Reparsed source: ${expected.id}`);
    if (expected.workId === 'ramcharitmanas') {
      const original = JSON.parse(await readFile(expected.source.localPath, 'utf8'));
      assert.equal(canonical(actual.records.map((record) => ({ ...record.metadata.original, content: record.text }))), canonical(original));
    }
  }
  const gita = await verifyGitaRoundTrip(datasets.filter((d) => d.work === 'gita').map((d) => d.dataset));
  const report = { status: 'passed', source: 'Returned PostgreSQL portable export', counts,
    portableSha256: release.portableSha256, additionalEditions: extra,
    allRevisionChecksumsVerified: datasets.length, ramayanaReparsedAndReconstructed: ramayana.length, gita };
  await writeFile(`${target}.verification.json`, `${JSON.stringify(report, null, 2)}\n`);
  console.log(JSON.stringify(report));
} finally { db.close(); originals.forEach((db) => db.close()); }
