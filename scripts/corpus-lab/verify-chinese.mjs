import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { DatabaseSync } from 'node:sqlite';
import { importDiverseSources } from './import-diverse.mjs';
import { canonical, sha256 } from './model.mjs';
import { verifyChineseSearch } from './verify.mjs';

// Targeted verification of the actual saved integrated database, without
// rebuilding it or racing another adapter consuming the portable archive.
const reportPath = 'research/corpus-model/results.json';
const report = JSON.parse(await readFile(reportPath, 'utf8'));
const db = new DatabaseSync('work/corpus-model/reading.sqlite', { readOnly: true });
try {
  const datasets = await importDiverseSources();
  for (const dataset of datasets) {
    const revision = db.prepare('SELECT checksum FROM revisions WHERE edition_id=?').get(dataset.id);
    assert.equal(revision?.checksum, sha256(canonical(dataset)), `Saved input revision: ${dataset.id}`);
  }
  const chineseSearch = verifyChineseSearch(db, datasets);
  const result = { status: 'passed', checkedAt: new Date().toISOString(), releaseChecksum: report.releaseChecksum, chineseSearch };
  if (process.argv.includes('--update-report')) {
    report.chineseSearch = chineseSearch;
    report.verification.savedChineseSearchCheckedAt = result.checkedAt;
    await writeFile(reportPath, `${JSON.stringify(report, null, 2)}\n`);
  }
  process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
} finally { db.close(); }
