import type { Metadata } from 'next';
import { readingTexts } from '@/app/lib/text-catalog';
import { WorkNavigation } from '@/components/work-navigation';

export const metadata: Metadata = {
  title: 'How OpenArtha checks each text',
  description: 'See how OpenArtha structures, aligns, validates, versions, and reviews primary texts while keeping uncertainty visible.',
  alternates: { canonical: '/methodology' },
};

const steps = [
  ['01', 'Identify the edition and its scope', 'Record the source edition, language, coverage and reference system. Books, chapters, surahs, verses and lines keep their own structure; alternate numbering and incomplete coverage stay explicit.'],
  ['02', 'Keep each reading tied to its source', 'Original-language witnesses, Roman reading aids, translations and commentaries remain separate. One edition is not silently substituted for another, and a reading aid is not presented as an original text.'],
  ['03', 'Check structure and source fidelity', 'Validate references, source order, exact text and SHA-256 checksums against pinned inputs. Checks follow each source’s declared coverage rather than assuming a single book’s verse count or script.'],
  ['04', 'Disclose alignment and review limits', 'Identify automated mappings, model-assisted judgments and human review separately. Structural checks do not establish linguistic or theological correctness. Approval requirements and unresolved issues remain specific to each edition.'],
  ['05', 'Publish corrections as new versions', 'Released artifacts are immutable. Reviewed corrections create a new version with source evidence and checksums; prior versions retain their identity.'],
  ['06', 'Preserve context and differences', 'Keep headings, notes, opening material and other paratext distinct from numbered readings. Combined references, variant witnesses, omissions and unavailable readings retain explicit explanations.'],
  ['07', 'Carry each source’s rights forward', 'Keep attribution, license notices, source versions and required original bytes with the relevant edition or reading aid. Permission for one source does not authorize publishing another.'],
];

const limitations: Record<string, { title: string; body: string }[]> = {
  gita: [
    { title: 'Edition and reference alignment', body: 'The research edition uses 18 chapters and 700 numbered verses. Chapter 13 has 34 numbered verses; its alternate opening question and chapter colophons remain separate paratext. The 719-unit commentary snapshot maps to that declared edition, with source numbering exceptions retained.' },
    { title: 'Translation and review', body: 'Telang’s chapter-level English transcription has a provisional machine-assisted verse alignment. Arnold’s poetry retains exact source spans, shared verse ranges, omissions and translator notes. Model-review records do not complete the two independent human reviews required for the stable Gita release.' },
    { title: 'Source-specific rights', body: 'The supplied VedicScriptures commentary fields retain the pinned snapshot’s GPL-3.0 terms. Arnold’s separate Project Gutenberg source retains its public-domain status in the USA and full Gutenberg license.' },
  ],
  bible: [
    { title: 'Edition and reference alignment', body: 'The 84-book WEB reference catalogue remains distinct from the displayed KJV translation. KJV is preferred where imported; WEB fallback and translation comparisons are labelled. Christian traditions differ in canons and numbering.' },
    { title: 'Witnesses and review', body: 'Hebrew, Aramaic, Greek and Latin witnesses retain their own identities and mapped reference ranges. They are not asserted to be the exact source underlying KJV. Uncertain matches remain withheld; source checks and machine alignment do not replace human linguistic review.' },
    { title: 'Source-specific rights', body: 'Translations, original-language witnesses, Roman aids and historical commentary retain separate rights. Public-domain, GPL, attribution and share-alike conditions differ across these layers; consult the source record before reuse.' },
  ],
  quran: [
    { title: 'Edition and reference alignment', body: 'The Tanzil Arabic edition preserves 6,236 numbered ayahs and 112 separate, unnumbered opening basmalas. English translations, translator notes and tafsir remain attributed interpretations beside the Arabic.' },
    { title: 'Reading aids and review', body: 'The Roman aid is machine-generated and has not been reviewed by a qualified reader. Source numbering and grouped commentary boundaries have been checked; those checks do not constitute a new theological review of the published translations or tafsir.' },
    { title: 'Source-specific rights', body: 'The Tanzil notice and verbatim-text conditions remain attached to the Arabic. QuranEnc translations retain publisher attribution, versions, update links and notes. The Roman aid and tafsir retain their own separate terms.' },
  ],
};

export default function MethodologyPage() {
  return <main className="shell page-shell prose-page">
    <header className="page-header">
      <div className="eyebrow">How OpenArtha earns trust</div>
      <h1>Meaning is stronger when the evidence stays visible.</h1>
      <p>The same source-aware process applies across the library. Each edition states what was checked, how readings were aligned, and what remains uncertain.</p>
    </header>
    <section className="method-steps" aria-label="Shared corpus method">
      {steps.map(([number, title, body]) => <article key={number}><span>{number}</span><h2>{title}</h2><p>{body}</p></article>)}
    </section>
    <h2 className="work-section">Edition-specific coverage and limitations</h2>
    <WorkNavigation label="Coverage and limitations by text" />
    {readingTexts.map((text) => <section className="work-section" id={text.id} key={text.id} aria-labelledby={`${text.id}-title`}>
      <div className="section-heading"><h2 id={`${text.id}-title`}>{text.title}</h2><a href={`/sources#${text.id}`}>Sources and rights →</a></div>
      <details>
        <summary>Coverage, alignment and review</summary>
        {(limitations[text.id] || [{ title: 'Source review', body: text.note || 'Consult this edition’s source and review records for its declared coverage and limitations.' }]).map((note) => <div className="work-note" key={note.title}><h3>{note.title}</h3><p>{note.body}</p></div>)}
        {text.id === 'gita' ? <a className="text-link" href="/data/gita-commentaries-0.2.1/alignment-report.json">Gita commentary alignment report →</a> : null}
      </details>
    </section>)}
    <section className="correction-policy">
      <h2>What a useful correction includes</h2>
      <p>Include the work, edition or revision, reference, representation, proposed reading, source and exact locator. Corrections go through repository review before a new publication; there is no public editing interface.</p>
      <div><a className="button button-secondary" href="/sources">View the sources</a><a className="button button-primary" href="/data">Explore the data</a></div>
    </section>
  </main>;
}
