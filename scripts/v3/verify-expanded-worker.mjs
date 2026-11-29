// Small runtime integration gate; complete independent data coverage lives in
// audit-expanded-http.py. This runs only against a locally built Worker preview.
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const base = process.env.OPENARTHA_V3_BASE_URL || 'http://localhost:5175';
assert.ok(['localhost', '127.0.0.1', '[::1]'].includes(new URL(base).hostname));
const release = JSON.parse(await readFile('corpus/catalogs/releases/expanded-public.json', 'utf8'));
const db = new DatabaseSync('work/corpus-postgres/expanded/union.sqlite', { readOnly: true });
const calls = [];
async function get(path, status = 200) {
  const started = performance.now(), response = await fetch(`${base}${path}`, { headers: { Origin: 'https://example.test' } });
  const body = await response.json();
  assert.equal(response.status, status, JSON.stringify(body));
  assert.equal(response.headers.get('access-control-allow-origin'), '*');
  if (status === 200) assert.equal(body.meta.release.id, release.id);
  calls.push({ path, status, milliseconds: Math.round(performance.now() - started) });
  return body;
}
try {
  for (const revision of release.revisions.filter((r) => r.workId !== 'gita')) {
    const path = `/api/v3/works/${revision.workId}/versions/${revision.versionId}`;
    const page = await get(`${path}/units?limit=1`);
    const expected = db.prepare('SELECT * FROM units WHERE revision_id=? ORDER BY ordinal LIMIT 1').get(revision.id);
    assert.deepEqual([page.data[0].id, page.data[0].text, page.data[0].checksum], [expected.id, expected.text, expected.text_checksum]);
    const references = await get(`/api/v3/works/${revision.workId}/references?limit=2`);
    assert.ok(references.data.length);
    const first = revision.firstReference;
    const passage = await get(`${path}/passages?system=${first.system}&path=${encodeURIComponent(JSON.stringify(first.path))}&limit=2`);
    assert.ok(passage.data.length);
    for (const part of passage.data) assert.equal(createHash('sha256').update(part.text).digest('hex'), part.checksum);
    const term = [...expected.text].slice(0, 6).join('');
    if (term.trim()) assert.ok((await get(`${path}/search?q=${encodeURIComponent(term)}&limit=1`)).data.length);
    if (revision.notices) for (const response of [page, passage]) assert.deepEqual(response.meta.sources[0].notices, revision.notices);
  }
  for (const work of ['diamond-sutra-kumarajiva', 'valmiki-ramayana', 'ramcharitmanas']) await get(`/api/v3/works/${work}`, 404);
  const old = await fetch(`${base}/api/v3/releases/${release.previousRelease}`);
  assert.equal(old.status, 200); assert.equal((await old.json()).data.revisionCount, 75);
  const evidence = { status: 'passed', base, release: release.id, runtime: 'Built Cloudflare Worker preview over disposable local PostgreSQL',
    requests: calls.length + 1, newEditions: 6, privateWorksDenied: true, previousReleaseRetained: true, calls };
  await writeFile('research/corpus-model/expanded-worker-http.json', `${JSON.stringify(evidence, null, 2)}\n`);
  console.log(JSON.stringify({ status: evidence.status, requests: evidence.requests, release: release.id }));
} finally { db.close(); }
