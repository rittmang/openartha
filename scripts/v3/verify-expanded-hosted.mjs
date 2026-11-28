// Bounded pre-deployment HTTP verification over the actual read-only PG reader.
// No browser, D1, production server, role/default changes or public listener.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { parseEnv } from 'node:util';
import { DatabaseSync } from 'node:sqlite';
import { createHandler } from '../../app/lib/v3/http.ts';
import { postgresReader } from '../../app/lib/v3/postgres.ts';
import { bootstrapRelease, currentRelease } from '../../app/lib/v3/core.ts';

const [file, expectedTarget, port = '5432'] = process.argv.slice(2);
if (!file || !expectedTarget || !['5432', '6432'].includes(port)) throw new Error('Usage: verify-expanded-hosted.mjs <private dotenv file> <destination fingerprint> [5432|6432]');
const env = parseEnv(await readFile(file, 'utf8'));
const secret = env.OPENARTHA_DATABASE_URL || env.DATABASE_ADMIN_URL || env.PLANETSCALE_ADMIN_DATABASE_URL || env.DATABASE_URL || env.PLANETSCALE_DATABASE_URL;
let server;
let phase = 'configuration', lastHttp, databaseFailure;
const db = new DatabaseSync('work/corpus-postgres/expanded/union.sqlite', { readOnly: true });
try {
  const url = new URL(secret); url.port = port;
  assert.equal(createHash('sha256').update(`${url.hostname}:${url.port}/${decodeURIComponent(url.pathname.slice(1))}`).digest('hex'), expectedTarget);
  const open = postgresReader(() => url.href);
  const handle = createHandler(async (release) => {
    phase = 'database-connect';
    const session = await open(release);
    return { ...session, reader: { query: async (sql, values) => {
      phase = 'database-query';
      const start = performance.now();
      try { return await session.reader.query(sql, values); }
      catch (error) {
        databaseFailure = { querySha256: createHash('sha256').update(sql).digest('hex'),
          milliseconds: performance.now() - start,
          code: /^[A-Z0-9_]{1,64}$/.test(error.code || '') ? error.code : 'unclassified' };
        throw error;
      }
    } } };
  });
  server = createServer(async (req, res) => {
    const response = await handle(new Request(`http://localhost${req.url}`));
    res.writeHead(response.status, Object.fromEntries(response.headers)); res.end(Buffer.from(await response.arrayBuffer()));
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}`;
  let requests = 0;
  const milliseconds = [];
  async function get(path, status = 200) {
    phase = 'http-request';
    const start = performance.now(), response = await fetch(`${base}${path}`), body = await response.json();
    lastHttp = { path, expectedStatus: status, actualStatus: response.status, problemCode: body.code,
      milliseconds: performance.now() - start };
    milliseconds.push(performance.now() - start); requests++;
    assert.equal(response.status, status, JSON.stringify(body));
    phase = 'response-comparison';
    return body;
  }
  const examples = [];
  for (const revision of currentRelease.revisions.filter((r) => r.workId !== 'gita')) {
    const path = `/api/v3/works/${revision.workId}/versions/${revision.versionId}`;
    const page = await get(`${path}/units?limit=1`);
    const expected = db.prepare('SELECT * FROM units WHERE revision_id=? ORDER BY ordinal LIMIT 1').get(revision.id);
    assert.deepEqual(page.data.map((u) => [u.id, u.text, u.checksum, u.metadata, u.extras]),
      [[expected.id, expected.text, expected.text_checksum, JSON.parse(expected.metadata_json), JSON.parse(expected.extras_json)]]);
    const source = await get(`${path}/revisions/${revision.id}`);
    assert.equal(source.data.checksum, revision.checksum);
    const work = currentRelease.works.find((w) => w.id === revision.workId);
    const refs = await get(`/api/v3/works/${work.id}/references?system=${work.defaultSystem}&limit=2`);
    const reference = revision.firstReference;
    const passage = await get(`${path}/passages?system=${reference.system}&path=${encodeURIComponent(JSON.stringify(reference.path))}&limit=2`);
    assert.ok(passage.data.length);
    assert.ok(passage.data.every((p) => createHash('sha256').update(p.text).digest('hex') === p.checksum));
    const q = [...expected.text].slice(0, 8).join('');
    if (q.trim()) assert.ok((await get(`${path}/search?q=${encodeURIComponent(q)}&limit=1`)).data.length);
    if (revision.workId === 'quran') {
      const metadata = JSON.parse(db.prepare('SELECT metadata_json FROM revisions WHERE id=?').get(revision.id).metadata_json);
      assert.ok(page.meta.sources.some((s) => s.notices?.includes(metadata.copyrightNotice)));
      assert.ok(passage.meta.sources.some((s) => s.notices?.includes(metadata.copyrightNotice)));
    }
    examples.push({ work: work.id, revision: revision.id, firstReference: refs.data[0].path, passage: reference.path });
  }
  for (const work of ['diamond-sutra-kumarajiva', 'valmiki-ramayana', 'ramcharitmanas']) await get(`/api/v3/works/${work}`, 404);
  const old = await get(`/api/v3/releases/${bootstrapRelease.id}`);
  assert.equal(old.data.revisionCount, 75);
  const gita = bootstrapRelease.revisions.find((r) => r.current && r.versionId === 'gita-devanagari');
  const page = await get(`/api/v3/works/gita/versions/${gita.versionId}/units?limit=1&release=${bootstrapRelease.id}`);
  assert.equal(page.data[0].text, db.prepare('SELECT text FROM units WHERE revision_id=? ORDER BY ordinal LIMIT 1').get(gita.id).text);
  milliseconds.sort((a, b) => a - b);
  const report = { status: 'passed', targetFingerprint: expectedTarget, port: Number(port), release: currentRelease.id, requests,
    connectionTimeoutMilliseconds: 15000, statementTimeoutMilliseconds: 4000,
    method: 'Local loopback HTTP handler, actual verified-TLS hosted PostgreSQL, repeatable-read READ ONLY sessions',
    allSixNewPublicEditions: examples, privateWorksExcluded: true, oldGitaReleaseRetained: true,
    milliseconds: { p50: milliseconds[Math.floor(milliseconds.length / 2)], max: milliseconds.at(-1) }, d1Accessed: false };
  await writeFile('research/corpus-model/expanded-hosted-http.json', `${JSON.stringify(report, null, 2)}\n`);
  console.log(JSON.stringify(report));
} catch {
  // Suppress raw URL, libpq/server and credential errors; actionable API problems
  // remain in the isolated failed assertion only when running local verifiers.
  process.exitCode = 1;
  console.error(JSON.stringify({ status: 'failed', phase, lastHttp, databaseFailure }));
} finally { db.close(); if (server) await new Promise((resolve) => server.close(resolve)); }
