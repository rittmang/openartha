import test from 'node:test';
import assert from 'node:assert/strict';
import { verseLayers, languageName, PRIMARY_BIBLE_SOURCE } from '../app/lib/verse-layers.ts';
import { loadReadingLayers, readingSources } from '../app/lib/reading-layers.ts';
import { textDirection, getText } from '../app/lib/text-catalog.ts';
import { hash } from '../app/lib/v3/core.ts';

const layer = (slot, text, language) => ({ id: slot, referenceId: 'reference', slot, text, language, checksum: hash(text),
  source: { id: slot === 'roman' ? 'original-roman' : slot, title: slot + ' edition', author: slot + ' author', kind: slot === 'roman' ? 'transliteration' : slot === 'original' ? 'original' : 'translation',
    url: 'https://example.org/source', review: 'review pending' } });

test('Bible English never masquerades as an original, and each language stays tied to its own witness', () => {
  const bible = getText('bible');
  const primary = { text: 'In the beginning', checksum: hash('In the beginning'), state: 'present' };
  const missing = verseLayers(bible, primary);
  assert.equal(missing.original, undefined);
  assert.equal(missing.roman, undefined);
  assert.equal(missing.english.text, primary.text);
  const original = layer('original', 'בְּרֵאשִׁית', 'he');
  const roman = layer('roman', 'bərēʾšīṯ', 'he-Latn');
  const alternate = layer('interpretation', 'At the beginning', 'en');
  const complete = verseLayers(bible, { ...primary, layers: [original, roman, alternate] });
  assert.equal(complete.original.text, original.text);
  assert.equal(complete.original.source.id, original.source.id);
  assert.equal(complete.roman.text, roman.text);
  assert.equal(complete.english.text, primary.text);
  assert.equal(complete.interpretations.length, 2);
  assert.equal(complete.interpretations[1].text, alternate.text);
});

test('Quran keeps exact Arabic separate from Roman and English, with Arabic and Aramaic labeled correctly', () => {
  const root = { text: 'بِسْمِ ٱللَّهِ', checksum: hash('بِسْمِ ٱللَّهِ'), layers: [layer('roman', 'Bismillāh', 'ar-Latn'), layer('english', 'In the name of Allah', 'en')] };
  const reading = verseLayers(getText('quran'), root);
  assert.equal(reading.original.text, root.text);
  assert.equal(reading.original.checksum, root.checksum);
  assert.equal(reading.roman.text, 'Bismillāh');
  assert.equal(reading.english.text, 'In the name of Allah');
  assert.equal(languageName('arc'), 'Aramaic');
  assert.equal(languageName('ar-Latn'), 'Arabic');
  for (const language of ['ar', 'he', 'arc']) assert.equal(textDirection(language), 'rtl');
  for (const language of ['ar-Latn', 'he-Latn', 'arc-Latn', 'grc', 'en']) assert.equal(textDirection(language), 'ltr');
});

test('companion reads bind selected reference and revision IDs and reject corrupted text or a changed edition', async () => {
  const sources = readingSources('quran');
  assert.ok(sources.length >= 3);
  const source = sources.find((entry) => entry.kind === 'transliteration');
  const text = 'Bismillāh';
  let corrupt = false, wrongRevision = false;
  const reader = { query: async (sql, values) => {
    if (sql.startsWith('SELECT id,checksum')) {
      assert.deepEqual(values, [sources.map((entry) => entry.revisionId), 'quran']);
      return sources.map((entry) => ({ id: entry.revisionId, checksum: wrongRevision ? 'changed' : entry.checksum, record_count: entry.recordCount }));
    }
    assert.match(sql, /r.target_reference_id=ANY\(\$1::text\[\]\)/);
    assert.match(sql, /u.revision_id=ANY\(\$2::text\[\]\)/);
    assert.deepEqual(values, [['selected-reference'], sources.map((entry) => entry.revisionId)]);
    return [{ id: 'stored-layer', revision_id: source.revisionId, source_key: '1/1', ordinal: 0, kind: 'transliteration',
      text, text_checksum: corrupt ? 'changed' : hash(text), metadata_json: '{"readingLayer":"roman","language":"ar-Latn"}', extras_json: '{}', target_reference_id: 'selected-reference' }];
  } };
  const [result] = await loadReadingLayers(reader, 'quran', ['selected-reference']);
  assert.equal(result.text, text);
  assert.equal(result.source.id, source.id);
  assert.equal(result.referenceId, 'selected-reference');
  corrupt = true;
  await assert.rejects(loadReadingLayers(reader, 'quran', ['selected-reference']), { code: 'CORPUS_INTEGRITY' });
  corrupt = false; wrongRevision = true;
  await assert.rejects(loadReadingLayers(reader, 'quran', ['selected-reference']), { code: 'READING_LAYERS_UNAVAILABLE' });
});

test('preferred originals always select their paired Roman witness and retain other editions', () => {
  const base = { text: 'WEB English', checksum: hash('WEB English') };
  const critical = layer('original', 'critical Greek', 'grc');
  const criticalRoman = layer('roman', 'critical Roman', 'grc-Latn');
  const preferred = { ...layer('original', 'majority Greek', 'grc'), priority: 'preferred', pairedSourceId: 'majority-roman',
    source: { ...critical.source, id: 'majority' } };
  const preferredRoman = { ...layer('roman', 'majority Roman', 'grc-Latn'), source: { ...criticalRoman.source, id: 'majority-roman' } };
  const reading = verseLayers(getText('bible'), { ...base, layers: [critical, preferredRoman, preferred, criticalRoman] });
  assert.equal(reading.original.text, 'majority Greek');
  assert.equal(reading.roman.text, 'majority Roman');
  assert.equal(reading.variants[0].original.text, 'critical Greek');
  assert.equal(reading.variants[0].roman.text, 'critical Roman');
  const unpaired = verseLayers(getText('bible'), { ...base, layers: [critical, preferredRoman, preferred] });
  assert.equal(unpaired.variants[0].roman, undefined);
});

test('a source-backed preferred WEB edition displays complete English and preserves the frozen edition in comparisons', () => {
  const text = 'The furnace of hell will be shown.';
  const current = { ...layer('english', text, 'en'), priority: 'preferred', sourceNotes: [{ kind: 'footnote', text: 'Latin Gehenna.' }] };
  const frozen = 'The furnace of shall be showed.';
  const item = { text: frozen, checksum: hash(frozen), state: 'present', layers: [current] };
  const reading = verseLayers(getText('bible'), item);
  assert.equal(reading.english.text, text);
  assert.equal(reading.english.source.id, current.source.id);
  assert.deepEqual(reading.english.sourceNotes, current.sourceNotes);
  assert.equal(reading.interpretations[0].text, text);
  assert.equal(reading.interpretations[1].text, frozen);
  assert.equal(item.text, frozen);
  assert.equal(item.checksum, hash(frozen));
});

test('KJV is primary without relabelling WEB or duplicating its comparison, including WEB omissions', () => {
  const kjv = { ...layer('interpretation', 'In the beginning God created the heaven and the earth.', 'en'),
    source: { ...layer('interpretation', '', 'en').source, id: PRIMARY_BIBLE_SOURCE, title: 'King James Version (1769)' } };
  const webText = 'In the beginning, God created the heavens and the earth.';
  const web = { text: webText, checksum: hash(webText), path: ['GEN', '1', '1'], state: 'present', layers: [kjv] };
  const before = structuredClone(web);
  const reading = verseLayers(getText('bible'), web);
  assert.equal(reading.english.text, kjv.text);
  assert.equal(reading.english.checksum, kjv.checksum);
  assert.equal(reading.english.source.id, PRIMARY_BIBLE_SOURCE);
  assert.equal(reading.interpretations.filter((entry) => entry.source.id === PRIMARY_BIBLE_SOURCE).length, 1);
  assert.equal(reading.interpretations[1].text, webText);
  assert.equal(reading.interpretations[1].source.title, 'World English Bible');
  assert.equal(reading.interpretations[1].checksum, web.checksum);
  assert.deepEqual(web, before);
  const omitted = verseLayers(getText('bible'), { ...web, path: ['ACT', '8', '37'], text: '', state: 'omitted' });
  assert.equal(omitted.english.text, kjv.text);
  assert.equal(omitted.interpretations.length, 1);
  assert.match(omitted.englishNotice, /KJV includes this verse/);
  const unavailable = verseLayers(getText('bible'), { ...web, text: '', state: 'omitted', layers: [] });
  assert.equal(unavailable.english, undefined);
  assert.equal(unavailable.interpretations.length, 0);
});

test('KJV preference retains current and frozen WEB readings; missing KJV uses explicitly labelled WEB', () => {
  const kjv = { ...layer('interpretation', 'KJV exact text', 'en'), source: { ...layer('interpretation', '', 'en').source, id: PRIMARY_BIBLE_SOURCE } };
  const current = { ...layer('english', 'Complete current WEB', 'en'), priority: 'preferred' };
  const item = { text: 'Frozen WEB', checksum: hash('Frozen WEB'), path: ['2ES', '7', '36'], state: 'present', layers: [current, kjv] };
  const selected = verseLayers(getText('bible'), item);
  assert.deepEqual(selected.interpretations.map((entry) => entry.text), ['KJV exact text', 'Complete current WEB', 'Frozen WEB']);
  const fallback = verseLayers(getText('bible'), { ...item, layers: [current] });
  assert.equal(fallback.english.text, current.text);
  assert.match(fallback.englishNotice, /KJV is not available/);
  assert.equal(fallback.interpretations[1].source.title, 'World English Bible');
  const heading = verseLayers(getText('bible'), { ...item, path: undefined, layers: [] });
  assert.equal(heading.english.source.title, 'World English Bible');
  assert.equal(heading.englishNotice, undefined);
});

test('vocalized qere is paired explicitly while ketiv and chapter context remain distinct', () => {
  const ketiv = layer('original', 'written ketiv', 'he');
  const ketivRoman = layer('roman', 'ketiv Roman', 'he-Latn');
  const qere = { ...ketiv, text: 'pointed qere', variantGroup: 'qere:0', variantKind: 'qere', pairedSourceId: 'qere-roman', source: { ...ketiv.source, id: 'qere' } };
  const qereRoman = { ...ketivRoman, text: 'qere Roman', variantGroup: 'qere:0', variantKind: 'qere', source: { ...ketivRoman.source, id: 'qere-roman' } };
  const context = { ...ketiv, text: 'Psalm title', context: 'source-heading', priority: 'preferred' };
  const reading = verseLayers(getText('bible'), { text: 'WEB', checksum: hash('WEB'), layers: [context, ketivRoman, qereRoman, ketiv, qere] });
  assert.equal(reading.original.text, 'pointed qere');
  assert.equal(reading.roman.text, 'qere Roman');
  assert.equal(reading.variants.length, 1);
  assert.equal(reading.variants[0].original.text, 'written ketiv');
  assert.equal(reading.variants[0].roman.text, 'ketiv Roman');
});
