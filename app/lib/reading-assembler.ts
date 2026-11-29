import { createApi } from './v3/api.ts';
import { ApiError, currentRelease, cursorContext, makeCursor, readCursor, requireValue } from './v3/core.ts';
import type { OpenReader, ReferenceEntry, Session } from './v3/types.ts';
import { listReferences, passages, referencePosition, unit as checkedUnit } from './v3/repository.ts';
import { canonicalReadingReferences, groupReadings, type ReadingNote, type ReadingPart } from './reading-groups.ts';
import { layerManifest, loadReadingLayers, readingSources, type ReadingLayer } from './reading-layers.ts';

export interface ReadingItem {
  id?: string;
  unitId?: string;
  referenceId?: string;
  text: string;
  displayText?: string;
  displayChecksum?: string;
  displayNote?: string;
  kind?: string;
  state?: string;
  ordinal?: number;
  checksum: string;
  path?: string[];
  label?: string;
  parts?: ReadingPart[];
  notes?: ReadingNote[];
  coverageNote?: string;
  layers?: ReadingLayer[];
  headings?: ReadingItem[];
}
export interface ReadingPage {
  data: ReadingItem[];
  links: Record<string, string | null>;
  total?: number;
  range?: { start: number; end: number };
}

// Reuse the public V3 selection, revision checks and checksummed text reads.
// The HTML reader only adds reference paths, inside the same read-only session.
export function createWebsiteReader(open: OpenReader) {
  return async (workId: string, operation: 'passages' | 'units' | 'search' | 'unit', query: Record<string, string>) => {
    const work = currentRelease.works.find((entry) => entry.id === workId && entry.id !== 'gita');
    if (!work) throw new ApiError(404, 'WORK_NOT_FOUND', 'Unknown public reading.');
    const revision = currentRelease.revisions.find((entry) => entry.workId === workId && entry.versionId === work.defaultVersion && entry.current)!;
    let session: Session | undefined;
    const api = createApi(async (release) => {
      session ??= await open(release);
      return { reader: session.reader, close: async () => {} };
    });
    const { unit, layers: includeLayers, ...filters } = query;
    const params = new URLSearchParams({ ...filters, revision: revision.id });
    if (operation === 'passages') params.set('system', work.defaultSystem);
    const endpoint = operation === 'unit' ? `units/${encodeURIComponent(unit)}` : operation;
    const url = new URL(`/api/v3/works/${work.id}/versions/${revision.versionId}/${endpoint}?${params}`, 'http://openartha.local');
    const system = work.referenceSystems.find((entry) => entry.id === work.defaultSystem)!;
    const completeReadings = async (references: ReferenceEntry[]) => {
      if (!references.length) return [];
      const selected = references.map((reference) => reference.id);
      const result = await passages(session!.reader, selected, [revision.id], null, 10001);
      requireValue(result.items.length <= 10000, 422, 'SELECTION_TOO_LARGE', 'Select a smaller reading section.');
      const rows = await session!.reader.query(`SELECT u.*,r.target_reference_id FROM openartha.relations r
        JOIN openartha.units u ON u.id=r.unit_id WHERE u.revision_id=$1
        AND r.target_reference_id=ANY($2::text[]) AND u.kind='note' ORDER BY u.ordinal,r.ordinal`, [revision.id, selected]);
      const notes = rows.map((row) => ({ ...checkedUnit(row), referenceId: String(row.target_reference_id) }));
      const readings: ReadingItem[] = groupReadings(workId, references, result.items as ReadingPart[], notes);
      if (includeLayers === '1') {
        const layers = await loadReadingLayers(session!.reader, workId, selected);
        for (const reading of readings) reading.layers = layers.filter((layer) => layer.referenceId === reading.referenceId);
      }
      return readings;
    };
    const adjacent = async (reference: ReferenceEntry, before: boolean) => {
      let position = referencePosition(reference);
      // Skip numeric aliases of combined source verses in reading navigation.
      for (let i = 0; i < 32; i++) {
        const [entry] = await listReferences(session!.reader, { workId, system }, position, 1, before);
        if (!entry) return null;
        if (workId === 'bible') {
          const [row] = await session!.reader.query(`SELECT u.metadata_json FROM openartha.realizations z
            JOIN openartha.units u ON u.id=z.unit_id WHERE z.reference_id=$1 AND u.revision_id=$2
            ORDER BY u.ordinal,z.ref_ordinal LIMIT 1`, [entry.id, revision.id]);
          const label = row && JSON.parse(String(row.metadata_json)).sourceVerseLabel;
          if (label !== entry.path.at(-1)) { position = referencePosition(entry); continue; }
        }
        return `/api/v3/works/${workId}/versions/${revision.versionId}/passages?${new URLSearchParams({ path: JSON.stringify(entry.path) })}`;
      }
      throw new ApiError(503, 'CORPUS_INTEGRITY', 'The reading navigation is inconsistent.');
    };
    try {
      if (operation === 'passages') {
        const selection = new URLSearchParams({ system: system.id, path: query.path, scope: query.scope, limit: '100' });
        let next: string | null = `/api/v3/works/${workId}/references?${selection}`;
        const catalogue: ReferenceEntry[] = [];
        while (next) {
          const result = await api(new URL(next, 'http://openartha.local'));
          catalogue.push(...result.data as ReferenceEntry[]);
          requireValue(catalogue.length <= 10000, 422, 'SELECTION_TOO_LARGE', 'Select a smaller reading section.');
          next = (result.links as Record<string, string | null>).next || null;
        }
        const references = query.scope === 'section' ? canonicalReadingReferences(workId, catalogue) : catalogue;
        const limit = Number(query.limit || '50');
        requireValue(limit >= 1 && limit <= 50 && Number.isInteger(limit), 400, 'INVALID_LIMIT', 'Invalid reading page size.');
        const context = cursorContext(currentRelease, 'website-complete-readings', { workId, revision: revision.id, path: query.path, scope: query.scope, limit });
        const cursor = readCursor(query.cursor || null, context);
        requireValue(!cursor || cursor.length === 1 && typeof cursor[0] === 'number', 400, 'INVALID_CURSOR', 'Invalid reading page.');
        const offset = cursor ? Number(cursor[0]) : 0;
        requireValue(offset < references.length, 400, 'INVALID_CURSOR', 'Invalid reading page.');
        const selected = references.slice(offset, offset + limit);
        const items: ReadingItem[] = await completeReadings(selected);
        const links: Record<string, string | null> = { next: offset + limit < references.length ? `${url.pathname}?${new URLSearchParams({ cursor: makeCursor(context, [offset + limit]) })}` : null };
        if (query.scope === 'exact') {
          links.previous = await adjacent(selected[0], true);
          links.nextReference = await adjacent(selected[0], false);
        }
        if (workId === 'bible') {
          const path = JSON.parse(query.path) as string[];
          if (path[0] === 'PSA' && path.length >= 2) {
            const headings = await session!.reader.query(`SELECT h.*,
              (SELECT u.metadata_json::jsonb->>'sourceVerseLabel' FROM openartha.units u
                WHERE u.revision_id=h.revision_id AND u.ordinal>h.ordinal
                AND u.kind IN ('text','omission') AND u.metadata_json::jsonb->>'sourceVerseLabel' IS NOT NULL
                ORDER BY u.ordinal LIMIT 1) AS following_verse
              FROM openartha.units h WHERE h.revision_id=$1 AND h.kind='heading'
              AND h.metadata_json::jsonb->>'book'=$2 AND h.metadata_json::jsonb->>'chapter'=$3
              AND h.metadata_json::jsonb->'sourceSpans' @> '[{"elements":[{"tag":"d"}]}]'::jsonb
              ORDER BY h.ordinal`, [revision.id, path[0], path[1]]);
            for (const row of headings) {
              const target = items.find((item) => item.path?.at(-1) === row.following_verse);
              if (!target) continue;
              const unit = checkedUnit(row);
              const layers = target.layers?.filter((layer) => layer.context === 'source-heading' && layer.sourceKey === unit.sourceKey)
                .map((layer) => ({ ...layer, context: undefined }));
              (target.headings ??= []).push({ ...unit, label: 'Psalm heading · unnumbered', layers });
            }
          }
        }
        if (workId === 'quran' && query.scope === 'section' && !query.cursor) {
          const path = JSON.parse(query.path) as string[];
          const rows = await session!.reader.query('SELECT * FROM openartha.units WHERE revision_id=$1 AND source_key=$2', [revision.id, `${path[0]}:basmala`]);
          if (rows.length) {
            const layers = items[0]?.layers?.filter((layer) => layer.context === 'chapter-opening')
              .map((layer) => ({ ...layer, context: undefined }));
            items.unshift({ ...checkedUnit(rows[0]), label: 'Opening basmala · unnumbered', layers });
          }
        }
        return { data: items, links, total: references.length, range: { start: offset + 1, end: offset + selected.length } };
      }
      if (operation === 'search' && workId === 'bible') {
        // Bible source units split at inline notes and poetry boundaries. Search
        // complete verse bodies, including phrases that cross those boundaries.
        // This pinned edition's Bible realizations cover whole source units.
        await api(new URL(`/api/v3/works/${workId}/versions/${revision.versionId}/units?${new URLSearchParams({ revision: revision.id, limit: '1' })}`, url));
        const q = query.q, limit = Number(query.limit || '20');
        requireValue(q && q.length <= 128 && q.isWellFormed() && !q.includes('\0') && Number.isInteger(limit) && limit >= 1 && limit <= 50, 400, 'INVALID_SEARCH', 'Invalid search.');
        const context = cursorContext(currentRelease, 'website-bible-verse-search', { revision: revision.id, q, limit });
        const cursor = readCursor(query.cursor || null, context);
        requireValue(!cursor || cursor.length === 2 && typeof cursor[0] === 'number' && typeof cursor[1] === 'string', 400, 'INVALID_CURSOR', 'Invalid search page.');
        const matches = await session!.reader.query(`WITH readings AS (
          SELECT e.id,e.path_json,min(u.ordinal) AS ordinal,string_agg(u.text,'' ORDER BY u.ordinal,z.ref_ordinal) AS body
          FROM openartha.realizations z JOIN openartha.units u ON u.id=z.unit_id
          JOIN openartha.reference_entries e ON e.id=z.reference_id
          WHERE u.revision_id=$1 AND e.work_id='bible' AND e.system=$2
          AND e.path_json::jsonb->>-1=u.metadata_json::jsonb->>'sourceVerseLabel'
          GROUP BY e.id,e.path_json
        ), matches AS (
          SELECT v.id,v.path_json,v.ordinal,NULL::text AS source_id FROM readings v WHERE strpos(v.body,$3)>0
          OR v.id IN (SELECT r.target_reference_id FROM openartha.relations r JOIN openartha.units n ON n.id=r.unit_id
            WHERE n.revision_id=$1 AND n.kind='note' AND strpos(n.text,$3)>0)
          UNION ALL
          SELECT u.id,NULL::text,u.ordinal,u.id FROM openartha.units u WHERE u.revision_id=$1 AND strpos(u.text,$3)>0
          AND NOT EXISTS (SELECT 1 FROM openartha.realizations z JOIN openartha.reference_entries e ON e.id=z.reference_id
            WHERE z.unit_id=u.id AND e.system=$2)
          AND NOT EXISTS (SELECT 1 FROM openartha.relations r JOIN openartha.reference_entries e ON e.id=r.target_reference_id
            WHERE r.unit_id=u.id AND e.system=$2)
        ) SELECT * FROM matches WHERE (ordinal,id)>($4::bigint,$5::text) ORDER BY ordinal,id LIMIT $6`,
        [revision.id, system.id, q, cursor?.[0] ?? -1, cursor?.[1] ?? '', limit + 1]);
        const selected = matches.slice(0, limit);
        const refs = selected.filter((row) => !row.source_id).map((row) => ({ id: String(row.id), path: JSON.parse(String(row.path_json)), ordinal: Number(row.ordinal), refOrdinal: 0 }));
        const readings = await completeReadings(refs);
        const sourceIds = selected.filter((row) => row.source_id).map((row) => row.source_id);
        const source = sourceIds.length ? (await session!.reader.query('SELECT * FROM openartha.units WHERE revision_id=$1 AND id=ANY($2::text[])', [revision.id, sourceIds])).map(checkedUnit) : [];
        const data = selected.map((row) => row.source_id ? source.find((unit) => unit.id === row.source_id)! : readings.find((reading) => reading.referenceId === row.id)!);
        const last = selected.at(-1);
        return { data, links: { next: matches.length > limit && last ? `${url.pathname}?${new URLSearchParams({ cursor: makeCursor(context, [Number(last.ordinal), String(last.id)]) })}` : null } };
      }
      if (operation === 'search' && includeLayers === '1' && workId !== 'bible') {
        await api(new URL(`/api/v3/works/${workId}/versions/${revision.versionId}/units?${new URLSearchParams({ revision: revision.id, limit: '1' })}`, url));
        const q = query.q, limit = Number(query.limit || '20');
        requireValue(q && q.length <= 128 && q.isWellFormed() && !q.includes('\0') && Number.isInteger(limit) && limit >= 1 && limit <= 50, 400, 'INVALID_SEARCH', 'Invalid search.');
        const context = cursorContext(currentRelease, 'website-layered-search', { manifest: layerManifest.id, revision: revision.id, q, limit });
        const cursor = readCursor(query.cursor || null, context);
        requireValue(!cursor || cursor.length === 2 && typeof cursor[0] === 'number' && typeof cursor[1] === 'string', 400, 'INVALID_CURSOR', 'Invalid search page.');
        const matches = await session!.reader.query(`WITH matches AS (
          SELECT e.id,e.path_json,min(u.ordinal) AS ordinal,NULL::text AS source_id
          FROM openartha.realizations z JOIN openartha.units u ON u.id=z.unit_id
          JOIN openartha.reference_entries e ON e.id=z.reference_id
          WHERE u.revision_id=$1 AND e.work_id=$2 AND e.system=$3
          AND (strpos(u.text,$4)>0 OR EXISTS (
            SELECT 1 FROM openartha.relations r JOIN openartha.units c ON c.id=r.unit_id
            WHERE r.target_reference_id=e.id AND c.revision_id=ANY($5::text[])
            AND c.metadata_json::jsonb->>'context' IS NULL AND strpos(c.text,$4)>0))
          GROUP BY e.id,e.path_json
          UNION ALL
          SELECT u.id,NULL::text,u.ordinal,u.id FROM openartha.units u WHERE u.revision_id=$1 AND strpos(u.text,$4)>0
          AND NOT EXISTS (SELECT 1 FROM openartha.realizations z WHERE z.unit_id=u.id)
          AND NOT EXISTS (SELECT 1 FROM openartha.relations r WHERE r.unit_id=u.id)
        ) SELECT * FROM matches WHERE (ordinal,id)>($6::bigint,$7::text) ORDER BY ordinal,id LIMIT $8`,
        [revision.id, workId, system.id, q, readingSources(workId).map((source) => source.revisionId), cursor?.[0] ?? -1, cursor?.[1] ?? '', limit + 1]);
        const selected = matches.slice(0, limit);
        const refs = selected.filter((row) => !row.source_id).map((row) => ({ id: String(row.id), path: JSON.parse(String(row.path_json)), ordinal: Number(row.ordinal), refOrdinal: 0 }));
        const readings = await completeReadings(refs);
        const sourceIds = selected.filter((row) => row.source_id).map((row) => row.source_id);
        const units = sourceIds.length ? (await session!.reader.query('SELECT * FROM openartha.units WHERE revision_id=$1 AND id=ANY($2::text[])', [revision.id, sourceIds])).map(checkedUnit) : [];
        const data = selected.map((row) => row.source_id ? units.find((unit) => unit.id === row.source_id)! : readings.find((reading) => reading.referenceId === row.id)!);
        const last = selected.at(-1);
        return { data, links: { next: matches.length > limit && last ? `${url.pathname}?${new URLSearchParams({ cursor: makeCursor(context, [Number(last.ordinal), String(last.id)]) })}` : null } };
      }
      const result = await api(url);
      const items = (operation === 'unit' ? [result.data] : result.data) as ReadingItem[];
      if (items.length) {
        const ids = [...new Set(items.map((item) => item.unitId || item.id!))];
        const mappings = await session!.reader.query(`SELECT z.unit_id,e.id,e.path_json FROM openartha.realizations z
          JOIN openartha.reference_entries e ON e.id=z.reference_id
          WHERE z.revision_id=$1 AND z.unit_id=ANY($2::text[]) AND e.work_id=$3 AND e.system=$4
          ORDER BY z.ref_ordinal`, [revision.id, ids, work.id, work.defaultSystem]);
        for (const item of items) {
          const mapping = mappings.find((row) => row.unit_id === (item.unitId || item.id) && (!item.referenceId || row.id === item.referenceId));
          if (mapping) item.path = JSON.parse(String(mapping.path_json));
        }
      }
      return { data: items, links: result.links } as ReadingPage;
    } finally { await session?.close(); }
  };
}

export function readingRevision(workId: string) {
  const work = currentRelease.works.find((entry) => entry.id === workId);
  return work && currentRelease.revisions.find((entry) => entry.workId === workId && entry.versionId === work.defaultVersion && entry.current);
}
