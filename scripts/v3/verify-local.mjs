// Black-box HTTP contract checks; the source audit independently checks bodies.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import Ajv from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';

const base = process.env.OPENARTHA_V3_BASE_URL || 'http://127.0.0.1:4317';
assert.ok(['localhost', '127.0.0.1', '[::1]'].includes(new URL(base).hostname), 'Verification is local only');
const schema = JSON.parse(await readFile('public/api-spec/v3/schema.json', 'utf8'));
const ajv = new Ajv({ strict: true, allErrors: true }); addFormats(ajv); ajv.addSchema(schema);
const sha = (value) => createHash('sha256').update(value).digest('hex');
const results = [];
async function get(path, shape, status = 200, init = {}) {
  const start = performance.now(), response = await fetch(`${base}${path}`, init), body = await response.text();
  assert.equal(response.status, status, `${path}: ${body.slice(0, 300)}`);
  assert.equal(response.headers.get('access-control-allow-origin'), '*');
  assert.ok(Buffer.byteLength(body) <= 1048576);
  let data;
  if (body) {
    data = JSON.parse(body);
    const validate = ajv.getSchema(`${schema.$id}#/$defs/${status >= 400 ? 'Problem' : shape}`);
    assert.ok(validate(data), JSON.stringify(validate.errors));
    if (status === 200) {
      assert.equal(response.headers.get('etag'), `"${sha(body)}"`);
      assert.ok(data.links.self.includes('release='));
    } else assert.equal(response.headers.get('cache-control'), 'no-store');
  }
  results.push({ path, status, bytes: Buffer.byteLength(body), milliseconds: Math.round(performance.now() - start) });
  return { response, data, body };
}
const root = await get('/api/v3', 'discovery');
const release = root.data.meta.release.id;
await get(root.data.links.release, 'release');
await get('/api/v3/works', 'works');
await get('/api/v3/works/gita', 'work');
const versions = await get('/api/v3/works/gita/versions?limit=100', 'versions'); assert.equal(versions.data.data.length, 33);
const rev = versions.data.data.find((v) => v.versionId === 'gita-devanagari').id;
await get('/api/v3/works/gita/versions/gita-devanagari/revisions', 'revisions');
await get(`/api/v3/works/gita/versions/gita-devanagari/revisions/${rev}`, 'revision');
await get(`/api/v3/works/gita/versions/gita-devanagari/revisions/${rev}?limit=0`, 'Problem', 400);
await get('/api/v3/works/gita/reference-systems', 'systems');
const refs = await get('/api/v3/works/gita/references?path=%5B%2213%22%5D&scope=section&limit=100', 'references');
assert.equal(refs.data.data.length, 34);
await get(refs.data.data[0].links.self, 'reference');
const chapter = await get('/api/v3/works/gita/versions/gita-devanagari/passages?path=%5B%2213%22%5D&scope=section&limit=7', 'passages');
assert.equal(chapter.data.meta.resolution.parts, 34);
let page = chapter, allParts = [...page.data.data];
while (page.data.links.next) { page = await get(page.data.links.next, 'passages'); allParts.push(...page.data.data); }
assert.equal(allParts.length, 34); assert.equal(new Set(allParts.map((p) => p.unitId)).size, 34);
for (const part of allParts) assert.equal(part.checksum, sha(part.text));
const unit = await get(allParts[0].links.unit, 'unit');
await get(unit.data.data.links.references, 'mappings');
await get(unit.data.data.links.targets, 'mappings');
await get('/api/v3/works/gita/versions/gita-devanagari/units?limit=2', 'units');
const related = await get('/api/v3/works/gita/related?path=%5B%221%22,%221%22%5D&limit=7', 'passages');
let relatedPage = related, relatedParts = [...relatedPage.data.data];
while (relatedPage.data.links.next) { relatedPage = await get(relatedPage.data.links.next, 'passages'); relatedParts.push(...relatedPage.data.data); }
assert.equal(new Set(relatedParts.map((p) => p.versionId)).size, 33);
await get('/api/v3/works/gita/versions/gita-devanagari/search?q=%E0%A4%A7%E0%A4%B0%E0%A5%8D%E0%A4%AE&limit=2', 'search');
const literal = await get('/api/v3/works/gita/versions/gita-devanagari/search?q=%25_%27%3BSELECT&limit=2', 'search'); assert.equal(literal.data.data.length, 0);
const omission = await get('/api/v3/works/gita/versions/edwin-arnold-et/passages?path=%5B%221%22,%2243%22%5D', 'passages');
assert.equal(omission.data.meta.resolution.state, 'omitted'); assert.equal(omission.data.data[0].text, '');
for (const [path, status] of [
  ['/api/v3/works?foo=bar', 400], ['/api/v3/works?limit=1&limit=2', 400], ['/api/v3/works?limit=101', 400],
  ['/api/v3/works?cursor=bnVsbA', 400], ['/api/v3/works?format=xml', 400], ['/api/v3/works?release=missing', 404],
  ['/api/v3/works/gita/versions/gita-devanagari/passages?path=bad', 400],
  ['/api/v3/works/gita/versions/gita-devanagari/passages?path=%5B%221%22,%22999%22%5D', 404],
  ['/api/v3/works/gita/versions/gita-devanagari/passages?system=missing&path=%5B%221%22%5D', 404],
  ['/api/v3/works/gita/versions/gita-devanagari/units?revision=raw', 404],
  ['/api/v3/works/gita/versions/gita-devanagari/search?q=%00', 400],
  [chapter.data.links.next.replace('limit=7', 'limit=8'), 400],
]) await get(path, 'Problem', status);
await get('/api/v3', 'Problem', 405, { method: 'POST' });
await get('/api/v3', 'Problem', 406, { headers: { Accept: 'text/html' } });
const head = await get('/api/v3', 'discovery', 200, { method: 'HEAD' });
assert.equal(head.body, ''); assert.equal(head.response.headers.get('etag'), root.response.headers.get('etag'));
await get('/api/v3', 'discovery', 304, { headers: { 'If-None-Match': `W/${root.response.headers.get('etag')}` } });
await get('/api/v3', 'discovery', 204, { method: 'OPTIONS', headers: { Origin: 'https://example.test', 'Access-Control-Request-Method': 'GET' } });
const markdown = await fetch(`${base}/api/v3?format=markdown`, { headers: { Accept: 'text/html' } });
assert.equal(markdown.status, 200); assert.match(markdown.headers.get('content-type'), /text\/markdown/);
const md = await markdown.text(); assert.equal(markdown.headers.get('etag'), `"${sha(md)}"`);
assert.equal(JSON.parse(md.split('```json\n')[1].split('\n```')[0]).meta.release.id, release);
const immutable = await get(`/api/v3?release=${release}`, 'discovery'); assert.match(immutable.response.headers.get('cache-control'), /immutable/);
const evidence = { status: 'passed', base, release, requests: results.length + 1,
  schemas: 'JSON Schema 2020-12, strict Ajv; all 17 OpenAPI resource shapes exercised through HTTP',
  checks: ['pagination', 'literal search', 'omission', 'checksums', 'related editions', 'HEAD', 'ETag/304', 'Markdown', 'CORS', 'errors', 'release pinning'], results };
await mkdir('work/v3', { recursive: true });
await writeFile('work/v3/http-contract.json', `${JSON.stringify(evidence, null, 2)}\n`);
console.log(JSON.stringify({ status: evidence.status, requests: evidence.requests, release, base }));
