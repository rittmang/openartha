import assert from 'node:assert/strict';
import { importAbrahamicSources } from './import-abrahamic.mjs';
import { canonical, createStore, importDatasets, resolveReference, sha256 } from './model.mjs';

const datasets = await importAbrahamicSources();
assert.equal(sha256(canonical(datasets)), sha256(canonical(await importAbrahamicSources())), 'Deterministic offline imports');
const db = createStore();
try {
  importDatasets(db, datasets);
  const get = (editionId, workId, system, path) => resolveReference(db, { editionId, workId, system, path });
  const juz = get('quran-tanzil-uthmani', 'quran', 'quran-tanzil-juz', ['1']);
  assert.equal(juz.parts.length, 148);
  assert.equal(juz.parts[0].source_key, '1:1');
  assert.equal(juz.parts.at(-1).source_key, '2:141');
  const page = get('quran-tanzil-uthmani', 'quran', 'quran-tanzil-madani-page', ['2']);
  assert.deepEqual(page.parts.map((part) => part.source_key), ['2:1', '2:2', '2:3', '2:4', '2:5']);
  assert.equal(get('bible-web-usfx', 'bible', 'bible-web', ['SIR', '26', '19']).state, 'omitted');
  assert.deepEqual(datasets[0].metadata.printedVerseNumbers,
    [{ source: 'S3Y.1.55', printed: '56' }, { source: 'S3Y.1.56', printed: '55' }]);
  assert.ok(get('bible-web-usfx', 'bible', 'bible-web-printed', ['S3Y', '1', '56']).parts.every((part) => part.kind === 'text'));
  process.stdout.write(`${JSON.stringify({ status: 'passed', datasetSha256: sha256(canonical(datasets)),
    records: datasets.map(({ id, records }) => ({ id, count: records.length })),
    realCrossing: 'Juz 1 = 1:1–2:141; surah 2 = 2:1–2:286. Neither interval contains the other.',
    checks: ['offline deterministic repeat', 'actual juz and page lookup', 'actual joined omission', 'actual alternate printed numbering'] }, null, 2)}\n`);
} finally {
  db.close();
}
