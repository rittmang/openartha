import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

const run = promisify(execFile);
const cache = 'work/corpus-model/sources/diverse';
const raw = (repo, revision, path) => `https://raw.githubusercontent.com/${repo}/${revision}/${path}`;
const greekRevision = 'dacb04909e43dc47738828d33cc3d2b0635bc54c';
const latinRevision = '192fef80a2fd785a389e6584ca2315fd1f80a94e';
const chineseRevision = '8ebac86d00719479db5777dc6cd77ba111c3067a';

export const diverseSourceLock = {
  schema: 'openartha-local-source-lock-v1',
  scope: 'Local research only; no publication approval or production import.',
  sources: [
    {
      id: 'iliad', repository: 'PerseusDL/canonical-greekLit', revision: greekRevision,
      url: raw('PerseusDL/canonical-greekLit', greekRevision, 'data/tlg0012/tlg001/tlg0012.tlg001.perseus-grc2.xml'),
      localPath: `${cache}/iliad.xml`,
      sha256: 'cd74db353d411844774d7a6b5d870084967e6f7b082a30ea5be86f9e164bd71b',
      bytes: 2043739,
      rights: 'Perseus XML header and repository license: CC BY-SA 4.0. Credit Perseus Digital Library, identify and link this edition/repository, and offer corrections to Perseus as requested by its header. This experiment imports complete Book 1 only, not all 24 books.',
      rightsUrl: raw('PerseusDL/canonical-greekLit', greekRevision, 'license.md'),
      rightsEvidence: 'teiHeader/fileDesc/publicationStmt/availability and pinned greek-license.txt',
    },
    {
      id: 'aeneid', repository: 'PerseusDL/canonical-latinLit', revision: latinRevision,
      url: raw('PerseusDL/canonical-latinLit', latinRevision, 'data/phi0690/phi003/phi0690.phi003.perseus-lat2.xml'),
      localPath: `${cache}/aeneid.xml`,
      sha256: '91a1882ad5c348c86120f5af374d38f2e35a18c044e077323ebb5aaa885dd09b',
      bytes: 695038,
      rights: 'Perseus repository license: CC BY-SA 4.0; XML revision history describes the underlying 1881 Greenough text as public domain. Preserve edition/editor/Perseus attribution and repository share-alike conditions. This experiment imports complete Book 1 only, not all 12 books.',
      rightsUrl: raw('PerseusDL/canonical-latinLit', latinRevision, 'license.md'),
      rightsEvidence: 'pinned latin-license.txt; XML sourceDesc and revisionDesc',
    },
    {
      id: 'diamond', repository: 'cbeta-org/xml-p5', revision: chineseRevision,
      url: raw('cbeta-org/xml-p5', chineseRevision, 'T/T08/T08n0235.xml'),
      localPath: `${cache}/diamond.xml`,
      sha256: '45c5103fa03a6f12338cb7c5680a7b9a82e034c661ea9687e4b9f99540adea55',
      bytes: 60525,
      rights: 'CBETA XML header: Available for non-commercial use when distributed with this header intact. Local research only; do not publish this cached text or generated text records as an unrestricted corpus. No broad open license is inferred.',
      rightsUrl: raw('cbeta-org/xml-p5', chineseRevision, 'T/T08/T08n0235.xml'),
      rightsEvidence: 'teiHeader/fileDesc/publicationStmt/availability; intact header in cached XML',
    },
    ...[
      ['greek-license', 'PerseusDL/canonical-greekLit', greekRevision],
      ['latin-license', 'PerseusDL/canonical-latinLit', latinRevision],
    ].map(([id, repository, revision]) => ({
      id, repository, revision, url: raw(repository, revision, 'license.md'),
      localPath: `${cache}/${id}.txt`, bytes: 18625,
      sha256: 'ccf0e8ce183761bf82700126cc45a4e907b2cede024e65e3fef5c2338b9b7063',
      rights: 'Repository CC BY-SA 4.0 license evidence.',
      rightsUrl: raw(repository, revision, 'license.md'),
    })),
  ],
};

const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');

function checkBytes(source, bytes) {
  if (bytes.length !== source.bytes || digest(bytes) !== source.sha256) {
    throw new Error(`Pinned source integrity failure: ${source.id}`);
  }
}

/** Explicit online phase. Never follows an unpinned branch or silently repins. */
export async function acquireDiverseSources() {
  await mkdir(cache, { recursive: true });
  for (const source of diverseSourceLock.sources) {
    let bytes;
    try { bytes = await readFile(source.localPath); } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
    if (!bytes) {
      const response = await fetch(source.url);
      if (!response.ok) throw new Error(`Acquire ${source.id}: HTTP ${response.status}`);
      bytes = Buffer.from(await response.arrayBuffer());
      checkBytes(source, bytes);
      await writeFile(source.localPath, bytes, { flag: 'wx' });
    }
    checkBytes(source, bytes);
  }
  await writeFile(`${cache}/source-lock.json`, `${JSON.stringify(diverseSourceLock, null, 2)}\n`);
  return diverseSourceLock;
}

/** Offline phase. Reads only verified pinned bytes; Python uses XML stdlib. */
export async function importDiverseSources() {
  const savedLock = JSON.parse(await readFile(`${cache}/source-lock.json`, 'utf8'));
  if (JSON.stringify(savedLock) !== JSON.stringify(diverseSourceLock)) {
    throw new Error('Diverse source lock does not match committed pin definitions; run explicit acquisition.');
  }
  for (const source of diverseSourceLock.sources) checkBytes(source, await readFile(source.localPath));
  const helper = resolve(dirname(fileURLToPath(import.meta.url)), 'parse-diverse.py');
  const { stdout } = await run('python3', [helper, `${cache}/source-lock.json`], { maxBuffer: 32 * 1024 * 1024 });
  const datasets = JSON.parse(stdout);
  for (const dataset of datasets) {
    if (!dataset.records.length) throw new Error(`Empty import: ${dataset.id}`);
    const keys = new Set();
    dataset.records.forEach((record, order) => {
      if (record.order !== order || keys.has(record.key) || typeof record.text !== 'string') {
        throw new Error(`Invalid record ordering/key/text in ${dataset.id}: ${record.key}`);
      }
      keys.add(record.key);
    });
  }
  return datasets;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv.includes('--acquire')) await acquireDiverseSources();
  const datasets = await importDiverseSources();
  console.log(JSON.stringify(datasets.map(({ id, records, metadata }) => ({
    id, records: records.length, coverage: metadata.coverage,
  })), null, 2));
}
