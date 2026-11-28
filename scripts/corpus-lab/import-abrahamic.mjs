/** Local, pinned-source Bible/Qur'an import experiment. No production I/O. */
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const CACHE = 'work/corpus-model/sources/abrahamic';
const WEB_COMMIT = '8b330654ade69f7c96268c761da18dc83a1f49b7';
const WEB_RIGHTS = `https://raw.githubusercontent.com/seven1m/open-bibles/${WEB_COMMIT}/README.md`;

const SOURCES = [
  {
    id: 'web', file: 'web.usfx.xml',
    url: `https://raw.githubusercontent.com/seven1m/open-bibles/${WEB_COMMIT}/eng-web.usfx.xml`,
    revision: WEB_COMMIT,
    sha256: '5ffa2626f170a109a4a96afc90775c06f0821cb4ba81ed34e63663e085708d68',
    rights: 'World English Bible: public domain; retain source identity and distinguish this pinned edition from subsequent WEB editions.',
    rightsUrl: WEB_RIGHTS,
  },
  {
    id: 'web-rights', file: 'web-README.md', url: WEB_RIGHTS, revision: WEB_COMMIT,
    sha256: 'aa607d1970046b18a4cc1a7b5fd935d87f43010aa6c3a2fa501fc5dc0859144a',
    rights: 'Repository source and per-edition rights catalog.', rightsUrl: WEB_RIGHTS,
  },
  {
    id: 'quran', file: 'quran-uthmani.xml',
    url: 'https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=xml&agree=true',
    revision: 'Tanzil Uthmani 1.1; SHA-256 pinned snapshot (upstream has no commit-addressed endpoint)',
    sha256: '203f0f1bf3158b1e5be4ab9f8f6870e570aab6d9a626fe6192a70b75d4afe0fd',
    rights: 'Tanzil Project, https://tanzil.net. CC BY 3.0 with upstream verbatim-text and notice-preservation terms. Exact upstream notice is retained in dataset metadata; Arabic text is never normalized or changed.',
    rightsUrl: 'https://tanzil.net/docs/text_license',
  },
  {
    id: 'quran-metadata', file: 'quran-data.xml',
    url: 'https://tanzil.net/res/text/metadata/quran-data.xml',
    revision: 'Tanzil Quran metadata 1.0; SHA-256 pinned snapshot',
    sha256: '8867c1d88191472adec9db694b3cd9f135b1a2ef580574d32cf888dcb22c5c7a',
    rights: 'Source declares copyright (C) 2008-2009 Tanzil.info and license cc-by; specific CC version is not supplied by this metadata file.',
    rightsUrl: 'https://tanzil.net/docs/quran_metadata',
  },
].map(({ file, ...source }) => ({ ...source, localPath: `${CACHE}/${file}` }));

const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');

/** Acquisition is explicit; import never downloads. URLs and expected hashes are fixed in code. */
export async function acquireAbrahamicSources() {
  await mkdir(resolve(ROOT, CACHE), { recursive: true });
  for (const source of SOURCES) {
    const path = resolve(ROOT, source.localPath);
    let bytes;
    try { bytes = await readFile(path); } catch (error) { if (error.code !== 'ENOENT') throw error; }
    if (bytes && digest(bytes) !== source.sha256) throw new Error(`Cached checksum mismatch: ${source.localPath}`);
    if (!bytes) {
      const response = await fetch(source.url, { signal: AbortSignal.timeout(90_000) });
      if (!response.ok) throw new Error(`Source acquisition failed (${response.status}): ${source.url}`);
      bytes = Buffer.from(await response.arrayBuffer());
      if (digest(bytes) !== source.sha256) throw new Error(`Upstream snapshot changed; refusing replacement: ${source.url}`);
      await writeFile(path, bytes);
    }
  }
  const manifest = { schemaVersion: 1, sources: SOURCES };
  await writeFile(resolve(ROOT, CACHE, 'sources.lock.json'), `${JSON.stringify(manifest, null, 2)}\n`);
  return manifest;
}

/** Offline parse with standard-library XML, fixed source invariants, and checksum verification. */
export async function importAbrahamicSources() {
  const manifest = JSON.parse(await readFile(resolve(ROOT, CACHE, 'sources.lock.json'), 'utf8'));
  if (JSON.stringify(manifest) !== JSON.stringify({ schemaVersion: 1, sources: SOURCES })) {
    throw new Error('Abrahamic source lock differs from importer pins; run explicit acquisition after review.');
  }
  for (const source of SOURCES) {
    if (digest(await readFile(resolve(ROOT, source.localPath))) !== source.sha256) {
      throw new Error(`Source checksum mismatch: ${source.localPath}`);
    }
  }
  const datasets = JSON.parse(execFileSync('python3', [resolve(ROOT, 'scripts/corpus-lab/import-abrahamic.py'), ROOT], {
    encoding: 'utf8', maxBuffer: 256 * 1024 * 1024,
  }));
  for (const dataset of datasets) {
    const source = SOURCES.find((item) => item.id === dataset.metadata.sourceId);
    dataset.source = { ...source };
    delete dataset.source.id;
    dataset.metadata.sourceManifest = manifest;
    const seen = new Set();
    for (const [order, record] of dataset.records.entries()) {
      if (record.order !== order || !record.key || seen.has(record.key)) {
        throw new Error(`Invalid record identity/order in ${dataset.id}: ${record.key}`);
      }
      if (typeof record.text !== 'string' || (!record.text && record.kind !== 'omission')) {
        throw new Error(`Missing display text in ${dataset.id}: ${record.key}`);
      }
      seen.add(record.key);
    }
  }
  return datasets;
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  if (process.argv.includes('--acquire')) await acquireAbrahamicSources();
  const datasets = await importAbrahamicSources();
  process.stdout.write(`${JSON.stringify(datasets.map(({ id, metadata, records }) => ({
    id, records: records.length, coverage: metadata.coverage, verification: metadata.verification,
  })), null, 2)}\n`);
}
