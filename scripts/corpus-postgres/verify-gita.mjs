import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { importPortable } from '../corpus-lab/portable.mjs';
import { exportDataset } from '../corpus-lab/model.mjs';
import { verifyGitaRoundTrip } from '../corpus-lab/import-gita.mjs';

const directory = path.resolve(process.argv[2]);
const portable = path.resolve(process.argv[3]);
const target = path.resolve(process.argv[4]);
const release = JSON.parse(await readFile(path.join(directory, 'release.json'), 'utf8'));
const { db, counts } = await importPortable(portable, target, release.portableSha256);
try {
  assert.deepEqual(counts, release.counts);
  const datasets = db.prepare('SELECT edition_id, id FROM revisions ORDER BY id').all()
    .map((row) => exportDataset(db, row.edition_id, row.id));
  const report = await verifyGitaRoundTrip(datasets);
  await writeFile(`${target}.verification.json`, `${JSON.stringify(report, null, 2)}\n`);
  process.stdout.write(`${JSON.stringify(report)}\n`);
} finally {
  db.close();
}
