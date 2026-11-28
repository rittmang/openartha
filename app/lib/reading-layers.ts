import manifestData from '../../corpus/reading-layers/manifest.json' with { type: 'json' };
import { currentRelease, requireValue } from './v3/core.ts';
import { unit as checkedUnit } from './v3/repository.ts';
import type { Reader } from './v3/types.ts';

export interface ReadingSource {
  id: string;
  title: string;
  author?: string;
  language: string;
  kind: string;
  url: string;
  rights: string;
  rightsUrl: string;
  sha256: string;
  review: string;
  notices?: string[];
  revisionId: string;
  checksum: string;
  recordCount: number;
}
interface LayerManifest {
  id: string;
  baseRelease: string;
  works: Record<string, { sources: ReadingSource[]; coverage: Record<string, unknown>; readingCount: number; slotCounts: Record<string, number> }>;
}
export interface ReadingLayer {
  id: string;
  referenceId: string;
  slot: 'original' | 'roman' | 'english' | 'interpretation';
  text: string;
  language: string;
  checksum: string;
  source: ReadingSource;
  note?: string;
  context?: string;
  sourceKey?: string;
  variantGroup?: string;
  variantKind?: string;
  variantLabel?: string;
  priority?: string;
  groupLabel?: string;
  pairedSourceId?: string;
  sourceNotes?: { kind: string; text: string }[];
}
export const layerManifest = manifestData as unknown as LayerManifest;
if (layerManifest.baseRelease !== currentRelease.id) throw new Error('Reading layers must target the pinned public reference catalogue.');
export const readingSources = (work: string) => layerManifest.works[work]?.sources || [];
export function originalGapNote(work: string, path: string[]) {
  const withheld = layerManifest.works[work]?.coverage.withheldMappings;
  if (withheld && typeof withheld === 'object') {
    const note = (withheld as Record<string, unknown>)[path.join('/')];
    if (typeof note === 'string') return note;
  }
  return 'An original-language witness with a verified reference match has not been imported for this passage. The English edition is preserved below.';
}

// Companion revisions use existing units and reference relations. Only IDs in
// this explicit website manifest may be selected; research editions stay private.
export async function loadReadingLayers(reader: Reader, work: string, references: string[]) {
  const sources = readingSources(work);
  if (!sources.length || !references.length) return [];
  const revisions = sources.map((source) => source.revisionId);
  const stored = await reader.query('SELECT id,checksum,record_count FROM openartha.revisions WHERE id=ANY($1::text[]) AND work_id=$2', [revisions, work]);
  requireValue(sources.every((source) => stored.some((row) => row.id === source.revisionId && row.checksum === source.checksum && Number(row.record_count) === source.recordCount)),
    503, 'READING_LAYERS_UNAVAILABLE', 'The companion reading editions are temporarily unavailable.');
  const rows = await reader.query(`SELECT u.*,r.target_reference_id FROM openartha.relations r
    JOIN openartha.units u ON u.id=r.unit_id WHERE r.target_reference_id=ANY($1::text[])
    AND u.revision_id=ANY($2::text[]) ORDER BY u.revision_id,u.ordinal,r.ordinal`, [references, revisions]);
  return rows.map((row): ReadingLayer => {
    const unit = checkedUnit(row);
    const source = sources.find((source) => source.revisionId === unit.revisionId)!;
    requireValue(['original', 'roman', 'english', 'interpretation'].includes(unit.metadata.readingLayer), 503, 'CORPUS_INTEGRITY', 'Unknown reading representation.');
    return { id: unit.id, referenceId: String(row.target_reference_id), slot: unit.metadata.readingLayer,
      text: unit.text, language: unit.metadata.language || source.language, checksum: unit.checksum, source,
      note: [...new Set([unit.metadata.note, unit.metadata.alignmentNote].filter((note) => typeof note === 'string'))].join(' ') || undefined,
      context: unit.metadata.context, sourceKey: unit.metadata.sourceKey,
      variantGroup: unit.metadata.variantGroup, variantKind: unit.metadata.variantKind, variantLabel: unit.metadata.variantLabel,
      priority: unit.metadata.priority, groupLabel: unit.metadata.groupLabel, pairedSourceId: unit.metadata.pairedSourceId,
      sourceNotes: Array.isArray(unit.metadata.sourceNotes) ? unit.metadata.sourceNotes.map((note: { kind: string; text: string }) => ({ kind: note.kind, text: note.text })) : undefined };
  });
}
