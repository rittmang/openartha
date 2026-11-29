import type { ReadingItem } from '@/app/lib/reading-assembler';
import { verseLayers } from '@/app/lib/verse-layers';
import { textDirection, textHref, type TextInfo } from '@/app/lib/text-catalog';

export function ReadingContext({ text, item, className = '' }: { text: TextInfo; item: ReadingItem; className?: string }) {
  const { original, roman, english, variants } = verseLayers(text, item);
  return <aside className={`chapter-opening ${className}`} aria-label={item.label} data-context={text.id === 'quran' ? 'chapter-opening' : 'source-heading'}>
    <p className="chapter-kicker">{item.label}</p>
    {original ? <p className="passage-original" data-layer="original" lang={original.language} dir={textDirection(original.language)}>{original.text}</p> : null}
    {roman ? <p className="passage-iast" data-layer="roman" lang={roman.language} dir="ltr">{roman.text}</p> : null}
    {english ? <p className="passage-english" data-layer="english" lang="en" dir="ltr">{english.text}</p> : null}
    {roman || english?.source.author ? <p className="alignment-note">{roman ? <a href={roman.source.url}>{roman.source.title} ↗</a> : null}{roman && english ? ' · ' : ''}{english ? <a href={english.source.url}>{english.source.author || english.source.title} ↗</a> : null}</p> : null}
    {original?.note || roman?.note ? <details className="reader-evidence"><summary>Reading notes</summary><p>{original?.note || roman?.note}</p></details> : null}
    {variants.map((variant) => <details className="textual-variant" key={variant.original.source.id}><summary>{variant.label}</summary>
      <p className="passage-original" lang={variant.original.language} dir={textDirection(variant.original.language)}>{variant.original.text}</p>
      {variant.roman ? <p className="passage-iast" lang={variant.roman.language} dir="ltr">{variant.roman.text}</p> : null}
      <p className="alignment-note"><a href={variant.original.source.url}>{variant.original.source.title} ↗</a></p>
    </details>)}
    <a className="text-link" href={textHref(text, ['source', item.unitId || item.id!])}>Source record ↗</a>
  </aside>;
}
