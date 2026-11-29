import type { Commentary } from './commentaries';

export type CommentaryRow = {
  id: string;
  canonical_ref: string;
  chapter: number;
  verse: number;
  author_id: string;
  display_name: string;
  edition_id: string;
  field_code: string;
  language: string;
  script: string;
  content_type: string;
  content: string;
  source_locator: string;
  repository_url: string;
  commit_sha: string;
  license: string;
  alignment_relation: string | null;
  alignment_status: string;
  raw_checksum: string;
  display_checksum: string;
  corpus_version: string;
};

type ReadingMetadata = Pick<Commentary, 'id' | 'canonicalRef' | 'editionId' | 'checksum' | 'corpusVersion' | 'alignmentStatus'>
  & Partial<Pick<Commentary, 'sourceCommit' | 'sourceChecksum' | 'alignment' | 'firstReview'>>;

export function toCommentary(row: CommentaryRow, metadata?: ReadingMetadata): Commentary {
  const record: Commentary = {
    id: row.id,
    canonicalRef: row.canonical_ref,
    chapter: row.chapter,
    verse: row.verse,
    authorId: row.author_id,
    author: row.display_name,
    editionId: row.edition_id,
    fieldCode: row.field_code,
    language: row.language,
    script: row.script,
    contentType: row.content_type,
    content: row.content,
    sourceLocator: row.source_locator,
    sourceUrl: row.repository_url,
    sourceCommit: row.commit_sha,
    rights: row.license,
    alignmentRelation: row.alignment_relation ?? undefined,
    alignmentStatus: row.alignment_status,
    rawChecksum: row.raw_checksum,
    checksum: row.display_checksum,
    corpusVersion: row.corpus_version,
  };
  // Supplemental provenance describes a pinned record, never an alternative text store.
  if (!metadata || metadata.id !== record.id || metadata.canonicalRef !== record.canonicalRef
    || metadata.editionId !== record.editionId || metadata.checksum !== record.checksum
    || metadata.corpusVersion !== record.corpusVersion || metadata.alignmentStatus !== record.alignmentStatus
    || (metadata.sourceChecksum && metadata.sourceChecksum !== row.commit_sha)) return record;
  return {
    ...record,
    sourceCommit: metadata.sourceCommit ?? record.sourceCommit,
    ...(metadata.sourceChecksum ? { sourceChecksum: metadata.sourceChecksum } : {}),
    ...(metadata.alignment ? { alignment: metadata.alignment } : {}),
    ...(metadata.firstReview ? { firstReview: metadata.firstReview } : {}),
  };
}
