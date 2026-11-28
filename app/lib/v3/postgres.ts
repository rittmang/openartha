import pg from 'pg';
import { ApiError } from './core.ts';
import type { OpenReader } from './types.ts';

// Parse credentials into fields: URL ssl options must never override verified TLS.
export function connectionOptions(value: string): pg.ClientConfig {
  const url = new URL(value);
  if (!['postgres:', 'postgresql:'].includes(url.protocol) || !url.hostname || !url.pathname.slice(1)) throw new Error('Invalid PostgreSQL URL');
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
  const insecureLocal = local && url.searchParams.get('sslmode') === 'disable';
  if (!local && url.searchParams.get('sslmode') === 'disable') throw new Error('Remote TLS is required');
  return {
    host: url.hostname.replace(/^\[|\]$/g, ''), port: Number(url.port || 5432),
    database: decodeURIComponent(url.pathname.slice(1)), user: decodeURIComponent(url.username), password: decodeURIComponent(url.password),
    ssl: insecureLocal ? false : { rejectUnauthorized: true, servername: url.hostname },
    // Allow measured remote TCP/TLS setup latency without changing SQL limits.
    connectionTimeoutMillis: 15000, query_timeout: 6000, application_name: 'openartha-v3-reader',
    // No named prepared statements: compatible with transaction pooling.
  };
}

export function postgresReader(getUrl: () => string | undefined): OpenReader {
  return async (release) => {
    let client: pg.Client | undefined;
    try {
      const url = getUrl();
      if (!url) throw new Error('Unconfigured');
      client = new pg.Client(connectionOptions(url));
      client.on('error', () => { /* Query errors are translated at the API boundary. */ });
      await client.connect();
      await client.query('BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY');
      await client.query("SET LOCAL statement_timeout = '4s'");
      await client.query("SET LOCAL lock_timeout = '1s'");
      const marker = await client.query("SELECT obj_description('openartha.revisions'::regclass, 'pg_class') AS marker");
      if (marker.rows[0]?.marker !== release.backendMarker) throw new Error('Release mismatch');
      const connected = client;
      return {
        reader: { query: async (sql, values = []) => (await connected.query(sql, values)).rows },
        close: async () => { try { await connected.query('ROLLBACK'); } finally { await connected.end(); } },
      };
    } catch {
      await client?.end().catch(() => {});
      throw new ApiError(503, 'CORPUS_UNAVAILABLE', 'The selected corpus release is temporarily unavailable.');
    }
  };
}
