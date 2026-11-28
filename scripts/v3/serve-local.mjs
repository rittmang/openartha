// The production handler over a disposable localhost PostgreSQL copy, no browser.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { createHandler } from '../../app/lib/v3/http.ts';
import { postgresReader } from '../../app/lib/v3/postgres.ts';

const config = JSON.parse(await readFile('work/v3/local-postgres.json', 'utf8'));
if (new URL(config.url).hostname !== '127.0.0.1') throw new Error('Local verification requires loopback');
const args = process.argv.slice(2);
if (args.length && (args.length !== 2 || args[0] !== '--release-file')) throw new Error('Use --release-file work/v3/explicit-local-manifest.json');
let release;
if (args.length) {
  const file = path.resolve(args[1]);
  if (!file.startsWith(`${path.resolve('work/v3')}${path.sep}`)) throw new Error('Local manifest must be an ignored work/v3 file');
  release = JSON.parse(await readFile(file, 'utf8'));
}
const handle = createHandler(postgresReader(() => config.url), release);
const port = Number(process.env.OPENARTHA_TEST_HTTP_PORT || 4317);
createServer(async (incoming, outgoing) => {
  const request = new Request(`http://127.0.0.1:${port}${incoming.url}`, { method: incoming.method, headers: incoming.headers });
  const response = await handle(request);
  outgoing.writeHead(response.status, Object.fromEntries(response.headers));
  outgoing.end(Buffer.from(await response.arrayBuffer()));
}).listen(port, '127.0.0.1', () => console.log(`V3 local HTTP ready: http://127.0.0.1:${port}/api/v3`));
