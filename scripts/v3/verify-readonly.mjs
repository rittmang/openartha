import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile, writeFile } from 'node:fs/promises';
import pg from 'pg';
import { currentRelease } from '../../app/lib/v3/core.ts';
import { createHandler } from '../../app/lib/v3/http.ts';
import { connectionOptions, postgresReader } from '../../app/lib/v3/postgres.ts';

const state = JSON.parse(await readFile('work/v3/local-postgres.json', 'utf8'));
assert.equal(new URL(state.url).hostname, '127.0.0.1');
const open = postgresReader(() => state.url);
let session = await open(currentRelease);
assert.equal((await session.reader.query('SHOW transaction_read_only'))[0].transaction_read_only, 'on');
assert.equal((await session.reader.query('SHOW transaction_isolation'))[0].transaction_isolation, 'repeatable read');
assert.equal((await session.reader.query('SHOW statement_timeout'))[0].statement_timeout, '4s');
await assert.rejects(session.reader.query("INSERT INTO openartha.works(id) VALUES ('forbidden-api-write')"), /read-only transaction/);
await session.close();
session = await open(currentRelease);
await assert.rejects(session.reader.query('SELECT * FROM unrelated.sentinel'), /permission denied/);
await session.close();
await assert.rejects(postgresReader(() => undefined)(currentRelease), { status: 503 });
await assert.rejects(open({ ...currentRelease, backendMarker: 'wrong-marker' }), { status: 503 });

const unavailable = createHandler(postgresReader(() => 'postgresql://test-only:private-test-value@127.0.0.1:1/postgres?sslmode=disable'));
const timeout = createHandler(async (release) => {
  const connected = await open(release);
  return { ...connected, reader: { query: async () => connected.reader.query('SELECT pg_sleep(5)') } };
});
let active = unavailable;
const server = createServer(async (req, res) => {
  const response = await active(new Request(`http://localhost${req.url}`, { method: req.method }));
  res.writeHead(response.status, Object.fromEntries(response.headers)); res.end(Buffer.from(await response.arrayBuffer()));
});
await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
try {
  const base = `http://127.0.0.1:${server.address().port}`;
  const results = [];
  for (const [name, handler] of [['connection-refused', unavailable], ['SQL-timeout', timeout], ['missing-revision', createHandler(async (release) => {
    const connected = await open(release);
    return { ...connected, reader: { query: async () => [] } };
  })]]) {
    active = handler;
    const started = performance.now();
    const response = await fetch(`${base}/api/v3/works/gita/versions/gita-devanagari/units`);
    const body = await response.text();
    assert.equal(response.status, 503); assert.match(response.headers.get('content-type'), /application\/problem\+json/);
    assert.equal(response.headers.get('cache-control'), 'no-store');
    assert.ok(!body.includes('private-test-value') && !body.includes('127.0.0.1') && !body.includes('pg_sleep'));
    results.push({ name, status: response.status, code: JSON.parse(body).code, milliseconds: Math.round(performance.now() - started) });
  }
  const connection = new URL(state.url); connection.username = 'v3_setup';
  const admin = new pg.Client(connectionOptions(connection.href)); await admin.connect();
  try {
    assert.equal((await admin.query("SELECT count(*) FROM openartha.works WHERE id='forbidden-api-write'")).rows[0].count, '0');
    assert.equal((await admin.query('SELECT value FROM unrelated.sentinel')).rows[0].value, 'unchanged');
  } finally { await admin.end(); }
  const report = { status: 'passed', readOnly: true, isolation: 'repeatable read', selectOnlyRole: true, unrelatedSentinelUnchanged: true,
    rejectedWritePersisted: false, results, remoteDatabaseAccessed: false };
  await writeFile('research/corpus-model/v3-readonly-failures.json', `${JSON.stringify(report, null, 2)}\n`);
  console.log(JSON.stringify(report));
} finally { await new Promise((resolve) => server.close(resolve)); }
