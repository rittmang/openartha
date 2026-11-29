import { DatabaseSync } from 'node:sqlite';
import { readFile, writeFile } from 'node:fs/promises';
import { canonical, sha256 } from '../corpus/model.mjs';

// Explicitly offline: consumes the verified committed export restored locally.
const db = new DatabaseSync(process.argv[2] || 'work/corpus-postgres/planetscale-committed-verify-20261114/reconstructed.sqlite', { readOnly: true });
try {
  const bootstrap = JSON.parse(await readFile('work/corpus-postgres/gita/release.json', 'utf8'));
  const rows = db.prepare('SELECT * FROM revisions ORDER BY edition_id, id').all().filter((r) =>
    ['current-reading-edition', 'historical-reading-edition'].includes(JSON.parse(r.metadata_json).role));
  const revisions = rows.map((r) => {
    const metadata = JSON.parse(r.metadata_json);
    const versionId = metadata.edition?.id || metadata.editionId || `gita-${metadata.representation}`;
    if (!versionId || versionId.includes('undefined')) throw new Error(`Version identity missing: ${r.edition_id}`);
    return { id: r.id, versionId, datasetId: r.edition_id, workId: r.work_id, title: r.title,
      language: r.language, kind: r.kind, checksum: r.checksum, recordCount: r.record_count,
      current: metadata.role === 'current-reading-edition' };
  });
  const systems = [
    { id: 'gita-standard', title: 'Canonical chapter and verse', components: ['chapter', 'verse'], sectionDepths: [1], anchor: 'gita-devanagari-gita-1.0.0-rc.1' },
    { id: 'gita-vedic-source', title: 'VedicScriptures source numbering, including paratext', components: ['sourceChapter', 'sourceVerse'], sectionDepths: [1], anchor: 'abhinavagupta-et-gita-commentaries-0.2.1' },
    { id: 'gita-arnold-canonical-alignment', title: 'Arnold canonical alignment and chapter paratext', components: ['chapter', 'label'], sectionDepths: [1], anchor: 'edwin-arnold-et-gita-edwin-arnold-1.0.0' },
  ].map(({ anchor, ...system }) => {
    const revision = revisions.find((r) => r.datasetId === anchor);
    if (!revision) throw new Error(`Missing navigation anchor ${anchor}`);
    const references = db.prepare(`SELECT e.id,e.path_json,u.ordinal,z.ref_ordinal
      FROM reference_entries e JOIN realizations z ON z.reference_id=e.id
      JOIN units u ON u.id=z.unit_id WHERE z.revision_id=? AND e.system=?
      ORDER BY u.ordinal,z.ref_ordinal,e.id`).all(revision.id, system.id);
    const seen = new Set();
    return { ...system, anchorRevision: revision.id, references: references.filter((r) => {
      if (seen.has(r.id)) return false;
      seen.add(r.id); return true;
    }).map((r) => ({ id: r.id, path: JSON.parse(r.path_json), ordinal: r.ordinal, refOrdinal: r.ref_ordinal })) };
  });
  const payload = {
    corpusChecksum: bootstrap.portableSha256,
    offsetUnit: 'utf16-code-unit', normalization: 'none',
    backendMarker: `openartha-gita-bootstrap/1 portable=${bootstrap.portableSha256} schema=${bootstrap.schemaSha256}`,
    works: [{ id: 'gita', title: 'Bhagavad Gita', originalTitle: 'भगवद्गीता', language: 'sa',
      defaultVersion: 'gita-devanagari', defaultSystem: 'gita-standard', referenceSystems: systems }], revisions,
  };
  if (revisions.length !== 75 || revisions.filter((r) => r.current).length !== 33) throw new Error('Unexpected published revision inventory');
  // Publication policy and navigation are part of the immutable API snapshot.
  const identified = { id: `release_${sha256(canonical(payload))}`, ...payload };
  const release = { ...identified, checksum: sha256(canonical(identified)) };
  await writeFile('corpus/catalogs/releases/gita-bootstrap.json', `${JSON.stringify(release, null, 2)}\n`);
  console.log(JSON.stringify({ release: release.id, checksum: release.checksum, revisions: revisions.length,
    references: systems.map((s) => ({ id: s.id, count: s.references.length })) }));
} finally { db.close(); }
