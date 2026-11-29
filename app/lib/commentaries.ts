import { env } from 'cloudflare:workers';
import authorRegistry from '@/corpus/catalogs/gita-commentary-authors.json';
import sourceRegistry from '@/corpus/catalogs/gita-commentary-source.json';
import { findSearchTerms, normalizeSearchText, type SearchMatchKind, type SearchRange } from '@/app/lib/search';
import { translationAuthors } from '@/app/lib/translations';
import { publishedJson } from './publication';
import { postgresReader } from './v3/postgres';
import { currentRelease } from './v3/core';
import { unit as checkedUnit } from './v3/repository';
import { toCommentary, type CommentaryRow } from './commentary-record';

export type CommentaryAuthor = {
  id: string;
  sourceKey: string;
  displayName: string;
  availableFields: string[];
  publicFields: string[];
  rightsStatus: string;
  rightsNote: string;
  sourceId?: string;
  sourceUrl?: string;
  corpusVersion?: string;
};

export type Commentary = {
  id: string;
  canonicalRef: string;
  chapter: number;
  verse: number;
  authorId: string;
  author: string;
  editionId: string;
  fieldCode: string;
  language: string;
  script: string;
  contentType: string;
  content: string;
  sourceLocator: string;
  sourceUrl: string;
  sourceCommit: string;
  alignmentStatus: string;
  checksum: string;
  rawChecksum?: string;
  corpusVersion: string;
  sourceChecksum?: string;
  rights?: string;
  alignmentRelation?: string;
  firstReview?: {
    reviewerModel: string;
    status: string;
    confidence: number;
    notes: string;
    secondReview: string;
  };
  alignment?: {
    id: string;
    references: string[];
    relation: string;
    note: string | null;
    review: { reviewerModel: string; status: string; method: string; date: string };
  };
};

export type CommentarySearchResult = Omit<Commentary, 'content'> & {
  content: string;
  kind: SearchMatchKind;
  ranges: SearchRange[];
};

export const datasetCommentaryAuthors = authorRegistry as CommentaryAuthor[];
export const commentaryAuthors: CommentaryAuthor[] = [...datasetCommentaryAuthors, ...translationAuthors];
export const commentarySource = sourceRegistry;
export const publicCommentaryAuthors = commentaryAuthors.filter((author) => author.publicFields.length > 0);
export const publicCommentaryWitnessCount = publicCommentaryAuthors.reduce((count, author) => count + author.publicFields.length, 0);
export const commentaryFieldLabels: Record<string, string> = {
  et: 'English translation',
  ec: 'English commentary',
  ht: 'Hindi translation',
  hc: 'Hindi commentary',
  sc: 'Sanskrit commentary',
};
export const commentaryLanguageLabels: Record<string, string> = { en: 'English', hi: 'Hindi', sa: 'Sanskrit' };

export function commentaryDescriptor(commentary: Pick<Commentary, 'contentType' | 'language'>) {
  const contentType = commentary.contentType === 'translation' ? 'Translation' : 'Commentary';
  return `${contentType} · ${commentaryLanguageLabels[commentary.language] ?? commentary.language}`;
}

export function commentaryLang(commentary: Pick<Commentary, 'language' | 'script'>) {
  return `${commentary.language}-${commentary.script}`;
}

export { commentaryReviewSummary } from '@/app/lib/commentary-review';

export async function getPassageCommentaries(chapter: number, verse: number) {
  return (await publishedJson<{ commentaries: Commentary[] }>(`gita/verses/${chapter}/${verse}.json`)).commentaries;
}
export async function getAuthorChapterCommentaries(authorId: string, chapter: number) {
  return (await publishedJson<{ commentaries: Commentary[] }>(`gita/chapters/${chapter}.json`)).commentaries
    .filter((item) => item.authorId === authorId)
    .sort((a, b) => a.verse - b.verse || a.contentType.localeCompare(b.contentType) || a.language.localeCompare(b.language) || a.id.localeCompare(b.id));
}

function matchEvidence(content: string, query: string) {
  const terms = normalizeSearchText(query).split(/\s+/).filter(Boolean);
  const ranges: SearchRange[] = [];
  let exact = true;
  for (const occurrences of findSearchTerms(content, terms)) {
    if (!occurrences.length) continue;
    ranges.push(...occurrences.map(({ start, end }) => ({ start, end })));
    if (!occurrences.some((occurrence) => occurrence.exact)) exact = false;
  }
  ranges.sort((left, right) => left.start - right.start || left.end - right.end);
  return { kind: exact ? 'exact' as const : 'compound' as const, ranges };
}

export async function searchCommentaries(query: string, limit = 60): Promise<CommentarySearchResult[]> {
  const terms = normalizeSearchText(query).match(/[\p{L}\p{M}\p{N}]+/gu) || [];
  if (!terms.length) return [];
  const session = await postgresReader(() => env.OPENARTHA_DATABASE_URL)(currentRelease);
  try {
    const revisions = currentRelease.revisions.filter((r) => r.workId === 'gita' && r.current).map((r) => r.id);
    const hits = await session.reader.query(`SELECT u.*,r.metadata_json AS revision_metadata
      FROM openartha.units u JOIN openartha.revisions r ON r.id=u.revision_id
      WHERE u.revision_id=ANY($1::text[]) AND u.kind='text'
      AND u.metadata_json::jsonb->>'passage_id' IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM unnest($2::text[]) AS term WHERE
        strpos(regexp_replace(normalize(lower(u.text),NFKD), U&'[\\0300-\\036F]', '', 'g'),term)=0)
      ORDER BY u.ordinal,u.id LIMIT $3`, [revisions, terms, Math.min(100, Math.max(1, limit))]);
    return hits.map((row) => {
      const unit = checkedUnit(row), metadata = unit.metadata;
      const revision = JSON.parse(String(row.revision_metadata));
      const edition = revision.edition, source = revision.source, author = revision.author;
      const [, chapter, verse] = String(metadata.passage_id).split('.');
      const record = toCommentary({ ...metadata, ...edition, id: metadata.id,
        canonical_ref: metadata.passage_id, chapter: Number(chapter), verse: Number(verse),
        edition_id: edition.id, display_name: author.display_name, content: unit.text,
        repository_url: source.repository_url, commit_sha: source.commit_sha, license: source.license,
      } as CommentaryRow, metadata.original);
      return { ...record, ...matchEvidence(record.content, query) };
    }).sort((a,b) => a.kind === b.kind ? 0 : a.kind === 'exact' ? -1 : 1);
  } finally { await session.close(); }
}
