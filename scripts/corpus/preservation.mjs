import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import catalog from '../../corpus/archives/gita-preservation.json' with { type: 'json' };

export const canonical = value => JSON.stringify(value, (_, item) => item && typeof item === 'object' && !Array.isArray(item)
  ? Object.fromEntries(Object.keys(item).sort().map(key => [key, item[key]])) : item);
export const semanticHash = value => createHash('sha256').update(canonical(value)).digest('hex');
export function verifyPreservedDocument(path, value) {
  const expected = catalog.files[path];
  assert(expected, `Unindexed preservation document: ${path}`);
  assert.equal(semanticHash(value), expected.semanticSha256, `Reconstructed Gita document changed: ${path}`);
  if (expected.localPath) {
    const raw = readFileSync(expected.localPath, 'utf8');
    const local = expected.localPath.endsWith('.jsonl') ? raw.trimEnd().split('\n').map(JSON.parse) : JSON.parse(raw);
    assert.deepEqual(value, local, `Frozen Gita input differs from master: ${expected.localPath}`);
  }
}
