import { hash, requireValue } from './v3/core.ts';
import type { ReferenceEntry } from './v3/types.ts';

export interface ReadingPart {
  unitId: string;
  referenceId: string;
  unitOrdinal: number;
  text: string;
  checksum: string;
  state: string;
  metadata?: Record<string, unknown>;
}
export interface ReadingNote {
  id: string;
  referenceId: string;
  text: string;
  checksum: string;
  ordinal: number;
}

// A source range is one reading. Its numeric aliases remain valid deep links,
// but must not repeat the range's body as additional chapter entries.
export function canonicalReadingReferences(work: string, references: ReferenceEntry[]) {
  if (work !== 'bible') return references;
  const ranges = references.flatMap((reference) => {
    const match = /^(\d+)-(\d+)$/.exec(reference.path.at(-1)!);
    return match ? [{ prefix: JSON.stringify(reference.path.slice(0, -1)), start: Number(match[1]), end: Number(match[2]) }] : [];
  });
  return references.filter((reference) => !/^\d+$/.test(reference.path.at(-1)!) || !ranges.some((range) =>
    range.prefix === JSON.stringify(reference.path.slice(0, -1)) && Number(reference.path.at(-1)) >= range.start && Number(reference.path.at(-1)) <= range.end));
}

export function groupReadings(work: string, references: ReferenceEntry[], parts: ReadingPart[], notes: ReadingNote[] = []) {
  return references.map((reference) => {
    const source = parts.filter((part) => part.referenceId === reference.id);
    requireValue(source.length, 503, 'CORPUS_INTEGRITY', 'A selected reference has no stored reading.');
    const text = source.map((part) => part.text).join(work === 'bible' ? '' : '\n');
    let displayText = '';
    let previousBlock: unknown;
    let previousOrdinal: number | undefined;
    for (const part of source) {
      const spans = part.metadata?.sourceSpans;
      const musicalPause = Array.isArray(spans) && spans.some((span) => Array.isArray(span.elements)
        && span.elements.some((element: { tag?: string }) => element.tag === 'qs'));
      const sourceBlockBoundary = previousBlock && part.metadata?.block && previousBlock !== part.metadata.block;
      const inlineNoteBoundary = previousOrdinal !== undefined && notes.some((note) => note.referenceId === reference.id
        && note.ordinal > previousOrdinal! && note.ordinal < part.unitOrdinal);
      if (work === 'bible' && displayText && !/\s$/u.test(displayText) && !/^\s/u.test(part.text)) {
        if (musicalPause || sourceBlockBoundary) displayText += '\n';
        else if (inlineNoteBoundary && /^[\p{L}\p{N}\p{Pi}]/u.test(part.text)) displayText += ' ';
      }
      displayText += (work !== 'bible' && displayText ? '\n' : '') + part.text;
      previousBlock = part.metadata?.block;
      previousOrdinal = part.unitOrdinal;
    }
    const sourceLabel = source[0].metadata?.sourceVerseLabel;
    return { referenceId: reference.id, unitId: source[0].unitId, path: reference.path, text, checksum: hash(text),
      state: source.every((part) => part.state === 'omitted') ? 'omitted' : source.some((part) => part.state === 'partial') ? 'partial' : 'present',
      parts: source, notes: notes.filter((note) => note.referenceId === reference.id),
      ...(displayText !== text ? { displayText, displayChecksum: hash(displayText), displayNote: 'Source paragraph, poetry, musical-pause and inline-note boundaries receive display spacing. Stored source fragments remain unchanged.' } : {}),
      ...(typeof sourceLabel === 'string' && sourceLabel !== reference.path.at(-1) ? { coverageNote: `This source combines verses ${sourceLabel}; it does not supply a separate reading for verse ${reference.path.at(-1)}.` } : {}),
    };
  });
}
