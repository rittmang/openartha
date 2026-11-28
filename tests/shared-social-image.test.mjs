import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { gzipSync } from 'node:zlib';
import { artifactFor } from '../app/lib/artifact-delivery.ts';

const require = createRequire(import.meta.url);
const wranglerRequire = createRequire(require.resolve('wrangler/package.json'));
const { build } = wranglerRequire('esbuild');
const { Miniflare } = wranglerRequire('miniflare');
const image = 'https://openartha.rittmang.xyz/og.png';

test('published HTML gets the shared card on cold and cached reads in workerd', async () => {
  const body = '<body><p>धर्म مَٰلِكِ יְהוָה 𠀀</p><script>const original = "<head>";</script></body></html>';
  const document = (meta = '') => '<!doctype html><html><head><title>Original title</title>' + meta + '</head>' + body;
  const fixtures = new Map([
    ['/gita/2/1', document()],
    ['/bible/GEN/1/1', document('<meta property="og:image" content="old"><meta property="og:image" content="duplicate"><meta name="twitter:card" content="summary">')],
    ['/quran/112/1', document(`<meta property="og:image" content="${image}"><meta name="description" content="Original description">`)],
    ['/api/reader/quran/112/1', '{"text":"Exact original text"}'],
  ].map(([path, text]) => [artifactFor(new Request('https://site.test' + path)).key, text]));
  let originReads = 0;
  const origin = createServer((req, res) => {
    originReads++;
    const key = req.url.split('/pub/test/')[1];
    const text = fixtures.get(key);
    if (text === undefined) { res.writeHead(404); res.end(); return; }
    const compressed = gzipSync(text);
    res.writeHead(200, {
      'content-type': key.startsWith('html/') ? 'text/html; charset=utf-8' : 'application/json',
      'content-encoding': 'gzip', 'content-length': compressed.length,
      'x-bz-info-sha256': 'source-checksum',
    });
    // Split the compressed input to exercise streaming UTF-8 delivery too.
    res.write(compressed.subarray(0, 37));
    res.end(compressed.subarray(37));
  });
  await new Promise(resolve => origin.listen(0, '127.0.0.1', resolve));
  let worker;
  try {
    const bundle = await build({
      stdin: { contents: `
        import { createArtifactDelivery } from './app/lib/artifact-delivery.ts';
        import { withSharedSocialImage } from './app/lib/shared-social-image.ts';
        export default { async fetch(request, env, ctx) {
          return await createArtifactDelivery({ origin: env.ORIGIN, release: 'test',
            rewriteHtml: withSharedSocialImage, cache: caches.default,
            waitUntil: promise => ctx.waitUntil(promise) })(request);
        } };`, resolveDir: process.cwd() },
      bundle: true, write: false, format: 'esm', platform: 'node', external: ['node:crypto'],
    });
    worker = new Miniflare({
      modules: true, script: bundle.outputFiles[0].text,
      compatibilityDate: '2026-05-22', compatibilityFlags: ['nodejs_compat'],
      bindings: { ORIGIN: `http://127.0.0.1:${origin.address().port}` },
    });
    for (const path of ['/gita/2/1', '/bible/GEN/1/1', '/quran/112/1']) {
      const before = originReads;
      let etag;
      for (let i = 0; i < 3; i++) {
        const response = await worker.dispatchFetch('https://site.test' + path);
        assert.equal(response.status, 200);
        const html = await response.text();
        assert(html.endsWith(body), 'All reading text, scripts and body bytes must be preserved');
        assert(html.includes('<title>Original title</title>'));
        for (const key of ['og:image', 'og:image:width', 'og:image:height', 'og:image:alt', 'twitter:card', 'twitter:image']) {
          assert.equal([...html.matchAll(new RegExp(`(?:property|name)="${key}"`, 'g'))].length, 1, key);
        }
        assert(html.includes(`property="og:image" content="${image}"`));
        assert(html.includes(`name="twitter:image" content="${image}"`));
        assert(html.includes('name="twitter:card" content="summary_large_image"'));
        assert.equal(response.headers.get('content-encoding'), null);
        etag = response.headers.get('etag');
        assert.equal(etag, 'W/"source-checksum-shared-og-v1"');
      }
      assert.equal(originReads - before, 1, 'Warm HTML must use the transformed cache');
      for (const validator of [etag, etag.replace(/^W\//, ''), '*']) {
        const unchanged = await worker.dispatchFetch('https://site.test' + path, { headers: { 'if-none-match': validator } });
        assert.equal(unchanged.status, 304);
        assert.equal(await unchanged.text(), '');
      }
      const old = await worker.dispatchFetch('https://site.test' + path, { headers: { 'if-none-match': '"source-checksum"' } });
      assert.equal(old.status, 200, 'The old HTML validator must not hide the new card');
      await old.text();
      const head = await worker.dispatchFetch('https://site.test' + path, { method: 'HEAD' });
      assert.equal(head.headers.get('etag'), etag);
      assert.equal(await head.text(), '');
    }
    const json = await worker.dispatchFetch('https://site.test/api/reader/quran/112/1');
    assert.equal(await json.text(), '{"text":"Exact original text"}');
    assert.equal(json.headers.get('etag'), '"source-checksum"');
    const missing = await worker.dispatchFetch('https://site.test/bible/GEN/999');
    assert.equal(missing.status, 404);
    assert.equal(missing.headers.get('cache-control'), 'no-store');
  } finally {
    await worker?.dispose();
    await new Promise(resolve => origin.close(resolve));
  }
});
