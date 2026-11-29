import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readdir, readFile, writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';

export async function filesBelow(directory) {
  const files = [];
  for (const item of await readdir(directory, { withFileTypes: true })) {
    const path = `${directory}/${item.name}`;
    assert(!item.isSymbolicLink(), `Corpus inputs must be regular files: ${path}`);
    if (item.isDirectory()) files.push(...await filesBelow(path));
    else if (item.isFile()) files.push(path);
  }
  return files.sort();
}
const sha256 = value => createHash('sha256').update(value).digest('hex');
export async function validateLayout({ update = false } = {}) {
  const allowed = ['README.md', 'archives', 'catalogs', 'publication', 'works'];
  for (const item of await readdir('corpus')) assert(allowed.includes(item), `Unexpected corpus root: ${item}`);
  const summary = [];
  for (const workId of (await readdir('corpus/works')).sort()) {
    assert.match(workId, /^[a-z][a-z0-9-]*$/);
    const directory = `corpus/works/${workId}`;
    for (const item of await readdir(directory)) assert(['manifest.json', 'records', 'sources'].includes(item), `Unexpected work input: ${directory}/${item}`);
    const manifestPath = `${directory}/manifest.json`;
    const manifest = JSON.parse(await readFile(manifestPath, 'utf8'));
    assert.equal(manifest.schemaVersion, 1);
    assert.equal(manifest.workId, workId);
    assert.equal(manifest.authority, 'postgresql');
    assert(manifest.title && manifest.description);
    assert(Array.isArray(manifest.readingCompanions));
    const actual = [];
    for (const role of ['records', 'sources']) {
      const files = await filesBelow(`${directory}/${role}`);
      assert(files.length, `Missing ${role}: ${workId}`);
      for (const path of files) {
        const bytes = await readFile(path);
        actual.push({ path: path.slice(directory.length + 1), role, bytes: bytes.length, sha256: sha256(bytes) });
      }
    }
    if (update) {
      manifest.inputs = actual;
      await writeFile(manifestPath, JSON.stringify(manifest, null, 2) + '\n');
    } else assert.deepEqual(manifest.inputs, actual, `${workId}: input inventory changed; review source changes and run pnpm corpus:index-inputs.`);
    assert.equal(new Set(manifest.readingCompanions).size, manifest.readingCompanions.length);
    for (const input of manifest.readingCompanions) {
      assert(actual.some(file => file.role === 'records' && file.path === input), `Unknown companion: ${workId}/${input}`);
      const document = JSON.parse(await readFile(`${directory}/${input}`, 'utf8'));
      assert.equal(document.work, workId, `Companion work mismatch: ${input}`);
    }
    summary.push({ workId, files: actual.length, bytes: actual.reduce((sum, file) => sum + file.bytes, 0) });
  }
  return summary;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(JSON.stringify(await validateLayout({ update: process.argv.includes('--update') }), null, 2));
}
