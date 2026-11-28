import type { Metadata } from 'next';
import { TextLibrary } from '@/components/text-library';
import { Breadcrumbs } from '@/components/breadcrumbs';
import { readingTexts, pendingTexts } from '@/app/lib/text-catalog';
export const metadata: Metadata = { title: 'The library', description: 'Read the Gita, King James Bible, Qur’an and more, with dedicated pages and source-aware reading.', alternates: { canonical: '/texts' } };

export default function LibraryPage() {
  return <main className="shell page-shell">
    <Breadcrumbs items={[{ label: 'Home', href: '/' }, { label: 'Library' }]} />
    <header className="page-header"><div className="eyebrow">The OpenArtha library</div><h1>Many texts.<br />A place for each.</h1><p>Choose a text to explore its own edition, structure and sources. Available coverage is stated on every page.</p></header>
    <section aria-labelledby="reading-title"><div className="section-heading"><h2 id="reading-title">Available to read</h2><span>{readingTexts.length} texts</span></div><TextLibrary /></section>
    <section className="library-pending" aria-labelledby="pending-title"><div className="section-heading"><h2 id="pending-title">Awaiting publication review</h2><span>{pendingTexts.length} texts</span></div><p className="search-explainer">These sources have been imported for verification. Their pages explain what is available and what still needs review.</p><TextLibrary pending /></section>
  </main>;
}
