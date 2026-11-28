import assert from 'node:assert/strict';
import test from 'node:test';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { canonical, counts, createStore, exportDataset, importDatasets, navigate, relatedReadings, resolveReference, searchSubstring, sha256 } from '../scripts/corpus-lab/model.mjs';
import { compressPortable, exportPortable, importPortable } from '../scripts/corpus-lab/portable.mjs';
import { verifyChineseSearch } from '../scripts/corpus-lab/verify.mjs';

const ref = (path, system = 'standard') => ({ system, path, label: path.join(':') });
function fixture(records, extra = {}) {
  return {
    id: 'edition', workId: 'work', title: 'Test', language: 'mul', kind: 'root',
    source: { sha256: sha256('source'), rights: 'Test fixture', localPath: 'fixture' },
    metadata: { review: { model: 'pending', human: 'pending' }, nullable: null }, records,
    ...extra,
  };
}
function store(t, datasets) {
  const db = createStore();
  t.after(() => db.close());
  importDatasets(db, datasets);
  return db;
}

test('portable reading model round-trips arbitrary Unicode and every metadata field, including absent vs empty', (t) => {
  const dataset = fixture([
    { key: 'ten', order: 0, kind: 'text', text: 'धर्मक्षेत्रे 𠀀 مَٰلِكِ יְהוָה e\u0301', reference: ref(['10']), metadata: { checksum: 'original', variant: ['ketiv', 'qere'], raw: '\r\n' } },
    { key: 'two', order: 1, kind: 'paratext', text: 'Colophon', references: [], targets: [], metadata: {} },
    { key: 'one', order: 2, kind: 'omission', text: '', reference: ref(['1']) },
  ]);
  const db = store(t, [dataset]);
  assert.equal(canonical(exportDataset(db, dataset.id)), canonical(dataset));
  assert.equal(navigate(db, 'edition', 'two').previous.source_key, 'ten');
  assert.equal(navigate(db, 'edition', 'two').next.source_key, 'one');
  assert.equal(searchSubstring(db, 'edition', '𠀀')[0].source_key, 'ten');
  assert.equal(searchSubstring(db, 'edition', 'e\u0301')[0].source_key, 'ten');
  assert.equal(searchSubstring(db, 'edition', 'é').length, 0, 'source is not normalized');
});

test('one text stream supports overlapping citation systems without duplicating text', (t) => {
  const dataset = fixture(Array.from({ length: 4 }, (_, i) => ({
    key: String(i), order: i, kind: 'text', text: `Text ${i}`,
    reference: ref([String(Math.floor(i / 2) + 1), String(i % 2 + 1)], 'surah-ayah'),
    references: [ref([String(i < 3 ? 1 : 2)], 'juz')],
  })));
  const db = store(t, [dataset]);
  const q = (system, path) => resolveReference(db, { workId: 'work', editionId: 'edition', system, path });
  assert.deepEqual(q('juz', ['1']).parts.map((part) => part.source_key), ['0', '1', '2']);
  assert.equal(q('surah-ayah', ['2', '1']).parts[0].text, 'Text 2');
  assert.equal(counts(db).units, 4);
});

test('shared reference identity distinguishes present, split, omitted, unmapped, and unknown across editions', (t) => {
  const first = fixture([
    { key: 'a', order: 0, kind: 'text', text: 'one', reference: ref(['1']) },
    { key: 'b', order: 1, kind: 'text', text: 'two', reference: ref(['1']) },
    { key: 'c', order: 2, kind: 'omission', text: '', reference: ref(['2']) },
  ]);
  const second = fixture([{ key: 'x', order: 0, kind: 'text', text: 'merged', reference: ref(['1']) }], { id: 'other' });
  const db = store(t, [first, second]);
  const q = (path, editionId = 'edition') => resolveReference(db, { workId: 'work', editionId, system: 'standard', path });
  assert.equal(q(['1']).state, 'split');
  assert.equal(q(['1'], 'other').state, 'present');
  assert.equal(q(['2']).state, 'omitted');
  assert.equal(q(['2'], 'other').state, 'unmapped');
  assert.equal(q(['3']).state, 'unknown');
  assert.equal(q(['1']).referenceId, q(['1'], 'other').referenceId);
});

test('one commentary body can target several passages without text duplication or false 1:1 mapping', (t) => {
  const root = fixture([1, 2].map((n, i) => ({ key: String(n), order: i, kind: 'text', text: String(n), reference: ref([String(n)]) })));
  const commentary = fixture([{ key: 'span', order: 0, kind: 'text', text: 'Shared explanation', targets: [1, 2].map((n) => ({ workId: 'work', system: 'standard', path: [String(n)], relation: 'comments_on' })), metadata: { relation: 'shared-span', firstReview: { model: 'verified', human: 'pending' } } }], { id: 'commentary', kind: 'commentary' });
  const db = store(t, [root, commentary]);
  const revisionIds = db.prepare('SELECT id FROM revisions').all().map((row) => row.id);
  for (const n of [1, 2]) assert.equal(relatedReadings(db, { workId: 'work', system: 'standard', path: [String(n)], revisionIds })[0].text, 'Shared explanation');
  assert.equal(counts(db).units, 3);
  assert.equal(counts(db).relations, 2);
});

test('historical revisions are explicit and old references do not silently switch to new text', (t) => {
  const r1 = fixture([{ key: 'a', order: 0, kind: 'text', text: 'old', reference: ref(['1']) }]);
  const r2 = fixture([{ key: 'a', order: 0, kind: 'text', text: 'new', reference: ref(['1']) }]);
  const db = store(t, [r1, r2]);
  assert.throws(() => exportDataset(db, 'edition'), /Explicit revision required/);
  assert.throws(() => searchSubstring(db, 'edition', 'old'), /Explicit revision required/);
  const revisionId = `rev_${sha256(canonical(r1))}`;
  assert.equal(exportDataset(db, 'edition', revisionId).records[0].text, 'old');
  assert.equal(resolveReference(db, { workId: 'work', editionId: 'edition', revisionId, system: 'standard', path: ['1'] }).parts[0].text, 'old');
});

test('byte integrity checks reject text and provenance tampering', (t) => {
  const dataset = fixture([{ key: 'a', order: 0, kind: 'text', text: 'original', reference: ref(['1']), metadata: { review: 'pending' } }]);
  const db = store(t, [dataset]);
  db.prepare('UPDATE units SET text=?').run('altered');
  assert.throws(() => exportDataset(db, 'edition'), /Body checksum mismatch/);
  db.prepare('UPDATE units SET text=?').run('original');
  db.prepare('UPDATE units SET metadata_json=?').run('{"review":"approved"}');
  assert.throws(() => exportDataset(db, 'edition'), /Revision checksum mismatch/);
});

test('malformed imports fail atomically instead of losing records or splitting Unicode characters', (t) => {
  const db = createStore();
  t.after(() => db.close());
  const good = fixture([{ key: 'a', order: 0, kind: 'text', text: '𠀀' }]);
  const broken = fixture([{ key: 'a', order: 1, kind: 'text', text: 'out of order' }], { id: 'broken' });
  assert.throws(() => importDatasets(db, [good, broken]), /Noncontiguous/);
  assert.equal(counts(db).units, 0);
  const split = fixture([{ key: 'a', order: 0, kind: 'text', text: '𠀀', reference: { ...ref(['1']), start: 0, end: 1 } }]);
  assert.throws(() => importDatasets(db, [split]), /Split surrogate/);
  assert.equal(counts(db).units, 0);
});

test('arbitrary source fields cannot collide with reconstruction bookkeeping', (t) => {
  const dataset = fixture([{ key: 'a', order: 0, kind: 'text', text: 'source', $fields: ['source-owned'], extras: { fields: 'also source-owned' }, fields: null, metadata: {} }]);
  const db = store(t, [dataset]);
  assert.equal(canonical(exportDataset(db, dataset.id)), canonical(dataset));
});

test('a reference with a present part and an omitted part reports partial coverage', (t) => {
  const dataset = fixture([
    { key: 'a', order: 0, kind: 'text', text: 'preserved', reference: ref(['1']) },
    { key: 'b', order: 1, kind: 'omission', text: '', reference: ref(['1']) },
  ]);
  const db = store(t, [dataset]);
  const actual = resolveReference(db, { workId: 'work', editionId: dataset.id, system: 'standard', path: ['1'] });
  assert.equal(actual.state, 'partial');
  assert.deepEqual(actual.parts.map((part) => part.state), ['present', 'omitted']);
});

test('Chinese verification includes Classical Chinese and fails if its expected fixture is absent', (t) => {
  const dataset = fixture([{ key: 'a', order: 0, kind: 'text', text: '佛菩薩' }], { language: 'lzh-Hant' });
  const db = store(t, [dataset]);
  assert.deepEqual(verifyChineseSearch(db, [dataset]).map((check) => check.exactKeysVerified), [1, 1]);
  assert.throws(() => verifyChineseSearch(db, []), /must not silently skip/);
});

test('related historical readings expose the pinned revision identity', (t) => {
  const record = (text) => ({ key: 'a', order: 0, kind: 'text', text, targets: [{ workId: 'work', system: 'standard', path: ['1'], relation: 'comments_on' }] });
  const old = fixture([record('old commentary')]);
  const next = fixture([record('new commentary')]);
  const db = store(t, [old, next]);
  const oldId = `rev_${sha256(canonical(old))}`;
  const nextId = `rev_${sha256(canonical(next))}`;
  const query = { workId: 'work', system: 'standard', path: ['1'] };
  assert.throws(() => relatedReadings(db, query), /Pin allowed revisions/);
  const rows = relatedReadings(db, { ...query, revisionIds: [oldId, nextId] });
  assert.deepEqual(new Map(rows.map((row) => [row.revision_id, row.text])), new Map([[oldId, 'old commentary'], [nextId, 'new commentary']]));
  assert.deepEqual(relatedReadings(db, { ...query, revisionIds: [oldId] }).map((row) => row.text), ['old commentary']);
});

test('portable gzip restores exact datasets and rejects checksum or semantic corruption', async (t) => {
  const directory = await mkdtemp(path.join(tmpdir(), 'openartha-portable-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const one = fixture([{ key: 'a', order: 0, kind: 'text', text: '𠀀 धर्म', reference: ref(['1']) }]);
  const two = fixture([{ key: 'b', order: 0, kind: 'text', text: 'another', reference: ref(['2']) }], { id: 'other' });
  const db = store(t, [one, two]);
  const file = path.join(directory, 'reading.jsonl');
  const portable = await exportPortable(db, file);
  await compressPortable(file, `${file}.gz`);
  const restored = await importPortable(`${file}.gz`, path.join(directory, 'restored.sqlite'), portable.sha256);
  try {
    assert.equal(canonical(exportDataset(restored.db, one.id)), canonical(one));
    assert.deepEqual(restored.counts, counts(db));
  } finally { restored.db.close(); }
  await assert.rejects(importPortable(file, path.join(directory, 'bad-hash.sqlite'), '0'.repeat(64)), /Portable artifact checksum/);
  const lines = (await readFile(file, 'utf8')).trimEnd().split('\n').map((line) => JSON.parse(line));
  const realization = lines.find((line) => line.table === 'realizations');
  const otherRevision = lines.find((line) => line.table === 'revisions' && line.row.id !== realization.row.revision_id);
  realization.row.revision_id = otherRevision.row.id;
  const altered = `${lines.map(canonical).join('\n')}\n`;
  const alteredPath = path.join(directory, 'cross-revision.jsonl');
  await writeFile(alteredPath, altered);
  await assert.rejects(importPortable(alteredPath, path.join(directory, 'bad-semantic.sqlite'), sha256(altered)), /Cross-revision realization/);
  await assert.rejects(importPortable(path.join(directory, 'missing.jsonl.gz'), path.join(directory, 'missing.sqlite'), portable.sha256), { code: 'ENOENT' });
  const invalidGzip = path.join(directory, 'invalid.jsonl.gz');
  await writeFile(invalidGzip, 'not a gzip archive');
  await assert.rejects(importPortable(invalidGzip, path.join(directory, 'invalid.sqlite'), portable.sha256), /incorrect header check/);
});
