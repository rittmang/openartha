import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const root = new URL('../', import.meta.url);
const load = (name) => JSON.parse(readFileSync(new URL(`corpus/works/quran/records/${name}`, root), 'utf8'));
const layers = load('quran.json');

test('Quran opening companions preserve numbered references and the absent ninth-surah opening', () => {
  assert.equal(Object.keys(layers.readings).length, 6236);
  assert.equal(Object.keys(layers.openings).length, 112);
  assert.equal(layers.openings['1'], undefined);
  assert.equal(layers.openings['9'], undefined);
  assert.equal(layers.readings['1/1'].roman.text, 'Bismillāhir-raḥmānir-raḥīm');
  assert.equal(layers.readings['2/1'].roman.text, 'Alif lām mīm');
  for (const [chapter, opening] of Object.entries(layers.openings)) {
    assert.equal(opening.isUnnumbered, true);
    assert.equal(opening.context, 'chapter-opening');
    assert.equal(opening.sourceKey, `${chapter}:basmala`);
    assert.deepEqual(opening.referencePath, [chapter, '1']);
    assert.deepEqual(opening.reusedFromReference, ['1', '1']);
    assert.equal(opening.original, undefined);
    for (const slot of ['roman', 'english']) assert.deepEqual(opening[slot], layers.readings['1/1'][slot]);
    assert.deepEqual(opening.interpretations, layers.readings['1/1'].interpretations);
  }
});

test('Independent Quran tafsir covers each existing ayah once with explicit grouped source mappings', () => {
  const tafsir = load('quran-tafsir.json');
  const source = tafsir.sources[0];
  assert.equal(source.kind, 'commentary');
  assert.equal(source.metadata.publisherGrantPdfPage, 5);
  assert.match(source.rights, /This translation and commentary of the Quran is copyright free/);
  const covered = new Set();
  for (const group of tafsir.groups) {
    assert.equal(group.interpretation.sourceId, source.id);
    assert.ok(group.interpretation.sourceHtml.length > 0);
    assert.ok(group.interpretation.text.trim().length > 0);
    for (const path of group.paths) {
      const key = path.join('/');
      assert.ok(layers.readings[key], `Unknown tafsir reference ${key}`);
      assert.equal(covered.has(key), false, `Repeated tafsir reference ${key}`);
      covered.add(key);
    }
  }
  assert.deepEqual(covered, new Set(Object.keys(layers.readings)));
  const openingGroup = tafsir.groups.find((group) => group.paths.some((path) => path.join('/') === '1/2'));
  assert.deepEqual(openingGroup.paths, ['2', '3', '4', '5', '6', '7'].map((ayah) => ['1', ayah]));
  assert.equal(openingGroup.interpretation.sourceRange, '1:2–1:7');
});

