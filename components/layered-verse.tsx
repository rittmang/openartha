import { notFound } from 'next/navigation';
import { Breadcrumbs } from './breadcrumbs';
import { StatusPill } from './status-pill';
import { SourceNotes } from './text-reader';
import { ReadingSources } from './reading-sources';
import { ReadingContext } from './reading-context';
import { readText } from '@/app/lib/reader-worker';
import type { ReadingPage } from '@/app/lib/reader-data';
import { ApiError } from '@/app/lib/v3/core';
import { originalGapNote, readingSources } from '@/app/lib/reading-layers';
import { sourceEditionTitle, textDirection, textHref, type TextInfo } from '@/app/lib/text-catalog';
import { adjacentHref, referenceLabel, sectionFor } from '@/app/lib/text-navigation';
import { languageName, originalLabel, verseLayers, type VerseRepresentation } from '@/app/lib/verse-layers';

function RepresentationCredit({ value }: { value: VerseRepresentation }) {
  return <p className="alignment-note"><a href={value.source.url}>{value.source.author || value.source.title} ↗</a>{value.note ? ` · ${value.note}` : ''}<br />{value.source.review}</p>;
}

function RepresentationNotes({ value }: { value: VerseRepresentation }) {
  return value.sourceNotes?.length ? <details className="representation-notes"><summary>Notes from this edition ({value.sourceNotes.length})</summary><ol className="verse-source-notes">{value.sourceNotes.map((note, i) => <li key={i}><p>{note.text}</p></li>)}</ol></details> : null;
}

export async function LayeredVerse({ text, path }: { text: TextInfo; path: string[] }) {
  let page: ReadingPage;
  try { page = await readText(text.id, 'passages', { path: JSON.stringify(path), scope: 'exact', limit: '1', layers: '1' }); }
  catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    return <main className="shell page-shell verse-page"><Breadcrumbs items={[{ label: text.title, href: textHref(text) }, { label: path.join('.') }]} /><div className="empty-state" role="status"><p>This reading is temporarily unavailable. Please try again shortly.</p><a href={textHref(text)}>Return to contents</a></div></main>;
  }
  const item = page.data[0];
  if (!item) notFound();
  const { original, roman, english, englishNotice, interpretations, variants } = verseLayers(text, item);
  const section = sectionFor(text, path.slice(0, -1))!;
  const label = referenceLabel(text, path);
  const previous = adjacentHref(text, page.links.previous);
  const next = adjacentHref(text, page.links.nextReference);
  const sources = readingSources(text.id).filter((source) => item.layers?.some((layer) => layer.source.id === source.id));
  return <main className="shell page-shell verse-page layered-verse-page" data-reference={JSON.stringify(path)}>
    <Breadcrumbs items={[{ label: text.title, href: textHref(text) }, { label: section.title, href: textHref(text, section.path) }, { label: `${text.id === 'quran' ? 'Ayah' : 'Verse'} ${path.at(-1)}` }]} />
    <header className="verse-page-header"><div><span className="eyebrow">{text.title} · {section.title}</span><h1>{path.slice(-2).join('.')}</h1></div><div className="verse-badges"><StatusPill>Source editions · review pending</StatusPill></div></header>
    {item.coverageNote ? <details className="reader-evidence"><summary>Shared source verse</summary><p>{item.coverageNote}</p></details> : null}
    {item.headings?.map((heading) => <ReadingContext text={text} item={heading} key={heading.id} />)}
    <article className="detail-verse" aria-label={label}>
      <section aria-labelledby="original-title" data-layer="original">
        <div className="detail-section-title"><h2 id="original-title">{originalLabel(original?.language)}</h2>{original ? <span><a href={original.source.url}>{original.source.title} ↗</a></span> : null}</div>
        {original ? <p className="detail-original" lang={original.language} dir={textDirection(original.language)}>{original.text}</p> : <p className="alignment-note">{item.state === 'omitted' ? 'Omitted in the aligned witness.' : 'Original-language text unavailable.'}</p>}
      </section>
      <section aria-labelledby="roman-title" data-layer="roman">
        <h2 id="roman-title">{roman?.language.startsWith('sa') ? 'Sanskrit · IAST' : 'Roman transliteration'}</h2>
        {roman ? <p className="detail-iast" lang={roman.language} dir="ltr">{roman.text}</p> : <p className="alignment-note">{item.state === 'omitted' ? 'Omitted in the aligned witness.' : 'Roman reading unavailable.'}</p>}
      </section>
      <section aria-labelledby="translation-title" data-layer="english">
        <div className="detail-section-title"><h2 id="translation-title">English translation</h2>{english ? <span><a href={english.source.url}>{english.source.title} ↗</a></span> : null}</div>
        {english ? <blockquote lang="en" dir="ltr">{english.text}</blockquote> : <p className="alignment-note">{item.state === 'omitted' ? 'Omitted in this edition.' : 'English translation unavailable.'}</p>}
      </section>
    </article>
    {variants.length ? <section className="textual-variants" aria-labelledby="variants-title"><h2 id="variants-title">Other textual witnesses</h2>
      {variants.map((variant) => <details className="textual-variant" key={variant.original.source.id}><summary>{variant.label}</summary>
        <p className="detail-original" lang={variant.original.language} dir={textDirection(variant.original.language)}>{variant.original.text}</p>
        <RepresentationCredit value={variant.original} />
        <RepresentationNotes value={variant.original} />
        {variant.roman ? <><p className="detail-iast" lang={variant.roman.language} dir="ltr">{variant.roman.text}</p><RepresentationCredit value={variant.roman} /><RepresentationNotes value={variant.roman} /></> : null}
      </details>)}
    </section> : null}
    <section className="commentary-panel" id="commentaries" aria-labelledby="commentaries-title">
      <div className="commentary-heading"><div><span className="eyebrow">Interpretations</span><h2 id="commentaries-title">Compare translations and commentaries</h2></div><p>Translations and commentaries aligned to this verse.</p></div>
      <div className="witness-list">{interpretations.map((reading, i) => <article className={`witness-reading witness-reading-${reading.kind === 'translation' ? 'translation' : 'commentary'}`} data-source={reading.source.id} key={`${reading.source.id}-${i}`}>
        <div className="detail-section-title witness-section-title"><h3>{reading.kind === 'translation' ? 'Translation' : /^Translator notes\b/.test(reading.source.title) || reading.kind === 'translator-note' ? 'Translator notes' : text.id === 'quran' || reading.kind === 'tafsir' ? 'Tafsir' : 'Commentary'} · {languageName(reading.language)}</h3><span>{reading.kind === 'translation' ? reading.source.title : reading.source.author || reading.source.title}</span></div>
        {'groupLabel' in reading && reading.groupLabel ? <p className="alignment-note">Commentary on {reading.groupLabel}</p> : null}
        <p className="witness-text" lang={reading.language} dir={textDirection(reading.language)}>{reading.text}</p>
        <RepresentationNotes value={reading} />
        <details className="reader-evidence"><summary>Source details</summary><RepresentationCredit value={reading} /><p>SHA-256 <code>{reading.checksum}</code></p></details>
      </article>)}
      {item.notes?.length ? <article className="witness-reading witness-reading-commentary"><div className="detail-section-title witness-section-title"><h3>Source notes</h3><span>{sourceEditionTitle(text)}</span></div><ol className="verse-source-notes">{item.notes.map((note) => <li key={note.id}><p className="witness-text" lang={text.id === 'bible' ? 'en' : original?.language}>{note.text}</p><a className="text-link" href={textHref(text, ['source', note.id])}>Note source ↗</a></li>)}</ol></article> : null}
      {!interpretations.length && !item.notes?.length ? <p className="alignment-note">No translations or commentaries have been imported for this verse yet.</p> : null}</div>
      <p className="commentary-rights-note"><a href="#verse-sources">Sources and reading notes ↓</a></p>
    </section>
    <section className="provenance-panel" aria-labelledby="provenance-title"><div><span className="eyebrow">Source trail</span><h2 id="provenance-title">Trace this verse</h2></div><div><dl><div><dt>Reference</dt><dd>{label}</dd></div>{english ? <div><dt>Primary translation</dt><dd>{english.source.title}</dd></div> : null}<div><dt>Reference edition</dt><dd>{sourceEditionTitle(text)}</dd></div><div><dt>Reference edition SHA-256</dt><dd className="checksum"><code>{item.checksum}</code></dd></div></dl>
      <details className="reader-evidence"><summary>Original source records and checksums</summary><ol>{item.parts?.map((part) => <li key={part.unitId}><a href={textHref(text, ['source', part.unitId])}>Source record ↗</a> · <code className="checksum">{part.checksum}</code></li>)}</ol>{item.layers?.map((layer) => <p key={layer.id}>{layer.source.title} · <code className="checksum">{layer.checksum}</code></p>)}</details>
      <div className="source-links"><a href={textHref(text, section.path)}>All verses in {section.title} →</a><a href={textHref(text, ['edition'])}>Complete source edition →</a></div></div></section>
    <nav className="passage-navigation" aria-label="Passage navigation">{previous ? <a href={previous}><span>Previous</span><strong>{previous.split('/').slice(2).map(decodeURIComponent).join('.')}</strong></a> : <span />}{next ? <a href={next}><span>Next</span><strong>{next.split('/').slice(2).map(decodeURIComponent).join('.')}</strong></a> : <a href={textHref(text)}><span>All</span><strong>Contents</strong></a>}</nav>
    <details className="reader-source" id="verse-sources"><summary>Sources and reading notes</summary>
      {englishNotice ? <p>{englishNotice}</p> : null}
      {!original ? <p>{text.id === 'bible' && item.state === 'omitted' ? 'The WEB-aligned original-language witnesses omit this reference; no original-language text has been supplied for it.' : originalGapNote(text.id, path)}</p> : null}
      {([{ label: 'Original-language text', value: original }, { label: 'Roman transliteration', value: roman }, { label: 'English translation', value: english }]).map(({ label: heading, value }) => value ? <div key={heading} data-reading-source={value.source.id}><h3>{heading} · {value.source.title}</h3><RepresentationCredit value={value} /><RepresentationNotes value={value} /></div> : null)}
      <p>Roman letters help you follow the source language. This transcription does not replace instruction in pronunciation{text.id === 'quran' ? ' or Qur’anic recitation' : ''}.</p>
      <p>Notes supplied with a translation are identified as translator notes. They are not presented as independent commentary.</p>
      <SourceNotes text={text} /><ReadingSources sources={sources} title="Sources for this verse" />
    </details>
  </main>;
}
