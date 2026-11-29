import assert from 'node:assert/strict';
import { createReadStream } from 'node:fs';
import { open } from 'node:fs/promises';
import { createInterface } from 'node:readline';
import { createHash } from 'node:crypto';
import { createGzip, createGunzip } from 'node:zlib';
import { createWriteStream } from 'node:fs';
import { compose } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { canonical, counts, createStore, integrityCheck } from './model.mjs';

const tables = ['works', 'revisions', 'units', 'reference_entries', 'realizations', 'relations'];
const order = { works: 'id', revisions: 'id', units: 'id', reference_entries: 'id', realizations: 'unit_id, ref_ordinal', relations: 'id' };

export async function exportPortable(db, path) {
  const file = await open(path, 'w');
  const hash = createHash('sha256');
  const statistics = {};
  let chunk = '';
  let bytes = 0;
  try {
    for (const table of tables) {
      statistics[table] = { records: 0, bytes: 0 };
      for (const row of db.prepare(`SELECT * FROM ${table} ORDER BY ${order[table]}`).iterate()) {
        const line = `${canonical({ table, row })}\n`;
        const size = Buffer.byteLength(line);
        statistics[table].records++;
        statistics[table].bytes += size;
        bytes += size;
        hash.update(line);
        chunk += line;
        if (chunk.length >= 1024 * 1024) { await file.write(chunk); chunk = ''; }
      }
    }
    if (chunk) await file.write(chunk);
  } finally { await file.close(); }
  return { sha256: hash.digest('hex'), bytes, tables: statistics };
}

export async function importPortable(path, databasePath, expectedHash) {
  const db = createStore(databasePath);
  const columns = new Map(tables.map((table) => [table, db.prepare(`PRAGMA table_info(${table})`).all().map((column) => column.name)]));
  const statements = new Map([...columns].map(([table, names]) => [table, db.prepare(`INSERT INTO ${table} (${names.join(',')}) VALUES (${names.map(() => '?').join(',')})`)]));
  const hash = createHash('sha256');
  const rawStream = createReadStream(path);
  // compose forwards file and gzip errors to the iterated readable stream.
  const stream = path.endsWith('.gz') ? compose(rawStream, createGunzip()) : rawStream;
  stream.on('data', (chunk) => hash.update(chunk));
  const lines = createInterface({ input: stream, crlfDelay: Infinity });
  db.exec('BEGIN');
  let committed = false;
  try {
    for await (const line of lines) {
      const { table, row } = JSON.parse(line);
      assert.ok(columns.has(table), `Unknown portable table: ${table}`);
      const names = columns.get(table);
      assert.deepEqual(Object.keys(row).sort(), [...names].sort(), `Portable columns: ${table}`);
      statements.get(table).run(...names.map((name) => row[name]));
    }
    assert.equal(hash.digest('hex'), expectedHash, 'Portable artifact checksum');
    integrityCheck(db);
    db.exec('COMMIT');
    committed = true;
    return { db, counts: counts(db) };
  } catch (error) {
    if (!committed) db.exec('ROLLBACK');
    db.close();
    throw error;
  } finally {
    lines.close();
    stream.destroy();
  }
}

export async function compressPortable(inputPath, outputPath) {
  await pipeline(createReadStream(inputPath), createGzip({ level: 9 }), createWriteStream(outputPath));
  const hash = createHash('sha256');
  let bytes = 0;
  for await (const chunk of createReadStream(outputPath)) { hash.update(chunk); bytes += chunk.length; }
  return { bytes, sha256: hash.digest('hex') };
}
