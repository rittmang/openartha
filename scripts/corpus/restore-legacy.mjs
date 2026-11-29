// Reproduce the one-time D1 → six-table migration in an isolated scratch tree.
// This does not restore any retired code or assets to the working repository.
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import preservation from '../../corpus/archives/gita-preservation.json' with { type: 'json' };

const directory = 'work/legacy-gita';
const marker = `${directory}/.baseline`;
const baseline = `${preservation.baselineCommit}:gita-preservation/1`;
if (existsSync(marker) && readFileSync(marker, 'utf8') === baseline) {
  console.log(`Historical migration inputs available at ${directory}.`);
} else {
  if (existsSync(directory)) throw new Error(`Preserve the unexpected ${directory} before retrying.`);
  try {
    execFileSync('git', ['cat-file', '-e', `${preservation.baselineCommit}^{commit}`], { stdio: 'pipe' });
  } catch {
    throw new Error(`Historical replay needs Git commit ${preservation.baselineCommit}. Fetch repository history explicitly, then retry; no remote access is performed here.`);
  }
  const temporary = `${directory}.tmp`;
  if (existsSync(temporary)) throw new Error(`Preserve the unexpected ${temporary} before retrying.`);
  mkdirSync(temporary, { recursive: true });
  try {
    const archive = execFileSync('git', ['archive', preservation.baselineCommit, 'corpus/gita', 'corpus/gita-commentaries', 'corpus/gita-translations', 'public/data', 'drizzle'], { maxBuffer: 512 * 1024 * 1024 });
    const result = spawnSync('tar', ['-x', '-C', temporary], { input: archive });
    if (result.status !== 0) throw new Error('Historical input extraction failed');
    writeFileSync(`${temporary}/.baseline`, baseline);
    renameSync(temporary, directory);
  } finally { rmSync(temporary, { recursive: true, force: true }); }
  console.log(`Restored isolated historical migration inputs at ${directory}.`);
}
