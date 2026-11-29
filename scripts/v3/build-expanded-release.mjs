// Offline publication projection over already verified, immutable local imports.
import { DatabaseSync } from 'node:sqlite';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { canonical, sha256 } from '../corpus/model.mjs';

const previous = JSON.parse(await readFile('corpus/catalogs/releases/gita-bootstrap.json', 'utf8'));
const prepared = JSON.parse(await readFile('work/corpus-postgres/expanded/release.json', 'utf8'));
if (prepared.baselinePortableSha256 !== previous.corpusChecksum) throw new Error('Expanded package has a different baseline');
const publicDatasets = new Set(['bible-web-usfx', 'quran-tanzil-uthmani', 'iliad-perseus-book1', 'aeneid-perseus-book1']);
const profiles = {
  bible: ['World English Bible', 'World English Bible', 'en', [
    ['bible-web', ['book', 'chapter', 'verse'], [1, 2]], ['bible-web-layout', ['book', 'sourceBlock'], [1]],
    ['bible-web-notes', ['book', 'sourceRecord'], [1]], ['bible-web-markers', ['book', 'sourceRecord'], [1]],
    ['bible-web-printed', ['book', 'chapter', 'printedVerse'], [1, 2]],
  ]],
  quran: ['Qur’an — Tanzil Uthmani 1.1', 'القرآن الكريم', 'ar', [
    ['quran-kufan', ['surah', 'ayah'], [1]], ...['juz', 'hizb', 'hizb-quarter', 'ruku', 'manzil', 'madani-page'].map((name) => [`quran-tanzil-${name}`, [name], []]),
  ]],
  iliad: ['Iliad — Book 1', 'Ἰλιάς', 'grc', [['iliad-book-line', ['book', 'line'], [1]], ['iliad-perseus-card', ['book', 'card'], [1]]]],
  aeneid: ['Aeneid — Book 1', 'Aeneis', 'la', [['aeneid-book-line', ['book', 'line'], [1]], ['aeneid-perseus-card', ['book', 'card'], [1]]]],
  'diamond-sutra-kumarajiva': ['Diamond Sutra — local research', '金剛般若波羅蜜經', 'lzh-Hant', [
    ['taisho-collection-page-line', ['collection', 'volume', 'text', 'page', 'column', 'line'], [1, 2, 3, 4, 5]],
    ['cbeta-source-annotation', ['annotationCollection', 'sourceIndex'], [1]],
  ]],
  'valmiki-ramayana': ['Vālmīki Rāmāyaṇa — GRETIL local research', 'रामायणम्', 'sa-Latn', [
    ['valmiki-gretil-critical', ['kanda', 'sarga', 'verse'], [1, 2]], ['valmiki-gretil-line', ['sourceVerseId', 'part', 'sourceLabel'], [1]],
  ]],
  ramcharitmanas: ['Rāmcaritmānas — supplied seven-section research source', 'रामचरितमानस', 'mul', [
    ['manas-source-block', ['kanda', 'sourceBlock'], [1]], ['manas-source-chaupai-line', ['kanda', 'block', 'group', 'line'], [1, 2, 3]],
    ['manas-source-meter-block', ['kanda', 'block', 'meter', 'group'], [1, 2, 3]], ['manas-source-doha-or-soratha', ['kanda', 'sourceBlock'], [1]],
  ]],
};
const connections = ['work/corpus-model/reading.sqlite', 'work/corpus-model/ramayana-check.sqlite'].map((file) => new DatabaseSync(file, { readOnly: true }));
try {
  const datasets = [];
  for (const db of connections) for (const row of db.prepare("SELECT * FROM revisions WHERE work_id!='gita'").all()) {
    const approved = prepared.revisions.find((r) => r.id === row.id);
    if (!approved || approved.checksum !== row.checksum || approved.records !== row.record_count) throw new Error(`Unverified revision ${row.id}`);
    const metadata = JSON.parse(row.metadata_json), source = JSON.parse(row.source_json);
    const { localPath, ...publicSource } = source; void localPath;
    const descriptor = { id: row.id, versionId: row.edition_id, datasetId: row.edition_id, workId: row.work_id,
      title: row.title, language: row.language, kind: row.kind, checksum: row.checksum, recordCount: row.record_count, current: true,
      source: publicSource, attribution: metadata.attribution || source.rights, coverage: metadata.coverage,
      ...(metadata.copyrightNotice ? { notices: [metadata.copyrightNotice] } : {}),
    };
    datasets.push({ db, row, metadata, descriptor });
  }
  if (datasets.length !== 14 || datasets.filter((d) => publicDatasets.has(d.row.edition_id)).length !== 4) throw new Error('Unexpected publication inventory');
  function workFor(workId) {
    const [title, originalTitle, language, systems] = profiles[workId];
    const selected = datasets.filter((d) => d.row.work_id === workId).sort((a, b) =>
      workId === 'ramcharitmanas' ? Number(a.metadata.kanda) - Number(b.metadata.kanda) : a.row.edition_id.localeCompare(b.row.edition_id));
    const referenceSystems = systems.map(([id, components, sectionDepths]) => {
      const seen = new Set(); let firstReference;
      for (const [anchorIndex, dataset] of selected.entries()) {
        for (const row of dataset.db.prepare(`SELECT e.id,e.path_json,u.ordinal,z.ref_ordinal FROM reference_entries e
          JOIN realizations z ON z.reference_id=e.id JOIN units u ON u.id=z.unit_id
          WHERE z.revision_id=? AND e.system=? ORDER BY u.ordinal,z.ref_ordinal,e.id`).all(dataset.row.id, id)) {
          if (seen.has(row.id)) continue;
          const path = JSON.parse(row.path_json);
          if (path.length !== components.length) throw new Error(`Wrong reference components for ${id}`);
          firstReference ??= { id: row.id, path, ordinal: row.ordinal, refOrdinal: row.ref_ordinal, anchorIndex };
          seen.add(row.id);
        }
      }
      if (!firstReference) throw new Error(`No references for ${id}`);
      return { id, title: id, components, sectionDepths, storage: 'database', anchorRevision: selected[0].row.id,
        anchorRevisions: selected.map((d) => d.row.id), referenceCount: seen.size, firstReference };
    });
    for (const d of selected) {
      const ref = d.db.prepare(`SELECT e.path_json FROM reference_entries e JOIN realizations z ON z.reference_id=e.id
        JOIN units u ON u.id=z.unit_id WHERE z.revision_id=? AND e.system=? ORDER BY u.ordinal,z.ref_ordinal LIMIT 1`).get(d.row.id, systems[0][0]);
      if (ref) d.descriptor.firstReference = { system: systems[0][0], path: JSON.parse(ref.path_json) };
    }
    return { id: workId, title, originalTitle, language, defaultVersion: selected[0].descriptor.versionId,
      defaultSystem: referenceSystems[0].id, referenceSystems, coverage: selected.map((d) => ({ versionId: d.descriptor.versionId, coverage: d.metadata.coverage })) };
  }
  const extraWorks = Object.keys(profiles).map(workFor);
  async function publish(access, selected, output) {
    const ids = new Set(selected.map((d) => d.row.work_id));
    const payload = { corpusChecksum: prepared.unionPortableSha256, backendMarker: previous.backendMarker,
      offsetUnit: previous.offsetUnit, normalization: previous.normalization, access, previousRelease: previous.id,
      works: [...previous.works, ...extraWorks.filter((w) => ids.has(w.id))], revisions: [...previous.revisions, ...selected.map((d) => d.descriptor)] };
    const identified = { id: `release_${sha256(canonical(payload))}`, ...payload };
    const release = { ...identified, checksum: sha256(canonical(identified)) };
    await writeFile(output, `${JSON.stringify(release, null, 2)}\n`);
    console.log(JSON.stringify({ output, access, id: release.id, works: release.works.length, revisions: release.revisions.length,
      dynamicSystems: release.works.flatMap((w) => w.referenceSystems).filter((s) => s.storage === 'database').length }));
  }
  await mkdir('work/v3', { recursive: true });
  await publish('public', datasets.filter((d) => publicDatasets.has(d.row.edition_id)), 'corpus/catalogs/releases/expanded-public.json');
  await publish('local-research', datasets, 'work/v3/expanded-research-release.json');
} finally { for (const db of connections) db.close(); }
