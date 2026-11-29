import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import test from 'node:test';
import { validateLayout } from '../scripts/corpus/validate-layout.mjs';
import { validateCatalogue, validateDocumentation, validateRepository, validateRuntimeSource } from '../scripts/corpus/validate-repository.mjs';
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

test('active runtime, tools, catalogues, assets and maintained links respect repository boundaries', async () => {
  await validateRepository();
});

test('maintained links cannot depend on ignored evidence present only in the local workspace', async () => {
  await mkdir('work', { recursive: true });
  const directory = await mkdtemp('work/documentation-link-test-');
  const file = join(directory, 'README.md');
  try {
    await writeFile(join(directory, 'evidence.txt'), 'Local audit evidence.');
    await writeFile(file, '[Evidence](./evidence.txt)');
    await assert.rejects(validateDocumentation([file]), /must target a tracked file or directory/);
    await writeFile(file, '[Missing guide](../../docs/missing-guide.md)');
    await assert.rejects(validateDocumentation([file]), /must target a tracked file or directory/);
    await writeFile(file, '[Guide](../../README.md) [Catalogues](../../corpus/catalogs/)');
    assert.equal(await validateDocumentation([file]), 1);
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
});

test('runtime boundaries reject re-exports, aliases, traversal and computed offline imports', () => {
  for (const source of [
    "export { default } from '@/corpus/works/gita/records/root.json'",
    "import corpus from '../../corpus/catalogs/../works/gita/records/root.json'",
    "const data = import('../../work/derived/gita-search-index.json')",
    "type Input = import('../../scripts/publication/offline-corpus.ts').Corpus",
    "const tool = require('../../scripts/corpus/model.mjs')",
    'const tool = import(selectedPath)',
  ]) assert.throws(() => validateRuntimeSource('app/lib/guard-fixture.ts', source), /forbidden runtime dependency|literal paths/);
  validateRuntimeSource('app/lib/guard-fixture.ts', "import pin from '@/corpus/publication/active.json'");
});

test('catalogues reject text bodies, oversized metadata and new bundled reference inventories', () => {
  for (const document of [{ records: [] }, { works: [{ id: 'new-text', text: 'body' }] }, { references: ['verse-1'] }]) {
    assert.throws(() => validateCatalogue('new-text.json', document, 100), /corpus body|per-reference inventories/);
  }
  assert.throws(() => validateCatalogue('new-text.json', {}, 1024 * 1024 + 1), /exceeds 1 MiB/);
  validateCatalogue('new-text.json', { source: { license: { text: 'Required license notice.' } } }, 100);
});

test('the documented Cloudflare secret files are ignored by Git', () => {
  const paths = ['.env', '.env.local', '.dev.vars', '.dev.vars.preview'];
  const ignored = execFileSync('git', ['check-ignore', '--no-index', '--stdin'], { input: paths.join('\n') + '\n', encoding: 'utf8' });
  assert.deepEqual(ignored.trim().split('\n'), paths);
});

test('historical database identities still verify against relocated frozen Gita input', async () => {
  const original = JSON.parse(await readFile('corpus/works/gita/records/root.json', 'utf8'));
  verifyPreservedDocument('corpus/gita/gita.json', original);
  const changed = structuredClone(original);
  changed.verses[0].representations.english += ' changed';
  assert.throws(() => verifyPreservedDocument('corpus/gita/gita.json', changed), /document changed/);
  assert.throws(() => verifyPreservedDocument('unknown.json', original), /Unindexed/);
});
