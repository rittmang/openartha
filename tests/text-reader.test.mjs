import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createWebsiteReader, readingRevision } from '../app/lib/reading-assembler.ts';
import { currentRelease, hash } from '../app/lib/v3/core.ts';
import { texts } from '../app/lib/text-catalog.ts';
import { canonicalReadingReferences, groupReadings } from '../app/lib/reading-groups.ts';

test('website section navigation matches every default public edition and its reference inventory', async () => {
  const index = JSON.parse(await readFile('corpus/catalogs/reader-navigation.json', 'utf8'));
  assert.equal(index.release, currentRelease.id);
  assert.deepEqual(Object.keys(index.works), currentRelease.works.filter((work) => work.id !== 'gita').map((work) => work.id));
  for (const [id, navigation] of Object.entries(index.works)) {
    const work = currentRelease.works.find((work) => work.id === id);
    const system = work.referenceSystems.find((system) => system.id === work.defaultSystem);
    assert.equal(navigation.version, work.defaultVersion);
    assert.equal(navigation.system, system.id);
    assert.equal(navigation.revision, readingRevision(id).id);
    assert.equal(navigation.sections.reduce((sum, section) => sum + section.count, 0), system.referenceCount);
    assert.equal(new Set(navigation.sections.map((section) => JSON.stringify(section.path))).size, navigation.sections.length);
    assert.ok(navigation.sections.every((section) => system.sectionDepths.includes(section.path.length) && section.first && section.last));
  }
  assert.deepEqual(texts.filter((text) => text.available).map((text) => text.id), ['gita', 'bible', 'quran']);
  assert.ok(!texts.some((text) => ['hebrew-bible', 'ashtavakragita', 'iliad', 'aeneid'].includes(text.id)));
});

test('one Bible reading joins all verse fragments, preserving whitespace and attaching notes separately', () => {
  const reference = { id: 'verse', path: ['GEN', '1', '1'], ordinal: 44, refOrdinal: 0 };
  const parts = ['In the beginning, God', ' created the heavens and the earth.\n'].map((text, i) => ({ unitId: `part-${i}`, referenceId: 'verse', unitOrdinal: 44 + i * 2, text, checksum: hash(text), state: 'present' }));
  const note = { id: 'note', referenceId: 'verse', ordinal: 45, text: 'Elohim', checksum: hash('Elohim') };
  const [reading] = groupReadings('bible', [reference], parts, [note]);
  assert.equal(reading.text, 'In the beginning, God created the heavens and the earth.\n');
  assert.equal(reading.checksum, hash(reading.text));
  assert.deepEqual(reading.parts, parts);
  assert.deepEqual(reading.notes, [note]);
  assert.ok(!reading.text.includes(note.text));
  const poetry = parts.map((part, i) => ({ ...part, text: i ? 'Second line.\n' : 'First line.\n' }));
  assert.equal(groupReadings('bible', [reference], poetry)[0].text, 'First line.\nSecond line.\n');
});

test('combined printed labels appear once while exact numeric aliases retain their coverage explanation', () => {
  const entries = ['14', '15-16', '15', '16', '17'].map((label, i) => ({ id: label, path: ['SIR', '11', label], ordinal: i, refOrdinal: 0 }));
  assert.deepEqual(canonicalReadingReferences('bible', entries).map((entry) => entry.id), ['14', '15-16', '17']);
  const [alias] = groupReadings('bible', [entries[2]], [{ unitId: 'omission', referenceId: '15', unitOrdinal: 1, text: '', checksum: hash(''), state: 'omitted', metadata: { sourceVerseLabel: '15-16' } }]);
  assert.equal(alias.state, 'omitted');
  assert.match(alias.coverageNote, /combines verses 15-16/);
});

test('a source musical pause gets display spacing without changing stored text or evidence', () => {
  const reference = { id: 'verse', path: ['PSA', '3', '2'], ordinal: 0, refOrdinal: 0 };
  const parts = ['God.”', 'Selah.'].map((text, i) => ({ unitId: `part-${i}`, referenceId: 'verse', unitOrdinal: i,
    text, checksum: hash(text), state: 'present', metadata: { sourceSpans: [{ elements: [{ tag: i ? 'qs' : 'q' }] }] } }));
  const [reading] = groupReadings('bible', [reference], parts);
  assert.equal(reading.text, 'God.”Selah.');
  assert.equal(reading.checksum, hash('God.”Selah.'));
  assert.equal(reading.displayText, 'God.”\nSelah.');
  assert.equal(reading.displayChecksum, hash(reading.displayText));
  assert.deepEqual(reading.parts, parts);
});

test('source poetry blocks retain their word boundary when legacy fragments contain no separator', () => {
  const reference = { id: 'verse', path: ['DEU', '32', '22'], ordinal: 0, refOrdinal: 0 };
  const parts = ['that burns to the lowest Sheol,', 'devours the earth with its increase,'].map((text, i) => ({
    unitId: `part-${i}`, referenceId: 'verse', unitOrdinal: i, text, checksum: hash(text), state: 'present', metadata: { block: `q-${i}` },
  }));
  const [reading] = groupReadings('bible', [reference], parts);
  assert.equal(reading.text, parts.map((part) => part.text).join(''));
  assert.equal(reading.checksum, hash(reading.text));
  assert.equal(reading.displayText, parts.map((part) => part.text).join('\n'));
  assert.deepEqual(reading.parts, parts);
  const withinBlock = groupReadings('bible', [reference], parts.map((part) => ({ ...part, metadata: { block: 'q-0' } })))[0];
  assert.equal(withinBlock.displayText, undefined);
});

test('inline source notes retain a word or opening-quote separator without altering bodies or closing punctuation', () => {
  const reference = { id: 'verse', path: ['MAT', '7', '14'], ordinal: 0, refOrdinal: 0 };
  const parts = ['How', 'narrow is the gate'].map((text, i) => ({ unitId: `part-${i}`, referenceId: 'verse', unitOrdinal: i * 2,
    text, checksum: hash(text), state: 'present', metadata: { block: 'p-1' } }));
  const note = { id: 'note', referenceId: 'verse', ordinal: 1, text: 'Source reading', checksum: hash('Source reading') };
  const [reading] = groupReadings('bible', [reference], parts, [note]);
  assert.equal(reading.text, 'Hownarrow is the gate');
  assert.equal(reading.displayText, 'How narrow is the gate');
  assert.deepEqual(reading.notes, [note]);
  assert.equal(groupReadings('bible', [reference], parts)[0].displayText, undefined);
  const withStart = (start) => groupReadings('bible', [reference], [parts[0], { ...parts[1], text: start }], [note])[0];
  assert.equal(withStart('“who was').displayText, 'How “who was');
  assert.equal(withStart('” says').displayText, undefined);
});

test('HTML reader retains exact Unicode, resolves reference paths with bound SQL, and closes its read-only session once', async () => {
  const revision = readingRevision('quran');
  const text = 'بِسْمِ ٱللَّهِ\n𝄞';
  let closes = 0;
  const read = createWebsiteReader(async (release) => {
    assert.equal(release.id, currentRelease.id);
    return { close: async () => { closes++; }, reader: { query: async (sql, values) => {
      if (sql.startsWith('SELECT id,checksum')) return [{ id: revision.id, checksum: revision.checksum, edition_id: revision.datasetId, record_count: revision.recordCount }];
      if (sql.startsWith('SELECT * FROM openartha.units')) return [{ id: 'source-unit', revision_id: revision.id, source_key: '1:1', ordinal: 0, kind: 'text', text, text_checksum: hash(text), metadata_json: '{}', extras_json: '{}' }];
      assert.match(sql, /WHERE z.revision_id=\$1 AND z.unit_id=ANY\(\$2::text\[\]\)/);
      assert.deepEqual(values, [revision.id, ['source-unit'], 'quran', 'quran-kufan']);
      return [{ unit_id: 'source-unit', id: 'reference', path_json: '["1","1"]' }];
    } } };
  });
  const page = await read('quran', 'units', { limit: '50' });
  assert.equal(page.data[0].text, text);
  assert.equal(page.data[0].checksum, hash(text));
  assert.deepEqual(page.data[0].path, ['1', '1']);
  assert.equal(closes, 1);
});

test('HTML reader never opens private works and closes failed reads', async () => {
  let opens = 0, closes = 0;
  const read = createWebsiteReader(async () => {
    opens++;
    return { close: async () => { closes++; }, reader: { query: async () => { throw new Error('reader failure'); } } };
  });
  for (const id of ['valmiki-ramayana', 'ramcharitmanas', 'diamond-sutra-kumarajiva', 'gita']) await assert.rejects(read(id, 'units', {}), { code: 'WORK_NOT_FOUND' });
  assert.equal(opens, 0);
  await assert.rejects(read('bible', 'units', {}), /reader failure/);
  assert.equal(opens, 1);
  assert.equal(closes, 1);
});
