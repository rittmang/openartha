import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { verifyDownloads } from '../scripts/corpus/downloads.mjs';

test('archive restore refuses unavailable or changed bytes and repairs a corrupted local copy', async t => {
  const directory = await mkdtemp(join(tmpdir(), 'openartha-archive-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const original = Buffer.from('original source bytes\r\n');
  let status = 200, body = Buffer.from('changed bytes'), requests = 0;
  const server = createServer((request, response) => {
    requests++;
    assert.equal(request.url, '/pub/frozen/downloads/data/edition/source.txt');
    response.writeHead(status); response.end(body);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const index = { origin: `http://127.0.0.1:${server.address().port}`, release: 'frozen', files: [{
    path: 'data/edition/source.txt', bytes: original.length, sha256: createHash('sha256').update(original).digest('hex'),
  }] };
  const options = { index, directory };
  await assert.rejects(verifyDownloads(options), /Missing or changed/);
  assert.equal(requests, 0, 'Offline verification must never fetch');
  await assert.rejects(verifyDownloads({ ...options, restore: true }), /Archive size/);
  await assert.rejects(readFile(join(directory, 'edition/source.txt')), { code: 'ENOENT' });
  body = Buffer.alloc(original.length, 'x');
  await assert.rejects(verifyDownloads({ ...options, restore: true }), /Archive checksum/);
  status = 404;
  await assert.rejects(verifyDownloads({ ...options, restore: true }), /Unavailable archive/);
  status = 200; body = original;
  await verifyDownloads({ ...options, restore: true });
  assert.deepEqual(await readFile(join(directory, 'edition/source.txt')), original);
  const completedRequests = requests;
  await verifyDownloads({ ...options, restore: true });
  assert.equal(requests, completedRequests, 'A verified copy must be reused');
  await writeFile(join(directory, 'edition/source.txt'), 'corrupted');
  await assert.rejects(verifyDownloads(options), /Missing or changed/);
  await verifyDownloads({ ...options, restore: true });
  assert.deepEqual(await readFile(join(directory, 'edition/source.txt')), original);
});

test('archive paths cannot escape the scratch directory', async () => {
  await assert.rejects(verifyDownloads({ index: { files: [{ path: 'data/../outside.txt' }] } }), /match/);
});
