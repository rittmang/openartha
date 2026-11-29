import type { Metadata } from 'next';
import { gitaSources } from '@/app/lib/sources';
import { datasetCommentaryAuthors, commentaryFieldLabels, commentarySource } from '@/app/lib/commentaries';
import { readingTexts, sourceEditionTitle, textHref } from '@/app/lib/text-catalog';
import { readingRevision } from '@/app/lib/reading-assembler';
import { readingSources } from '@/app/lib/reading-layers';
import { WorkNavigation } from '@/components/work-navigation';

export const metadata: Metadata = {
  title: 'Sources and rights',
  description: 'Trace the texts, translations, and commentaries in OpenArtha to their bibliographic sources, licenses, and review records.',
  alternates: { canonical: '/sources' },
};

function GitaSources() {
  return <>
    <div className="source-list">
      {gitaSources.map((source, index) => <article key={source.id} className="source-entry">
        <span className="source-index">{String(index + 1).padStart(2, '0')}</span>
        <div>
          <h3>{source.title}</h3>
          <p className="source-contributor">{source.contributor}{source.year ? ` · ${source.year}` : ''}</p>
          <p>{source.role}</p>
          <dl><div><dt>Rights</dt><dd>{source.rights}</dd></div><div><dt>Source ID</dt><dd><code>{source.id}</code></dd></div></dl>
          <div className="source-links"><a href={source.url}>View source ↗</a>{source.transcriptionUrl && <a href={source.transcriptionUrl}>View transcription ↗</a>}</div>
        </div>
      </article>)}
      <article className="source-entry commentary-source-entry">
        <span className="source-index">{String(gitaSources.length + 1).padStart(2, '0')}</span>
        <div>
          <h3>{commentarySource.source.title}</h3>
          <p className="source-contributor">Pinned Git commit · <code>{commentarySource.source.commit.slice(0, 12)}</code></p>
          <p>The GitHub snapshot is the import source. Kaggle is recorded only as a same-lineage mirror, not as independent textual evidence.</p>
          <dl><div><dt>License</dt><dd>{commentarySource.source.license}</dd></div><div><dt>Scope</dt><dd>719 source units · {datasetCommentaryAuthors.length} authors · {datasetCommentaryAuthors.reduce((count, author) => count + author.publicFields.length, 0)} published fields</dd></div></dl>
          <div className="source-links"><a href={commentarySource.source.repository}>Open repository ↗</a><a href={`/data/${commentarySource.corpusVersion}/rights.json`}>Rights matrix</a><a href={`/data/${commentarySource.corpusVersion}/alignment-report.json`}>Alignment report</a></div>
        </div>
      </article>
    </div>
    <details className="work-details">
      <summary>Gita commentary authors and supplied fields</summary>
      <div className="source-author-table">{datasetCommentaryAuthors.map((author) => <article key={author.id}><div><strong>{author.displayName}</strong><span>{author.publicFields.map((field) => commentaryFieldLabels[field]).join(' · ')}</span></div><p>Full supplied text published · {author.rightsNote}</p></article>)}</div>
    </details>
  </>;
}

export default function SourcesPage() {
  return <main className="shell page-shell prose-page">
    <header className="page-header">
      <div className="eyebrow">Bibliography and rights</div>
      <h1>Follow every reading to its source.</h1>
      <p>Explore sources by text. Each edition, translation, commentary and reading aid keeps its own attribution, rights and review record.</p>
    </header>
    <WorkNavigation label="Sources by text" />
    {readingTexts.map((text) => {
      const revision = readingRevision(text.id);
      return <section className="work-section" id={text.id} key={text.id} aria-labelledby={`${text.id}-title`}>
        <div className="section-heading"><h2 id={`${text.id}-title`}>{text.title}</h2><a href={textHref(text)}>Read this text →</a></div>
        <p>{text.edition} · {text.scope}</p>
        <details>
          <summary>Source editions, attribution and rights</summary>
          {text.id === 'gita' ? <GitaSources /> : <div className="source-list">
            {revision?.source ? <article className="source-entry">
              <span className="source-index">↗</span>
              <div><h3>{sourceEditionTitle(text)} · Reference edition</h3>{text.credit ? <p>{text.credit}</p> : null}<p>{String(revision.source.rights)}</p>{text.projection ? <p>{text.projection}</p> : null}
                <div className="source-links"><a href={String(revision.source.url)}>Pinned source ↗</a><a href={String(revision.source.rightsUrl)}>Source rights ↗</a>{text.project ? <a href={text.project.url}>{text.project.title} ↗</a> : null}{text.id === 'quran' ? <a href="https://tanzil.net">Tanzil Project ↗</a> : null}</div>
              </div>
            </article> : null}
            {readingSources(text.id).map((source) => <article className="source-entry" key={source.id}>
              <span className="source-index">↗</span>
              <div><h3>{source.title}</h3><p className="source-contributor">{source.author}</p><p>{source.rights}</p><p>{source.review}</p><div className="source-links"><a href={source.url}>Source edition ↗</a><a href={source.rightsUrl}>Rights ↗</a></div></div>
            </article>)}
          </div>}
        </details>
      </section>;
    })}
    <section className="rights-section">
      <div><span className="eyebrow">Rights policy</span><h2>Rights stay attached to every layer.</h2></div>
      <div><p>Project code is MIT licensed. Original project metadata and research annotations are offered under CC BY 4.0. Source texts, translations, commentaries and reading aids retain their own terms. A license for one layer does not apply to the whole library.</p><a className="text-link" href="/data">Explore data and source rights →</a></div>
    </section>
  </main>;
}
