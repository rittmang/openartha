import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import Ajv from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import { bootstrapRelease, canonical, currentRelease, cursorContext, hash, makeCursor, parsePath, publicReleases, readCursor } from '../app/lib/v3/core.ts';
import { createHandler, representation } from '../app/lib/v3/http.ts';
import { connectionOptions } from '../app/lib/v3/postgres.ts';
import { listReferences, passages, unit } from '../app/lib/v3/repository.ts';

const unavailable = async () => { throw new Error('private host:password must not leak'); };
const handler = createHandler(unavailable);
const request = (path = '', init) => new Request(`http://localhost/api/v3${path}`, init);
const schema = JSON.parse(await readFile('public/api-spec/v3/schema.json', 'utf8'));
const ajv = new Ajv({ strict: true, allErrors: true }); addFormats(ajv); ajv.addSchema(schema);

test('V3 release identity includes the complete publication/navigation manifest', () => {
  const { checksum, ...payload } = currentRelease;
  assert.equal(hash(canonical(payload)), checksum);
  const { id, ...identity } = payload;
  assert.equal(`release_${hash(canonical(identity))}`, id);
  assert.equal(currentRelease.revisions.length, 79);
  assert.equal(currentRelease.revisions.filter((r) => r.current).length, 37);
  assert.equal(new Set(currentRelease.revisions.map((r) => r.id)).size, 79);
  assert.equal(bootstrapRelease.revisions.length, 75);
  assert.equal(bootstrapRelease.id, 'release_c011b22330af97a6d9b1489612a5a14f974dbd28abb6558062a58c3d950f6d28');
  assert.deepEqual(currentRelease.revisions.slice(0, 75), bootstrapRelease.revisions);
  for (const work of currentRelease.works) {
    assert.ok(currentRelease.revisions.find((r) => r.current && r.workId === work.id && r.versionId === work.defaultVersion));
    for (const system of work.referenceSystems) {
      if (system.references) {
        assert.equal(new Set(system.references.map((r) => r.id)).size, system.references.length);
        assert.ok(system.references.every((r, i, refs) => !i || refs[i - 1].ordinal <= r.ordinal));
      } else {
        assert.equal(system.storage, 'database'); assert.ok(system.referenceCount > 0); assert.ok(system.firstReference);
        assert.ok(system.anchorRevisions.every((id) => currentRelease.revisions.some((r) => r.id === id && r.workId === work.id)));
      }
    }
  }
});

test('V3 public expansion excludes private research while the original release remains addressable', async () => {
  assert.deepEqual(currentRelease.works.map((w) => w.id), ['gita', 'bible', 'quran', 'iliad', 'aeneid']);
  assert.equal(publicReleases.length, 2);
  const old = await handler(request(`/works?release=${bootstrapRelease.id}`));
  assert.equal(old.status, 200); assert.equal(old.headers.get('x-corpus-release'), bootstrapRelease.id);
  assert.deepEqual((await old.json()).data.map((w) => w.id), ['gita']);
  const releaseResource = await handler(request(`/releases/${bootstrapRelease.id}`));
  assert.equal(releaseResource.status, 200); assert.equal((await releaseResource.json()).data.revisionCount, 75);
  for (const work of ['hebrew-bible', 'ashtavakragita', 'ramcharitmanas', 'valmiki-ramayana', 'diamond-sutra-kumarajiva']) {
    assert.equal((await handler(request(`/works/${work}`))).status, 404);
    assert.equal((await handler(request(`/works/${work}/related?path=["1"]`))).status, 404);
  }
  const page = await (await handler(request('/works?limit=1'))).json();
  const cursor = new URL(page.links.next, 'http://local').searchParams.get('cursor');
  assert.equal((await handler(request(`/works?limit=1&release=${bootstrapRelease.id}&cursor=${cursor}`))).status, 400);
});

test('V3 database-backed reference pagination binds ordered anchors and never interpolates path components', async () => {
  const system = { id: 'test', title: 'Test', components: ['section', 'verse'], sectionDepths: [1], anchorRevision: 'first', anchorRevisions: ['first', 'second'], storage: 'database' };
  let calls = 0;
  const reader = { query: async (sql, values) => {
    calls++; assert.deepEqual(values[0], ['first', 'second']); assert.equal(values[4], '["1\'); DROP SCHEMA unrelated; --"]');
    assert.ok(!sql.includes('DROP SCHEMA')); assert.deepEqual(values.slice(-5), [1, 4, 2, 'ref', 21]);
    return [{ id: 'reference', path_json: '["2","1"]', ordinal: '4', ref_ordinal: '2', anchor_index: '1' }];
  } };
  const rows = await listReferences(reader, { workId: 'work', system, path: ["1'); DROP SCHEMA unrelated; --"], scope: 'section' }, [1, 4, 2, 'ref'], 21);
  assert.equal(calls, 1); assert.equal(rows[0].anchorIndex, 1); assert.deepEqual(rows[0].path, ['2', '1']);
});

test('V3 text-bearing Tanzil responses carry exact notice and attribution without editorial text changes', async () => {
  const revision = currentRelease.revisions.find((r) => r.datasetId === 'quran-tanzil-uthmani');
  const text = 'بِسْمِ اللَّهِ'; let closed = 0;
  const open = async () => ({ close: async () => { closed++; }, reader: { query: async (sql) => {
    if (sql.startsWith('SELECT id,checksum')) return [{ id: revision.id, checksum: revision.checksum, edition_id: revision.datasetId, record_count: revision.recordCount }];
    if (sql.startsWith('SELECT * FROM openartha.units')) return [{ id: 'fixture-unit', revision_id: revision.id, source_key: '1.1', ordinal: 0, kind: 'text', text, text_checksum: hash(text), metadata_json: '{}', extras_json: '{}' }];
    throw new Error('Unexpected SQL');
  } } });
  const response = await createHandler(open)(request('/works/quran/versions/quran-tanzil-uthmani/units?limit=1'));
  assert.equal(response.status, 200); const payload = await response.json();
  assert.equal(payload.data[0].text, text); assert.equal(payload.data[0].checksum, hash(text));
  assert.deepEqual(payload.meta.sources[0].notices, revision.notices);
  assert.equal(payload.meta.sources[0].attribution, revision.attribution);
  assert.match(payload.meta.sources[0].url, /tanzil.net/); assert.equal(closed, 1);
  assert.ok(ajv.getSchema(`${schema.$id}#/$defs/units`)(payload), JSON.stringify(ajv.errors));
});

test('V3 JSON Schemas compile, and all OpenAPI routes reference actual response schemas', async () => {
  for (const key of Object.keys(schema.$defs)) assert.ok(ajv.getSchema(`${schema.$id}#/$defs/${key}`));
  const api = JSON.parse(await readFile('public/api-spec/v3/openapi.json', 'utf8'));
  assert.equal(api.openapi, '3.1.2');
  assert.equal(Object.keys(api.paths).length, 17);
  for (const item of Object.values(api.paths)) {
    const name = item.get.responses['200'].content['application/json'].schema.$ref.split('/').at(-1);
    assert.ok(schema.$defs[name]);
    assert.ok(item.head && item.options);
    for (const param of item.get.parameters) assert.notEqual(Boolean(param.schema), Boolean(param.content));
  }
});

test('V3 executable Gita/Bible/Quran examples use the same response schema and exact text checksums', async () => {
  const examples = JSON.parse(await readFile('docs/api/v3/examples.json', 'utf8'));
  assert.deepEqual(examples.examples.map((e) => e.work), ['gita', 'bible', 'quran']);
  assert.match(examples.tanzilCopyrightNotice, /Tanzil Quran Text/);
  const validate = ajv.getSchema(`${schema.$id}#/$defs/passages`);
  for (const example of examples.examples) {
    assert.ok(validate(example.response), JSON.stringify(validate.errors));
    for (const part of example.response.data) assert.equal(part.checksum, hash(part.text));
  }
  const sample = structuredClone(examples.examples[0].response);
  delete sample.meta.resolution;
  assert.equal(validate(sample), false, 'Passage state is required, not optional metadata');
});

test('V3 malformed cursor values are input errors, and cursors bind release/filters/page size', () => {
  const ctx = cursorContext(currentRelease, 'test', { limit: 20 });
  const cursor = makeCursor(ctx, [0]);
  assert.deepEqual(readCursor(cursor, ctx), [0]);
  for (const value of [null, [], 7, 'x', {}, { v: 1, context: ctx, position: null }]) {
    assert.throws(() => readCursor(Buffer.from(JSON.stringify(value)).toString('base64url'), ctx), { status: 400, code: 'INVALID_CURSOR' });
  }
  for (const other of [cursorContext(currentRelease, 'test', { limit: 10 }), cursorContext({ ...currentRelease, id: 'changed' }, 'test', { limit: 20 })]) {
    assert.throws(() => readCursor(cursor, other), { status: 400 });
  }
  assert.deepEqual(parsePath('["Genesis","1","1a"]'), ['Genesis', '1', '1a']);
  for (const value of ['[]', '[1]', '["\\ud800"]', 'bad']) assert.throws(() => parsePath(value), { status: 400 });
});

test('V3 Accept specificity, quality, overrides and exclusions are honored', () => {
  const choose = (accept, suffix = '') => representation(request(suffix, { headers: { Accept: accept } }));
  assert.equal(choose('*/*'), 'json');
  assert.equal(choose('application/json;q=0,text/*;q=0.5,*/*;q=1'), 'markdown');
  assert.equal(choose('text/markdown;q=0.9,application/json;q=0.2'), 'markdown');
  assert.equal(choose('text/html', '?format=json'), 'json');
  for (const accept of ['text/html', 'application/json;q=0,text/markdown;q=0,*/*;q=1', '*/*;q=2']) {
    assert.throws(() => choose(accept), { status: 406 });
  }
});

test('V3 catalog runs without a database; HEAD, ETags, Markdown and errors share the contract', async () => {
  const response = await handler(request('/works'));
  assert.equal(response.status, 200);
  const body = await response.text();
  assert.equal(response.headers.get('etag'), `"${hash(body)}"`);
  const parsed = JSON.parse(body);
  assert.ok(ajv.getSchema(`${schema.$id}#/$defs/works`)(parsed));
  assert.match(parsed.links.self, /release=release_/);
  const head = await handler(request('/works', { method: 'HEAD' }));
  assert.equal(await head.text(), ''); assert.equal(head.headers.get('etag'), response.headers.get('etag'));
  assert.equal(head.headers.get('content-length'), response.headers.get('content-length'));
  const conditional = await handler(request('/works', { headers: { 'If-None-Match': `"other", W/${response.headers.get('etag')}` } }));
  assert.equal(conditional.status, 304); assert.equal(await conditional.text(), '');
  const markdown = await handler(request('/works?format=markdown'));
  assert.match(markdown.headers.get('content-type'), /text\/markdown/);
  assert.equal(JSON.parse((await markdown.text()).split('```json\n')[1].split('\n```')[0]).data[0].id, 'gita');
  assert.notEqual(markdown.headers.get('etag'), response.headers.get('etag'));
  const options = await handler(request('', { method: 'OPTIONS' }));
  assert.equal(options.status, 204); assert.equal(options.headers.get('access-control-allow-origin'), '*');
  for (const [path, init, status] of [
    ['/works?unknown=x', {}, 400], ['/works?limit=1&limit=2', {}, 400], ['/works?release=bad', {}, 404],
    ['/works?limit=0', {}, 400], ['/works?cursor=bnVsbA', {}, 400], ['', { method: 'POST' }, 405],
    ['/works/gita/versions/gita-devanagari/units', {}, 503], ['/works/gita/versions/gita-devanagari/units?revision=private', {}, 404],
  ]) {
    const error = await handler(request(path, init));
    assert.equal(error.status, status, path); assert.equal(error.headers.get('cache-control'), 'no-store');
    const payload = await error.json(); assert.ok(ajv.getSchema(`${schema.$id}#/$defs/Problem`)(payload));
    assert.ok(!JSON.stringify(payload).includes('password'));
  }
});

test('V3 PostgreSQL config verifies remote TLS and permits explicit local test sockets only', () => {
  const remote = connectionOptions('postgresql://user:secret@host.example:6432/db?sslmode=require&sslrootcert=system');
  assert.equal(remote.ssl.rejectUnauthorized, true); assert.equal(remote.ssl.servername, 'host.example');
  assert.equal(remote.port, 6432); assert.equal(remote.connectionString, undefined);
  assert.throws(() => connectionOptions('postgresql://user:secret@host.example/db?sslmode=disable'));
  assert.equal(connectionOptions('postgresql://user@127.0.0.1/db?sslmode=disable').ssl, false);
});

test('V3 partial section coverage, complete-state aggregation and returned slice integrity', async () => {
  const text = 'A😀אבधर्म';
  const row = { id: 'unit', revision_id: 'revision', source_key: 'source', ordinal: '0', kind: 'text', text,
    text_checksum: hash(text), metadata_json: '{}', extras_json: '{}', position: '1', ref_ordinal: '0', mapping_ordinal: '0',
    state: 'present', via: 'realization', predicate: null, descriptor_json: '{}', start_offset: '1', end_offset: '3', reference_id: 'a' };
  let calls = 0;
  const reader = { query: async (sql, values) => {
    assert.ok(sql.includes('openartha.')); assert.deepEqual(values[0], ['a', 'b']);
    return calls++ === 0 ? [{ parts: '1', omitted: '0', partial: '0', mapped: '1' }] : [row];
  } };
  const result = await passages(reader, ['a', 'b'], ['revision'], null, 20);
  assert.equal(result.summary.state, 'partial');
  assert.equal(result.items[0].text, '😀'); assert.equal(result.items[0].checksum, hash('😀'));
  assert.equal(result.items[0].unitChecksum, hash(text));
  assert.throws(() => unit({ ...row, text: 'corrupted' }), { status: 503 });
});
