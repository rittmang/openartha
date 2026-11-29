import type { Metadata } from 'next';
import { publicCommentaryAuthors } from '@/app/lib/commentaries';
import { readingSources } from '@/app/lib/reading-layers';
import { readingRevision } from '@/app/lib/reading-assembler';
import { readingTexts, sourceEditionTitle, textHref } from '@/app/lib/text-catalog';
import { WorkNavigation } from '@/components/work-navigation';

export const metadata: Metadata = {
  title: 'Translations and interpretations',
  description: 'Choose a text to compare its available translations, commentaries and translator notes, with attribution and source-specific coverage.',
  alternates: { canonical: '/commentaries' },
};

export default function InterpretationsPage() {
  return <main className="shell page-shell prose-page">
    <header className="page-header">
      <div className="eyebrow">Across the library</div>
      <h1>Read alongside other interpretations.</h1>
      <p>Choose a text to explore the translations, commentaries and notes available for it. Coverage and review status belong to each source.</p>
    </header>
    <WorkNavigation label="Interpretations by text" />
    {readingTexts.map((text) => {
      const sources = readingSources(text.id).filter((source) => ['translation', 'commentary'].includes(source.kind));
      const revision = readingRevision(text.id);
      return <section className="work-section" id={text.id} key={text.id} aria-labelledby={`${text.id}-title`}>
        <div className="section-heading"><h2 id={`${text.id}-title`}>{text.title}</h2><a href={textHref(text)}>Read and compare →</a></div>
        <p>{text.description}</p>
        <details>
          <summary>Available translations and commentaries</summary>
          <ul className="interpretation-list">
            {text.id === 'gita' ? publicCommentaryAuthors.map((author) => <li key={author.id}><a href={`/gita/commentaries/${author.id}`}>{author.displayName}</a></li>) : <>
              {revision?.kind === 'translation' ? <li>{sourceEditionTitle(text)} · Reference translation</li> : null}
              {sources.map((source) => <li key={source.id}>{source.title} · {source.kind === 'commentary' ? 'Commentary or notes' : 'Translation'}</li>)}
            </>}
          </ul>
          {text.id === 'gita' ? <p>The reader also includes the provisional Telang English alignment. <a href="/gita/commentaries">Explore Gita authors and chapters →</a></p> : <p>Available interpretations appear beside each reading. A source may cover only part of this text.</p>}
        </details>
        <div className="source-links"><a href={`/sources#${text.id}`}>Sources and rights →</a><a href={`/methodology#${text.id}`}>Review and limitations →</a></div>
      </section>;
    })}
  </main>;
}
