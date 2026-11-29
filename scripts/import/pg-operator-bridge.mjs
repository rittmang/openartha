// Private stdin/stdout bridge for the operator. Never logs SQL or credentials.
import { readFileSync } from 'node:fs';
import { createInterface } from 'node:readline';
import pg from 'pg';

const local = process.env.PGSSLMODE === 'disable' && process.env.PGHOST === '127.0.0.1';
if (!local && process.env.PGSSLMODE !== 'verify-full') throw new Error('Verified TLS required');
const client = new pg.Client({
  host: process.env.PGHOST, port: Number(process.env.PGPORT), database: process.env.PGDATABASE,
  user: process.env.PGUSER, password: process.env.PGPASSWORD,
  ssl: local ? false : { rejectUnauthorized: true, servername: process.env.PGHOST, ca: readFileSync(process.env.PGSSLROOTCERT, 'utf8'),
    minVersion: 'TLSv1.3', maxVersion: 'TLSv1.3', ciphers: 'TLS_CHACHA20_POLY1305_SHA256' },
  application_name: 'openartha-reading-companion-operator', connectionTimeoutMillis: 15000,
  query_timeout: 600000, keepAlive: true,
});
client.on('error', () => {});
const emit = (value) => process.stdout.write(JSON.stringify(value) + '\n');
try {
  await client.connect();
  if (client.connection.stream.encrypted) client.connection.stream.setMaxSendFragment(4096);
  for await (const line of createInterface({ input: process.stdin, crlfDelay: Infinity })) {
    try {
      const request = JSON.parse(line);
      if (request.action === 'security') {
        const stream = client.connection.stream;
        emit({ result: { encrypted: Boolean(stream.encrypted), authorized: Boolean(stream.authorized), protocol: stream.getProtocol?.() || null,
          cipher: stream.getCipher?.()?.standardName || null, verificationMode: process.env.PGSSLMODE } });
      } else if (request.action === 'query') {
        const response = await client.query(request.sql, request.values);
        const results = Array.isArray(response) ? response : [response];
        emit({ result: results.flatMap((result) => result.rows.map((row) => Object.values(row)[0])) });
      } else if (request.action === 'close') {
        await client.end();
        emit({ result: [] });
        break;
      } else throw new Error('Unknown operator action');
    } catch (error) {
      emit({ error: error.code || error.name || 'DATABASE_ERROR' });
    }
  }
} catch (error) {
  emit({ error: error.code || error.name || 'CONNECTION_ERROR' });
} finally {
  await client.end().catch(() => {});
}
