# Layered reading pages — local verification


Scope update (2026-11-15): standalone Hebrew Bible/Ruth and Aṣṭāvakragītā, their stored data and exclusive sources have been removed. Bible’s Ruth remains. Earlier counts below describe the historical verification; current deletion evidence is in [the removal milestone](../plans/remove-research-texts.md). Removed-source documentation and reproduction commands no longer apply.

Date: 2026-11-15. Status: local implementation verified; awaiting user local review before any push or deployment.

Each available non-Gita religious passage now uses the existing Gita detail styles and reading sequence: original script, Roman reading aid, English translation, then attributed translations and translator/source notes. Chapter cards link directly to individual passages and show English previews. Quran, Ruth and Aṣṭāvakragītā search includes companion English and Roman text. Bible continues to search complete WEB verse bodies and attached notes.

## Chapter presentation follow-up

Chapter and surah pages now also use the Gita’s centered header, two-column bordered verse grid, compact original/Roman/English typography and chapter navigation. The shared grid collapses to one column below 640 px. Verse cards link to the full detail page; per-record evidence widgets remain accessible there and in source-order browsing. Chapter footers retain source and companion attribution, review labels, rights and notices. Quran basmalas appear separately above the grid and never count as numbered ayah cards. Long chapters retain bounded pagination and a whole-chapter verse count with combined-reference aliases deduplicated.

The follow-up extended and reran the original independent verifier without a browser: **237,327 assertions across 77 loopback requests**, including 838 chapter cards, 2,399 exact card representations and all 47 unchanged Gita chapter-1 cards. It covers Bible Hebrew, Greek, Aramaic and missing originals, joined-verse aliases, full pagination for Quran 2, Psalm 119 and Aṣṭāvakragītā 18, source notices and adjacent chapters. Existing detail, search and source-record checks also passed. All 72 tests, TypeScript, ESLint and the production build passed again. No corpus import or database mutation was needed for this presentation follow-up.

Current receipt: [chapter presentation verification](../../research/corpus-model/layered-chapter-pages.json). The earlier independent verse-detail milestone receipt remains below for provenance. Review chapter examples at `http://localhost:5175/bible/GEN/1`, `http://localhost:5175/quran/2`, `http://localhost:5175/hebrew-bible/Ruth/1` and `http://localhost:5175/ashtavakragita/1`.

## Coverage and source limits

| Work | Original / Roman / English | Interpretations and limits |
| --- | --- | --- |
| Bhagavad Gita | Existing 700-passage corpus retained | Existing translations, commentaries and source data retained. |
| Bible | WEB remains the primary English for the complete supplied 84-book edition; 31,061 Hebrew/Aramaic/Greek originals and Roman pairs | 31,100 KJV comparison readings. Of 37,654 source references, 6,593 lack an aligned original; 23 unsafe boundary mappings are expressly withheld. Gaps are displayed. |
| Qur’an | Exact existing Tanzil Arabic plus Roman aid and Noor English for all 6,236 numbered ayahs | Rowwad English plus 1,613 Noor and 2,216 Rowwad note-bearing blocks. The blocks can contain multiple notes; these are translator notes, not independent tafsir. All 112 unnumbered opening basmalas retain their original source position. |
| Hebrew Ruth | All 85 exact existing Hebrew bodies, Roman aid, WEB English | All 85 KJV comparisons. Source annotations retained, including the empty qere record at Ruth 3:12 via its original source link. |
| Aṣṭāvakragītā | All 298 canonical readings: derived Devanagari, exact supplied IAST, Baijnath 1904 English | Historical English OCR has selective scan repairs but still needs complete transcription and expert review. Displaced paragraph 17:6 carries an explicit alignment notice. No commentary was invented. |

Roman aids retain their source/derivation and pending-review labels. They are not certified pronunciation or recitation guides. The Bible witnesses are named editions, not claims about WEB’s exact underlying manuscript. Hebrew and Aramaic retain RTL, Greek retains its source characters, and English/Latin-script aids use LTR. Missing-source sections explain gaps instead of inventing text.

QuranEnc attribution, XML versions, transcript metadata and republication terms are retained. OSHB/WLC, SBLGNT, KJV, SARIT and historical scan rights are recorded independently. KJV distributor licensing and jurisdiction-specific Crown-rights caveats remain visible. No noncommercial Byzantine material is included. Ramayana, Ramcharitmanas and Diamond Sutra retain their existing publication-review pages; Iliad and Aeneid remain absent from the website.

Source details and reproduction instructions:

- [Bible and Ruth](https://github.com/rittmang/openartha/blob/db6e4ee0caa3ca2476e74a29ff45207671b04bec/scripts/reading-layers/bible.md), including the pinned 104-input lock and withheld mappings.
- [Qur’an](https://github.com/rittmang/openartha/blob/db6e4ee0caa3ca2476e74a29ff45207671b04bec/corpus/reading-layers/quran.md), including publisher identity, terms, source versions and all-ayah verification.

## Storage and preservation

Manifest: `reading-layers-30a54d4a76ed0c664611ef77`.

The same six-table PostgreSQL model stores 17 additive companion revisions, 116,993 units and 116,993 reference relations. Full companion artifacts are offline preparation inputs; only the approximately 40 KB source/coverage manifest is bundled by the application. Existing immutable V3 releases are unchanged; the website selects companions explicitly from its manifest.

`import-local.py` has no remote mode. It uses the disposable loopback fixture, checks the cluster path, live cluster marker and server `data_directory`, verifies package hashes, and stages the additive import in a transaction. Conflicting IDs must match every imported field. Before committing it fingerprints previous corpus rows, schema/access metadata and an unrelated sentinel. An identical repeat passed. One initial fingerprint query timed out and rolled back before import; indexed staging and a relation anti-join resolved it.

No remote PostgreSQL, Unspammed data, old D1, billing, production binding, push or deployment was changed. Gita HTTP continuity checks used local emulated D1 only.

## Verification

- **72 project tests passed**, including representation selection, source/revision binding, corrupted content rejection, verse grouping, navigation and existing V3 behavior.
- **TypeScript, ESLint and production build passed.** Client assets contain no database URL or server-only binding identifier.
- **Independent audit: 231,277 assertions, 67 loopback HTTP requests.** Checked 30 detail pages, 73 exact original/Roman/English representations, 55 attributed interpretations, source notes, 466 chapter readings, 89 deduplicated English search results, 12 raw source records, Gita 1:1 continuity, source notices, reading order, RTL, previous/next links, numbering shifts, combined-verse aliases, explicit gaps and epic route 404s.
- **All companion references** checked against the frozen reference catalogue; artifact hashes and every frozen corpus text checksum verified. Bible generation checks all 104 pinned inputs, 7,939 Greek source bodies against separate publisher exports and 31,061 original/Roman pairs. Quran generation checks all 22,537 added strings, surah counts and basmala boundaries. Aṣṭāvakragītā independently checks all 298 script roundtrips, frozen IAST bodies and historical English transcription entries, plus 37 scan and 37 OCR pins. Curated OCR transcription reproduces exactly from the extractor.
- **Local import and same-package repeat passed**, comparing every imported field and retaining prior corpus/schema/unrelated data.

Machine checks verify preservation, derivation, reference alignment evidence and HTTP behavior. They do not certify scholarly translation accuracy, Roman pronunciation, complete English OCR accuracy, browser rendering or client interaction. No browser was used.

Receipts:

- [Independent reading-page audit](../../research/corpus-model/layered-reader-pages.json).
- [Local import and preservation](../../research/corpus-model/reading-layers-local-import.json).
- [Bible source verification](../../research/corpus-model/bible-reading-layers.json).

## Reproduce and review

With the existing frozen source caches and disposable PostgreSQL fixture present:

```sh
python3 scripts/reading-layers/bible.py generate
python3 scripts/reading-layers/quran.py --check
python3 scripts/reading-layers/prepare.py
python3 scripts/reading-layers/import-local.py
pnpm test
pnpm exec tsc --noEmit
pnpm lint
pnpm build
```

Configure the preview's server-only database binding with the disposable fixture's read-only loopback URL; then start `pnpm preview --port 5175` and run `python3 scripts/reading-layers/verify-pages.py`. No credentials belong in tracked files or client assets. The local importer deliberately rejects remote targets; it is not a production deployment command.

Local review examples: `http://localhost:5175/bible/GEN/1/1`, `http://localhost:5175/bible/JHN/1/1`, `http://localhost:5175/quran/2/255`, `http://localhost:5175/hebrew-bible/Ruth/1/1`, `http://localhost:5175/ashtavakragita/1/1` and the existing `http://localhost:5175/gita/1/1`.

The project's `AGENTS.md` requires local user review and confirmation before a user-facing push or deployment. A production rollout also needs a separately prepared additive database import for this manifest; deploying the UI without those companion revisions would leave the new readings unavailable.
