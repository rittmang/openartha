import type { ReadingSource } from '@/app/lib/reading-layers';

export function ReadingSources({ sources, title }: { sources: ReadingSource[]; title: string }) {
  if (!sources.length) return null;
  return <aside className="reader-source companion-sources" aria-label="Reading editions and rights">
    <div className="eyebrow">Translations &amp; reading aids</div><h2>{title}</h2>
    {sources.map((source) => <details key={source.id}>
      <summary>{source.title}</summary><p>{source.author}</p><p>{source.rights}</p><p>{source.review}</p>
      {source.notices?.map((notice, i) => <pre key={i}>{notice}</pre>)}
      <div className="source-links"><a href={source.url}>Source edition ↗</a><a href={source.rightsUrl}>Rights ↗</a></div>
      <p className="checksum">Source SHA-256 <code>{source.sha256}</code></p>
    </details>)}
  </aside>;
}
