# Multi-text website

Current disposition — November 28, 2026: The Gita/Bible/Quran website is deployed. Later removal and B2 publication milestones supersede the original availability list and request-time delivery below. See [current architecture](../architecture.md) and [the cleanup deployment](repository-cleanup.md#publication).

## Library neutrality follow-up — November 28, 2026

Status: complete, merged in PR #4 and deployed to Cloudflare. The user requested removing book-specific promotion from the homepage and auditing equivalent shared surfaces.

- [x] Audit `/`, `/texts`, `/commentaries`, `/sources`, `/data`, `/methodology`, global navigation, metadata, 404 recovery, discovery copy and publication dispatch.
- [x] Remove featured readings and work-specific summary defaults; give available texts consistent access to interpretations, sources and data.
- [x] Keep source-specific rights, coverage, review limitations and download availability clearly scoped to their work. Do not invent uniform coverage, licenses or exports.
- [x] Validate actual server-rendered shared pages and publication route selection without a browser, database mutation or deployed-site requests; run appropriate checks.
- [x] Record findings and local review state before any push or deployment.

Shared entry points must describe the library rather than treating a single book as the default corpus. Dedicated work/author/reference pages and immutable V1/V2 APIs retain their accurate scope. Future works should join shared navigation and per-work sections through the existing text catalogue. Source bodies, publication pins, approval state and required rights notices are preserved.

Findings and fixes:

| Surface | Corrected behavior |
| --- | --- |
| Homepage | Removed the featured Gita reading and its fetch/styles, replaced the Gita-only statistic, used a library-wide introduction, and linked comparison to the shared interpretations hub. Review status is explicitly source-specific. |
| Global navigation and 404 | Interpretations leads to `/commentaries`; missing-page recovery leads to `/texts`. Neither selects a default work. |
| Interpretations | `/commentaries` covers every available reading text with consistent sections. The original Gita author registry remains byte-identical at `/gita/commentaries`; author/reference compatibility URLs retain their canonical scope. |
| Sources | Replaced unlabelled Gita-first bibliography/commentary sections and “More reading editions” with one consistently structured section per available text. All source links, rights and review descriptions remain available in expandable details. |
| Data | Removed the global Gita release badge and unscoped review gate. Each text has matching API/version/rights links. Existing Gita download packages and their release gate remain labelled within Gita; no Bible/Quran archives are fabricated. |
| Methodology | Replaced a Gita-specific default method with a shared edition/source/validation/versioning process, followed by equally structured coverage, alignment, rights and review limitations for each text. |
| Discovery and standards | Generalized default/library metadata; updated `llms.txt`, README and contributor/product guidance. Marked old Gita-first copy recommendations as historical. Sitemap includes the shared hub; work landing priorities remain equal. Robots and shared social-card branding needed no change. |
| Publication | Added the shared hub to offline compilation and immutable HTML selection while keeping Gita author dispatch separate. |

Verification: **87 JavaScript tests passed**, including the added shared-hub route case. TypeScript, ESLint, repository validation and production build passed. An independent HTML parser checked **15 rendered shared/work/availability/compatibility/recovery pages with 318 assertions**: neutral shared introductions/metadata/navigation, twelve consistently grouped work sections, 31 internal fragment links, all 18 current download file links, and retained source rights/review links. Rendering ran with network access explicitly refused; no database was used. All corpus inputs, catalogues and active pins match the pre-change Git tree. Local HTML and the detailed verification receipt are under ignored `work/library-neutrality/`.

Publication requirement: shared navigation appears inside every immutable reading page, so activation required rebuilding all three works and shared HTML. The user confirmed local review and authorized PR, merge and deployment with “ok pr merge deploy” on November 28, 2026. Full all-work publication, B2 staging, pin activation and deployment are complete; receipts follow. No browser or post-deployment application checks were performed.

### Publication progress

- [x] Receive local-review confirmation and authorization for PR, merge and deployment.
- [x] Compare all six tables for all three works against a read-only PostgreSQL master snapshot; parity passed.
- [x] Verify all 41 preserved download bodies before compilation.
- [x] Regenerate and independently verify all work and shared artifacts, including `/commentaries`.
- [x] Stage and verify the immutable publication in the existing `openartha` B2 bucket.
- [x] Install the proposed pin, complete local gates and commit the publication receipt.
- [x] Create the PR, merge the verified head after checks, and complete Cloudflare deployment.
- [x] Record deployment logs and outcome without post-deployment application requests.

### Verified publication

Active site and all-work pin: `reading-6fa606dc520a5e9b84e6f24e`. The full release contains **96,806 immutable objects**, **46,834 HTML pages**, **45,582 layered reading JSON objects**, **700 Gita passages** and **21,000 public Gita interpretations**. Coverage includes all 37,654 Bible readings across 1,391 chapters, all 6,236 Quran ayahs across 114 surahs, 112 opening basmalas, 138 Psalm headings and all 17 combined-verse aliases. Stored output is 681,564,153 bytes; the largest ordinary object is 6,371,087 bytes, below the 8 MiB limit.

Independent output verification passed all compressed/decoded checksums, **589,201 text hashes** and **209,403,907 original download bytes**. Every rendered page has the neutral shared navigation; all six shared pages and 12 per-work resource sections passed. All 4,390 existing Gita/API/download artifacts match their prior decoded checksums. All 45,582 layered reading artifacts preserve their bytes, with 6,426 differing only in the reviewed Quran tafsir source-lock path relocation; reversing that exact metadata path restores each prior checksum. Source text, rights, notes and review state remain unchanged.

The compiler's SQL-backed sample check initially refused a stale chapter cache retaining the retired source-lock path. The cache key now includes the entire layer-manifest checksum, and the full regenerated build and exact samples pass. This changes offline cache invalidation, not source content or hosted database state.

Final local gates passed: corpus validation, **87 JavaScript tests**, TypeScript, ESLint, repository boundary/link checks, production build and whitespace checks. The final app build retains the exact stylesheet referenced by the staged HTML. The disposable PostgreSQL fixture was stopped with state preserved. Local receipts are under ignored `work/library-neutrality/` and the release directory; B2 staging and complete remote inventory verification passed for all **96,806 objects** (681,564,153 stored bytes), including compressed lengths, SHA-256 metadata, MIME types and server-validated upload SHA-1. The operator used only the existing `openartha` bucket and did not activate the site. The completed deployment receipt follows.

### Deployment receipt — November 29, 2026 UTC

- [PR #4](https://github.com/rittmang/openartha/pull/4) merged the verified head `2318fdc48fa5cfa5e2e0bd2f5a936cfb4db21c43` as `3eae1a5d0336ca777db1de27956745bee03be0ab`, after [validation](https://github.com/rittmang/openartha/actions/runs/46227864856) passed with no conflicts or unresolved review threads.
- [Cloudflare deployment workflow](https://github.com/rittmang/openartha/actions/runs/46227959063) succeeded for that exact merge commit. Corpus validation, all **88 JavaScript tests**, TypeScript, ESLint, production build and deployment passed in Actions.
- The deploy step completed at `2026-11-29T05:11:22Z`; the job completed at `2026-11-29T05:11:25Z`. The log confirms Worker `openartha` and its triggers deployed successfully, with version **`a3481a14-0c79-442d-861c-81073d8db982`**.
- Active site, Gita, Bible and Quran publication: `reading-6fa606dc520a5e9b84e6f24e`. All 96,806 immutable objects were staged and verified before activation. This includes the rebuilt homepage, shared pages, interpretations hub and shared navigation inside every reading page.
- Deployment completion is established by workflow status and deployment logs. No browser or post-deployment application requests were performed, per `AGENTS.md`. Hosted databases, billing and subscriptions were unchanged. Local workflow JSON/logs and publication receipts remain under ignored `work/library-neutrality/` and `work/publication/reading-6fa606dc520a5e9b84e6f24e/`.
- This documentation-only receipt is committed with `[skip ci]` to avoid another deployment.

The dated implementation record below predates this follow-up; its former Gita-led homepage/navigation decisions are superseded by this neutrality requirement.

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
