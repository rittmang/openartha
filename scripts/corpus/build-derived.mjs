// Reproducible scratch output from frozen inputs. No source or runtime writes.
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { buildPassageSearchIndex } from '../../app/lib/search.ts';
const compiled = JSON.parse(await readFile('corpus/works/gita/records/root.json', 'utf8'));
const { verses, sources, corpusVersion: version } = compiled;
const escapeXml = value => value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
await mkdir('work/derived', { recursive: true });
const passageDigest = createHash('sha256').update(JSON.stringify(verses.map(({ canonicalRef, checksum, speaker }) => ({ canonicalRef, checksum, speaker })))).digest('hex');
await writeFile('work/derived/gita-search-index.json', JSON.stringify({ corpusVersion: version, passageDigest, passages: buildPassageSearchIndex(verses) }) + '\n');
const teiLines = [
  '<?xml version="1.0" encoding="UTF-8"?>',
  '<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:id="openartha-gita">',
  '  <teiHeader>',
  '    <fileDesc>',
  '      <titleStmt><title>Bhagavad Gita: Standard 700-verse research edition</title><editor>OpenArtha contributors</editor></titleStmt>',
  '      <publicationStmt><publisher>OpenArtha</publisher><availability><p>Source-specific rights are recorded in the accompanying rights manifest.</p></availability></publicationStmt>',
  '      <sourceDesc><listBibl>',
  ...sources.map((source) => `        <bibl xml:id="${source.id}"><title>${escapeXml(source.title)}</title><ref target="${escapeXml(source.url)}">source</ref></bibl>`),
  '      </listBibl></sourceDesc>',
  '    </fileDesc>',
  `    <revisionDesc><change when="${compiled.generatedAt.slice(0, 10)}">Generated ${version}; first review verified, second review pending.</change></revisionDesc>`,
  '  </teiHeader>',
  '  <text><body><div type="work" xml:id="gita">',
];
for (let chapter = 1; chapter <= 18; chapter += 1) {
  teiLines.push(`    <div type="chapter" n="${chapter}" xml:id="gita.${chapter}">`);
  for (const verse of verses.filter((item) => item.chapter === chapter)) {
    teiLines.push(`      <div type="verse" n="${verse.verse}" xml:id="${verse.canonicalRef}">`);
    teiLines.push(`        <ab type="text" xml:lang="sa-Deva">${escapeXml(verse.representations.devanagari)}</ab>`);
    teiLines.push(`        <ab type="transliteration" xml:lang="sa-Latn">${escapeXml(verse.representations.iast)}</ab>`);
    teiLines.push(`        <quote type="translation" xml:lang="en" source="#telang-1882">${escapeXml(verse.representations.english)}</quote>`);
    teiLines.push(`        <note type="speaker">${escapeXml(verse.speaker ?? 'Unknown')}</note>`);
    teiLines.push(`        <note type="review">${escapeXml(verse.translation.status)}</note>`);
    teiLines.push(`        <note type="checksum" subtype="sha256">${verse.checksum}</note>`);
    for (const variant of verse.variants) {
      teiLines.push(`        <app type="${variant.type}"><rdg wit="#vedic-scriptures">${escapeXml(variant.devanagari)}</rdg><note>${escapeXml(variant.note)}</note></app>`);
    }
    teiLines.push('      </div>');
  }
  teiLines.push('    </div>');
}
teiLines.push('  </div></body></text>', '</TEI>', '');
const tei = teiLines.join('\n');

await writeFile('work/derived/gita.xml', tei);
console.log(`Derived Gita search index and TEI for ${verses.length} passages.`);
