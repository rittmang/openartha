import corpusJson from '../../corpus/publication/gita-metadata.json';
import { publishedJson } from './publication';
import { searchPassages, type PassageSearchIndex } from './search';
export type { CorpusSearchResults, PassageSearchResult, SearchHit, SearchMatchKind } from '@/app/lib/search';

export type Source = {
  id: string;
  title: string;
  contributor: string;
  year: number | null;
  url: string;
  transcriptionUrl?: string;
  rights: string;
  role: string;
};

export type Variant = {
  type: string;
  note: string;
  devanagari: string;
  iast: string;
};

export type Passage = {
  id: string;
  canonicalRef: string;
  workId: string;
  editionId: string;
  corpusVersion: string;
  chapter: number;
  verse: number;
  speaker: string | null;
  representations: {
    devanagari: string;
    iast: string;
    english: string;
  };
  translation: {
    translator: string;
    editionYear: number;
    status: string;
    alignmentConfidence: number;
  };
  variants: Variant[];
  provenance: Array<{ sourceId: string; locator: string; role: string }>;
  review: {
    transcription: string;
    firstHumanReview: string;
    secondHumanReview: string;
    releaseEligible: boolean;
    reviewerModel?: string;
    firstReviewConfidence?: number;
    firstReviewDate?: string;
    firstReviewNotes?: string;
  };
  checksum: string;
};

export type Corpus = {
  schemaVersion: number;
  corpusVersion: string;
  generatedAt: string;
  status: string;
  releaseEligible: boolean;
  releaseBlocker: string;
  chapterCounts: number[];
  work: {
    id: string;
    title: string;
    originalTitle: string;
    language: string;
    passageCount: number;
    edition: { id: string; title: string; status: string };
  };
  sources: Source[];
  verses: Passage[];
};

export const corpus = corpusJson as Omit<Corpus, 'verses'>;

export const chapterTitles = [
  ['Arjuna Viṣāda Yoga', 'The Yoga of Arjuna’s Dejection'],
  ['Sāṅkhya Yoga', 'The Yoga of Knowledge'],
  ['Karma Yoga', 'The Yoga of Action'],
  ['Jñāna Karma Sannyāsa Yoga', 'Knowledge and the Renunciation of Action'],
  ['Karma Sannyāsa Yoga', 'The Yoga of Renunciation'],
  ['Dhyāna Yoga', 'The Yoga of Meditation'],
  ['Jñāna Vijñāna Yoga', 'Knowledge and Realization'],
  ['Akṣara Brahma Yoga', 'The Imperishable Absolute'],
  ['Rāja Vidyā Rāja Guhya Yoga', 'Royal Knowledge and the Royal Secret'],
  ['Vibhūti Yoga', 'Divine Manifestations'],
  ['Viśvarūpa Darśana Yoga', 'The Vision of the Universal Form'],
  ['Bhakti Yoga', 'The Yoga of Devotion'],
  ['Kṣetra Kṣetrajña Vibhāga Yoga', 'The Field and Its Knower'],
  ['Guṇatraya Vibhāga Yoga', 'The Three Qualities'],
  ['Puruṣottama Yoga', 'The Supreme Person'],
  ['Daivāsura Sampad Vibhāga Yoga', 'Divine and Demonic Qualities'],
  ['Śraddhātraya Vibhāga Yoga', 'The Three Kinds of Faith'],
  ['Mokṣa Sannyāsa Yoga', 'Liberation through Renunciation'],
] as const;


export async function getPassage(chapter: number, verse: number) {
  if (!Number.isInteger(chapter) || !Number.isInteger(verse) || chapter < 1 || chapter > 18 || verse < 1 || verse > corpus.chapterCounts[chapter - 1]) return undefined;
  return (await publishedJson<{ passage: Passage }>(`gita/verses/${chapter}/${verse}.json`)).passage;
}
export async function getChapter(chapter: number) {
  if (!Number.isInteger(chapter) || chapter < 1 || chapter > 18) return [];
  return (await publishedJson<{ passages: Passage[] }>(`gita/chapters/${chapter}.json`)).passages;
}
export async function getAdjacentPassages(passage: Passage) {
  const { chapter: c, verse: v } = passage;
  const previous = v > 1 ? [c, v - 1] : c > 1 ? [c - 1, corpus.chapterCounts[c - 2]] : null;
  const next = v < corpus.chapterCounts[c - 1] ? [c, v + 1] : c < 18 ? [c + 1, 1] : null;
  return { previous: previous ? await getPassage(previous[0], previous[1]) : null, next: next ? await getPassage(next[0], next[1]) : null };
}
export async function searchCorpusDetailed(query: string) {
  const [body, index] = await Promise.all([publishedJson<Corpus>('gita/core.json'), publishedJson<{ passages: PassageSearchIndex }>('gita/search-index.json')]);
  return searchPassages(body.verses, query, index.passages);
}
export async function searchCorpus(query: string, limit = 30) {
  return (await searchCorpusDetailed(query)).results.slice(0, Math.max(1, Math.min(limit, 100))).map((result) => result.passage);
}

export function publicPassage(passage: Passage) {
  return {
    canonicalRef: passage.canonicalRef,
    workId: passage.workId,
    work: passage.workId,
    edition: passage.editionId,
    corpusVersion: passage.corpusVersion,
    chapter: passage.chapter,
    verse: passage.verse,
    speaker: passage.speaker,
    representations: passage.representations,
    translation: passage.translation,
    variants: passage.variants,
    provenance: passage.provenance,
    review: passage.review,
    checksum: passage.checksum,
  };
}

export function passageAsMarkdown(passage: Passage) {
  return [
    `# Bhagavad Gita ${passage.chapter}.${passage.verse}`,
    '',
    `**Canonical reference:** \`${passage.canonicalRef}\`  `,
    `**Speaker:** ${passage.speaker ?? 'Not recorded'}  `,
    `**Corpus version:** ${passage.corpusVersion}`,
    '',
    '## Sanskrit (Devanagari)',
    '',
    passage.representations.devanagari,
    '',
    '## IAST',
    '',
    passage.representations.iast,
    '',
    `## English translation — ${passage.translation.translator}, ${passage.translation.editionYear}`,
    '',
    passage.representations.english,
    '',
    `Review status: ${passage.translation.status}.`,
    '',
    `SHA-256: \`${passage.checksum}\``,
    '',
  ].join('\n');
}
