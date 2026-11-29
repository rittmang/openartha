import type { ReadingItem } from './reading-assembler.ts';
import { readingRevision } from './reading-assembler.ts';
import type { ReadingLayer, ReadingSource } from './reading-layers.ts';
import type { TextInfo } from './text-catalog.ts';
import { sourceEditionTitle } from './text-catalog.ts';

export const PRIMARY_BIBLE_SOURCE = 'kjv-1769';

export interface VerseRepresentation {
  text: string;
  language: string;
  checksum: string;
  source: Pick<ReadingSource, 'id' | 'title' | 'author' | 'url' | 'review' | 'kind'>;
  note?: string;
  sourceNotes?: ReadingLayer['sourceNotes'];
}
const representation = (layer: ReadingLayer | undefined): VerseRepresentation | undefined => layer && ({
  text: layer.text, language: layer.language, checksum: layer.checksum, source: layer.source, note: layer.note, sourceNotes: layer.sourceNotes,
});

export function verseLayers(text: TextInfo, item: ReadingItem) {
  const revision = readingRevision(text.id)!;
  const root: VerseRepresentation = { text: item.displayText || item.text, language: revision.language, checksum: item.displayChecksum || item.checksum, note: item.displayNote,
    source: { id: revision.id, title: sourceEditionTitle(text), author: text.id === 'bible' ? 'World English Bible' : undefined,
      url: String(revision.source?.url || ''), review: 'Source import checked; editorial review pending.', kind: text.id === 'bible' ? 'translation' : 'original' } };
  const layers = (item.layers || []).filter((layer) => !layer.context);
  const originals = layers.filter((layer) => layer.slot === 'original');
  const selectedOriginal = originals.find((layer) => layer.priority === 'preferred')
    || originals.find((layer) => layer.variantKind === 'qere') || originals.find((layer) => !layer.variantGroup) || originals[0];
  const matchingRoman = (original: ReadingLayer) => layers.find((layer) => layer.slot === 'roman'
    && layer.source.id === (original.pairedSourceId || original.source.id + '-roman') && layer.variantGroup === original.variantGroup);
  const original = representation(selectedOriginal) || (text.id !== 'bible' ? root : undefined);
  const roman = representation(selectedOriginal ? matchingRoman(selectedOriginal) : layers.find((layer) => layer.slot === 'roman'));
  const variants = originals.filter((layer) => layer !== selectedOriginal).map((layer) => ({
    label: layer.variantLabel || layer.source.title, original: representation(layer)!, roman: representation(matchingRoman(layer)),
  }));
  const preferredEnglish = layers.find((layer) => layer.slot === 'english' && layer.priority === 'preferred');
  const primaryBible = text.id === 'bible' ? layers.find((layer) => layer.slot === 'interpretation'
    && layer.source.id === PRIMARY_BIBLE_SOURCE && layer.source.kind === 'translation' && layer.text.trim()) : undefined;
  // Omission state belongs to the WEB reference edition, not to independent
  // translations. A present KJV reading must survive a WEB omission.
  const web = text.id === 'bible' ? representation(preferredEnglish) || (item.state !== 'omitted' ? root : undefined) : undefined;
  const english = text.id === 'bible' ? representation(primaryBible) || web : representation(layers.find((layer) => layer.slot === 'english'));
  const englishNotice = text.id !== 'bible' || !item.path ? undefined : primaryBible
    ? item.state === 'omitted'
      ? 'KJV includes this verse; the WEB reference edition omits it. Original-language and Roman readings follow separately identified witnesses.'
      : item.headings?.length
        ? 'The KJV source retains its Psalm heading within the verse text. The separate heading above follows the WEB reference edition.' : undefined
    : english ? 'WEB translation · KJV is not available at this reference.' : undefined;
  // Keep the main translation visible in the comparison, alongside independent
  // translations and separately labeled source notes, as in the Gita reader.
  const interpretations = [
    ...(english ? [{ ...english, kind: 'translation' }] : []),
    ...(primaryBible && web ? [{ ...web, kind: 'translation' }] : []),
    ...(text.id === 'bible' && preferredEnglish && item.state !== 'omitted' ? [{ ...root, kind: 'translation' }] : []),
    ...layers.filter((layer) => layer.slot === 'interpretation' && layer !== primaryBible)
      .sort((a, b) => Number(a.source.kind !== 'translation') - Number(b.source.kind !== 'translation'))
      .map((layer) => ({ ...representation(layer)!, kind: layer.source.kind, groupLabel: layer.groupLabel })),
  ];
  return { original, roman, english, englishNotice, interpretations, variants };
}

export function languageName(language: string) {
  if (language.startsWith('arc')) return 'Aramaic';
  if (language.startsWith('ar')) return 'Arabic';
  if (language.startsWith('he')) return 'Hebrew';
  if (language.startsWith('grc') || language.startsWith('el')) return 'Greek';
  if (language.startsWith('sa')) return 'Sanskrit';
  if (language.startsWith('en')) return 'English';
  if (language.startsWith('la')) return 'Latin';
  return language;
}

export function originalLabel(language?: string) {
  if (!language) return 'Original-language text';
  return `${languageName(language)}${language.includes('Deva') ? ' · Devanagari' : ''}`;
}
