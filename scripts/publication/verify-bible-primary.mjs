// Audit actual publication bytes independently of the UI's verse selection code.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';

const directory = process.argv[2] || JSON.parse(readFileSync('work/publication/current-build.json')).directory;
const manifest = JSON.parse(readFileSync(directory + '/upload-manifest.json'));
const objects = new Map(manifest.objects.map((entry) => [entry.key.replace(`pub/${manifest.release}/`, ''), entry]));
const sha = (value) => createHash('sha256').update(value).digest('hex');
function read(key) {
  const entry = objects.get(key);
  assert(entry, `Missing object: ${key}`);
  const raw = gunzipSync(readFileSync(directory + '/' + entry.file));
  assert.equal(sha(raw), entry.decodedSha256);
  return raw.toString();
}
const decode = (value) => value.replace(/<!--.*?-->/gs, '').replace(/&(#x[\da-f]+|#\d+|amp|lt|gt|quot|apos);/gi, (_, entity) => {
  if (entity.startsWith('#x')) return String.fromCodePoint(parseInt(entity.slice(2), 16));
  if (entity.startsWith('#')) return String.fromCodePoint(Number(entity.slice(1)));
  return { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" }[entity];
});
const codes = 'GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV'.split(' ');
const sourceBytes = readFileSync('work/reading-layers/bible/KJV.json');
const sourceInfo = JSON.parse(readFileSync('corpus/reading-layers/manifest.json')).works.bible.sources.find((source) => source.id === 'kjv-1769');
assert.equal(sha(sourceBytes), sourceInfo.sha256);
const source = new Map();
for (const [i, book] of JSON.parse(sourceBytes).books.entries()) for (const chapter of book.chapters) for (const verse of chapter.verses) {
  source.set([codes[i], chapter.chapter, verse.verse].join('/'), verse.text);
}
const routes = JSON.parse(readFileSync(directory + '/routes.json')).filter(([path]) => /^\/bible\/[A-Z0-9]+\/\d+(?:\/[\d-]+)?$/.test(path));
const seen = new Set(), selected = new Set(), fallbacks = [], omitted = [];
let details = 0, chapters = 0, kjvOccurrences = 0, webOccurrences = 0, preservedComparisons = 0;
for (const [path, search] of routes) {
  const parts = path.split('/').slice(2), exact = parts.length === 3;
  const query = { path: JSON.stringify(parts), scope: exact ? 'exact' : 'section', limit: exact ? '1' : '50', layers: '1', ...(search.cursor ? { cursor: search.cursor } : {}) };
  const page = JSON.parse(read('read/' + sha(JSON.stringify(['bible', 'passages', Object.entries(query).sort(([a], [b]) => a.localeCompare(b))])) + '.json'));
  const html = read('html/' + sha(JSON.stringify([path, Object.entries(search).sort(([a], [b]) => a.localeCompare(b))])) + '.html');
  const cards = exact ? [] : [...html.matchAll(/<article class="passage-card layered-passage-card" data-reference="([^"]+)">([\s\S]*?)<\/article>/g)];
  if (exact) details++; else { chapters++; assert.equal(cards.length, page.data.filter((item) => item.path).length); }
  for (const item of page.data.filter((item) => item.path)) {
    const key = item.path.join('/');
    const layers = (item.layers || []).filter((layer) => !layer.context);
    const kjv = layers.find((layer) => layer.source.id === 'kjv-1769' && layer.slot === 'interpretation');
    const current = layers.find((layer) => layer.slot === 'english' && layer.priority === 'preferred');
    const english = kjv || current || (item.state !== 'omitted' ? { text: item.displayText || item.text } : undefined);
    const body = exact ? html.match(/<section aria-labelledby="translation-title" data-layer="english">([\s\S]*?)<\/section>/)?.[1]
      : cards.find((card) => decode(card[1]) === JSON.stringify(item.path))?.[2];
    assert(body, `Missing English section: ${path}`);
    const rendered = body.match(exact ? /<blockquote[^>]*>([\s\S]*?)<\/blockquote>/ : /<p class="passage-english"[^>]*>([\s\S]*?)<\/p>/);
    if (english) assert.equal(decode(rendered?.[1] || ''), english.text, `Wrong primary English: ${path}/${key}`);
    else assert.equal(rendered, null, `Omission rendered as an English verse: ${path}`);
    if (kjv) {
      assert.equal(kjv.text, source.get(key), `KJV differs from pinned source: ${key}`);
      assert.equal(kjv.checksum, sha(kjv.text));
      assert(body.includes('King James Version (1769)'), `Missing KJV label: ${path}`);
      selected.add(key); kjvOccurrences++;
      if (item.state === 'omitted') assert((exact ? html : body).includes('KJV includes this verse'), `Undisclosed WEB omission: ${path}`);
    } else if (english) {
      assert(body.includes('World English Bible'), `Unlabelled WEB fallback: ${path}`);
      webOccurrences++;
    }
    if (exact) {
      const comparisons = [...html.matchAll(/<article class="witness-reading [^"]*" data-source="([^"]+)">([\s\S]*?)<\/article>/g)].map((match) => ({ source: decode(match[1]), text: decode(match[2].match(/<p class="witness-text"[^>]*>([\s\S]*?)<\/p>/)?.[1] || '') }));
      assert.equal(comparisons.filter((entry) => entry.source === 'kjv-1769').length, kjv ? 1 : 0, `Duplicate or missing KJV comparison: ${path}`);
      for (const layer of layers.filter((layer) => layer.slot === 'interpretation' || layer.slot === 'english' && layer.priority === 'preferred')) {
        assert(comparisons.some((entry) => entry.source === layer.source.id && entry.text === layer.text), `Lost comparison: ${path}/${layer.source.id}`);
        preservedComparisons++;
      }
      if (item.state !== 'omitted') assert(comparisons.some((entry) => entry.text === (item.displayText || item.text) && entry.source !== 'kjv-1769'), `Lost WEB comparison: ${path}`);
      if (!seen.has(key)) {
        seen.add(key);
        if (!kjv && english) fallbacks.push(key);
        if (item.state === 'omitted') omitted.push({ reference: key, hasKjv: Boolean(kjv) });
      }
    }
  }
}
assert.equal(seen.size, 37654 + 17); // Canonical readings plus preserved numeric aliases.
assert.equal(selected.size, 31100);
assert.equal(source.size, 31102);
const sourceReferencesOutsideCatalogue = [...source.keys()].filter((key) => !selected.has(key));
assert.deepEqual(sourceReferencesOutsideCatalogue, ['ROM/16/26', 'ROM/16/27']);
const report = { status: 'passed', publication: manifest.release, details, chapters, uniqueReferences: seen.size,
  primaryKjvReferences: selected.size, kjvHtmlOccurrences: kjvOccurrences, webFallbackHtmlOccurrences: webOccurrences,
  preservedComparisonOccurrences: preservedComparisons, webFallbackReferences: fallbacks, editionOmissions: omitted,
  sourceReferencesOutsideCatalogue, sourceChecksum: sha(sourceBytes), browserUsed: false, databaseWrites: false };
writeFileSync(directory + '/bible-primary-verification.json', JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify({ ...report, webFallbackReferences: fallbacks.length }));
