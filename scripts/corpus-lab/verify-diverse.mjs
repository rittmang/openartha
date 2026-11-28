import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { diverseSourceLock, importDiverseSources } from './import-diverse.mjs';
import { canonical, createStore, exportDataset, importDatasets, resolveReference, searchSubstring, validateDataset } from './model.mjs';

const run = promisify(execFile);
const helper = resolve(dirname(fileURLToPath(import.meta.url)), 'parse-diverse.py');

/** Meaningful real-source invariants plus fail-closed parser checks. No network. */
export async function verifyDiverseSources() {
  const savedFetch = globalThis.fetch;
  globalThis.fetch = () => { throw new Error('Verification must remain offline'); };
  let datasets;
  try {
    datasets = await importDiverseSources();
    assert.equal(canonical(datasets), canonical(await importDiverseSources()), 'Offline repeat import must be deterministic');
  } finally {
    globalThis.fetch = savedFetch;
  }
  datasets.forEach(validateDataset);
  const db = createStore();
  try {
    assert.deepEqual(importDatasets(db, datasets), { integrity: 'ok', foreignKeyViolations: 0 });
    for (const dataset of datasets) assert.equal(canonical(exportDataset(db, dataset.id)), canonical(dataset));
    for (const [id, expected] of [['iliad-perseus-book1', 611], ['aeneid-perseus-book1', 756]]) {
      const dataset = datasets.find((candidate) => candidate.id === id);
      assert.equal(dataset.records.length, expected);
      assert.deepEqual(dataset.records.map((record) => record.reference.path), Array.from({ length: expected }, (_, index) => ['1', String(index + 1)]));
    }
    const chinese = datasets.find((dataset) => dataset.id === 'diamond-cbeta-t235');
    const derived = datasets.find((dataset) => dataset.id === 'diamond-cbeta-t235-unpunctuated-derived');
    assert.equal(chinese.records.filter((record) => record.metadata.sourceLine).length, 342);
    assert.equal(chinese.records.filter((record) => record.metadata.sourceElement === 'app').length, 30);
    assert.equal(chinese.records.filter((record) => record.metadata.gaiji).length, 4);
    assert.ok(chinese.records.some((record) => record.text.includes(String.fromCodePoint(0xF03CC))), 'Actual gaiji PUA code point must survive');
    assert.ok(chinese.metadata.gaijiDefinitions.CB00972.sourceXml.includes('[自/幸]'));
    assert.equal(derived.records.length, 342);
    assert.ok(derived.records.every((record) => !/\p{Punctuation}/u.test(record.text)));
    assert.ok(searchSubstring(db, derived.id, '佛').length > 0);
    assert.ok(searchSubstring(db, derived.id, '如是').length > 0);
    const bodyStart = resolveReference(db, { workId: chinese.workId, editionId: chinese.id, system: 'taisho-collection-page-line', path: ['T', '08', '0235', '0748', 'c', '20'] });
    assert.equal(bodyStart.parts.length, 1, 'Physical line lookup must not concatenate the apparatus');
    assert.ok(bodyStart.parts[0].text.startsWith('如是我聞'));
  } finally {
    db.close();
  }

  const temporary = await mkdtemp(join(tmpdir(), 'openartha-diverse-'));
  try {
    const lock = structuredClone(diverseSourceLock);
    for (const source of lock.sources) source.localPath = resolve(source.localPath);
    const classical = lock.sources.find((source) => source.id === 'iliad');
    const original = await readFile(classical.localPath);
    classical.localPath = join(temporary, 'mutated.xml');
    await writeFile(classical.localPath, Buffer.concat([original, Buffer.from(' ')]));
    const lockPath = join(temporary, 'lock.json');
    await writeFile(lockPath, JSON.stringify(lock));
    await assert.rejects(run('python3', [helper, lockPath]), /Integrity failure: iliad/, 'Changed source bytes must fail closed');

    // A hypothetical re-pinned unexpected body element must still be rejected:
    // source byte retention alone cannot establish semantic support for markup.
    const unsupported = original.toString('utf8').replace('<l n="1">', '<l n="1"><unsupported/>');
    assert.notEqual(unsupported, original.toString('utf8'));
    await writeFile(classical.localPath, unsupported);
    classical.sha256 = createHash('sha256').update(unsupported).digest('hex');
    await writeFile(lockPath, JSON.stringify(lock));
    await assert.rejects(run('python3', [helper, lockPath]), /Unsupported classical first-book markup/, 'Unsupported semantic markup must fail closed');
  } finally {
    await rm(temporary, { recursive: true, force: true });
  }
  return {
    status: 'pass',
    checks: ['offline deterministic rebuild', 'exact six-table reconstruction', 'complete scoped source counts', 'Taishō body-only coordinate lookup', 'apparatus and gaiji retention', 'derived unpunctuated Chinese single/bigram search', 'checksum corruption rejection', 'unsupported source markup rejection'],
    editions: datasets.map((dataset) => ({ id: dataset.id, records: dataset.records.length, coverage: dataset.metadata.coverage })),
  };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  console.log(JSON.stringify(await verifyDiverseSources(), null, 2));
}
