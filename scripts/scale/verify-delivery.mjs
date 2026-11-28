// Local workerd/R2 integration. This does not deploy or contact production.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { performance } from 'node:perf_hooks';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import worker from './stream-reader-worker.mjs';

const root = fileURLToPath(new URL('../../', import.meta.url));
const require = createRequire(import.meta.url);
const { Miniflare } = createRequire(require.resolve('wrangler/package.json'))('miniflare');
const sourcePath = new URL('./stream-reader-worker.mjs', import.meta.url);
const source = await readFile(sourcePath);
const sha = (value) => createHash('sha256').update(value instanceof ArrayBuffer ? new Uint8Array(value) : value).digest('hex');
const release = sha('capacity-test-release-one');
const nextRelease = sha('capacity-test-release-two');
const mf = new Miniflare({ modules: true, scriptPath: fileURLToPath(sourcePath), compatibilityDate: '2026-05-22', r2Buckets: ['READINGS'] });
const report = { status: 'running', verifiedAt: new Date().toISOString(),
  method: 'Actual local workerd/Miniflare R2 put/get/stream integration; no cache or DB binding',
  workerBytes: source.length, workerGzipBytes: gzipSync(source).length, workerSha256: sha(source),
  scales: [], productionAccess: false, provisionedServices: false,
  limits: ['Not a deployed CPU measurement or guarantee of the Workers Free 10ms limit',
    'All 1,000 work pointers are created, but only two sentinel pages per work, not 37.7 million page objects',
    'Sentinel bodies contain source-backed Bible records; this is byte-preservation/streaming verification, not a new production UI or complete release exporter',
    'Workerd latency is local wall time including host-side R2 emulation, not Cloudflare CPU time',
    'Full corpus object counts, storage, generation time and provider throughput remain separate capacity constraints'] };
const folder = `${root}research/corpus-model/scale-1000`;
await mkdir(folder, { recursive: true });
let assertions = 0;
const check = (actual, expected) => { assert.deepEqual(actual, expected); assertions++; };

async function pool(values, fn, concurrency = 8) {
  let index = 0;
  await Promise.all(Array.from({ length: concurrency }, async () => {
    while (index < values.length) { const value = values[index++]; await fn(value); }
  }));
}

try {
  const bucket = await mf.getR2Bucket('READINGS');
  // Construct byte-preserving sentinel documents outside the Worker from real
  // source records, including variants, notes and shared commentary bodies.
  const docs = await Promise.all(['bible.json', 'bible-witnesses.json', 'bible-witness-recovery.json', 'bible-web-recovery.json', 'bible-headings.json', 'bible-commentary.json']
    .map(async (name) => ({ name, value: JSON.parse(await readFile(`${root}corpus/reading-layers/${name}`, 'utf8')) })));
  const bodies = {};
  for (const path of ['GEN/1/1', '2ES/7/36']) {
    const selected = docs.flatMap(({ name, value }) => {
      const reading = value.readings?.[path];
      const groups = value.groups?.filter((group) => group.paths.some((parts) => parts.join('/') === path)) || [];
      return reading || groups.length ? [{ file: name, sources: value.sources, reading, groups }] : [];
    });
    assert(selected.length > 0);
    // A static document can keep structured source evidence without asking the
    // delivery Worker to interpret or reserialize any of it.
    const content = JSON.stringify({ path, records: selected }).replaceAll('<', '\\u003c');
    bodies[path] = `<html lang="en"><head><meta charset="utf-8"></head><body><main>Capacity fixture ${path}</main><script type="application/json">${content}</script></body></html>`;
  }
  report.sentinelBytes = Object.fromEntries(Object.entries(bodies).map(([key, body]) => [key, Buffer.byteLength(body)]));
  for (const count of [1, 10, 100, 1000]) {
    const names = Array.from({ length: count }, (_, i) => `capacity-${count}-${i}`);
    await pool(names, async (work) => {
      await bucket.put(`catalog/${work}.json`, JSON.stringify({ work, release, public: true }));
      for (const [path, body] of Object.entries(bodies)) await bucket.put(`published/${work}/${release}/${path}.html`, body, { httpMetadata: { contentType: 'text/html; charset=utf-8' } });
    });
    const durations = [];
    await pool(names, async (work) => {
      const begin = performance.now();
      const response = await mf.dispatchFetch(`https://capacity.test/${work}/GEN/1/1`);
      check(response.status, 200);
      check(response.headers.get('X-Corpus-Release'), release);
      check(sha(await response.arrayBuffer()), sha(bodies['GEN/1/1']));
      durations.push(performance.now() - begin);
    });
    for (const work of [names[0], names.at(-1)]) {
      const url = `https://capacity.test/${work}/2ES/7/36?release=${release}`;
      const full = await mf.dispatchFetch(url);
      check(full.status, 200);
      check(await full.text(), bodies['2ES/7/36']);
      check(full.headers.get('Cache-Control'), 'public, max-age=31536000, immutable');
      const head = await mf.dispatchFetch(url, { method: 'HEAD' });
      check(head.status, 200);
      check(await head.text(), '');
      const conditional = await mf.dispatchFetch(url, { headers: { 'If-None-Match': full.headers.get('ETag') } });
      check(conditional.status, 304);
      check(await conditional.text(), '');
    }
    durations.sort((a, b) => a - b);
    report.scales.push({ works: count, actualPublishedSentinelObjects: count * 2,
      actualPointers: count, workerBytes: source.length, workerSha256: sha(source),
      coldUncachedReadingRequests: count, localWallTimeMedianMs: durations[Math.floor(durations.length / 2)],
      localWallTimeP95Ms: durations[Math.floor((durations.length - 1) * 0.95)],
      expectedObjectOperationsPerReading: 2, corpusBytesParsedByWorker: 0 });
    console.log(`Delivery stage ${count}: all ${count} uncached reading bodies preserved; same ${source.length}-byte Worker.`);
  }
  const work = 'capacity-1000-999';
  // Publication switch and pinned historical reads remain distinct.
  await bucket.put(`published/${work}/${nextRelease}/GEN/1/1.html`, 'NEW', { httpMetadata: { contentType: 'text/html' } });
  await bucket.put(`catalog/${work}.json`, JSON.stringify({ work, release: nextRelease, public: true }));
  check(await (await mf.dispatchFetch(`https://capacity.test/${work}/GEN/1/1`)).text(), 'NEW');
  check(await (await mf.dispatchFetch(`https://capacity.test/${work}/GEN/1/1?release=${release}`)).text(), bodies['GEN/1/1']);
  for (const [path, expected] of [
    ['/unknown/GEN/1/1', 404], [`/${work}/GEN/999/999`, 404], [`/${work}/GEN/1/1?release=bad`, 400],
    [`/${work}/GEN/1/1?release=${release}&release=${release}`, 400], [`/${work}/GEN/1/1?private=1`, 400],
    [`/${work}/GEN/%2F/1`, 404], [`/${work}/GEN/%ZZ/1`, 400],
  ]) check((await mf.dispatchFetch('https://capacity.test' + path)).status, expected);
  check((await mf.dispatchFetch(`https://capacity.test/${work}/GEN/1/1`, { method: 'POST' })).status, 405);
  // Instrument the same function with plain R2-contract objects, separately
  // from the real workerd integration above. Miniflare's host RPC objects
  // cannot accept Node's Headers object for writeHttpMetadata().
  let operations = 0;
  const instrumented = { READINGS: {
    get: async (key) => {
      operations++;
      if (key === `catalog/${work}.json`) return {
        size: 180, json: async () => ({ work, release: nextRelease, public: true }),
      };
      check(key, `published/${work}/${nextRelease}/GEN/1/1.html`);
      return { size: 3, httpEtag: '"fixture"', body: 'NEW',
        writeHttpMetadata: (headers) => headers.set('Content-Type', 'text/html'),
        text: () => { throw new Error('Worker must not parse the reading'); },
        json: () => { throw new Error('Worker must not parse the reading'); },
      };
    },
  } };
  const delivered = await worker.fetch(new Request(`https://capacity.test/${work}/GEN/1/1`), instrumented);
  check(await delivered.text(), 'NEW'); check(operations, 2);
  report.instrumentedObjectOperationsPerReading = operations;
  const unavailable = await worker.fetch(new Request(`https://capacity.test/${work}/GEN/1/1`), { READINGS: { get: async () => { throw new Error('offline'); } } });
  check(unavailable.status, 503); check(unavailable.headers.get('Cache-Control'), 'no-store');
  await bucket.put('catalog/oversized.json', ' '.repeat(2049));
  check((await mf.dispatchFetch('https://capacity.test/oversized/GEN/1/1')).status, 503);
  report.assertions = assertions;
  report.status = 'passed';
} catch (error) {
  report.status = 'failed';
  report.error = String(error);
  throw error;
} finally {
  await mf.dispose();
  report.localRuntimeDisposed = true;
  await writeFile(`${folder}/delivery-verification.json`, JSON.stringify(report, null, 2) + '\n');
}
