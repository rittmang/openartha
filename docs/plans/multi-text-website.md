# Multi-text website

Current disposition — November 28, 2026: The Gita/Bible/Quran website is deployed. Later removal and B2 publication milestones supersede the original availability list and request-time delivery below. See [current architecture](../architecture.md) and [the cleanup deployment](repository-cleanup.md#publication).

Historical implementation/import record. Current production architecture and setup are maintained only in [the architecture guide](../architecture.md). Bundled Gita bodies and request-time D1 reading are retired by the Backblaze publication migration; retain historical source and rollback evidence.


Current scope update (2026-11-15): standalone `hebrew-bible` / Ruth and `ashtavakragita` were explicitly removed, including stored data and exclusive sources. Bible’s Ruth and its shared Hebrew witness remain. See [removal milestone](remove-research-texts.md), which supersedes the historical preservation and publication scope below.

## Scope and decisions

Give each religious text an independent landing page, aligned with the existing Gita design. Keep the Gita reader, translations and commentaries intact. Add a shared library at `/texts` and dedicated public readers at `/bible`, `/quran`, `/hebrew-bible` and `/ashtavakragita`.

Use the existing public V3 release and read-only PostgreSQL adapter for reading. Derive a compact section navigation index from the verified frozen corpus. Bible navigation follows books and chapters; other texts follow their supplied chapter, surah, or book structure. Preserve exact source text and attribution, including the full Tanzil notice on text-bearing pages.

Website reading scope remains explicit: WEB Bible; Tanzil Qur’an; Hebrew Bible Ruth only; complete supplied Aṣṭāvakragītā; existing Gita. Diamond Sutra, Valmiki Ramayana and Ramcharitmanas get availability pages while their existing publication restrictions remain in effect. The Iliad and Aeneid remain stored structural fixtures in the immutable API release, excluded from the website following user review.

No D1 changes, database writes, Unspammed changes, production cutover, push or deployment. Browser verification is prohibited by AGENTS.md. User local review is required before push/deploy.

## Work

- [x] Inspect existing reader, V3 contract and source coverage.
- [x] Generate compact, reproducible navigation from the verified corpus.
- [x] Implement dedicated landing/section/passage pages, search and source attribution.
- [x] Update home, shared navigation, Sources, Open Data and sitemap.
- [x] Check actual server-rendered HTML, navigation, errors and source notices over local HTTP; run types/lint/build and relevant tests.
- [x] Record verification and leave a local review handoff.

## Initial verification (historical; see correction below)

Completed 2026-11-14 local time (2026-11-15 UTC). TypeScript, lint, production build, all 67 tests and reproducible navigation generation pass. Independent non-browser verification passed 16,543 assertions across 232 HTTP requests, including 2,939 exact Unicode text comparisons and all 1,531 section links. Fully reconstructed Qur’an surah 2 (including its stored unnumbered basmala), Iliad Book 1 and Aeneid Book 1 through pagination. Source-order records, split Sanskrit verses, search, RTL attributes, complete Tanzil notice, bibliographic credits, invalid input, publication restrictions and Gita root/chapter continuity pass.

Independent review found and resolved repeated-query handling, surah-opening basmala omission and missing displayed bibliographic credits. Only fixed, parameterized SELECT queries were added; public release and database structure are unchanged. No browser, remote database access or D1 query was used for this website milestone. Generated client JavaScript contains no PostgreSQL URL or database binding name.

Evidence: [website report](../reports/multi-text-website.md), [independent HTTP receipt](../../research/corpus-model/reader-pages.json), [verification script](../../scripts/corpus/verify-reader-pages.py). Earlier corpus/API receipts remain historical and are not represented as website verification.

## Initial completion (historical)

Local implementation complete. Review at `http://localhost:5175/texts` with the disposable local PostgreSQL reader. Browser layout/hydration and production availability were not tested; browser testing is reserved by project instructions. No push, deployment, production secret change or database write has been performed. User local review and confirmation remain required before push/deploy under AGENTS.md; a deployment also needs the production V3 PostgreSQL binding configured.

## User-review correction: complete verses and religious-text scope

User review found that Genesis 1:1 appeared as two entries. The first audit verified exact source fragments but failed to assert one complete displayed reading per reference. Reference grouping and pagination now use complete readings so a verse cannot be split between cards or pages; source records and notes remain intact. Bible search also joins fragments before matching and searches attached notes. Combined printed verse labels appear once in chapter lists; exact numeric alias URLs explain the source grouping.

The Iliad and Aeneid were structural verification fixtures, not requested religious texts. Removed them from website pages/discovery and updated counts. Stored imports and immutable API releases are preserved; no database deletions or D1 changes. The website scope is five reading works plus three publication-review pages. Historical verification above describes the initial implementation.

- [x] Reproduce Genesis 1:1 fragmentation and inspect inline-note/source relationships.
- [x] Group complete reference bodies and attach notes; preserve exact source whitespace, fragments and checksums.
- [x] Paginate references and search complete Bible verses/notes; handle combined printed labels and numeric aliases.
- [x] Exclude classical fixtures from website routes, discovery and counts.
- [x] Run type checks, lint, build and all 69 tests.
- [x] Run corrected broad HTTP audit: 9,013 assertions, 184 requests, 981 exact Unicode bodies and all 1,529 website section links passed. Historical receipt preserved.
- [x] Finish independent full Bible source/semantic and rendered-page verification; record receipt and final local handoff. All 37,654 source verse bodies and 2,872 notes matched storage; 210,267 assertions passed, including 86 HTTP requests, 1,374 displayed complete verses and 30 full chapter reconstructions.

Correction complete locally. Current receipts are [complete-verses.json](../../research/corpus-model/complete-verses.json) and [reader-pages-corrected.json](../../research/corpus-model/reader-pages-corrected.json), with source/implementation hashes. Review `/bible/GEN/1` and `/texts` at `http://localhost:5175`. No browser checks, remote access, D1 use, database writes, push or deployment occurred. User local review and confirmation are still required before push/deploy, as specified by AGENTS.md; all authorized local work is complete.
