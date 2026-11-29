// Read-only application/database integration, explicitly before Worker release.
// URLs are private file inputs; errors never include credentials or passage text.
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { parseEnv } from 'node:util';
import { createHash } from 'node:crypto';
import { createWebsiteReader } from '../../app/lib/reading-assembler.ts';
import { postgresReader } from '../../app/lib/v3/postgres.ts';
import { currentRelease } from '../../app/lib/v3/core.ts';
import { createApi } from '../../app/lib/v3/api.ts';
import { getText } from '../../app/lib/text-catalog.ts';
import { verseLayers } from '../../app/lib/verse-layers.ts';

const [filename, output, localFlag] = process.argv.slice(2);
const local = localFlag === '--local-fixture';
assert(!localFlag || local, 'Only --local-fixture is supported as a third argument');
assert(filename && output, 'Provide private dotenv path and a new receipt path');
const env = parseEnv(readFileSync(filename, 'utf8'));
const value = env.OPENARTHA_DATABASE_URL || env.DATABASE_ADMIN_URL || env.PLANETSCALE_ADMIN_DATABASE_URL || env.DATABASE_URL || env.PLANETSCALE_DATABASE_URL;
const url = new URL(value);
if (!local) url.port = '5432';
const target = createHash('sha256').update(`${url.hostname}:${url.port}/${decodeURIComponent(url.pathname.slice(1))}`).digest('hex');
assert.equal(target, local ? '18de5efd5279b870d76e4dcd1db34bd438c5b058947e9e3279566a039301371e' : '4935a4a8d6b2eb69e5ff04886c148c6f49759a758504e741397f79a72c6f0d4b', 'Unexpected destination');
if (local) assert.equal(decodeURIComponent(url.username), 'v3_reader', 'Use the read-only fixture role');
const openRaw = postgresReader(() => url.toString());
const open = async (release) => {
  const session = await openRaw(release);
  return { ...session, reader: { query: async (sql, values = []) => {
    try { return await session.reader.query(sql, values); }
    catch (error) {
      writeFileSync('work/reading-layers/slow-query.json', JSON.stringify({ sql, values }, null, 2));
      throw error;
    }
  } } };
};
const read = createWebsiteReader(open);
const cases = [
  ['bible', ['GEN', '1', '1']],
  ['bible', ['GEN', '31', '47']],
  ['bible', ['MAT', '6', '13']],
  ['bible', ['JHN', '5', '4']],
  ['bible', ['NEH', '7', '68']],
  ['bible', ['2ES', '7', '36']],
  ['bible', ['PSA', '3', '1']],
  ['quran', ['1', '1']],
  ['quran', ['2', '255']],
];
const results = [];
let active = 'initialization';
try {
  for (const [work, path] of cases) {
    active = `${work}/${path.join('/')}`;
    const page = await read(work, 'passages', { path: JSON.stringify(path), scope: 'exact', limit: '1', layers: '1' });
    const item = page.data[0];
    assert(item, 'Missing hosted passage');
    const layers = verseLayers(getText(work), item);
    assert(layers.original?.text && layers.roman?.text && layers.english?.text, 'Incomplete hosted reading');
    if (path.join('/') === '2ES/7/36') assert.match(layers.english.text, /the furnace of hell will be shown/i, 'Current WEB companion unavailable');
    if (path.join('/') === 'NEH/7/68') assert(layers.original.language.startsWith('la'), 'Transmitted Latin not selected');
    if (work === 'quran' || ['GEN','MAT','JHN','PSA'].includes(path[0])) assert(layers.interpretations.some((item) => item.kind === 'commentary'), 'Commentary unavailable');
    results.push({ work, path, original: layers.original.language, roman: true, english: true, interpretations: layers.interpretations.length });
  }
  for (const [work, path] of [['bible', ['GEN','1']], ['quran', ['2']]]) {
    active = `${work}/${path.join('/')}`;
    const page = await read(work, 'passages', { path: JSON.stringify(path), scope: 'section', limit: '50', layers: '1' });
    assert(page.data.length >= 31, 'Incomplete hosted chapter');
    for (const item of page.data) {
      const layers = verseLayers(getText(work), item);
      assert(layers.original?.text && layers.roman?.text && layers.english?.text, 'Incomplete chapter card');
    }
    if (work === 'quran') assert(page.data.some((item) => item.label?.includes('basmala') && item.layers?.some((layer) => layer.slot === 'english')), 'Opening English companion unavailable');
    results.push({ work, path, cards: page.data.length });
  }
  const api = createApi(open);
  active = 'gita/1/1';
  const gita = await api(new URL('https://openartha.local/api/v3/works/gita/versions/gita-devanagari/passages?path=%5B%221%22%2C%221%22%5D&scope=exact&limit=1'));
  assert(gita.data?.[0]?.text, 'Gita API unavailable');
  const receipt = { status: 'passed', phase: local ? 'local-rehearsal' : 'before-worker-deployment', readOnly: true, browserUsed: false, release: currentRelease.id, targetFingerprint: target, cases: results, gitaApi: true };
  writeFileSync(output, JSON.stringify(receipt, null, 2) + '\n', { flag: 'wx' });
  console.log(JSON.stringify(receipt));
} catch (error) {
  console.error(JSON.stringify({ status: 'failed', location: active, completed: results.length, code: error.code || error.name, message: error instanceof assert.AssertionError ? error.message : 'Read-only hosted integration failed; credentials and content omitted.' }));
  process.exitCode = 1;
}
