import type { ReadingItem } from '@/app/lib/reading-assembler';
import { textDirection, textHref, type TextInfo } from '@/app/lib/text-catalog';
import { referenceLabel } from '@/app/lib/text-navigation';
import { languageName, verseLayers } from '@/app/lib/verse-layers';

export function TextPassageCard({ text, item }: { text: TextInfo; item: ReadingItem }) {
  const path = item.path!;
  const href = textHref(text, path);
  const { original, roman, english, englishNotice } = verseLayers(text, item);
  return <article className="passage-card layered-passage-card" data-reference={JSON.stringify(path)}>
    <a className="passage-ref" href={href} aria-label={referenceLabel(text, path)}>
      <span>{path.slice(-2).join('.')}</span><span>{original ? languageName(original.language) : text.title}</span>
    </a>
    {original ? <p className="passage-original" data-layer="original" lang={original.language} dir={textDirection(original.language)}>{original.text}</p> : <p className="passage-gap">An aligned original-language witness is not yet available.</p>}
    {roman ? <p className="passage-iast" data-layer="roman" lang={roman.language} dir="ltr">{roman.text}</p> : <p className="passage-gap">A Roman reading aid is not yet available.</p>}
    {english ? <><p className="passage-english" data-layer="english" lang="en" dir="ltr">{english.text}</p>{text.id === 'bible' ? <p className="alignment-note">{english.source.title}</p> : null}{englishNotice ? <details className="reader-evidence"><summary>Reading notes</summary><p>{englishNotice}</p></details> : null}</> : <p className="passage-gap">{item.state === 'omitted' ? 'Omitted in this edition.' : 'English translation unavailable.'}</p>}
    <a className="text-link" href={href} aria-label={`Open ${text.title} ${path.join('.')}`}>Read {text.id === 'quran' ? 'ayah' : 'verse'} <span aria-hidden="true">→</span></a>
  </article>;
}
