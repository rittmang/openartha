import type { Metadata } from 'next';
import manifest from '@/public/data/gita-1.0.0-rc.1/manifest.json';
import commentaryManifest from '@/public/data/gita-commentaries-0.2.1/manifest.json';
import translationManifest from '@/public/data/gita-edwin-arnold-1.0.0/manifest.json';
import { corpus } from '@/app/lib/corpus';
import { StatusPill } from '@/components/status-pill';
import { texts, readingTexts } from '@/app/lib/text-catalog';
export const metadata: Metadata = {
  title: 'Download OpenArtha data',
  description: 'Explore the multi-text reading API and download versioned Bhagavad Gita text and commentary data with manifests, source rights and checksums.',
  alternates: { canonical: '/data' },
};

const formatNotes: Record<string, string> = {
  'gita.xml': 'Canonical TEI P5 source representation',
  'gita.jsonl': 'One complete passage record per line',
  'gita.csv': 'Flat table for spreadsheets and analysis',
};

function commentaryFormatNote(name: string) {
  if (name.endsWith('.jsonl')) return 'Verse-aligned records, split by language';
  if (name.endsWith('.xml')) return 'Simplified TEI, split by language';
  if (name === 'rights.json') return 'Dataset licensing and author-field coverage';
  if (name === 'alignment-report.json') return 'Canonical alignment counts and exceptions';
  if (name.startsWith('LICENSE')) return 'GPL-3.0 license text';
  return 'Versioned corpus file';
}

function fileSize(bytes: number) {
  return bytes > 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${(bytes / 1024).toFixed(0)} KB`;
}

export default function DataPage() {
  return (
    <main className="shell page-shell data-page">
      <header className="page-header split-header">
        <div><div className="eyebrow">Open data</div><h1>Take the text further.</h1><p>Explore the reading API across the library, or download versioned, checksummed Gita exports.</p></div>
        <StatusPill>{corpus.corpusVersion}</StatusPill>
      </header>
      <section className="release-card commentary-release" aria-labelledby="multi-text-data-title"><div className="release-heading"><div><span>V3 · Reading API preview</span><h2 id="multi-text-data-title">The multi-text library</h2></div><span>{readingTexts.length} reading works · source-specific rights</span></div><div className="download-list">{texts.filter((text) => text.available).map((text) => <a key={text.id} href={`/api/v3/works/${text.id}`}><span className="file-type">API</span><span><strong>{text.title}</strong><small>{text.scope} · {text.edition}</small></span><span aria-hidden="true">↗</span></a>)}</div><div className="manifest-links"><a href="/api/v3/works">Works catalogue</a><a href="/api-spec/v3/openapi.json">OpenAPI specification</a><a href="/texts">Read in the library</a></div></section>
      <section className="release-card" aria-labelledby="release-title">
        <div className="release-heading"><div><span>Current release candidate</span><h2 id="release-title">{manifest.corpusVersion}</h2></div><span>{manifest.passages} passages · {manifest.chapters} chapters</span></div>
        <div className="download-list">
          {manifest.files.map((file) => (
            <a key={file.name} href={`/data/${manifest.corpusVersion}/${file.name}`} download>
              <span className="file-type">{file.name.split('.').at(-1)?.toUpperCase()}</span>
              <span><strong>{file.name}</strong><small>{formatNotes[file.name]} · {fileSize(file.bytes)}</small></span>
              <span aria-hidden="true">↓</span>
            </a>
          ))}
        </div>
        <div className="manifest-links">
          <a href={`/data/${manifest.corpusVersion}/manifest.json`}>Manifest.json</a>
          <a href={`/data/${manifest.corpusVersion}/checksums.sha256`}>SHA-256 checksums</a>
          <a href="/corpus-rights.json">Rights manifest</a>
        </div>
      </section>
      <section className="release-card commentary-release" aria-labelledby="commentary-release-title">
        <div className="release-heading"><div><span>Commentary research preview</span><h2 id="commentary-release-title">{commentaryManifest.corpusVersion}</h2></div><span>{commentaryManifest.commentaryRecords.toLocaleString()} records · {commentaryManifest.publicEditions} public witnesses</span></div>
        <div className="download-list">{commentaryManifest.files.map((file) => <a key={file.name} href={`/data/${commentaryManifest.corpusVersion}/${file.name}`} download><span className="file-type">{file.name.split('.').at(-1)?.toUpperCase()}</span><span><strong>{file.name}</strong><small>{commentaryFormatNote(file.name)} · {fileSize(file.bytes)}</small></span><span aria-hidden="true">↓</span></a>)}</div>
        <div className="manifest-links"><a href={`/data/${commentaryManifest.corpusVersion}/manifest.json`}>Manifest.json</a><a href={`/data/${commentaryManifest.corpusVersion}/checksums.sha256`}>SHA-256 checksums</a><a href="/api/v2/commentaries/authors">Author registry API</a></div>
      </section>
      <section className="release-card commentary-release" aria-labelledby="translation-release-title">
        <div className="release-heading"><div><span>Edwin Arnold · The Song Celestial</span><h2 id="translation-release-title">Verse-aligned English translation</h2></div><span>{translationManifest.canonicalPassages} records · {translationManifest.chapters} chapters</span></div>
        <div className="download-list">{translationManifest.files.map((file) => <a key={file.name} href={`/data/${translationManifest.corpusVersion}/${file.name}`} download><span className="file-type">{file.name.split('.').at(-1)?.toUpperCase()}</span><span><strong>{file.name}</strong><small>{file.name === 'translation.json' ? 'Verse alignments, original chapters, and all translator notes' : file.name === 'pg2388.txt' ? 'Unchanged Gutenberg source, credits, and full license' : file.name === 'verses.jsonl' ? 'One alignment record per canonical verse; omissions identified' : file.name === 'alignment-report.json' ? 'Exact source spans, shared renderings, omissions, and review provenance' : 'Source-specific rights and attribution'} · {fileSize(file.bytes)}</small></span><span aria-hidden="true">↓</span></a>)}</div>
        <div className="manifest-links"><a href={`/data/${translationManifest.corpusVersion}/manifest.json`}>Manifest.json</a><a href={`/data/${translationManifest.corpusVersion}/checksums.sha256`}>SHA-256 checksums</a><a href="/gita/commentaries/edwin-arnold">Read the translation</a></div>
      </section>
      <section className="data-notice">
        <div><span className="eyebrow">Release gate</span><h2>Structured does not mean verified.</h2></div>
        <div><p>{corpus.releaseBlocker}</p><p>The current files deliberately identify themselves as a research preview. Stable <code>gita-1.0.0</code> will be cut only when all 700 passages satisfy the review gate.</p><a className="text-link" href="/methodology">See how releases are checked →</a></div>
      </section>
      <section className="api-callout"><div><span className="eyebrow">Read-only API</span><h2>Build with OpenArtha.</h2></div><div><code>GET /api/v3/works</code><code>GET /api/v3/works/bible/versions</code><code>GET /api/v3/works/quran/versions</code><a href="/api/v3">View the multi-text API →</a><p>Existing Gita integrations remain available through V1 and V2.</p></div></section>
    </main>
  );
}
