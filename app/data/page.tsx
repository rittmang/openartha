import type { Metadata } from 'next';
import manifest from '@/corpus/catalogs/downloads/gita-1.0.0-rc.1.json';
import commentaryManifest from '@/corpus/catalogs/downloads/gita-commentaries-0.2.1.json';
import translationManifest from '@/corpus/catalogs/downloads/gita-edwin-arnold-1.0.0.json';
import { corpus } from '@/app/lib/gita';
import { readingTexts, textHref } from '@/app/lib/text-catalog';
import { WorkNavigation } from '@/components/work-navigation';

export const metadata: Metadata = {
  title: 'Open data and APIs',
  description: 'Explore data access for each text, including versioned reading APIs, available download packages, source rights and checksums.',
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

const downloadGroups = [
  {
    manifest, title: 'Gita text · Research release candidate',
    scope: `${manifest.passages} passages · ${manifest.chapters} chapters`,
    note: (name: string) => formatNotes[name] || 'Versioned corpus file',
    links: [{ href: '/corpus-rights.json', label: 'Gita rights manifest' }],
  },
  {
    manifest: commentaryManifest, title: 'Gita translations and commentaries · Research preview',
    scope: `${commentaryManifest.commentaryRecords.toLocaleString()} records · ${commentaryManifest.publicEditions} public witnesses`,
    note: commentaryFormatNote,
    links: [{ href: '/api/v2/commentaries/authors', label: 'Gita author registry API' }],
  },
  {
    manifest: translationManifest, title: 'Gita · Edwin Arnold’s The Song Celestial',
    scope: `${translationManifest.canonicalPassages} records · ${translationManifest.chapters} chapters`,
    note: (name: string) => name === 'translation.json' ? 'Verse alignments, original chapters, and all translator notes' : name === 'pg2388.txt' ? 'Unchanged Gutenberg source, credits, and full license' : name === 'verses.jsonl' ? 'One alignment record per canonical verse; omissions identified' : name === 'alignment-report.json' ? 'Exact source spans, shared renderings, omissions, and review provenance' : 'Source-specific rights and attribution',
    links: [{ href: '/gita/commentaries/edwin-arnold', label: 'Read the translation' }],
  },
];

function GitaDownloads() {
  return <details>
    <summary>Versioned Gita download packages</summary>
    {downloadGroups.map((group) => <section className="release-card commentary-release" key={group.manifest.corpusVersion} aria-label={group.title}>
      <div className="release-heading"><div><span>{group.title}</span><h3>{group.manifest.corpusVersion}</h3></div><span>{group.scope}</span></div>
      <div className="download-list">{group.manifest.files.map((file) => <a key={file.name} href={`/data/${group.manifest.corpusVersion}/${file.name}`} download>
        <span className="file-type">{file.name.split('.').at(-1)?.toUpperCase()}</span>
        <span><strong>{file.name}</strong><small>{group.note(file.name)} · {fileSize(file.bytes)}</small></span><span aria-hidden="true">↓</span>
      </a>)}</div>
      <div className="manifest-links"><a href={`/data/${group.manifest.corpusVersion}.json`}>Manifest.json</a><a href={`/data/${group.manifest.corpusVersion}/checksums.sha256`}>SHA-256 checksums</a>{group.links.map((link) => <a href={link.href} key={link.href}>{link.label}</a>)}</div>
    </section>)}
    <div className="work-note"><h3>Gita release gate</h3><p>{corpus.releaseBlocker}</p><p>These Gita files identify themselves as a research preview. Stable <code>gita-1.0.0</code> requires all 700 passages to satisfy its review gate.</p><a className="text-link" href="/methodology#gita">Gita review and alignment →</a></div>
  </details>;
}

export default function DataPage() {
  return <main className="shell page-shell data-page">
    <header className="page-header">
      <div className="eyebrow">Open data</div><h1>Take the texts further.</h1>
      <p>Explore each text’s read-only API, sources and available download packages. Formats, coverage and reuse rights vary by edition.</p>
    </header>
    <WorkNavigation label="Data access by text" />
    {readingTexts.map((text) => <section className="work-section" id={text.id} key={text.id} aria-labelledby={`${text.id}-title`}>
      <div className="section-heading"><h2 id={`${text.id}-title`}>{text.title}</h2><a href={textHref(text)}>Read this text →</a></div>
      <p>{text.scope} · {text.edition}</p>
      <div className="source-links"><a href={`/api/v3/works/${text.id}`}>Work API →</a><a href={`/api/v3/works/${text.id}/versions`}>Versions →</a><a href={`/sources#${text.id}`}>Sources and reuse rights →</a></div>
      {text.id === 'gita' ? <GitaDownloads /> : <p>Available through the reading API. Standalone download packages are not currently listed for this text.</p>}
    </section>)}
    <section className="api-callout">
      <div><span className="eyebrow">Read-only API</span><h2>Build with OpenArtha.</h2></div>
      <div><code>GET /api/v3/works</code><a href="/api/v3">Discover works, editions and revisions →</a><div className="source-links"><a href="/api-spec/v3/openapi.json">OpenAPI specification</a><a href="/api-spec/v3/schema.json">Response schemas</a></div><p>V3 offers JSON and Markdown. Each source retains its own coverage and rights. Existing Gita integrations remain available through the V1 and V2 compatibility APIs.</p></div>
    </section>
  </main>;
}
