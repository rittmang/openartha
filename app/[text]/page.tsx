import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { getText, textHref } from '@/app/lib/text-catalog';
import { sectionsFor } from '@/app/lib/text-navigation';
import { Reading, SectionList, SourceNotes, TextBreadcrumbs, TextHeader, normalizeReaderSearch, type ReaderSearchInput } from '@/components/text-reader';
type Props = { params: Promise<{ text: string }>; searchParams: Promise<ReaderSearchInput> };
export async function generateMetadata({ params, searchParams }: Props): Promise<Metadata> {
  const text = getText((await params).text);
  if (!text) return {};
  const search = normalizeReaderSearch(await searchParams);
  return { title: `Read ${text.title}`, description: `${text.description} ${text.scope}.`, alternates: { canonical: textHref(text) }, ...(search.q || search.cursor || search.invalid ? { robots: { index: false, follow: true } } : {}) };
}
export default async function TextLanding({ params, searchParams }: Props) {
  const text = getText((await params).text);
  if (!text || text.id === 'gita') notFound();
  const search = normalizeReaderSearch(await searchParams);
  if (!text.available) return <main className="shell page-shell"><TextBreadcrumbs text={text} /><TextHeader text={text} /><section className="reader-availability"><div className="eyebrow">Availability</div><h2>{text.scope}</h2><p>{text.note}</p><a className="text-link" href="/texts">Explore the available reading editions →</a></section></main>;
  const sections = sectionsFor(text);
  const groups = [...new Set(sections.map((section) => section.group).filter(Boolean))];
  return <main className="shell page-shell"><TextBreadcrumbs text={text} />
    {search.q || search.invalid ? null : <TextHeader text={text} />}
    <form className="search-form" role="search" action={textHref(text)}><label htmlFor="text-search">Search {text.title}{text.id === 'bible' ? ' · WEB edition' : ''}</label><div className="search-input-row"><input id="text-search" name="q" defaultValue={search.q || ''} maxLength={128} placeholder={text.id === 'bible' ? 'Search the WEB English text' : 'Search text or English translation'} autoComplete="off" /><button className="button button-primary" type="submit">Search this text</button></div></form>
    {search.q || search.invalid ? <Reading text={text} search={search} mode="search" /> : <>
      <div className="reader-intro"><p>{text.scope}</p><a className="text-link" href={textHref(text, [...sections[0].path, sections[0].first])}>Begin reading →</a><a href={textHref(text, ['edition'])}>{text.id === 'bible' ? 'WEB edition in source order →' : 'Full edition in source order →'}</a></div>
      {text.note ? <p className="reader-coverage">{text.note}</p> : null}
      <section aria-labelledby="text-contents-title"><div className="section-heading"><h2 id="text-contents-title">{text.section}</h2><span>{groups.length || sections.length} {text.section.toLowerCase()}</span></div>
        {groups.length > 1 ? <ol className="chapter-grid">{groups.map((group, i) => { const chapters = sections.filter((section) => section.group === group); return <li key={group}><a href={textHref(text, [group!])}><span className="chapter-number">{String(i + 1).padStart(2, '0')}</span><span className="chapter-name"><strong>{chapters[0].groupTitle || group}</strong></span><span className="chapter-count">{chapters.length} chapters</span><span aria-hidden="true">↗</span></a></li>; })}</ol> : <SectionList text={text} />}
      </section><SourceNotes text={text} />
    </>}
  </main>;
}
