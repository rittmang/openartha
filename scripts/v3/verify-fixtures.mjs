// Actual imported-source excerpts plus adversarial fixtures, in a separate local
// database. This script never reads a production URL or publishes these texts.
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { createServer } from 'node:http';
import { readFile, writeFile } from 'node:fs/promises';
import pg from 'pg';
import Ajv from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import { createHandler } from '../../app/lib/v3/http.ts';
import { postgresReader, connectionOptions } from '../../app/lib/v3/postgres.ts';
import { canonical, hash } from '../../app/lib/v3/core.ts';

const state = JSON.parse(await readFile('work/v3/local-postgres.json', 'utf8'));
const connection = new URL(state.url);
assert.equal(connection.hostname, '127.0.0.1');
assert.equal(connection.username, 'v3_reader');
const database = `v3_fixture_${Date.now()}`;
connection.username = 'v3_setup';
const admin = new pg.Client(connectionOptions(connection.href)); await admin.connect();
await admin.query(`CREATE DATABASE ${database}`); // Generated identifier; loopback only.
connection.pathname = `/${database}`;
const setup = new pg.Client(connectionOptions(connection.href));
let server;
try {
  await setup.connect();
  await setup.query(await readFile('scripts/corpus-postgres/schema.sql', 'utf8'));
  const release = { id: 'local-fixtures', checksum: '', corpusChecksum: hash('local research excerpts'), backendMarker: 'openartha-v3-local-fixtures',
    offsetUnit: 'utf16-code-unit', normalization: 'none', works: [], revisions: [] };
  const inserted = { works: new Set(), revisions: new Set(), units: new Set(), reference_entries: new Set(), realizations: new Set(), relations: new Set() };
  const expected = new Map();
  let tanzilNotice;
  async function insert(table, row) {
    const id = table === 'realizations' ? `${row.unit_id}:${row.ref_ordinal}` : row.id;
    if (inserted[table].has(id)) return;
    const keys = Object.keys(row);
    await setup.query(`INSERT INTO openartha.${table} (${keys.join(',')}) VALUES (${keys.map((_, i) => `$${i + 1}`).join(',')})`, Object.values(row));
    inserted[table].add(id);
  }
  const profiles = {
    bible: [['bible-web', ['book', 'chapter', 'verse'], [1, 2]]],
    quran: [['quran-kufan', ['surah', 'ayah'], [1]], ['quran-tanzil-juz', ['juz'], []]],
    iliad: [['iliad-book-line', ['book', 'line'], [1]]],
    aeneid: [['aeneid-book-line', ['book', 'line'], [1]]],
    'diamond-sutra-kumarajiva': [['taisho-collection-page-line', ['collection', 'volume', 'text', 'page', 'column', 'line'], [1, 2, 3, 4, 5]]],
    'valmiki-ramayana': [['valmiki-gretil-critical', ['kanda', 'sarga', 'verse'], [1, 2]], ['valmiki-gretil-line', ['sourceVerseId', 'part', 'sourceLabel'], [1]]],
    ramcharitmanas: [['manas-source-block', ['kanda', 'sourceLabel'], [1]], ['manas-source-chaupai-line', ['kanda', 'block', 'group', 'line'], [1, 2, 3]], ['manas-source-meter-block', ['kanda', 'block', 'meter', 'group'], [1, 2, 3]]],
  };
  for (const file of ['work/corpus-model/reading.sqlite', 'work/corpus-model/ramayana-check.sqlite']) {
    const db = new DatabaseSync(file, { readOnly: true });
    try {
      for (const revision of db.prepare("SELECT * FROM revisions WHERE work_id!='gita' ORDER BY work_id,edition_id").all()) {
        if (revision.work_id === 'ramcharitmanas' && revision.edition_id !== 'ramcharitmanas-balkanda-check') continue;
        await insert('works', { id: revision.work_id }); await insert('revisions', revision);
        const descriptor = { id: revision.id, versionId: revision.edition_id, datasetId: revision.edition_id, workId: revision.work_id,
          title: `${revision.title} — local API excerpt fixture`, language: revision.language, kind: revision.kind,
          checksum: revision.checksum, recordCount: Number(revision.record_count), current: true };
        release.revisions.push(descriptor);
        if (revision.edition_id === 'quran-tanzil-uthmani') tanzilNotice = JSON.parse(revision.metadata_json).copyrightNotice;
        const units = db.prepare('SELECT * FROM units WHERE revision_id=? ORDER BY ordinal LIMIT 120').all(revision.id);
        expected.set(revision.id, units);
        for (const unit of units) {
          await insert('units', unit);
          for (const table of ['realizations', 'relations']) {
            for (const row of db.prepare(`SELECT * FROM ${table} WHERE unit_id=?`).all(unit.id)) {
              const id = row.reference_id || row.target_reference_id;
              await insert('reference_entries', db.prepare('SELECT * FROM reference_entries WHERE id=?').get(id));
              await insert(table, row);
            }
          }
        }
        if (!release.works.some((w) => w.id === revision.work_id)) {
          const systems = [];
          for (const [id, components, sectionDepths] of profiles[revision.work_id]) {
            const refs = db.prepare(`SELECT e.id,e.path_json,u.ordinal,z.ref_ordinal FROM reference_entries e
              JOIN realizations z ON z.reference_id=e.id JOIN units u ON u.id=z.unit_id
              WHERE u.revision_id=? AND u.ordinal<=? AND e.system=? ORDER BY u.ordinal,z.ref_ordinal,e.id`).all(revision.id, units.at(-1).ordinal, id);
            const seen = new Set();
            systems.push({ id, title: id, components, sectionDepths, anchorRevision: revision.id,
              references: refs.filter((r) => !seen.has(r.id) && seen.add(r.id)).map((r) => ({ id: r.id, path: JSON.parse(r.path_json), ordinal: Number(r.ordinal), refOrdinal: Number(r.ref_ordinal) })) });
          }
          release.works.push({ id: revision.work_id, title: revision.work_id, originalTitle: revision.work_id, language: revision.language,
            defaultVersion: descriptor.versionId, defaultSystem: systems[0].id, referenceSystems: systems });
        }
      }
    } finally { db.close(); }
  }
  // Explicit synthetic cases distinguish split/partial/omitted/unmapped and
  // section-prefix matching, Unicode spans and grouped relation fallback.
  const syntheticRevision = { id: 'synthetic-revision', edition_id: 'synthetic-version', work_id: 'synthetic', title: 'Adversarial fixture', language: 'mul', kind: 'root', source_json: '{}', metadata_json: '{}', header_json: '{}', checksum: hash('synthetic-revision'), record_count: 6 };
  await insert('works', { id: 'synthetic' }); await insert('revisions', syntheticRevision);
  const references = ['split', 'omitted', 'absent', 'grouped', 'prefix'].map((name, ordinal) => ({ id: `synthetic-${name}`, path: name === 'prefix' ? ['10', name] : ['1', name], ordinal, refOrdinal: 0 }));
  for (const r of references) await insert('reference_entries', { id: r.id, work_id: 'synthetic', system: 'synthetic-system', path_json: JSON.stringify(r.path) });
  const bodies = ['A😀אבधर्म', 'second', '', 'Grouped body', 'prefix', 'separate'];
  for (const [ordinal, text] of bodies.entries()) {
    const unit = { id: `synthetic-unit-${ordinal}`, revision_id: syntheticRevision.id, source_key: String(ordinal), ordinal, kind: ordinal === 2 ? 'omission' : 'text', text, text_checksum: hash(text), metadata_json: '{}', extras_json: '{}' };
    await insert('units', unit);
    if ([0, 1, 2, 4].includes(ordinal)) await insert('realizations', { reference_id: references[ordinal <= 1 ? 0 : ordinal === 2 ? 1 : 4].id,
      revision_id: syntheticRevision.id, unit_id: unit.id, ref_ordinal: 0, role: 'primary', state: ordinal === 2 ? 'omitted' : 'present',
      start_offset: ordinal === 0 ? 1 : 0, end_offset: ordinal === 0 ? 3 : text.length, descriptor_json: '{}' });
    if (ordinal === 3) await insert('relations', { id: 'synthetic-group-relation', unit_id: unit.id, target_reference_id: references[3].id, ordinal: 0, predicate: 'commentary_on', descriptor_json: '{"coverage":"shared-span"}' });
  }
  release.revisions.push({ id: syntheticRevision.id, versionId: syntheticRevision.edition_id, datasetId: syntheticRevision.edition_id, workId: 'synthetic', title: 'Synthetic', language: 'mul', kind: 'root', checksum: syntheticRevision.checksum, recordCount: 6, current: true });
  release.works.push({ id: 'synthetic', title: 'Synthetic', originalTitle: 'Synthetic', language: 'mul', defaultVersion: syntheticRevision.edition_id, defaultSystem: 'synthetic-system',
    referenceSystems: [{ id: 'synthetic-system', title: 'Synthetic', components: ['section', 'label'], sectionDepths: [1], anchorRevision: syntheticRevision.id, references }] });
  const { id: ignoredId, checksum: ignoredChecksum, ...payload } = release;
  void ignoredId; void ignoredChecksum;
  release.id = `fixtures_${hash(canonical(payload))}`;
  release.checksum = hash(canonical({ id: release.id, ...payload }));
  await setup.query("COMMENT ON TABLE openartha.revisions IS 'openartha-v3-local-fixtures'");
  await setup.query('GRANT USAGE ON SCHEMA openartha TO v3_reader; GRANT SELECT ON ALL TABLES IN SCHEMA openartha TO v3_reader');
  connection.username = 'v3_reader';
  const handle = createHandler(postgresReader(() => connection.href), release);
  server = createServer(async (req, res) => {
    const response = await handle(new Request(`http://localhost${req.url}`, { method: req.method, headers: req.headers }));
    res.writeHead(response.status, Object.fromEntries(response.headers)); res.end(Buffer.from(await response.arrayBuffer()));
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}`;
  const schema = JSON.parse(await readFile('public/api-spec/v3/schema.json', 'utf8'));
  const ajv = new Ajv({ strict: true, allErrors: true }); addFormats(ajv); ajv.addSchema(schema);
  let requests = 0;
  async function get(path, shape) {
    const response = await fetch(`${base}${path}`), body = await response.json(); requests++;
    assert.equal(response.status, 200, JSON.stringify(body));
    const validate = ajv.getSchema(`${schema.$id}#/$defs/${shape}`); assert.ok(validate(body), JSON.stringify(validate.errors));
    return body;
  }
  const examples = [];
  for (const work of release.works.filter((w) => w.id !== 'synthetic')) {
    for (const revision of release.revisions.filter((r) => r.workId === work.id)) {
      const units = expected.get(revision.id);
      let page = await get(`/api/v3/works/${work.id}/versions/${revision.versionId}/units?limit=17`, 'units'), all = [...page.data];
      while (page.links.next) { page = await get(page.links.next, 'units'); all.push(...page.data); }
      assert.deepEqual(all.map((u) => [u.id, u.text, u.checksum]), units.map((u) => [u.id, u.text, u.text_checksum]));
    }
    for (const system of work.referenceSystems) {
      const entry = system.references.find((r) => r.ordinal > 0) || system.references[0];
      assert.ok(entry, system.id);
      const route = `/api/v3/works/${work.id}/versions/${work.defaultVersion}/passages`;
      const query = new URLSearchParams({ system: system.id, path: JSON.stringify(entry.path), limit: '5' });
      const response = await get(`${route}?${query}`, 'passages');
      assert.ok(response.data.length, `${work.id}/${system.id}`);
      for (const part of response.data) assert.equal(part.checksum, hash(part.text));
      if (examples.length < 3 || ['bible', 'quran'].includes(work.id)) examples.push({ work: work.id, request: `${route}?${query}`, response });
      if (system.sectionDepths.length) {
        query.set('scope', 'section'); query.set('path', JSON.stringify(entry.path.slice(0, system.sectionDepths.at(-1))));
        const section = await get(`${route}?${query}`, 'passages'); assert.ok(section.meta.resolution.parts > 0);
      }
    }
  }
  for (const [workId, path, count, parts] of [['bible', ['GEN', '1'], 31, 33], ['quran', ['1'], 7, 7]]) {
    const work = release.works.find((w) => w.id === workId);
    const query = new URLSearchParams({ path: JSON.stringify(path), scope: 'section', limit: '100' });
    const chapter = await get(`/api/v3/works/${workId}/versions/${work.defaultVersion}/passages?${query}`, 'passages');
    assert.equal(chapter.meta.resolution.requestedReferences, count);
    assert.equal(chapter.meta.resolution.parts, parts);
    assert.equal(chapter.data.length, parts);
    examples.push({ work: workId, request: `/api/v3/works/${workId}/versions/${work.defaultVersion}/passages?${query}`, response: chapter });
  }
  async function synthetic(path, more = {}) {
    return get(`/api/v3/works/synthetic/versions/synthetic-version/passages?${new URLSearchParams({ path: JSON.stringify(path), ...more })}`, 'passages');
  }
  const split = await synthetic(['1', 'split'], { limit: '1' }); assert.equal(split.meta.resolution.state, 'split'); assert.equal(split.meta.resolution.parts, 2); assert.equal(split.data[0].text, '😀');
  assert.notEqual(split.data[0].checksum, split.data[0].unitChecksum);
  assert.equal((await get(split.links.next, 'passages')).data[0].text, 'second');
  assert.equal((await synthetic(['1', 'omitted'])).meta.resolution.state, 'omitted');
  assert.equal((await synthetic(['1', 'absent'])).meta.resolution.state, 'unmapped');
  const grouped = await synthetic(['1', 'grouped']); assert.equal(grouped.meta.resolution.state, 'partial'); assert.equal(grouped.data[0].via, 'relation');
  const section = await synthetic(['1'], { scope: 'section', limit: '100' }); assert.equal(section.meta.resolution.state, 'partial');
  assert.ok(!section.data.some((p) => p.text === 'prefix'));
  const report = { status: 'passed', requests, works: release.works.filter((w) => w.id !== 'synthetic').map((w) => w.id),
    realSourceRevisions: expected.size, sourceUnits: [...expected.values()].reduce((n, rows) => n + rows.length, 0),
    scope: 'First120 source units per selected imported revision, including complete Genesis1 and Quran surah1; local research excerpts only.',
    syntheticChecks: ['split before pagination', 'omitted vs unmapped', 'shared-span relation', 'partial section', 'component-prefix isolation', 'UTF-16 emoji slice'],
    productionManifestChanged: false, productionDatabaseAccessed: false };
  await writeFile('research/corpus-model/v3-cross-text-http.json', `${JSON.stringify(report, null, 2)}\n`);
  await writeFile('work/v3/cross-text-examples.json', `${JSON.stringify(examples, null, 2)}\n`);
  const gitaResponse = await fetch('http://127.0.0.1:4317/api/v3/works/gita/versions/gita-devanagari/passages?path=%5B%221%22,%221%22%5D');
  assert.equal(gitaResponse.status, 200);
  const publicExamples = [{ work: 'gita', request: '/api/v3/works/gita/versions/gita-devanagari/passages?path=%5B%221%22,%221%22%5D', response: await gitaResponse.json() },
    ...examples.filter((e) => ['bible', 'quran'].includes(e.work) && !e.request.includes('scope=')).slice(0, 2)];
  await writeFile('docs/api/v3/examples.json', `${JSON.stringify({ status: 'Local verification examples; Bible/Quran fixture IDs are not production resources.',
    tanzilCopyrightNotice: tanzilNotice,
    attribution: { gita: 'VedicScriptures Bhagavad Gita, source-specific GPL-3.0 transcription terms retained in revision metadata.',
      bible: 'World English Bible, public domain, eBible.org pinned USFX research import.',
      quran: 'Tanzil Quran Text, Uthmani1.1, https://tanzil.net — verbatim excerpts; Tanzil attribution and no-change terms apply. See research/corpus-model/source-catalog.json.' },
    examples: publicExamples }, null, 2)}\n`);
  console.log(JSON.stringify(report));
} finally {
  if (server) await new Promise((resolve) => server.close(resolve));
  await setup.end();
  await admin.query(`DROP DATABASE ${database}`);
  await admin.end();
}
