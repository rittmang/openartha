// Non-browser presentation audit against the generated HTML, plus an exact
// comparison of reading JSON with the publications preceding this UI change.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';

const directory = process.argv[2] || JSON.parse(readFileSync('work/publication/current-build.json')).directory;
const baselineDirectories = process.argv.slice(3);
assert(baselineDirectories.length, 'Provide the baseline publication directories');
const manifest = JSON.parse(readFileSync(directory + '/upload-manifest.json'));
const baseline = new Map();
for (const root of baselineDirectories) {
  const previous = JSON.parse(readFileSync(root + '/upload-manifest.json'));
  for (const object of previous.objects) {
    const key = object.key.replace(`pub/${previous.release}/`, '');
    if (key.startsWith('read/')) baseline.set(key, object.decodedSha256);
  }
}
const sha = (value) => createHash('sha256').update(value).digest('hex');
const decode = (value) => value.replace(/<!--.*?-->/gs, '').replace(/&(#x[\da-f]+|#\d+|amp|lt|gt|quot|apos);/gi, (_, entity) => {
  if (entity.startsWith('#x')) return String.fromCodePoint(parseInt(entity.slice(2), 16));
  if (entity.startsWith('#')) return String.fromCodePoint(Number(entity.slice(1)));
  return { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" }[entity];
});
let readingsUnchanged = 0, detailPages = 0, primarySections = 0, comparisonDetails = 0;
const works = {};
for (const object of manifest.objects) {
  const key = object.key.replace(`pub/${manifest.release}/`, '');
  if (key.startsWith('read/')) {
    assert.equal(object.decodedSha256, baseline.get(key), `Reading data changed: ${key}`);
    readingsUnchanged++;
    continue;
  }
  if (!key.startsWith('html/')) continue;
  const bytes = gunzipSync(readFileSync(directory + '/' + object.file));
  assert.equal(sha(bytes), object.decodedSha256);
  const html = bytes.toString();
  if (!html.includes('layered-verse-page')) continue;
  const work = html.match(/rel="canonical" href="https:\/\/openartha\.rittmang\.xyz\/(bible|quran)\//)?.[1];
  assert(work, 'Unknown layered reading work');
  works[work] = (works[work] || 0) + 1;
  const primary = html.match(/<article class="detail-verse"[^>]*>([\s\S]*?)<\/article>/)?.[1];
  assert(primary, 'Missing primary reading');
  assert.equal((primary.match(/<section /g) || []).length, 3);
  assert(!primary.includes('<details'), 'Move primary notes out of the text sections');
  assert(!primary.includes('<br'), 'Inline source/review boilerplate in the primary text');
  assert(!primary.includes('SHA-256'), 'Primary text shows checksum metadata');
  // Any paragraph other than an actual text body must be a short missing state.
  for (const paragraph of primary.matchAll(/<p[^>]*class="alignment-note"[^>]*>([\s\S]*?)<\/p>/g)) {
    const value = decode(paragraph[1]);
    assert(['Omitted in the aligned witness.', 'Original-language text unavailable.', 'Roman reading unavailable.', 'Omitted in this edition.', 'English translation unavailable.'].includes(value), `Verbose inline explanation: ${value}`);
  }
  for (const phrase of ['Roman letters help', 'Source-backed machine alignment', 'KJV includes this verse', 'KJV is not available at this reference', 'SHA-256']) {
    assert(!primary.includes(phrase), `Reading contains metadata: ${phrase}`);
  }
  const details = html.match(/<details class="reader-source" id="verse-sources">([\s\S]*)<\/details>/)?.[1];
  assert(details?.startsWith('<summary>Sources and reading notes</summary>'), 'Reading sources must be closed by default');
  assert(details.includes('Roman letters help you follow the source language'), 'Pronunciation guidance lost');
  assert(details.includes('Edition &amp; source'), 'Edition provenance lost');
  const credits = [...details.matchAll(/data-reading-source="([^"]+)"/g)].map((match) => decode(match[1]));
  const hasOriginal = primary.includes('class="detail-original"');
  const hasRoman = primary.includes('class="detail-iast"');
  const hasEnglish = primary.includes('<blockquote');
  assert.equal(credits.length, Number(hasOriginal) + Number(hasRoman) + Number(hasEnglish));
  for (const comparison of html.matchAll(/<article class="witness-reading [^"]*" data-source="[^"]+">([\s\S]*?)<\/article>/g)) {
    assert(comparison[1].includes('<details class="reader-evidence"><summary>Source details</summary>'), 'Comparison metadata must be expandable');
    comparisonDetails++;
  }
  primarySections += 3;
  detailPages++;
}
assert.equal(readingsUnchanged, baseline.size);
assert.equal(detailPages, 43907);
assert.deepEqual(works, { bible: 37671, quran: 6236 });
const report = { status: 'passed', publication: manifest.release, browserUsed: false, detailPages, works,
  primarySections, comparisonDetails, readingJsonObjectsUnchanged: readingsUnchanged,
  sourceGuidancePreserved: true, metadataClosedByDefault: true };
writeFileSync(directory + '/clean-reading-verification.json', JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify(report));
