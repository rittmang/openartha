// Credentials are read privately and passed only in the child process environment.
// No credential value is printed, stored in the repo, or placed in argv.
import { readFileSync, existsSync } from 'node:fs';
import { parseEnv } from 'node:util';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const sourceFlag = args.shift();
const filename = args.shift();
if (!['--env-file', '--url-file'].includes(sourceFlag) || !filename) {
  throw new Error('Use --env-file <private dotenv> or --url-file <private URL file>, then operate.py arguments.');
}
let secret;
if (sourceFlag === '--url-file') secret = readFileSync(filename, 'utf8').trim();
else {
  const env = parseEnv(readFileSync(filename, 'utf8'));
  secret = env.OPENARTHA_DATABASE_URL || env.DATABASE_ADMIN_URL || env.PLANETSCALE_ADMIN_DATABASE_URL || env.DATABASE_URL || env.PLANETSCALE_DATABASE_URL;
}
let url;
try { url = new URL(secret); } catch { throw new Error('Private file must contain a PostgreSQL connection URL.'); }
if (!['postgresql:', 'postgres:'].includes(url.protocol) || !url.hostname || !url.username || !url.password || url.pathname.length < 2) {
  throw new Error('Complete PostgreSQL connection URL required.');
}
// Postgres.app's OpenSSL cannot load the URL's `sslrootcert=system` store on
// this Mac. Use the OS PEM trust bundle, retaining verify-full in every case.
const configuredCa = url.searchParams.get('sslrootcert');
const ca = configuredCa && configuredCa !== 'system' ? configuredCa : '/etc/ssl/cert.pem';
if (!existsSync(ca)) throw new Error('Verified PostgreSQL CA bundle is missing.');
let port = url.port || '5432';
const operationIndex = args.indexOf('--operation');
const operation = operationIndex < 0 ? 'bootstrap' : args.splice(operationIndex, 2)[1];
if (!['bootstrap', 'expand', 'discover', 'remove', 'reading-layers', 'reading-layers-batched'].includes(operation)) {
  throw new Error('Operation must be bootstrap, expand, discover, remove, reading-layers, or reading-layers-batched.');
}
// A direct endpoint must be selected explicitly and pinned with its own target
// fingerprint after read-only identity verification; never switch implicitly.
if (args[0] === '--port') {
  args.shift();
  port = args.shift();
  if (!/^\d+$/.test(port || '') || Number(port) < 1 || Number(port) > 65535) {
    throw new Error('An explicit valid PostgreSQL port is required.');
  }
}
let tlsMax;
if (args[0] === '--tls-max') {
  args.shift();
  tlsMax = args.shift();
  if (!['TLSv1.2', 'TLSv1.3'].includes(tlsMax)) throw new Error('TLS maximum must be TLSv1.2 or TLSv1.3.');
}
const env = Object.fromEntries(Object.entries(process.env).filter(([key]) => !key.startsWith('PG') && !key.startsWith('OPENARTHA_')));
Object.assign(env, {
  PGHOST: url.hostname, PGPORT: port, PGDATABASE: decodeURIComponent(url.pathname.slice(1)),
  PGUSER: decodeURIComponent(url.username), PGPASSWORD: decodeURIComponent(url.password),
  PGSSLMODE: 'verify-full', PGSSLROOTCERT: ca, PGCONNECT_TIMEOUT: '15', PGCLIENTENCODING: 'UTF8',
  PGPASSFILE: '/dev/null', PGSERVICEFILE: '/dev/null', PGAPPNAME: `openartha-corpus-${operation}`,
  OPENARTHA_VERIFIED_TLS: '1',
  OPENARTHA_OPERATOR_NODE: process.execPath,
});
if (tlsMax) env.PGSSLMAXPROTOCOLVERSION = tlsMax;
env.OPENARTHA_TARGET_FINGERPRINT = createHash('sha256').update(`${url.hostname}:${env.PGPORT}/${env.PGDATABASE}`).digest('hex');
const script = operation === 'bootstrap' ? './operate.py' : operation === 'remove' ? './remove-works.py' : operation === 'reading-layers' ? '../reading-layers/import-hosted.py' : operation === 'reading-layers-batched' ? '../reading-layers/import-hosted-batched.py' : './expand.py';
const result = spawnSync('python3', [fileURLToPath(new URL(script, import.meta.url)), ...(operation === 'discover' ? ['--discover'] : []), ...args], {
  env, stdio: ['ignore', 'inherit', 'pipe'], encoding: 'utf8', timeout: 5400000,
});
if (result.status !== 0) {
  let error = result.stderr || 'Database operation failed; reconcile the destination before retrying.';
  for (const value of [secret, env.PGPASSWORD, env.PGHOST, env.PGUSER]) if (value) error = error.replaceAll(value, '[redacted]');
  process.stderr.write(error);
  process.exit(result.status || 1);
}
