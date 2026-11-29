import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { filesBelow, validateLayout } from '../scripts/corpus/validate-layout.mjs';
import { verifyPreservedDocument } from '../scripts/corpus/preservation.mjs';

test('every work uses the same complete, checksummed input manifest', async () => {
  const works = await validateLayout();
  for (const required of ['bible', 'gita', 'quran']) assert(works.some(work => work.workId === required));
});

test('small Gita runtime catalogues are exact source projections', async () => {
  const json = async path => JSON.parse(await readFile(path, 'utf8'));
  for (const [catalog, input] of [['gita-commentary-authors', 'authors'], ['gita-commentary-source', 'source']]) {
    assert.deepEqual(await json(`corpus/catalogs/${catalog}.json`), await json(`corpus/works/gita/sources/commentaries/${input}.json`));
  }
  const metadata = await json('corpus/works/gita/records/root.json');
  delete metadata.verses;
  assert.deepEqual(await json('corpus/catalogs/gita-metadata.json'), metadata);
});

test('runtime code cannot import frozen corpus bodies, archives, or retired D1 code', async () => {
  for (const path of [...await filesBelow('app'), ...await filesBelow('components'), 'worker.ts']) {
    if (!/\.(ts|tsx)$/.test(path)) continue;
    const source = await readFile(path, 'utf8');
    assert.doesNotMatch(source, /corpus\/(?:works|archives)|work\/(?:derived|archives)|drizzle|D1Database|env\.DB\b/, path);
    for (const match of source.matchAll(/(?:from\s*|import\s*\()['"]([^'"]+)['"]/g)) {
      assert.doesNotMatch(match[1], /(?:scripts|db)\//, path);
    }
  }
  const config = await readFile('wrangler.jsonc', 'utf8');
  assert.doesNotMatch(config, /d1_databases|migrations_dir/);
});

test('historical database identities still verify against relocated frozen Gita input', async () => {
  const original = JSON.parse(await readFile('corpus/works/gita/records/root.json', 'utf8'));
  verifyPreservedDocument('corpus/gita/gita.json', original);
  const changed = structuredClone(original);
  changed.verses[0].representations.english += ' changed';
  assert.throws(() => verifyPreservedDocument('corpus/gita/gita.json', changed), /document changed/);
  assert.throws(() => verifyPreservedDocument('unknown.json', original), /Unindexed/);
});
