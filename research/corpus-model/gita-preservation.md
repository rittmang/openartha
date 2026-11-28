# Existing Gita preservation experiment

The local adapter in `scripts/corpus-lab/import-gita.mjs` imports the existing Gita without changing the application, checked-in corpus, public releases, or migrations. Offline import never invokes Wrangler, connects to remote D1, fetches a source, or changes billing. It uses either the existing `43dfc8db815d01e15a347ea294b089334cf2aa17` source cache or an explicitly acquired private copy; absence or failed pin validation stops offline import.

## Interfaces and reproduction

```js
import { acquireGitaSources, importGitaSources, verifyGitaRoundTrip } from './scripts/corpus-lab/import-gita.mjs';
// Explicit acquisition on a clean machine, before offline import:
await acquireGitaSources();
const imported = await importGitaSources();
// Persist with the candidate model, retrieve its actual datasets, then:
const report = await verifyGitaRoundTrip(retrievedDatasets);
```

Running `node scripts/corpus-lab/import-gita.mjs` performs an offline import and a preliminary in-memory reconstruction. The integrated corpus-lab runner must supply actual saved/retrieved datasets for the storage proof. The verifier does not silently reimport missing text: it follows explicit pointers into the supplied datasets, reads independent existing inputs for comparison, and fails on missing or changed records, order, metadata, checksums, or source assets.

`acquireGitaSources()` fetches the exact Git commit into `work/corpus-model/sources/gita/vedicscriptures-bhagavad-gita`, validates all 719 file hashes against the pinned aggregate `5e6beaafde250e47dafa3548c7cee916d4e6739f17566e96a6c8722d4afc871d`, and checks license SHA-256 `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986`. It preserves the existing cache and refuses to overwrite an invalid acquired directory. Validation checks exact bytes, so an unchanged Git HEAD with dirty source files cannot pass.

The explicit network fetch was exercised successfully. A complete forced acquired-source import (`importGitaSources({ sourceDirectory: 'work/corpus-model/sources/gita/vedicscriptures-bhagavad-gita' })`) then reconstructed all 756 documents and 16 SQL tables. Default import prefers the existing valid cache and falls back to the private acquisition. Reconstruction identities include local input paths; byte-level dataset/release determinism therefore assumes the same input-path layout. The edition identifiers and imported textual content remain identical between the two source locations.

Generated source snapshots, the isolated migration database, input inventories, and detailed reports live under ignored `work/corpus-model/gita/`. The database is built by Python's standard-library SQLite from all 46 checked-in SQL migrations. This preserves facts missing from the public JSONL; public downloads alone are insufficient migration input.

## Inventory

The complete import currently contains **110 datasets and 79,676 records**. Dataset role metadata distinguishes reading editions from raw witnesses, historical releases, derived search projections, and migration evidence.

| Imported category | Datasets | Records |
| --- | ---: | ---: |
| Current Sanskrit, IAST, Telang, Vedic commentary/translation fields, Arnold | 33 | 23,637 |
| Sanskrit/IAST recensional variant representations | 1 | 2 |
| Exact upstream source Sanskrit/IAST and 29 supplied fields | 31 | 22,251 |
| Arnold complete raw source, chapters, headings, notes, paratext | 1 | 114 |
| Historical commentary releases 0.1.0 and 0.2.0 | 42 | 29,400 |
| Existing search projections | 1 | 3,500 |
| Source-document and SQL reconstruction maps | 1 | 772 |

The source inventory contains **823 exact byte snapshots**, including every checked-in `corpus/` and `public/data/` file, all SQL migrations, the 719 pinned upstream source JSON files, and their GPL license. Content-addressed snapshots retain duplicate source paths without duplicating identical asset bytes. The independent reconstruction covers **756 JSON/JSONL documents and all 16 logical SQL tables**. XML/CSV and the other source artifacts also receive exact byte-retention and checksum checks.

## What is preserved and exposed

- All 700 canonical passages retain three independent queryable representations: Sanskrit, IAST, and Telang English. Passage identities, speaker, translation alignment confidence, provenance, variants, checksums, release eligibility, and the complete original review objects remain metadata.
- All 22 Vedic authors and 29 public edition fields survive, with **20,300 canonical alignments and 515 paratext records**. The 486 chapter colophons and 29 alternate chapter-13 openings retain source order and source numbering. Prabhupada's shared source unit for 1.36–1.37, shifted later source numbering, and chapter-13 shift remain explicit.
- Raw source text and normalized display text are separate records. The adapter checks raw and display checksums independently, retains the raw source locator, and preserves the exact original SQL chunk boundaries. NFC/space cleanup in the existing project is not repeated or silently applied to imported strings.
- Arnold retains all 700 canonical records, including **16 explicit omissions** and **21 records with grouped targets**. The model keeps all members of each source group instead of treating repeated display text as an accidental duplicate. The 18 source chapter texts, 36 headings/titles, 37 translator notes, 22 paratext items, and complete raw Gutenberg source remain queryable text. Source character spans, source line spans, raw/display checksums, alignment fingerprints, review evidence, and all first/second-review distinctions remain intact.
- Stable `gita-standard` references use string paths such as `['13', '1']`. Raw upstream coordinates belong to the independent `gita-vedic-source` system, so its 13.1 prelude does not replace canonical 13.1. Unnumbered paratext need not invent a canonical verse. Translations/commentaries carry explicit target relations; shared readings preserve every target.
- The historical 0.1.0 and 0.2.0 public records remain separate immutable datasets. Their review labels and content are not rewritten to match 0.2.1.
- Sources, rights, licenses, source commits, release metadata, review status, and confidence values are preserved as data. The source's legacy `firstHumanReview` field is retained exactly even where `reviewerModel` names a model. Preservation does not certify that a human performed that review or promote deterministic validation to independent review.

## Reconstruction proof

Each source JSON/JSONL document has a metadata-only reconstruction template. Text-body leaves become explicit `$gitaText` pointers to ordinary dataset records. Optional UTF-16 slice offsets reconstruct individual SQL chunks from a complete display record. No commentary or translation body is hidden in a metadata template. Empty catalog records explicitly declare `allowEmpty` and their reconstruction role.

The verifier retrieves those referenced text bodies from the candidate storage output and reconstructs the original parsed documents and logical database rows. It compares documents/rows directly with the independent originals, while byte snapshots separately prove exact original-file retention. Parsed JSON reconstruction does not claim to reproduce original whitespace/key formatting; the exact bytes remain in the immutable asset snapshot. SQL FTS shadow tables and SQLite internal bookkeeping are implementation artifacts; both logical FTS tables are reconstructed, including all their original text and metadata fields.

Per-dataset ordered-record digests cover text, references, targets, and every per-record metadata field. These detect dropped records, changed order, lost source locators, flattened review distinctions, lost group targets, and alterations to source chunk lengths even if another identical text body could still satisfy a reconstruction pointer. Existing public release checksum files, canonical passage checksums, raw witness checksums, display checksums, and Arnold's pinned source checksum are independently validated during import.

| Logical SQLite table | Rows retained |
| --- | ---: |
| `works`, `corpus_versions`, `editions` | 1 each |
| `passages` | 700 |
| `text_representations` | 2,100 |
| `sources` | 3 |
| `passage_sources` | 1,400 |
| `variants` | 1 |
| `reviews` | 0 |
| `passages_fts` | 700 |
| `commentary_sources` | 2 |
| `commentary_authors` | 23 |
| `commentary_editions` | 30 |
| `commentary_units` | 21,537 |
| `commentary_unit_chunks` | 21,675 |
| `commentary_fts` | 21,121 |

The empty SQL `reviews` table is material: review evidence exists in the canonical/Arnold JSON, not in SQL review rows. Migrating the SQL tables alone would lose that evidence.

`node scripts/corpus-lab/check-gita-preservation.mjs` also passed eight negative checks: changed Unicode text, a changed reference coordinate, a dropped passage, changed order, a flattened shared-target group, a promoted review state, a lost chunk boundary, and a changed source hash were all rejected. Both JavaScript files passed ESLint under Node 22.22.0.

## Boundaries

This is a comprehensive preservation/import adapter and migration proof. It is not a production migration, publication approval, expert textual verification, or a proof of optimality among every conceivable storage model. The catalog templates are migration evidence, not required permanent reading-schema concepts. XML/CSV are retained exactly; this adapter does not claim generic TEI apparatus or XML annotation support merely because an XML file is archived. Current Gita data fits the common ordered text/reference/target interface, but other traditions' actual imports and independent structural challenge are separate acceptance gates.
