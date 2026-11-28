import { Fragment } from 'react';
import { notFound } from 'next/navigation';
import { Breadcrumbs } from './breadcrumbs';
import { StatusPill } from './status-pill';
import { TextPassageCard } from './text-passage-card';
import { ReadingSources } from './reading-sources';
import { ReadingContext } from './reading-context';
import { readText } from '@/app/lib/reader-worker';
import { readingRevision, type ReadingPage } from '@/app/lib/reader-data';
import { readingSources } from '@/app/lib/reading-layers';
import { ApiError } from '@/app/lib/v3/core';
import { sourceEditionTitle, textDirection, textHref, type TextInfo } from '@/app/lib/text-catalog';
import { PRIMARY_BIBLE_SOURCE } from '@/app/lib/verse-layers';
import { adjacentHref, nextPageHref, readingLanguage, referenceLabel, sectionsFor, sectionFor, type TextSection } from '@/app/lib/text-navigation';

export type ReaderSearch = { q?: string; cursor?: string; invalid?: boolean };
export type ReaderSearchInput = { q?: string | string[]; cursor?: string | string[] };
export function normalizeReaderSearch(input: ReaderSearchInput): ReaderSearch {
  return { q: typeof input.q === 'string' ? input.q : '', cursor: typeof input.cursor === 'string' ? input.cursor : undefined, invalid: Array.isArray(input.q) || Array.isArray(input.cursor) };
}

export function SourceNotes({ text }: { text: TextInfo }) {
  const revision = readingRevision(text.id);
  if (!revision?.source) return null;
  const source = revision.source;
  const primary = text.id === 'bible' ? readingSources(text.id).find((entry) => entry.id === PRIMARY_BIBLE_SOURCE) : undefined;
  return <aside className="reader-source" aria-label="Edition and source">
    <div className="eyebrow">Edition &amp; source</div>
    {primary ? <><h2>{primary.title}</h2><p>Primary English translation where available. WEB remains available in the translation comparisons and supplies additional books and references outside this KJV source.</p><p>The original-language texts and Roman aids are separately attributed witnesses. Their wording and numbering can differ from KJV; they are not presented as its exact underlying source.</p><p>{primary.rights}</p><div className="source-links"><a href={primary.url}>KJV source edition ↗</a><a href={primary.rightsUrl}>KJV rights ↗</a></div></> : null}
    <h2>{sourceEditionTitle(text)}{primary ? ' · Reference edition' : ''}</h2>
    {text.credit ? <p>{text.credit}</p> : null}
    <p>{revision.attribution}</p>
    {source.rights !== revision.attribution ? <p>{String(source.rights || '')}</p> : null}
    {text.projection ? <p>{text.projection}</p> : null}
    <div className="source-links"><a href={text.id === 'quran' ? 'https://tanzil.net' : String(source.url)}>Visit {text.id === 'quran' ? 'Tanzil Project' : 'the source edition'} ↗</a>{text.project ? <a href={text.project.url}>{text.project.title} ↗</a> : null}{source.rightsUrl ? <a href={String(source.rightsUrl)}>Source rights ↗</a> : null}<a href={`/api/v3/works/${text.id}/versions/${revision.versionId}` + `/revisions/${revision.id}`}>Edition data</a></div>
    {revision.notices?.map((notice, i) => <details className="reader-notice" key={i}><summary>Full source notice</summary><pre>{notice}</pre></details>)}
  </aside>;
}

export function SectionList({ text, sections = sectionsFor(text) }: { text: TextInfo; sections?: TextSection[] }) {
  return <ol className="chapter-grid">{sections.map((section, i) => <li key={section.path.join('/')}><a href={textHref(text, section.path)}><span className="chapter-number">{String(i + 1).padStart(2, '0')}</span><span className="chapter-name"><strong>{section.title}</strong></span><span className="chapter-count">{section.count} {text.unit}</span><span aria-hidden="true">↗</span></a></li>)}</ol>;
}

function ReaderNavigation({ previous, next, center }: { previous?: string; next?: string; center: string }) {
  return <nav className="reader-navigation" aria-label="Reading navigation"><span>{previous ? <a href={previous}>← Previous</a> : null}</span><a href={center}>Contents</a><span>{next ? <a href={next}>Next →</a> : null}</span></nav>;
}

export async function Reading({ text, path = [], search = {}, mode = 'passages' }: { text: TextInfo; path?: string[]; search?: ReaderSearch; mode?: 'passages' | 'units' | 'search' | 'unit' }) {
  const root = textHref(text);
  const section = sectionFor(text, path) || sectionFor(text, path.slice(0, -1));
  const exact = mode === 'passages' && !sectionFor(text, path);
  const chapter = mode === 'passages' && !exact;
  const title = mode === 'units' ? 'The source edition' : mode === 'unit' ? 'Source record' : mode === 'search' ? 'Search results' : exact ? referenceLabel(text, path) : section!.title;
  const displayedEdition = mode === 'units' || mode === 'unit' || mode === 'search' ? sourceEditionTitle(text) : text.edition;
  const query: Record<string, string> = mode === 'passages' ? { path: JSON.stringify(path), scope: exact ? 'exact' : 'section', limit: '50' }
    : mode === 'search' ? { q: search.q || '', limit: '20' } : mode === 'unit' ? { unit: path[1] } : { limit: '50' };
  if (search.cursor) query.cursor = search.cursor;
  if (mode === 'passages' || mode === 'search') query.layers = '1';
  let page: ReadingPage | undefined;
  let error = '';
  if (search.invalid) error = 'Use a single search term and page link. Open the contents and try again.';
  else if (mode === 'search' && (!search.q || search.q.length > 128 || search.q.includes('\0') || !search.q.isWellFormed())) error = 'Enter a search of 1–128 characters.';
  else if (search.cursor && search.cursor.length > 2048) error = 'This page link is invalid. Open the contents and try again.';
  else try { page = await readText(text.id, mode, query); }
  catch (cause) {
    if (cause instanceof ApiError && cause.status === 404) notFound();
    error = cause instanceof ApiError && cause.status === 400 ? 'This page link is invalid. Open the contents and try again.' : 'This edition is temporarily unavailable. Please try again shortly.';
  }
  const sectionIndex = section ? sectionsFor(text).indexOf(section) : -1;
  const previous = exact || mode === 'unit' ? adjacentHref(text, page?.links.previous, mode === 'unit') : sectionIndex > 0 ? textHref(text, sectionsFor(text)[sectionIndex - 1].path) : undefined;
  const next = exact || mode === 'unit' ? adjacentHref(text, mode === 'unit' ? page?.links.next : page?.links.nextReference, mode === 'unit') : sectionIndex >= 0 && sectionsFor(text)[sectionIndex + 1] ? textHref(text, sectionsFor(text)[sectionIndex + 1].path) : undefined;
  const base = mode === 'search' ? root : mode === 'units' ? `${root}/edition` : textHref(text, path);
  const more = mode === 'unit' ? undefined : nextPageHref(base, page?.links.next, mode === 'search' ? { q: search.q || '' } : {});
  const language = readingLanguage(text);
  const tools = <div className="reader-tools"><a href={root}>← {text.title} contents</a><a href={`${root}/edition`}>{text.id === 'bible' ? 'Read WEB in source order' : 'Read in source order'}</a></div>;
  const sources = chapter ? readingSources(text.id).filter((source) => page?.data.some((item) => item.layers?.some((layer) => layer.source.id === source.id))) : [];
  return <>
    {chapter ? <header className="page-header chapter-header">
      <div className="chapter-kicker">{text.id === 'quran' ? 'Surah' : 'Chapter'} {path.at(-1)!.padStart(2, '0')}</div>
      <h1>{title}</h1><p>{section!.translatedTitle || (text.id === 'bible' ? text.edition : text.title)}</p>
      <span>{page?.total ?? section!.count} {text.id === 'quran' ? 'ayahs' : 'verses'}</span>
      {page?.range && page.total && page.total > page.data.filter((item) => item.path).length ? <nav className="chapter-reading-range" aria-label="Chapter pages"><span>Showing {text.id === 'quran' ? 'ayahs' : 'verses'} {page.range.start}–{page.range.end} of {page.total}</span>{more ? <a href={more}>Continue reading →</a> : null}{search.cursor ? <a href={base}>Back to first page</a> : null}</nav> : null}
    </header> : <header className="page-header reader-heading"><div className="eyebrow">{text.title} · {displayedEdition}</div><h1>{title}</h1><p>{text.scope}</p>{text.note ? <p className="reader-coverage">{text.note}</p> : null}</header>}
    {!chapter ? tools : null}
    {mode === 'search' ? <p className="search-explainer">{text.id === 'bible' ? 'Literal, case-sensitive search of the WEB reference edition and its source notes. Results show WEB text; open a verse to read KJV where available and compare translations.' : 'Literal, case-sensitive search across the source text, Roman reading aids, English translations and translator notes.'} Spelling and diacritics are preserved. <a href={root}>Clear search</a></p> : null}
    {error ? <div className="empty-state" role="status"><p>{error}</p><a href={root}>Return to contents</a></div> : page?.data.length ? chapter ? <>
      {page.data.filter((item) => !item.path).map((item, i) => <ReadingContext text={text} item={item} key={item.unitId || item.id || i} />)}
      <div className="passage-list chapter-passages">{page.data.filter((item) => item.path).map((item) => <Fragment key={item.referenceId}>
        {item.headings?.map((heading) => <ReadingContext text={text} item={heading} className="chapter-paratext" key={heading.id} />)}
        <TextPassageCard text={text} item={item} />
      </Fragment>)}</div>
    </> : <div className={`reader-passages${exact ? ' reader-exact' : ''}`}>
      {page.data.map((item, i) => <article className={`reader-passage reader-kind-${item.kind || 'text'}`} data-reference={item.path ? JSON.stringify(item.path) : undefined} key={`${item.unitId || item.id}-${item.referenceId || i}-${i}`}>
        <div className="reader-ref"><a href={item.path ? textHref(text, item.path) : textHref(text, ['source', item.unitId || item.id!])}>{item.label || (item.path ? referenceLabel(text, item.path) : `Source record ${(item.ordinal ?? i) + 1}`)}</a>{item.kind ? <span>{item.kind.replaceAll('-', ' ')}</span> : null}</div>
        {item.state === 'omitted' ? <p className="reader-coverage">This source marks the reference as omitted.</p> : <p className="reader-text" lang={language} dir={textDirection(language)}>{item.text}</p>}
        {item.layers?.find((layer) => layer.slot === 'english' && !layer.context) ? <div className="reader-english-preview"><span className="eyebrow">English translation</span><p lang="en" dir="ltr">{item.layers.find((layer) => layer.slot === 'english' && !layer.context)!.text}</p></div> : null}
        {item.path && (mode === 'passages' || mode === 'search') ? <a className="text-link reader-verse-link" href={textHref(text, item.path)}>Read {text.id === 'quran' ? 'ayah' : 'verse'} · original, Roman &amp; English →</a> : null}
        {item.coverageNote ? <p className="reader-coverage">{item.coverageNote}</p> : null}
        {item.notes?.length ? <details className="reader-notes"><summary>{item.notes.length} source {item.notes.length === 1 ? 'note' : 'notes'}</summary><ol>{item.notes.map((note) => <li key={note.id}><p className="reader-note-text" lang={language} dir={textDirection(language)}>{note.text}</p><a href={textHref(text, ['source', note.id])}>View note source</a></li>)}</ol></details> : null}
        <details className="reader-evidence"><summary>Source evidence</summary><p>Reading checksum <code className="checksum">{item.checksum}</code></p>{item.parts ? <ol>{item.parts.map((part, partIndex) => <li key={`${part.unitId}-${partIndex}`}><a href={textHref(text, ['source', part.unitId])}>Source part {partIndex + 1}</a> · <code className="checksum">{part.checksum}</code></li>)}</ol> : <a href={textHref(text, ['source', item.unitId || item.id!])}>Read the source record</a>}</details>
      </article>)}
    </div> : <div className="empty-state"><p>No matches in this edition. Try a shorter phrase with the source’s spelling and diacritics.</p></div>}
    {more ? <div className="reader-more"><a className="button button-secondary" href={more}>Continue {mode === 'search' ? 'search results' : 'reading'} →</a><a href={base + (mode === 'search' ? `?${new URLSearchParams({ q: search.q || '' })}` : '')}>Back to first page</a></div> : null}
    {chapter ? <nav className="chapter-navigation" aria-label={text.id === 'quran' ? 'Surah navigation' : 'Chapter navigation'}>
      {previous ? <a href={previous}>← {sectionsFor(text)[sectionIndex - 1].title}</a> : <span />}
      {next ? <a href={next}>{sectionsFor(text)[sectionIndex + 1].title} →</a> : <a href={root}>All {text.id === 'quran' ? 'surahs' : 'chapters'}</a>}
    </nav> : mode !== 'search' ? <ReaderNavigation previous={previous} next={next} center={root} /> : null}
    {chapter ? tools : null}
    {chapter ? <details className="reader-source"><summary>Sources and reading notes</summary><SourceNotes text={text} /><ReadingSources sources={sources} title="Sources for this chapter" /></details> : <SourceNotes text={text} />}
  </>;
}

export function TextHeader({ text }: { text: TextInfo }) {
  return <header className="page-header split-header"><div><div className="eyebrow">OpenArtha library · {text.edition}</div><h1>{text.title}</h1><p className="text-landing-original" lang={text.language} dir={textDirection(text.language)}>{text.original}</p><p>{text.description}</p></div><StatusPill>{text.available ? 'Reading edition' : 'Publication review pending'}</StatusPill></header>;
}

export function TextBreadcrumbs({ text, label }: { text: TextInfo; label?: string }) {
  return <Breadcrumbs items={[{ label: 'Library', href: '/texts' }, { label: text.title, ...(label ? { href: textHref(text) } : {}) }, ...(label ? [{ label }] : [])]} />;
}
