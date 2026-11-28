import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { sourceEditionTitle, getText, textHref } from '@/app/lib/text-catalog';
import { referenceLabel, sectionFor, sectionsFor } from '@/app/lib/text-navigation';
import { Reading, SectionList, TextBreadcrumbs, normalizeReaderSearch, type ReaderSearchInput } from '@/components/text-reader';
import { LayeredVerse } from '@/components/layered-verse';
type Props = { params: Promise<{ text: string; reference: string[] }>; searchParams: Promise<ReaderSearchInput> };
export async function generateMetadata({ params, searchParams }: Props): Promise<Metadata> {
  const { text: id, reference } = await params;
  const text = getText(id);
  if (!text) return {};
  const section = sectionFor(text, reference);
  const group = sectionsFor(text).find((entry) => entry.group === reference[0]);
  const label = reference[0] === 'edition' ? 'Source edition' : reference[0] === 'source' ? 'Source record' : section?.title || (reference.length === 1 && group ? group.groupTitle : referenceLabel(text, reference));
  return { title: `${text.title} · ${label}`, description: `${reference[0] === 'edition' || reference[0] === 'source' ? sourceEditionTitle(text) : text.edition}. ${text.scope}.`, alternates: { canonical: textHref(text, reference) }, ...((await searchParams).cursor || reference[0] === 'source' ? { robots: { index: false, follow: true } } : {}) };
}
export default async function TextReading({ params, searchParams }: Props) {
  const { text: id, reference } = await params;
  const text = getText(id);
  if (!text?.available || text.id === 'gita') notFound();
  const search = normalizeReaderSearch(await searchParams);
  if (reference.length === 1 && reference[0] === 'edition') return <main className="shell page-shell"><TextBreadcrumbs text={text} label="Source edition" /><Reading text={text} mode="units" search={search} /></main>;
  if (reference.length === 2 && reference[0] === 'source' && /^unit_[a-f0-9]{64}$/.test(reference[1])) return <main className="shell page-shell"><TextBreadcrumbs text={text} label="Source record" /><Reading text={text} path={reference} mode="unit" /></main>;
  const group = reference.length === 1 ? sectionsFor(text).filter((section) => section.path.length > 1 && section.group === reference[0]) : [];
  if (group.length) return <main className="shell page-shell"><TextBreadcrumbs text={text} label={group[0].groupTitle || reference[0]} /><header className="page-header"><div className="eyebrow">{text.title} · {text.edition}</div><h1>{group[0].groupTitle || reference[0]}</h1><p>{group.length} chapters in this edition</p></header><SectionList text={text} sections={group} /></main>;
  const section = sectionFor(text, reference) || sectionFor(text, reference.slice(0, -1));
  if (!section || reference.length > section.path.length + 1 || reference.some((part) => part.length > 128)) notFound();
  if (reference.length === section.path.length + 1) return <LayeredVerse text={text} path={reference} />;
  return <main className="shell page-shell"><TextBreadcrumbs text={text} label={section.title} /><Reading text={text} path={reference} search={search} /></main>;
}
