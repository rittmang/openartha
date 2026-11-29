// Offline publication inputs; ordinary readers never import this module.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';
import { pathToFileURL } from 'node:url';
import archive from '../../corpus/archives/gita-downloads.json' with { type: 'json' };

export const downloadDirectory = 'work/archives/gita-downloads';
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
export async function verifyDownloads({ restore = false, index = archive, directory = downloadDirectory } = {}) {
  for (const file of index.files) {
    assert.match(file.path, /^data\/[a-z][a-z0-9.-]*\/[a-zA-Z0-9][a-zA-Z0-9.-]*$/);
    const path = `${directory}/${file.path.slice(5)}`;
    let bytes = await readFile(path).catch(error => {
      if (error.code !== 'ENOENT') throw error;
    });
    if (bytes && bytes.length === file.bytes && digest(bytes) === file.sha256) continue;
    if (!restore) throw new Error(`Missing or changed archive ${file.path}; run pnpm corpus:restore-downloads.`);
    const response = await fetch(`${index.origin}/pub/${index.release}/downloads/${file.path}`);
    assert.equal(response.status, 200, `Unavailable archive ${file.path}`);
    bytes = Buffer.from(await response.arrayBuffer());
    assert.equal(bytes.length, file.bytes, `Archive size ${file.path}`);
    assert.equal(digest(bytes), file.sha256, `Archive checksum ${file.path}`);
    await mkdir(dirname(path), { recursive: true });
    try {
      await writeFile(`${path}.tmp`, bytes);
      await rename(`${path}.tmp`, path);
    } finally { await rm(`${path}.tmp`, { force: true }); }
  }
  return index.files;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const files = await verifyDownloads({ restore: process.argv[2] === 'restore' });
  console.log(`Verified ${files.length} immutable downloads (${archive.release}).`);
}
