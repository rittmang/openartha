import { canonical, hash, integer, MAX_SECTION_REFERENCES, requireValue } from './core.ts';
import type { Reader, ReferenceEntry, ReferenceSelection, Revision, Row } from './types.ts';

const json = (value: unknown) => JSON.parse(String(value));
export function unit(row: Row) {
  const text = String(row.text);
  requireValue(hash(text) === row.text_checksum, 503, 'CORPUS_INTEGRITY', 'Stored content failed its checksum.');
  return { id: String(row.id), revisionId: String(row.revision_id), sourceKey: String(row.source_key),
    ordinal: integer(row.ordinal), kind: String(row.kind), text, checksum: String(row.text_checksum),
    metadata: json(row.metadata_json), extras: json(row.extras_json) };
}
export async function revisionMetadata(reader: Reader, revision: Revision) {
  const rows = await reader.query('SELECT * FROM openartha.revisions WHERE id=$1', [revision.id]);
  requireValue(rows.length === 1 && rows[0].checksum === revision.checksum && rows[0].edition_id === revision.datasetId,
    503, 'CORPUS_INTEGRITY', 'The selected revision is missing or inconsistent.');
  return { ...revision, source: json(rows[0].source_json), metadata: json(rows[0].metadata_json), header: json(rows[0].header_json) };
}
export async function units(reader: Reader, revision: string, after: number, limit: number, query?: string) {
  return (await reader.query(`SELECT * FROM openartha.units WHERE revision_id=$1 AND ordinal>$2
    ${query === undefined ? '' : 'AND strpos(text,$4)>0'} ORDER BY ordinal LIMIT $3`,
  query === undefined ? [revision, after, limit] : [revision, after, limit, query])).map(unit);
}
export async function getUnit(reader: Reader, revision: string, id: string) {
  const rows = await reader.query('SELECT * FROM openartha.units WHERE revision_id=$1 AND id=$2', [revision, id]);
  requireValue(rows.length, 404, 'UNIT_NOT_FOUND', 'No unit exists in the selected revision.');
  const value = unit(rows[0]);
  const neighbors = await reader.query(`(SELECT id,ordinal,'previous' AS direction FROM openartha.units
    WHERE revision_id=$1 AND ordinal<$2 ORDER BY ordinal DESC LIMIT 1) UNION ALL
    (SELECT id,ordinal,'next' AS direction FROM openartha.units WHERE revision_id=$1 AND ordinal>$2 ORDER BY ordinal LIMIT 1)`, [revision, value.ordinal]);
  return { value, neighbors };
}
export async function unitMappings(reader: Reader, revision: string, id: string, type: 'references' | 'targets', after: number, limit: number) {
  // Both branches are fixed SQL; no user-provided identifiers are interpolated.
  const rows = type === 'references'
    ? await reader.query(`SELECT z.*,e.work_id,e.system,e.path_json FROM openartha.realizations z
      JOIN openartha.units u ON u.id=z.unit_id JOIN openartha.reference_entries e ON e.id=z.reference_id
      WHERE u.revision_id=$1 AND z.unit_id=$2 AND z.ref_ordinal>$3 ORDER BY z.ref_ordinal LIMIT $4`, [revision, id, after, limit])
    : await reader.query(`SELECT z.*,e.work_id,e.system,e.path_json FROM openartha.relations z
      JOIN openartha.units u ON u.id=z.unit_id JOIN openartha.reference_entries e ON e.id=z.target_reference_id
      WHERE u.revision_id=$1 AND z.unit_id=$2 AND z.ordinal>$3 ORDER BY z.ordinal LIMIT $4`, [revision, id, after, limit]);
  return rows.map((r) => ({ id: type === 'targets' ? r.id : r.reference_id, ordinal: integer(type === 'targets' ? r.ordinal : r.ref_ordinal),
    reference: { id: r.reference_id || r.target_reference_id, workId: r.work_id, system: r.system, path: json(r.path_json) },
    descriptor: json(r.descriptor_json), ...(type === 'targets' ? { predicate: r.predicate } : {
      role: r.role, state: r.state, start: integer(r.start_offset), end: integer(r.end_offset) }) }));
}

// Resolve direct realizations first, then relations only for references without a
// direct realization in that revision. A relation covers the whole source unit;
// it is deliberately marked partial rather than inventing a precise span.
const candidateCtes = (selected: string, revisions: string) => `${selected}, direct AS (
  SELECT s.position,u.revision_id,u.id AS unit_id,u.ordinal AS unit_ordinal,
    z.reference_id,z.ref_ordinal AS mapping_ordinal,z.state,z.start_offset,z.end_offset,
    'realization' AS via,z.descriptor_json,NULL::text AS predicate
  FROM selected s JOIN openartha.realizations z ON z.reference_id=s.id
  JOIN openartha.units u ON u.id=z.unit_id WHERE z.revision_id=ANY(${revisions}::text[])
), candidates AS (
  SELECT * FROM direct UNION ALL
  SELECT s.position,u.revision_id,u.id,u.ordinal,z.target_reference_id,z.ordinal,'partial',0,NULL::bigint,
    'relation',z.descriptor_json,z.predicate
  FROM selected s JOIN openartha.relations z ON z.target_reference_id=s.id
  JOIN openartha.units u ON u.id=z.unit_id WHERE u.revision_id=ANY(${revisions}::text[])
  AND NOT EXISTS (SELECT 1 FROM direct d WHERE d.reference_id=s.id AND d.revision_id=u.revision_id)
)`;
const candidates = candidateCtes(`WITH selected AS (
  SELECT id,position FROM unnest($1::text[]) WITH ORDINALITY AS s(id,position)
)`, '$2');
export async function passages(reader: Reader, refs: string[], revisions: string[], after: (string | number)[] | null, limit: number) {
  return readPassages(reader, candidates, [refs, revisions], after, limit, refs.length);
}
async function readPassages(reader: Reader, ctes: string, values: unknown[], after: (string | number)[] | null, limit: number, fallbackCount = 0) {
  const summary = await reader.query(`${ctes} SELECT count(*) AS parts,
    count(*) FILTER (WHERE state='omitted') AS omitted,count(*) FILTER (WHERE state='partial') AS partial,
    count(DISTINCT reference_id) AS mapped,(SELECT count(*) FROM selected) AS requested FROM candidates`, values);
  const requested = integer(summary[0].requested ?? fallbackCount);
  requireValue(requested > 0, 404, 'REFERENCE_NOT_FOUND', 'No reference matches this path in the selected system.');
  requireValue(requested <= MAX_SECTION_REFERENCES, 422, 'SELECTION_TOO_LARGE', `Select a smaller section containing at most ${MAX_SECTION_REFERENCES} references.`);
  const parts = integer(summary[0].parts), omitted = integer(summary[0].omitted), partial = integer(summary[0].partial), mapped = integer(summary[0].mapped);
  const revisions = values.at(-1) as string[];
  const state = !parts ? 'unmapped' : mapped < requested ? 'partial' : omitted === parts ? 'omitted' : partial || omitted ? 'partial' : parts > 1 && requested === 1 && revisions.length === 1 ? 'split' : 'present';
  const p = (offset: number) => `$${values.length + offset}`;
  const rows = await reader.query(`${ctes} SELECT c.*,u.*,c.unit_id AS matched_unit_id
    FROM candidates c JOIN openartha.units u ON u.id=c.unit_id
    WHERE (c.position,c.revision_id,c.unit_ordinal,c.mapping_ordinal)>(${p(1)}::bigint,${p(2)}::text,${p(3)}::bigint,${p(4)}::bigint)
    ORDER BY c.position,c.revision_id,c.unit_ordinal,c.mapping_ordinal LIMIT ${p(5)}`,
  [...values, ...(after || [0, '', 0, 0]), limit]);
  return { summary: { state, parts, mappedReferences: mapped, requestedReferences: requested },
    items: rows.map((row) => {
      const full = unit(row), start = integer(row.start_offset), end = row.end_offset === null ? full.text.length : integer(row.end_offset);
      requireValue(end <= full.text.length && start <= end && !(start > 0 && /[\uDC00-\uDFFF]/u.test(full.text[start]))
        && !(end < full.text.length && /[\uDC00-\uDFFF]/u.test(full.text[end])), 503, 'CORPUS_INTEGRITY', 'Stored span is invalid.');
      const text = full.text.slice(start, end);
      return { referenceId: String(row.reference_id), position: integer(row.position),
        unitId: full.id, revisionId: full.revisionId, unitOrdinal: full.ordinal, mappingOrdinal: integer(row.mapping_ordinal),
        state: String(row.state), via: String(row.via), predicate: row.predicate, descriptor: json(row.descriptor_json),
        start, end, text, checksum: hash(text), unitChecksum: full.checksum, metadata: full.metadata };
    }) };
}

// Reference order is the first occurrence in the manifest's ordered anchors.
// Prefix matching compares array components, never a string/containment prefix.
function referenceCatalogue(selection: ReferenceSelection, id?: string) {
  const { system, workId, path, scope } = selection;
  const exact = id || (path && scope !== 'section' ? `ref_${hash(canonical([workId, system.id, path]))}` : null);
  // Whole-catalogue navigation must read only its anchor editions. Materialize
  // their narrow identity/order projection so growth in companion editions
  // cannot turn navigation into thousands of random full-unit heap reads.
  // Exact and section reads retain their selective reference-first plan.
  const anchorUnits = !exact && !path;
  return {
    values: [system.anchorRevisions || [system.anchorRevision], workId, system.id, exact, path && scope === 'section' ? JSON.stringify(path) : null] as unknown[],
    // An explicit array filter lets PostgreSQL estimate skewed revision sizes;
    // joining unnest(anchors) caused expensive repeated index lookups remotely.
    sql: `WITH ${anchorUnits ? 'anchor_units AS MATERIALIZED (SELECT id,ordinal FROM openartha.units WHERE revision_id=ANY($1::text[])), ' : ''}occurrences AS (
      SELECT e.id,e.path_json,u.ordinal,z.ref_ordinal,
        array_position($1::text[],z.revision_id)-1 AS anchor_index
      FROM openartha.realizations z JOIN ${anchorUnits ? 'anchor_units' : 'openartha.units'} u ON u.id=z.unit_id
      JOIN openartha.reference_entries e ON e.id=z.reference_id
      WHERE z.revision_id=ANY($1::text[]) AND e.work_id=$2 AND e.system=$3 AND ($4::text IS NULL OR e.id=$4)
      AND ($5::jsonb IS NULL OR (jsonb_array_length(e.path_json::jsonb)>jsonb_array_length($5::jsonb)
        AND NOT EXISTS (SELECT 1 FROM jsonb_array_elements_text($5::jsonb) WITH ORDINALITY p(value,position)
          WHERE e.path_json::jsonb->>((p.position-1)::integer) IS DISTINCT FROM p.value)))
    ), catalogue AS (SELECT DISTINCT ON (id) * FROM occurrences ORDER BY id,anchor_index,ordinal,ref_ordinal)` };
}
const reference = (row: Row): ReferenceEntry => ({ id: String(row.id), path: json(row.path_json), ordinal: integer(row.ordinal), refOrdinal: integer(row.ref_ordinal), anchorIndex: integer(row.anchor_index) });
export const referencePosition = (entry: ReferenceEntry): (string | number)[] => [entry.anchorIndex || 0, entry.ordinal, entry.refOrdinal, entry.id];
export async function listReferences(reader: Reader, selection: ReferenceSelection, after: (string | number)[] | null, limit: number, before = false) {
  const catalogue = referenceCatalogue(selection), comparison = before ? '<' : '>', direction = before ? 'DESC' : 'ASC';
  const rows = await reader.query(`${catalogue.sql} SELECT * FROM catalogue
    WHERE (anchor_index,ordinal,ref_ordinal,id)${comparison}($6::bigint,$7::bigint,$8::bigint,$9::text)
    ORDER BY anchor_index ${direction},ordinal ${direction},ref_ordinal ${direction},id ${direction} LIMIT $10`,
  [...catalogue.values, ...(after || [-1, -1, -1, '']), limit]);
  return rows.map(reference);
}
export async function getReference(reader: Reader, selection: ReferenceSelection, id?: string) {
  const catalogue = referenceCatalogue(selection, id);
  const rows = await reader.query(`${catalogue.sql} SELECT * FROM catalogue`, catalogue.values);
  requireValue(rows.length === 1, 404, 'REFERENCE_NOT_FOUND', 'Unknown reference in the selected system.');
  return reference(rows[0]);
}
export async function dynamicPassages(reader: Reader, selection: ReferenceSelection, revisions: string[], after: (string | number)[] | null, limit: number) {
  const catalogue = referenceCatalogue(selection);
  const ctes = candidateCtes(`${catalogue.sql}, selected AS (
    SELECT id,row_number() OVER (ORDER BY anchor_index,ordinal,ref_ordinal,id) AS position FROM catalogue
    ORDER BY anchor_index,ordinal,ref_ordinal,id LIMIT $6
  )`, '$7');
  return readPassages(reader, ctes, [...catalogue.values, MAX_SECTION_REFERENCES + 1, revisions], after, limit);
}
