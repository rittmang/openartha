import { createHash } from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';

export function canonical(value) {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`;
  return `{${Object.keys(value).sort().map((key) => `${JSON.stringify(key)}:${canonical(value[key])}`).join(',')}}`;
}

export function sha256(value) {
  return createHash('sha256').update(value).digest('hex');
}

const identity = (kind, ...parts) => `${kind}_${sha256(canonical(parts))}`;
export const referenceId = (workId, system, path) => identity('ref', workId, system, path);

// These are the six logical reading-core tables. Source bytes and the manifest
// are immutable files; this SQLite file is a rebuildable indexed projection.
export const schema = `
PRAGMA foreign_keys = ON;
CREATE TABLE works (
  id TEXT PRIMARY KEY
) STRICT;
CREATE TABLE revisions (
  id TEXT PRIMARY KEY,
  edition_id TEXT NOT NULL,
  work_id TEXT NOT NULL REFERENCES works(id),
  title TEXT NOT NULL,
  language TEXT NOT NULL,
  kind TEXT NOT NULL,
  source_json TEXT NOT NULL CHECK(json_valid(source_json)),
  metadata_json TEXT NOT NULL CHECK(json_valid(metadata_json)),
  header_json TEXT NOT NULL CHECK(json_valid(header_json)),
  checksum TEXT NOT NULL UNIQUE,
  record_count INTEGER NOT NULL CHECK(record_count >= 0)
) STRICT;
CREATE INDEX revisions_work ON revisions(work_id, edition_id);
CREATE TABLE units (
  id TEXT PRIMARY KEY,
  revision_id TEXT NOT NULL REFERENCES revisions(id),
  source_key TEXT NOT NULL,
  ordinal INTEGER NOT NULL CHECK(ordinal >= 0),
  kind TEXT NOT NULL,
  text TEXT NOT NULL,
  text_checksum TEXT NOT NULL,
  metadata_json TEXT NOT NULL CHECK(json_valid(metadata_json)),
  extras_json TEXT NOT NULL CHECK(json_valid(extras_json)),
  UNIQUE(revision_id, source_key),
  UNIQUE(revision_id, ordinal)
) STRICT;
CREATE TABLE reference_entries (
  id TEXT PRIMARY KEY,
  work_id TEXT NOT NULL REFERENCES works(id),
  system TEXT NOT NULL,
  path_json TEXT NOT NULL CHECK(json_valid(path_json)),
  UNIQUE(work_id, system, path_json)
) STRICT;
CREATE TABLE realizations (
  reference_id TEXT NOT NULL REFERENCES reference_entries(id),
  revision_id TEXT NOT NULL REFERENCES revisions(id),
  unit_id TEXT NOT NULL REFERENCES units(id),
  ref_ordinal INTEGER NOT NULL CHECK(ref_ordinal >= 0),
  role TEXT NOT NULL CHECK(role IN ('primary', 'additional')),
  state TEXT NOT NULL CHECK(state IN ('present', 'omitted', 'partial')),
  start_offset INTEGER NOT NULL CHECK(start_offset >= 0),
  end_offset INTEGER NOT NULL CHECK(end_offset >= start_offset),
  descriptor_json TEXT NOT NULL CHECK(json_valid(descriptor_json)),
  PRIMARY KEY(unit_id, ref_ordinal)
) STRICT;
CREATE INDEX realizations_lookup ON realizations(reference_id, revision_id);
CREATE TABLE relations (
  id TEXT PRIMARY KEY,
  unit_id TEXT NOT NULL REFERENCES units(id),
  target_reference_id TEXT NOT NULL REFERENCES reference_entries(id),
  ordinal INTEGER NOT NULL CHECK(ordinal >= 0),
  predicate TEXT NOT NULL,
  descriptor_json TEXT NOT NULL CHECK(json_valid(descriptor_json)),
  UNIQUE(unit_id, ordinal)
) STRICT;
CREATE INDEX relations_target ON relations(target_reference_id, predicate);
`;

function checkReference(ref, context) {
  if (!ref || typeof ref.system !== 'string' || !ref.system || !Array.isArray(ref.path)
    || !ref.path.length || ref.path.some((part) => typeof part !== 'string' || !part)) {
    throw new Error(`Invalid reference: ${context}`);
  }
}

export function validateDataset(dataset) {
  for (const key of ['id', 'workId', 'title', 'language', 'kind']) {
    if (typeof dataset[key] !== 'string' || !dataset[key]) throw new Error(`Missing dataset ${key}`);
  }
  if (!dataset.source || !/^[0-9a-f]{64}$/.test(dataset.source.sha256)) throw new Error(`Missing source checksum: ${dataset.id}`);
  if (!dataset.source.rights || !dataset.source.localPath) throw new Error(`Missing source evidence: ${dataset.id}`);
  if (!Array.isArray(dataset.records) || !dataset.records.length) throw new Error(`Empty dataset: ${dataset.id}`);
  const keys = new Set();
  dataset.records.forEach((record, ordinal) => {
    if (!record.key || typeof record.key !== 'string' || keys.has(record.key)) throw new Error(`Duplicate/invalid record key: ${dataset.id}/${record.key}`);
    keys.add(record.key);
    if (record.order !== ordinal) throw new Error(`Noncontiguous source order: ${dataset.id}/${record.key}`);
    if (typeof record.text !== 'string' || typeof record.kind !== 'string') throw new Error(`Invalid body: ${dataset.id}/${record.key}`);
    if (!record.text && record.kind !== 'omission' && record.metadata?.allowEmpty !== true) throw new Error(`Undeclared empty text: ${dataset.id}/${record.key}`);
    for (const ref of [record.reference, ...(record.references ?? [])].filter(Boolean)) {
      checkReference(ref, `${dataset.id}/${record.key}`);
      const start = ref.start ?? 0;
      const end = ref.end ?? record.text.length;
      // Offsets are explicitly UTF-16 code units, matching JavaScript substring.
      if (!Number.isInteger(start) || !Number.isInteger(end) || start < 0 || end < start || end > record.text.length) throw new Error(`Invalid text span: ${record.key}`);
      for (const offset of [start, end]) {
        if (offset > 0 && offset < record.text.length && /[\uD800-\uDBFF]/.test(record.text[offset - 1]) && /[\uDC00-\uDFFF]/.test(record.text[offset])) throw new Error(`Split surrogate pair: ${record.key}`);
      }
    }
    for (const target of record.targets ?? []) {
      checkReference(target, `${record.key} target`);
      if (typeof target.workId !== 'string' || !target.workId || typeof target.relation !== 'string' || !target.relation) throw new Error(`Invalid relation: ${record.key}`);
    }
  });
}

export function createStore(path = ':memory:') {
  const db = new DatabaseSync(path);
  db.exec(schema);
  return db;
}

export function importDatasets(db, datasets) {
  const statements = {
    work: db.prepare('INSERT OR IGNORE INTO works VALUES (?)'),
    revision: db.prepare('INSERT INTO revisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'),
    unit: db.prepare('INSERT INTO units VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)'),
    ref: db.prepare('INSERT OR IGNORE INTO reference_entries VALUES (?, ?, ?, ?)'),
    realization: db.prepare('INSERT INTO realizations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)'),
    relation: db.prepare('INSERT INTO relations VALUES (?, ?, ?, ?, ?, ?)'),
  };
  function ensureReference(workId, ref) {
    statements.work.run(workId);
    const id = referenceId(workId, ref.system, ref.path);
    statements.ref.run(id, workId, ref.system, canonical(ref.path));
    return id;
  }
  db.exec('BEGIN');
  try {
    const imported = new Set();
    for (const dataset of datasets) {
      validateDataset(dataset);
      const checksum = sha256(canonical(dataset));
      const importKey = `${dataset.id}:${checksum}`;
      if (imported.has(importKey)) throw new Error(`Duplicate revision: ${dataset.id}`);
      imported.add(importKey);
      const revisionId = `rev_${checksum}`;
      const { records, ...header } = dataset;
      statements.work.run(dataset.workId);
      statements.revision.run(revisionId, dataset.id, dataset.workId, dataset.title, dataset.language,
        dataset.kind, canonical(dataset.source), canonical(dataset.metadata ?? {}), canonical(header), checksum, records.length);
      for (const record of records) {
        const unitId = identity('unit', revisionId, record.key);
        const { key, order, kind, text, metadata, reference, references, targets, ...extras } = record;
        // Preserve absence vs empty arrays/metadata exactly during reconstruction.
        const presence = { extras, fields: Object.keys(record).filter((name) => ['metadata', 'reference', 'references', 'targets'].includes(name)) };
        statements.unit.run(unitId, revisionId, key, order, kind, text, sha256(text), canonical(metadata ?? {}), canonical(presence));
        const refs = [...(reference ? [{ ref: reference, role: 'primary' }] : []), ...(references ?? []).map((ref) => ({ ref, role: 'additional' }))];
        refs.forEach(({ ref, role }, ordinal) => {
          const refId = ensureReference(dataset.workId, ref);
          const state = record.kind === 'omission' ? 'omitted' : ref.state ?? 'present';
          statements.realization.run(refId, revisionId, unitId, ordinal, role, state,
            ref.start ?? 0, ref.end ?? text.length, canonical(ref));
        });
        (targets ?? []).forEach((target, ordinal) => {
          const refId = ensureReference(target.workId, target);
          statements.relation.run(identity('rel', unitId, ordinal), unitId, refId, ordinal, target.relation, canonical(target));
        });
      }
    }
    db.exec('COMMIT');
  } catch (error) {
    db.exec('ROLLBACK');
    throw error;
  }
  return integrityCheck(db);
}

function selectRevision(db, editionId, revisionId) {
  const rows = revisionId
    ? db.prepare('SELECT * FROM revisions WHERE edition_id = ? AND id = ?').all(editionId, revisionId)
    : db.prepare('SELECT * FROM revisions WHERE edition_id = ?').all(editionId);
  if (!rows.length) throw new Error(`Unknown edition/revision: ${editionId}`);
  if (rows.length > 1) throw new Error(`Explicit revision required: ${editionId}`);
  return rows[0];
}

export function exportDataset(db, editionId, revisionId) {
  const revision = selectRevision(db, editionId, revisionId);
  const records = db.prepare('SELECT * FROM units WHERE revision_id = ? ORDER BY ordinal').all(revision.id).map((row) => {
    const saved = JSON.parse(row.extras_json);
    const extras = saved.extras;
    const fields = new Set(saved.fields);
    const record = { ...extras, key: row.source_key, order: row.ordinal, kind: row.kind, text: row.text };
    if (fields.has('metadata')) record.metadata = JSON.parse(row.metadata_json);
    const refs = db.prepare('SELECT * FROM realizations WHERE unit_id = ? ORDER BY ref_ordinal').all(row.id);
    if (fields.has('reference')) record.reference = refs.filter((item) => item.role === 'primary').map((item) => JSON.parse(item.descriptor_json))[0];
    if (fields.has('references')) record.references = refs.filter((item) => item.role === 'additional').map((item) => JSON.parse(item.descriptor_json));
    if (fields.has('targets')) record.targets = db.prepare('SELECT descriptor_json FROM relations WHERE unit_id = ? ORDER BY ordinal').all(row.id).map((item) => JSON.parse(item.descriptor_json));
    if (sha256(row.text) !== row.text_checksum) throw new Error(`Body checksum mismatch: ${row.id}`);
    return record;
  });
  const dataset = { ...JSON.parse(revision.header_json), records };
  if (records.length !== revision.record_count || sha256(canonical(dataset)) !== revision.checksum) throw new Error(`Revision checksum mismatch: ${editionId}`);
  return dataset;
}

export function resolveReference(db, { workId, system, path, editionId, revisionId }) {
  checkReference({ system, path }, 'query');
  const revision = selectRevision(db, editionId, revisionId);
  if (revision.work_id !== workId) throw new Error('Reference work does not match selected edition');
  const refId = referenceId(workId, system, path);
  const entry = db.prepare('SELECT * FROM reference_entries WHERE id = ?').get(refId);
  if (!entry) return { state: 'unknown', referenceId: refId, parts: [] };
  const parts = db.prepare(`SELECT u.source_key, u.ordinal, u.kind, u.text, u.text_checksum, u.metadata_json,
      z.state, z.start_offset, z.end_offset, r.edition_id
    FROM realizations z JOIN units u ON u.id = z.unit_id JOIN revisions r ON r.id = z.revision_id
    WHERE z.reference_id = ? AND r.id = ? ORDER BY u.ordinal, z.ref_ordinal`).all(refId, revision.id);
  return {
    state: !parts.length ? 'unmapped' : parts.every((part) => part.state === 'omitted') ? 'omitted' : parts.some((part) => part.state === 'partial' || part.state === 'omitted') ? 'partial' : parts.length > 1 ? 'split' : 'present',
    referenceId: refId,
    parts: parts.map((part) => ({ ...part, metadata: JSON.parse(part.metadata_json), text: part.text.slice(part.start_offset, part.end_offset) })),
  };
}

export function relatedReadings(db, { workId, system, path, limit = 100, revisionIds }) {
  if (!Number.isInteger(limit) || limit < 1 || limit > 1000) throw new Error('Invalid related-reading limit');
  if (!Array.isArray(revisionIds) || !revisionIds.length || revisionIds.some((id) => typeof id !== 'string')) throw new Error('Pin allowed revisions for related readings');
  return db.prepare(`SELECT r.edition_id, r.id AS revision_id, u.source_key, u.text, u.kind, u.metadata_json, x.predicate
    FROM relations x JOIN units u ON u.id = x.unit_id JOIN revisions r ON r.id = u.revision_id
    WHERE x.target_reference_id = ? AND r.id IN (${revisionIds.map(() => '?').join(',')})
    ORDER BY r.edition_id, r.id, u.ordinal, x.ordinal LIMIT ?`).all(referenceId(workId, system, path), ...revisionIds, limit)
    .map((row) => ({ ...row, metadata: JSON.parse(row.metadata_json) }));
}

export function navigate(db, editionId, key, revisionId) {
  const revision = selectRevision(db, editionId, revisionId);
  const current = db.prepare('SELECT * FROM units WHERE revision_id=? AND source_key=?').get(revision.id, key);
  if (!current) return null;
  const at = (ordinal) => db.prepare('SELECT source_key, ordinal, kind, text FROM units WHERE revision_id=? AND ordinal=?').get(current.revision_id, ordinal) ?? null;
  return { previous: at(current.ordinal - 1), current: at(current.ordinal), next: at(current.ordinal + 1) };
}

export function searchSubstring(db, editionId, query, limit = 50, revisionId) {
  if (typeof query !== 'string' || !query || !Number.isInteger(limit) || limit < 1 || limit > 1000) throw new Error('Invalid search');
  const revision = selectRevision(db, editionId, revisionId);
  // Exact Unicode substring baseline, deliberately no universal Western tokenizer.
  // This bounded result query is a scan: measured below, not claimed production-ready.
  return db.prepare(`SELECT u.source_key, u.ordinal, u.text FROM units u JOIN revisions r ON r.id=u.revision_id
    WHERE r.id=? AND instr(u.text, ?) > 0 ORDER BY u.ordinal LIMIT ?`).all(revision.id, query, limit);
}

export function integrityCheck(db) {
  const sqlite = db.prepare('PRAGMA integrity_check').all();
  const foreignKeys = db.prepare('PRAGMA foreign_key_check').all();
  if (sqlite.length !== 1 || sqlite[0].integrity_check !== 'ok' || foreignKeys.length) throw new Error('SQLite integrity failed');
  const badParts = db.prepare(`SELECT COUNT(*) n FROM realizations z JOIN units u ON u.id=z.unit_id
    WHERE z.revision_id != u.revision_id`).get().n;
  if (badParts) throw new Error('Cross-revision realization');
  return { integrity: 'ok', foreignKeyViolations: foreignKeys.length };
}

export function counts(db) {
  return Object.fromEntries(['works', 'revisions', 'units', 'reference_entries', 'realizations', 'relations']
    .map((table) => [table, db.prepare(`SELECT COUNT(*) n FROM ${table}`).get().n]));
}
