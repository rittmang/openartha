# Valmiki Ramayana and Ramcharitmanas fit

**Both fit the existing six-table reading core without a schema change.** An additional local import on 2026-11-14 checked the actual source text, citation spans, source order, and exact reconstruction. This supplements the earlier 118-dataset experiment; it does not change its saved artifacts or claim another independent audit.

## Valmiki Ramayana

The complete supplied [GRETIL TEI Rāmāyaṇa](https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_rAmAyaNa.xml) was imported: **18,761 verse groups and 38,043 addressed lines across seven kāṇḍas**. This is the selected critical-edition e-text; its count is not a claim about the traditional 24,000-verse text or all recensions. Raw SHA-256: `a569551e8a972935d540bc53e57effa919868367234ab3b5334d07a1e7f84901`.

- A verse reference is an edition-specific path such as `['1','1','1']` for kāṇḍa/sarga/śloka, independent of its source key `R_1.001.001`.
- Actual lines have separate exact text-span references, qualified by their parent group and source line order. Two original line IDs repeat even within their groups; retaining context and order prevents accidentally merging distinct lines. Groups with more than two lines do not require inventing another verse or discarding text.
- Original pāda markup, source IDs, and edition header survive in metadata and the original XML. There is no inferred cross-recension numbering equivalence.
- Translations and commentaries can use separate edition revisions and one-or-many relations to those references, as already verified with the Gita. No new Ramayana translation/commentary edition was imported in this follow-up.

The source declares CC BY-NC-SA 4.0. This import remains local research material.

## Ramcharitmanas

All **1,074 supplied blocks across seven kāṇḍa JSON files** from [WirelessAlien/Ramcharitmanas](https://github.com/WirelessAlien/Ramcharitmanas/tree/a8734282b3f95648032a53447f08ad77acb2ecd4) were imported at that pinned revision. This source credits IIT Kanpur and contains Devanagari source text without translations/commentaries.

The text is an ordered stream, not a single series of identically numbered verses. Actual headings distinguish chaupai, combined doha/soratha, chhand, and shloka blocks. Those labels remain metadata plus independently addressable spans; a source chaupai line can be addressed by its local ordinal without presenting that ordinal as a canonical verse number. The mixed Awadhi/Sanskrit dataset is marked multilingual rather than assigning every span a guessed language.

Lettered printed labels **`3(क)` and `3(ख)`** in Bālakāṇḍa resolve to two exact, nonoverlapping spans inside the same source block. Their bodies are not duplicated or collapsed. The source's combined `दोहा/सोरठा` label stays combined: this importer does not infer which meter a source failed to distinguish.

Source limitations matter:

- Its numeric `verse-number` values repeat: for example, the first and tenth Bālakāṇḍa records both have `1.1`. There are 106 repeated numeric IDs across the supplied files. Those values are preserved as original metadata, while actual source-order keys keep every block distinct. They must not become canonical text identity.
- The supplied Bālakāṇḍa begins with the guru-vandana chaupais and lacks the preceding opening invocations. Some blocks lack structural headings. The trial imports **every supplied record**, not an independently certified complete Ramcharitmanas edition.
- The repository declares Unlicense for its software/data and credits IIT Kanpur. Underlying text provenance and publication rights were not independently cleared. Keep this as a local research fixture until an authoritative edition is selected.

Missing source text or ambiguous source classification does not require another storage model. A fuller edition can preserve opening invocations as ordered units, use distinct metrical labels where supported, and declare its own numbered/unnumbered citation policy. Alternate editions and numbering systems remain separate revisions and reference systems, with explicit mappings only where justified.

## Verification

The combined follow-up database contains **19,835 units, eight edition datasets, 69,918 distinct references, and 69,918 realization rows** across the two works. All eight datasets round-trip completely through the unchanged model. Every imported reference resolves to its expected ordered source slice; navigation/order and source-substring checks pass. All seven Ramcharitmanas JSON arrays reconstruct exactly as parsed, including original repeated numeric values and CRLF body strings. Original raw bytes and all ten source/evidence file checksums are retained separately.

Reproduce using the repository-pinned Node runtime and Python 3:

```sh
# First run may acquire the ten byte-pinned public source/evidence files.
pnpm exec node scripts/corpus-lab/verify-ramayana.mjs --acquire

# Subsequent verification is offline and fails on changed/missing source bytes.
pnpm exec node scripts/corpus-lab/verify-ramayana.mjs
```

Tracked [source lock](../../scripts/corpus-lab/ramayana-sources.lock.json) and [machine-readable results](ramayana-results.json) specify exact scope and counts. Sources and the additional SQLite database stay under ignored `work/corpus-model/`. No app, original corpus experiment, live database, push, deployment, or billing was changed. Generic section reading and edition-aware public citation grammar remain production reader features already identified in the main plan; arbitrary string paths alone do not implement them.
