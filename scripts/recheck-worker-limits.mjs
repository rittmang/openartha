import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { parseArgs } from 'node:util';

const { values } = parseArgs({ options: {
  'base-url': { type: 'string', default: 'https://openartha.rittmang.xyz' },
  output: { type: 'string', default: 'docs/reports/public-api/worker-limits-retest.json' },
} });
const origin = new URL(values['base-url']);
const baseline = JSON.parse(await readFile(new URL('../docs/reports/public-api/search-delivery-rechecks.json', import.meta.url), 'utf8'));
const source = JSON.parse(await readFile(new URL('../corpus/gita-commentaries/source.json', import.meta.url), 'utf8'));
const cases = [...new Set(baseline.results.map((result) => result.path))];
const startedAt = new Date().toISOString();
const results = [];
const hash = (text) => createHash('sha256').update(text).digest('hex');

async function request(item, phase, sequence) {
  const url = new URL(item.path, origin);
  if (phase === 'cache-busted-concurrent') url.searchParams.set('_worker_recheck', `${startedAt}-${sequence}`);
  const started = performance.now();
  const result = { phase, sequence, originalRound: item.round, originalPath: item.path, path: url.pathname + url.search };
  try {
    const response = await fetch(url, {
      headers: { Accept: 'application/json', 'Cache-Control': 'no-cache', Pragma: 'no-cache' },
      signal: AbortSignal.timeout(30000), redirect: 'manual',
    });
    const bytes = Buffer.from(await response.arrayBuffer());
    const text = bytes.toString('utf8');
    Object.assign(result, {
      status: response.status, bytes: bytes.length, milliseconds: Math.round(performance.now() - started),
      contentType: response.headers.get('content-type'), cfRay: response.headers.get('cf-ray'),
      cfCacheStatus: response.headers.get('cf-cache-status'), age: response.headers.get('age'),
      corpusVersion: response.headers.get('x-corpus-version'), commentaryVersion: response.headers.get('x-commentary-corpus-version'),
      bodySha256: hash(bytes), workerResourceError: /Worker exceeded resource limits|worker_exceeded_resources|Error 1102/i.test(text),
    });
    try {
      assert.equal(response.status, 200);
      assert.match(result.contentType ?? '', /^application\/json/);
      const body = JSON.parse(text);
      assert.ok(Array.isArray(body.data));
      assert.ok(body.data.length > 0, 'the known positive queries must return records');
      assert.equal(body.meta.returned, body.data.length);
      assert.equal(body.meta.query, url.searchParams.get('q'));
      const requested = Number(url.searchParams.get('limit'));
      assert.equal(body.meta.limit, Math.max(1, Math.min(Math.trunc(requested), 100)));
      assert.ok(body.data.length <= body.meta.limit);
      assert.equal(result.workerResourceError, false);
      assert.equal(result.commentaryVersion, source.corpusVersion);
      let contentChecksums = 0;
      for (const hit of body.data) {
        if (hit.commentary) {
          assert.equal(hash(hit.commentary.content), hit.commentary.checksum);
          contentChecksums++;
        }
      }
      // A limit of 1 or 2 can legitimately contain only the highest-ranked root hits.
      if (url.pathname.startsWith('/api/v2/') && body.meta.limit === 100) assert.ok(contentChecksums > 0, 'unified search must include commentary witnesses');
      Object.assign(result, { passed: true, returned: body.data.length, limit: body.meta.limit, checkedCommentaryChecksums: contentChecksums });
    } catch (error) {
      Object.assign(result, { passed: false, error: error.message, bodyStart: text.slice(0, 500), bodyEnd: text.slice(-250) });
    }
  } catch (error) {
    Object.assign(result, { passed: false, error: error.message, cause: error.cause?.message, milliseconds: Math.round(performance.now() - started) });
  }
  results.push(result);
}

console.log(`Replaying the exact ${baseline.results.length} original requests serially at ${origin.origin}`);
for (let index = 0; index < baseline.results.length; index++) await request(baseline.results[index], 'exact-serial-replay', index + 1);
console.log('Repeating the same seven cases 49 times with cache busting and concurrency 4');
const extra = Array.from({ length: 7 }, (_, round) => cases.map((path) => ({ path, round: round + 1 }))).flat();
let cursor = 0;
await Promise.all(Array.from({ length: 4 }, async () => {
  while (cursor < extra.length) { const index = cursor++; await request(extra[index], 'cache-busted-concurrent', index + 1); }
}));

const summarize = (rows) => ({
  requests: rows.length, passed: rows.filter((row) => row.passed).length, failed: rows.filter((row) => !row.passed).length,
  statuses: rows.reduce((counts, row) => { const key = row.status ?? 'transport-error'; counts[key] = (counts[key] ?? 0) + 1; return counts; }, {}),
  resourceLimitErrors: rows.filter((row) => row.workerResourceError).length,
  cacheHits: rows.filter((row) => row.cfCacheStatus === 'HIT').length,
});
const report = {
  startedAt, finishedAt: new Date().toISOString(), origin: origin.origin,
  baseline: { evidence: 'search-delivery-rechecks.json', checkedAt: baseline.checkedAt, requests: baseline.results.length, failed: baseline.results.filter((row) => row.status !== 200 || row.parseError).length, cases },
  exactReplay: summarize(results.filter((row) => row.phase === 'exact-serial-replay')),
  cacheBustedConcurrent: summarize(results.filter((row) => row.phase === 'cache-busted-concurrent')),
  total: summarize(results),
  limitations: 'No application retries, browser, deployment, or forced Worker cold start. Cache-Control requests revalidation; the concurrent phase additionally uses unique query values. This is an observed regression check, not proof that every future request or load level will succeed.',
  results,
};
const output = resolve(values.output);
await mkdir(dirname(output), { recursive: true });
await writeFile(output, JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify({ baselineFailures: report.baseline.failed, exactReplay: report.exactReplay, cacheBustedConcurrent: report.cacheBustedConcurrent, total: report.total, output }, null, 2));
process.exitCode = report.total.failed ? 1 : 0;
