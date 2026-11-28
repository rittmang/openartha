# Shared verse reading pages

## Clean reading presentation — follow-up to KJV review

Status: deployed after the user's local confirmation, “ok deploy.” The Bible verse pages now use the clean Gita reading layout: language/edition label and complete text, without extensive inline source, transliteration or review explanations. The shared Bible/Quran reader uses the same presentation. Every text, source note, review statement, edition distinction and rights notice remains accessible in closed native details; short missing/omitted states and concise translation attribution remain visible. KJV remains primary, with WEB comparison/fallback.

- [x] Remove repetitive primary-layer explanations and shorten interpretation metadata; move full provenance/reading guidance to expandable source details.
- [x] Rebuild Bible/Quran HTML and shared pages without changing source data, Gita or the active production pin; verify complete bodies, notes and closed detail placement using non-browser checks.
- [x] Refresh the concrete local review and evidence. Deployment remains subject to local confirmation under AGENTS.md.
- [x] Obtain local confirmation, then upload and activate the reviewed proposal under the existing deployment gate.

Activation receipt: the user's “ok deploy” satisfied the local confirmation gate. All 91,261 immutable B2 objects passed complete remote inventory verification before activation. The built local Worker passed staged-origin reading/style/API checks and explicit work-pin/clean-layout checks; its build digest remained `83f7b01ebb5cb69898ed104ad0b6a9e52291e1ef9673b1efdd33b5f5f0339936`. `pnpm exec vinext-cloudflare deploy --skip-build` deployed version `73f0e542-17e0-4d68-adc6-41f92e96e56d` to `https://openartha.rittmang.xyz`. Previous remote releases and Gita's pin are retained. No post-deployment checks were performed, following AGENTS.md. Approval, build, B2 and deployment receipts and the previous pin are retained with the clean-reading evidence.

Active publication: `reading-62e7ee080cfe44ff25252ddc`, superseding the initial KJV-only proposal below. Bible and Quran use this publication; Gita retains `reading-972254d26834a904d37869cb`. All 43,907 detail pages pass the clean-presentation audit, including 123,200 expandable comparison source panels. All 45,582 reading JSON objects have exactly the same decoded hashes as the preceding Bible/Quran publications. The output audit verifies 91,261 objects and 589,201 text checksums; the complete KJV primary/comparison audit passes again. Tests (87), TypeScript, lint and build pass, with the existing unrelated lint warning unchanged. Chapter source explanations and heading/opening reading guidance also use closed details. No CSS changes, browser inspection, hosted database writes, remote deletion, D1 writes or billing changes occurred.

Review: `http://100.103.235.35:5177/bible/GEN/1/1` or `http://localhost:5177/bible/GEN/1/1`. The local artifact preview serves this exact proposal; dynamic source/search views use the built Worker with verified loopback PostgreSQL only. Frozen evidence: `research/corpus-model/bible-primary-kjv/clean-reading/`; maintained report: `docs/reports/bible-primary-kjv.md`.

## Main Bible English translation — KJV

Status: deployed together with the clean-presentation follow-up above after local user confirmation. The user selected the already imported KJV as the primary English translation instead of WEB, superseding the pending NKJV preference below. Select the exact existing KJV (1769) witness where available; keep WEB and KJV in the translation comparison section without duplicating KJV. Preserve all stored source bodies, originals/Roman aids, headings, notes, commentaries, revisions and numbering. The reader's reference catalogue remains the complete 84-book WEB inventory; use clearly labelled WEB fallback for additional books and WEB-only reference labels such as Romans 14:24–26.

- [x] Select KJV consistently on detail/chapter pages and keep edition-specific omissions from suppressing a present KJV reading.
- [x] Update visible edition/source labels and preserve WEB/current-WEB comparisons and source rights.
- [x] Rebuild affected immutable Bible/site artifacts; verify every selected primary/comparison body and source provenance, plus representative local HTML/chapter/omission/fallback cases.
- [x] Complete tests/type/lint/build checks and leave a concrete local review; deployment waits for that review under AGENTS.md.

The exact source has 31,102 KJV records; 31,100 have existing catalogue references. KJV Romans 16:26–27 are outside the WEB-based catalogue, while WEB prints the doxology at 14:24–26. This preference change does not create or silently remap source coordinates, and must not be described as a complete KJV reference edition.

Local HTTP verification also exposed an existing WEB-search query hitting its four-second SQL timeout. Scope expanded only to replacing its per-verse correlated note check with an equivalent matching-reference set. The six complete result inventories, first/second page bodies and cursors match the former query. No search profile, English source, substring/case semantics, timeout or hosted schema change is introduced.

No hosted database, D1, billing or other project data changes are required. No browser inspection is authorized by this implementation request; use local non-browser checks. Keep active production releases and rollback data intact.

Initial verified proposal: `reading-fabd2c76cbe6ee3c3f07b2b6`, with Gita and Quran pins unchanged, now superseded for review by the clean-presentation proposal above. All 31,100 existing KJV readings match the pinned source in both detail/chapter HTML; all 37,671 detail routes (including 17 numeric aliases) and 1,485 chapter-page URLs were checked. The independent byte audit verified 78,409 objects and 505,255 text hashes. Five genuine WEB omissions now show their independently present KJV reading; the 25 omitted Sirach readings remain explicit, with their numeric aliases retained. All 87 tests, type checks, build and lint pass (one pre-existing scale-prototype lint warning). Six complete search result inventories and first/second cursor pages match the old query. Twenty-nine local HTTP checks pass, including the tablet IP, sources/search, unchanged Gita/Quran and HTTP conditional delivery.

The current review URL above serves the clean-presentation publication, including these KJV changes. Initial KJV evidence remains frozen in `research/corpus-model/bible-primary-kjv/`; follow-up evidence is in its `clean-reading/` subdirectory. The new production pin selects the approved publication; hosted master, D1 and previous B2 objects remain unchanged.

- [x] After the user reviews and confirms, upload/verify the clean-presentation publication including these KJV changes, install its pin locally, rebuild the reviewed application and deploy. Follow AGENTS.md: no post-deployment checks without a new explicit instruction.

### Earlier NKJV investigation

Status: requested preference recorded; rights availability investigated, no corpus/application change made. The user prefers NKJV as the main English translation, with WEB and KJV in the comparison translations section. This supersedes the earlier preference for WEB as the main English once an authorized NKJV source is available.

NKJV is Thomas Nelson's copyrighted translation, not an open-source/public-domain text. The publisher's stated quotation allowance is limited and excludes complete books; it is not a license to publish the whole Bible. HarperCollins Christian Publishing explicitly directs digital-product/app use to its licensing department. Sources checked November 16, 2026: [publisher permissions](https://www.harpercollinschristian.com/sales-and-rights/permissions/) and [publisher-provided NKJV copyright notice](https://www.biblegateway.com/versions/New-King-James-Version-NKJV-Bible/). No permission request, purchase or contact was sent.

Implementation depends on a publisher-authorized source and terms covering the actual storage, CDN delivery, API and downloadable-artifact use. A publicly downloadable file or a repository's software license does not by itself establish rights in NKJV text. After rights/source are established, import a separately attributed revision, verify exact text/notes/numbering, choose it as preferred English, and retain WEB/KJV comparisons and all existing data. NKJV's 66-book scope does not cover the current edition's 18 additional books: preserve clearly labelled WEB fallback there. Omission state must be edition-specific; a genuine WEB omission must not suppress an available NKJV reading. Local review is required before any resulting deployment. No license expenditure or implementation choice of another translation is authorized by this investigation.

## Independent visual recheck after B2 activation — November 16, 2026

Status: independent audit complete, with sampled primary-layer/reliability passes and smaller residual defects disclosed. The user explicitly requested independent subagents to inspect the live new texts visually in a browser, confirm original/Roman completeness and check that Cloudflare 1102 errors no longer occur. This scoped instruction authorizes browser and post-deployment inspection for this audit, superseding the repository defaults. It authorizes no application, corpus, deployment, billing or hosted database changes.

- [x] Independently inspect Bible Hebrew/Aramaic, Bible Greek/additional books and Quran using separate browser tabs, desktop and narrow layouts, with Gita as the visual baseline.
- [x] Revisit prior failed URLs, inspect full long-reading/interpretation endings, headings/openings and chapter continuation; record every failure, including successful retries.
- [x] Consolidate screenshot evidence, exact sampled coverage, remaining source/presentation limitations and the limits of any reliability conclusion.

Target: `https://openartha.rittmang.xyz`, deployed version `d71d650b-82ba-4bd4-b9e9-251318b0edd9`. Bible/Quran publication `reading-9a0174a548719120aa139a1c`; Gita publication `reading-972254d26834a904d37869cb`. Earlier pre-B2 visual failures remain historical evidence and cannot serve as current confirmation. Three fresh reviewers own separate reports under `docs/reports/post-b2-visual-*.md` and evidence under `work/reading-layers/post-b2-visual/`.

Final result: 58 Bible/Quran visits plus three Gita baseline visits, all HTTP 200 with reading content or explicit genuine omission. Thirty non-omitted detail references had source-language/transmitted-witness, Roman and English layers; one additional detail was intentionally omitted. Six chapters, 45 distinct new-text URLs including all four Psalm 119 and six Quran 2 page URLs, and 182 retained screenshots support the scope. No 1102 or whole-reading fallback was reproduced. All reviewer tabs are closed. A stopped sanitized read-only Worker tail captured 50 successful events with zero exceptions on the deployed version; CPU/wall timings were unavailable.

Smaller issues remain: Numbers 26:1's terminal paragraph-marker `p̄`, the known incomplete frozen WEB comparison at 2 Esdras 7:36 without a direct card warning, stale/confusing Acts comparison/omission notes, and a slightly overflowing Psalm 119:176 mobile navigation row. No primary text was clipped in sampled non-omitted readings. Expert pronunciation, commentary breadth, all-route/load/quota guarantees and a deployed CPU measurement are outside this sampled confirmation. [Current consolidated report](../reports/post-b2-visual-reading-recheck.md), three independent detailed reports and machine-readable evidence record the result. No application/content fix, hosted write or further deployment occurred in this audit.

## Backblaze publication migration — November 16, 2026

Status: deployed and verified after local user approval on November 16, 2026. Canonical documentation, immutable B2 publication and the lightweight reader/API cutover are complete. The Gita migration includes its core text and all existing translations/commentaries, source records, review metadata, notes and variants; copying only the small core JSON would be incomplete.

- [x] Locate existing Backblaze configuration and verify complete authoritative corpus inputs without exposing credentials or changing unrelated projects.
- [x] Write canonical architecture/deployment documentation and retire obsolete setup descriptions.
- [x] Implement deterministic, release-consistent, byte-bounded publication and verification for all three works, preserving every source field.
- [x] Move the reader and ordinary passage API off request-time D1/PostgreSQL access and corpus-wide bundle imports; keep bounded dynamic search separate.
- [x] Verify content parity, pagination, headings/openings, navigation, error behavior, contracts and app build locally; stage and remotely verify immutable B2 artifacts.
- [x] Obtain final local confirmation and activate the exact reviewed build without rebuilding.
- [x] Perform the user's explicitly requested production HTTP verification without a browser.
- [x] Remove disposable rehearsal databases, duplicate readbacks, failed publication trials, generated caches and local copies of uploaded objects; retain frozen sources, reports and both immutable B2 releases.

Activation receipt: the user said “looks okay deploy and verify, get rid of junk data then.” This satisfies the local-review gate and explicitly authorizes HTTP verification after deployment, superseding the older default post-deployment-check restriction for this release. Build SHA-256 `4dbcf7c26d82e18315bc08a6f33c3378b85e6113d9bd193722734474b62fa62d` matched before `pnpm exec vinext-cloudflare deploy --skip-build`. Production version `d71d650b-82ba-4bd4-b9e9-251318b0edd9` serves `https://openartha.rittmang.xyz`. First and repeated HTTP passes verified all three works, original/Roman/English layers, Gita interpretations, headings/openings, styles, JSON/Markdown, HEAD/304 and errors; additional checks verified release headers, chapter JSON, V3 catalog, bounded search and CORS. No 1102 occurred in these samples; this is not a load test or deployed CPU measurement. Receipts: `research/corpus-model/backblaze-publication/deployment.json` and `production-*.json`.

Cleanup removed 119,362 temporary/duplicate files totaling 15.42 GB (15.68 GB of allocated file blocks), preserving small rehearsal/import receipts before deletion. `cleanup.json` lists every removed path and reason. Source packages, configured local development PostgreSQL, legacy D1, shared hosted database and both active B2 prefixes remain intact. No remote data deletion, billing change or unrelated-bucket change occurred. The temporary review preview on port 5178 is stopped. Local publication manifests remain, but their duplicate `objects/` bodies were pruned after live verification; regenerate or restore bodies before using the offline artifact preview.

Existing D1 remains alive for rollback. Shared PostgreSQL/Unspammed data and existing movies/books storage objects must not be modified. Use the separate `openartha` bucket in the existing `ror-php` account. Upload only to an OpenArtha-owned immutable release prefix; credentials stay in ignored private configuration. Do not enable paid Workers/D1 or change billing. Record any concrete provider/access blocker here while completing independent local work.

Implementation evidence: hosted master/replica parity passed across all six tables (143 master revisions; extra local revisions excluded). `reading-9a0174a548719120aa139a1c` contains 95,977 objects, 46,833 complete HTML pages, 700 Gita verses / 21,000 canonical public interpretations, 37,654 Bible readings including 30 genuine omissions, 6,236 Quran ayahs, 112 opening basmalas, 138 Psalm headings and 17 combined-verse aliases. The independent decoded audit verified 589,201 text hashes and 209,403,907 original download bytes. The full test suite, type check, lint and build passed; only the pre-existing scale prototype lint warning remains. Local HTTP reading/API/style checks passed without a browser. Actual local workerd streamed 1,111 uncached source-backed pages across 1/10/100/1000-work scenarios with one object read each and zero corpus bytes parsed / database bindings. These are local runtime checks, not a deployed 10 ms CPU measurement.

Incremental publication: a Gita-only build produced 4,813 objects while retaining the Bible/Quran pins. `corpus/publication/active.json` now supports per-work release pins, so unchanged corpora do not need republishing. Source-order views, arbitrary V3 selections and search retain the separate bounded dynamic path. Ordinary HTML and the layered `/api/reader` endpoint stream B2 artifacts. Old D1, hosted PostgreSQL rows and other Backblaze buckets were not changed.

## Agreed storage and delivery architecture

The user selected the following target after capacity verification: PlanetScale PostgreSQL is the authoritative master; an offline publication process generates immutable, byte-bounded JSON from approved database releases; **Backblaze B2**, already used in the user's movies/books projects, stores those public artifacts behind a CDN. The application is a lightweight reader and API layer. Ordinary passage reads use published artifacts; genuinely dynamic search/admin queries use the separately bounded PostgreSQL path. Preserve all reading layers, source metadata, edition distinctions and existing text/verse URLs.

Implementation and local verification are complete; immutable B2 staging is in progress and activation awaits local review. Backblaze is the selected object store; the earlier local R2 experiment verifies the bounded delivery pattern, not Backblaze-specific integration or pricing. Verify B2/CDN public delivery, cache behavior, CORS, compression, publication switching and actual costs during implementation, reusing the existing project setup where appropriate. R2 prices in the capacity report are illustrative evidence, not the selected provider's budget. Keep corpus bodies out of the application bundle and avoid request-time SQL/SSR for ordinary reading. Any requests that execute the API Worker still consume its Free invocation/CPU budget; direct CDN object requests do not.

## 1,000 Bible-sized works — capacity verification

Status: capacity verification complete, November 15, 2026 (November 16 UTC). Implementation and production validation remain open. The user requires a high limit of 1,000 Bible-sized works, a lightweight main application, PostgreSQL as the main data store, auxiliary data where appropriate, and continued Workers Free operation. The evidence supports separating the authoritative database from published CDN readings; it does not equate Workers Free with unlimited storage, traffic or a fixed $5 PostgreSQL bill.

- [x] Pin current official Workers/static assets/KV/R2/Pages limits and pricing that affect delivery; identify per-service costs separately from Worker-plan eligibility.
- [x] Measure the complete local Bible package, cardinalities, chunk sizes and representative compression; project storage/file counts for 1,000 equally sized works with explicit assumptions.
- [x] Exercise a constant-size routing/delivery prototype at 1, 10, 100 and 1,000 works, including uncached requests, invalid paths, release switches and storage failures. A complete lossless 16 MiB-chunk archive was round-trip verified separately; it is not the proposed production/mobile chunk layout.
- [x] Build actual indexed citation tables up to 37,671,000 rows in a disposable local PostgreSQL cluster, after a full actual Bible import. Distinguish citation-scale evidence and arithmetic body-size projections from a full 1,000-work concurrent load test.
- [x] Record a concrete feasible architecture, failed constraints, supporting evidence, traffic assumptions and remaining validation. Correct the earlier generic static-delivery recommendation against current free asset/file limits.

Results and decision: [capacity report](../reports/corpus-scale-1000.md), with scripts and machine-readable receipts under `scripts/scale/` and `research/corpus-model/scale-1000/`. One full Bible occupies 522,633,216 indexed PostgreSQL bytes; equal-size multiplication projects 538.5 million rows / 522.6 GB for 1,000 works, before headroom and unrelated Unspammed data. The current $5/10 GiB included allocation is insufficient at that high limit. The 37.7 million-row citation experiment retained indexed point lookups. The 2,881-byte experimental streamer stayed identical across all stages, with two object operations per reading, and passed 3,405 assertions in local workerd/R2. Both disposable runtimes were cleaned up.

Free-plan constraint: 20,000 static files/version and 25 MiB/file prevent blindly bundling one file per verse/chapter or the measured packed archive (22,000 bounded files before app assets). Use auxiliary object storage for published corpus artifacts and keep the app generic. Direct Static Assets navigation plus custom-domain CDN JSON reads avoid per-reading Worker execution; same-URL streamed HTML remains an option within the 100,000 dynamic requests/day/account quota. Its deployed CPU/memory use is not established by local wall times. Preserve initial readable HTML/SEO deliberately when choosing the final routing/UI path.

Remaining implementation: a public-allowlisted, release-consistent production exporter with byte-bounded reading payloads and shared commentary objects; generic static reading or prebuilt-HTML delivery preserving existing layered pages/URLs; complete exporter content equality and storage/time measurement; separate dynamic API/search/concurrency verification; concrete database/auxiliary storage capacity and cost decisions. No implementation, hosting or spending decision is implied by this completed verification. Current production 1102 errors were not fixed in this milestone.

No browser, deployment, paid provisioning, subscription/limits changes or hosted database writes are included. Keep D1 and unrelated shared PlanetScale data untouched. Additional storage capacity or billed auxiliary services require a concrete cost decision; no such spending is authorized by this verification request.

## Avoiding Worker resource failures — recommendation, 2026-11-15

Status: recommendation recorded after local source inspection; implementation and release remain open. The user's question is interpreted as how to avoid the observed 1102 errors. No additional production/browser checks, hosting changes or billing changes were performed for this recommendation.

Recommended direction: keep PlanetScale PostgreSQL as the authoritative corpus store, and publish immutable reading artifacts for CDN delivery instead of assembling every published verse/chapter from PostgreSQL on every visit. Import/release preparation should validate and assemble the complete reading once, including all originals, Roman aids, translations, commentaries, headings, notes and provenance. Preserve existing verse URLs, chapter presentation and edition distinctions. This changes delivery, not the six-table storage model.

### Storage and delivery as the corpus grows

The user's follow-up asks whether to copy Gita's JSON approach for Bible/Quran or use PostgreSQL overall. Recommendation, not yet an approved implementation: keep PostgreSQL for the growing structured collection and generate bounded JSON/HTML reading snapshots from the same approved release. These serve different purposes and must not become independently edited sources of truth. Retain pinned original source artifacts as archival evidence.

- PostgreSQL holds editions, ordered units, citation mappings, cross-reference/translation/commentary relations, notes and provenance, with indexes for management and dynamic queries. Corpus growth must not require embedding all works in the Worker.
- Release generation exports only public allowlisted data to small immutable chunks, split by work/section and bounded by bytes. Shared range commentaries can be stored once and referenced. Readers fetch only the needed content; complete translations/commentaries and source information must remain accessible, with no display truncation or accidental private-source publication.
- Generated readable HTML can serve initial pages; JSON can support navigation and ordinary passage API reads where their contracts match. All formats must identify the same release and reproduce the same data. Publishing changes only affected artifacts and atomically advances the release pointer; file-count/storage limits must be measured before choosing where to serve them.
- Search and arbitrary cross-corpus API operations can continue using an independently optimized PostgreSQL path. JSON delivery alone does not remove React SSR CPU or fix all dynamic endpoints; expensive processing must occur during publication for published reading pages to avoid it on cold visits too.

Gita is a partial precedent: only its core 700-verse Sanskrit/IAST/main-English dataset is bundled JSON. Its extra translations/commentaries still use D1 on the website, while V3 uses PostgreSQL. Do not copy that two-store dependency into new readers or assume its small primary JSON represents its complete collection. Existing Bible companion JSON alone is tens of MiB, excluding the base WEB edition, so importing each entire work's data into application code is not the recommended growing-corpus delivery design.

Local source evidence: `postgresReader` creates and closes a PostgreSQL client/read-only transaction for each reader operation; `createWebsiteReader` retrieves references, source bodies, companions and navigation before the React detail/chapter renderer runs. No explicit static published-reading delivery path is present. The earlier tail measured 67–80 ms CPU in three successful recovery requests, but did not capture a failing invocation; neither TLS nor SQL nor SSR is established as the precise 1102 cause. API cache headers alone are not a verified edge cache, and caching successful pages alone leaves cold misses exposed.

Implementation sequence:

- [ ] Profile representative cold and warm local requests by connection/setup, SQL, assembly/checksums and rendering; obtain correlated Worker failure diagnostics only when production verification is authorized. Track resource errors separately from database/read fallbacks.
- [ ] Prototype a release export and measure output bytes/file counts against the existing free hosting limits before selecting the artifact layout. Do not assume a separate HTML file for every verse fits the free asset allowance, introduce an unapproved billed storage service, or fall back silently to expensive request-time generation. Preserve independently addressable pages and readable HTML where feasible.
- [ ] Serve published readings through static delivery with release-scoped identity and an atomic manifest switch. Keep PlanetScale for imports and genuinely dynamic API/search operations; profile and bound that remaining path independently, including connection pooling where supported. Static reading delivery does not by itself fix arbitrary dynamic API requests.
- [ ] Make read failures return an appropriate failure signal, never a cacheable HTTP-200 substitute for missing content. Check cold requests as well as cache hits; do not treat cache warming or longer timeouts as the complete fix.
- [ ] Verify exact content/provenance equality and user-visible routes locally, obtain local user review, then release within existing cost constraints. A move of dynamic application execution to a conventional Node host is a fallback if the measured dynamic path cannot reliably fit the free Worker limits; price and access must be concrete before selecting it.

No paid Workers/D1 plan or overages are authorized. Deployment authorization would not authorize those spending changes.

## Independent production visual recheck — 2026-11-15

Status: audit complete; clean production confirmation failed. Following the release, the user explicitly requests independent subagents to inspect the new texts visually in a browser and confirm whether incomplete original and Roman layers remain. This scoped instruction authorizes production browser inspection for this audit, superseding the default browser/post-deployment-check restrictions. It does not authorize a further deployment or data mutation.

- [x] Independently inspect Bible Hebrew/Aramaic, Bible Greek/additional books, and Quran against the Gita reference, on desktop and narrow CSS viewports.
- [x] Recheck reachable prior failure examples, chapter cards, headings/openings, long passages and interpretations; retain screenshot evidence and separate reviewer reports. Broad requests stopped after repeated live failures; unvisited/pagination scope is explicitly recorded.
- [x] Consolidate actual findings, sampled coverage and remaining source limitations without claiming universal or expert linguistic verification.

Target: `https://openartha.rittmang.xyz`. Old D1, shared PlanetScale/Unspammed, source data and release configuration remain untouched. Historical pre-remediation audit reports remain as regression inventories and are not current confirmation.

Three reviewers retained 88 browser screenshots. Twenty-eight distinct verse detail URLs and three chapters rendered successfully at least once, with repaired Hebrew/Greek/Quran primary layers in the samples. All three reviewers independently encountered Cloudflare Error 1102; Quran additionally returned HTTP-200 whole-reading fallbacks on four visits. Minimal later retries recovered, so reliability remains intermittent. A brief read-only Worker tail captured only successful recovery requests and does not establish the earlier failure cause. All audit tabs and the tail are closed.

Two smaller issues remain: Numbers 26:1's Roman aid treats the Hebrew paragraph marker as a final `p̄`; the retained historical WEB comparison at 2 Esdras 7:36 still has its known incomplete phrase without an equally direct warning on that card, while the preferred current English is complete. Commentary diversity and genuine source omissions remain disclosed limitations. Report: `docs/reports/production-visual-reading-recheck.md`; three detailed independent reports and screenshot evidence are linked there.

Open follow-up, not performed in this read-only audit:

- [ ] Diagnose and repair intermittent Worker resource/read failures within existing free-plan constraints; make unavailable-reading responses detectable by content-aware checks and appropriate failure signalling.
- [ ] Distinguish non-spoken source paragraph markers in Roman pronunciation display; directly label known defective historical edition comparisons while preserving their source strings.
- [ ] Complete the interrupted failed-route, additional-book, long-chapter pagination and commentary visual checks after reliability is resolved. Local user review remains required before a further deployment.

## Approved hosted release — 2026-11-15

Status: complete. After the verified local preview handoff, the user explicitly requested “ok deploy now, openartha should be having this now.” This satisfied the local-review release gate and authorized the companion import and application deployment.

- [x] Confirm the pinned hosted destination, existing schema and required private Worker binding.
- [x] Rehearse and execute the verified additive, resumable import of manifest `reading-layers-a700bf362891e483384ec96e`; compare every staged field before each commit and preserve all prior OpenArtha rows, schema/grants and outside-schema catalogs.
- [x] Deploy the approved build to the existing OpenArtha Worker and domains; preserve old D1 and Unspammed.
- [x] Record import and deployment receipts. Do not perform browser or other post-deployment checks, per AGENTS.md.

No plan, storage allocation, billing, D1 migrations or unrelated application data changes are authorized or needed. Deployment must include the hosted reading data and private `OPENARTHA_DATABASE_URL` binding, not merely the frontend.

Release preparation: the 29 application/input file hashes still match the independent final verification receipt. The approved build fits Workers Free's upload limit (1,125.23 KiB gzip); its file digest is recorded separately. Both the direct and original pooled endpoints were independently matched to the same existing database, schema, grants and outside catalog.

Transport decision: long TLS transfers failed with record-MAC errors through psql, current psycopg/libpq, and the application's Node/pg stack, including COPY and parameter-bound staging. These failures occurred before permanent inserts; fresh reconciliation confirmed all 739,234 prior rows unchanged. The release will therefore use bounded resumable INSERT transactions through fresh verified-TLS connections. Each batch compares every field before commit; a held direct-session advisory lock excludes other corpus operators, and final whole-package inventory, original-row fingerprints and catalog/grant checks gate application deployment. This supersedes the original single-transaction import implementation choice; it does not change source data, the six-table model or publication scope. Interrupted additive batches can be reconciled and resumed without replacing existing rows.

The resumable operator's full local rollback/no-op rehearsal passed: 380 verified 512 KiB batches covered all 31 revisions, 154,486 units and 185,718 relations, with original row fingerprints and catalogs unchanged. The hosted operation uses the same verified logic with approximately 2 MiB source batches to reduce connection overhead. Receipt: `research/corpus-model/reading-layers-batched-local-rehearsal.json`. The read-only release-reader rehearsal also passed all selected verse, chapter, basmala, interpretation and Gita API checks locally: `research/corpus-model/reading-layers-release-reader-local-rehearsal.json`.

Final resumable refinement: every fresh connection first retrieves and compares any already committed rows by ID, then stages only missing rows. Transient TLS failures receive bounded retries only after this exact reconciliation, including a lost commit acknowledgement. The complete 2 MiB rehearsal passed in 97 batches, with every imported field and all prior-row/catalog fingerprints equal (`reading-layers-batched-reconciliation-rehearsal.json`). The hosted operator retains `verify-full` and authorized TLS 1.3, uses ChaCha20-Poly1305 with 4 KiB outbound TLS fragments, and never weakens certificate validation. These are client transport settings, not database/schema/billing changes.

Hosted import complete: `research/corpus-model/reading-layers-hosted-import.json` records all 31 companion revisions, 154,486 units and 185,718 relations verified in 97 reconciled batches. Earlier interrupted passes had committed 31 revisions and 36,606 units; the completing pass exactly reconciled these and added the remaining 117,880 units and all 185,718 relations. Every one of the 739,234 prior rows matches its original complete-row fingerprint; schema, grants and outside catalogs are unchanged. Final application/database integration checks precede the Worker release.

Release completed November 15 Pacific / November 16 UTC. The hosted reader initially exposed a cold navigation timeout after the larger import. Refreshing statistics and materializing only the selected anchor editions' IDs/ordinals fixed the read plan without schema or content changes. The measured query fell from 1,825.664 ms to 300.682 ms. Complete ordered catalogues matched the previous SQL for all 700 Gita, 37,671 Bible (including valid aliases) and 6,236 Quran references. All 80 tests, TypeScript, lint and the production build passed; hosted read-only verse/chapter/interpretation/basmala/Gita API integration passed before publication.

Configured the private `OPENARTHA_DATABASE_URL` Worker secret and deployed the pinned build `c250212f4b2d1fa1e8c471e70f4c90dd0fa12fdf8e8b69d6c8e7287414775797`. Cloudflare acknowledged version `fc1d426e-8057-4b59-ad2c-921ced858f51` at `https://openartha.rittmang.xyz` and the existing `gita.rittmang.xyz` alias. Upload was 1,125.15 KiB gzip; no plan or billing changes. No browser, post-deployment HTTP/database checks or Git push were performed. Receipts: `research/corpus-model/reading-layers-deployment.json`, `reading-layers-hosted-predeployment-verification.json`, and `hosted-navigation-equivalence.json`.


Current scope update (2026-11-15): standalone `hebrew-bible` / Ruth and `ashtavakragita` were explicitly removed, including stored data and exclusive sources. Bible’s Ruth and its shared Hebrew witness remain. See [removal milestone](remove-research-texts.md), which supersedes the historical preservation and publication scope below.

## Objective

Give every available religious work a passage page with the Gita reader's sequence and visual system: original-language text, Roman reading aid, English translation, then attributed translations and commentaries. Chapter lists remain useful indexes, with clear links into individual verse pages. Preserve all existing text, notes, checksums and Gita interpretations.

## Completeness remediation — 2026-11-15

Status: implemented and verified locally. The user authorized fixing and verifying the confirmed audit findings. Three independent workers own Bible witness/source acquisition, Hebrew/Greek transliteration and qere, and Quran openings/tafsir. The primary worker owns rendering, guaranteed Hebrew font coverage, Psalm headings, poetry boundaries, pagination, integration, guarded local import and final verification.

- [x] Correct Hebrew U+05BA and Greek rough breathing with independent linguistic regression examples; preserve ketiv and identify the vocalized qere reading witness.
- [x] Acquire and map missing Bible witnesses, including the additional books; retain textual variants and identify passage-specific disagreements with WEB English.
- [x] Render all stored Psalm headings and preserve inline poetry spacing.
- [x] Bundle a Hebrew font with verified coverage of all displayed marks.
- [x] Complete all 112 unnumbered Quran basmalas, leaving surah 9 and numbered ayah identities intact.
- [x] Import attributable independent Bible commentary and Quran tafsir with explicit verse/range coverage and source rights.
- [x] Show visible chapter ranges and nearby continuation for paginated chapters.
- [x] Rebuild/import additive companion revisions into local PostgreSQL; verify source fidelity, complete per-reference coverage, preserved base data and reader HTTP responses.
- [x] Run project checks and leave the updated tablet preview ready for local review.

No browser verification is authorized by the current remediation request; use non-browser checks under AGENTS.md. No push/deployment occurs before local user review. Old D1, shared hosted PostgreSQL/Unspammed and immutable base revisions remain untouched. Unknown source language, missing surviving witnesses, licensing restrictions or unresolved verse alignment must remain explicit, rather than be filled with invented content.

Integration decisions: preserve all base original bodies, WEB bodies, KJV translations and existing source evidence. Add source-backed preferred witnesses and retain alternatives. Recover the 70 restored Latin IV Esdras verses from Bensly 1875 and Nehemiah 7:68 from the actual Clementine Latin witness; these are explicitly Latin, without reconstructed Hebrew/Greek. Recompute merged canonical coverage after recovery, retaining historical acquisition counts per input file. Independent review includes all 19 Bensly scan pages, all 7,953 new NT source bodies, all 5,582 additional-book Greek source ranges, reviewed semantic boundary sentinels, and both independent commentary sources. The incomplete English phrase in the older pinned WEB 2 Esdras 7:36 export was confirmed as an upstream defect. A separately labelled complete current-publisher WEB Classic 2 Esdras English companion supplies all 944 references, independently agreeing between USFX and USFM; all 91 notes are retained and shown. The frozen older text remains available for comparison. Display separators also repair all 219 legacy joins across source blocks and inline notes, with all 37,654 normalized frozen English bodies matching raw USFX in an independent full audit.

Final result: manifest `reading-layers-a700bf362891e483384ec96e` imported twice into disposable loopback PostgreSQL with all imported fields equal, previous corpus/schema and unrelated sentinel unchanged. All 80 Node tests, 48 Python regressions, TypeScript, ESLint and production build pass. Final independent source/SSR verification passed **434,751 assertions across 458 read-only HTTP requests**, checking 130 detail pages, 7,510 chapter cards, 22,521 exact card representations, all 112 openings, all 138 headings, all 91 current-English notes, search/source pages and Gita continuity. Receipt: `research/corpus-model/reading-completeness-final-verification.json`; consolidated report: `docs/reports/reading-completeness-remediation.md`. Preview: `http://100.103.235.35:5175/texts` (tailnet IP), with byte-identical bundled Hebrew font verified over HTTP. Local user review remains the release gate; no hosted import, push or deployment was performed.

## Independent visual completeness audit — 2026-11-15

Status: independent audit complete; remediation recorded but not implemented in this audit. The user reports incomplete originals/Roman readings in the new texts and explicitly requested independent subagents using a browser. This direct instruction authorizes browser inspection for this audit and supersedes the repository's default no-browser instruction for this task. Local-review confirmation is still required before push/deployment.

- [x] Independently inspect Bible Hebrew/Aramaic, Bible Greek/deuterocanonical, and Quran verse/chapter pages visually against Gita, each reviewer using its own browser tab.
- [x] Record reproducible citations and screenshots; distinguish truncation/missing fragments from missing source coverage, editorial versification differences and unavailable commentary.
- [x] Audit all stored original/Roman/English layers and alignments, tracing reported defects to pinned raw sources and actual rendered pages.
- [x] Consolidate independent evidence into a prioritized remediation plan; distinguish source-acquisition work from rendering, transliteration and mapping fixes.
- [x] Document exact coverage and audit limits, with reproducible page examples and screenshots. This request is an independent audit; content replacement/imports and application fixes are follow-up work, not silently included in a visual review.

### Findings confirmed during review

- Bible has 37,654 canonical source references but only 31,061 original/Roman pairs. The 6,593 gaps comprise 6,551 references in its 18 additional books, 18 Hebrew/Aramaic mapping gaps and 24 NT gaps. Reference aliases are excluded from this count.
- A matching citation does not establish matching witness content: SBLGNT differs from WEB's Greek textual basis, including Matthew 5:44 and 6:13, and John 5:3. Prior exact-source-string checks did not establish this semantic relationship.
- Hebrew U+05BA handling drops consonantal waw in 386 readings; Greek diphthong rough breathing is misplaced in 2,985 instances across 2,280 verses. The current ketiv-only Hebrew Roman layer also cannot supply vowels absent from its selected written witness.
- Quran's 6,236 numbered ayahs have Arabic, Roman and both English translations, but all 112 unnumbered opening basmalas display Arabic only. Translator notes are not a substitute for independent tafsir.
- Stored Psalm superscriptions are not surfaced in the numbered chapter reader. Interpretive coverage is substantially smaller than Gita's.

Standalone Hebrew Bible/Ruth and Aṣṭāvakragītā remain deleted. The active readers are Gita, Bible and Quran; research publication-pending texts remain outside reading scope. No hosted writes or deployment are needed for visual diagnosis.

## Decisions and boundaries

- Reuse the existing Gita detail/interpretation styles for new passage pages; retain source-order browsing separately.
- Acquire missing source-backed layers locally, with pinned inputs, per-source rights and explicit review state. Roman transliteration is a reading aid, not a guarantee of pronunciation or recitation accuracy. Do not invent original-language readings, translations, commentary or alignment.
- Bible remains the tested 84-book WEB edition. Add originals where an independently traceable versification mapping is available; identify gaps instead of attaching a different verse. Bible original languages vary by book and passage.
- Preserve Tanzil Arabic verbatim and retain its notice; add separately attributed Roman and English witnesses.
- Store new layers in the existing six-table PostgreSQL model as revisions, units and reference relations. Bundle only a small manifest in application code. Use guarded, idempotent local import first; do not modify immutable releases, old D1, Unspammed data, production bindings or remote database state for this milestone.
- Retain existing publication-review pages for sources awaiting review.
- No browser testing. User local review and confirmation are required before push/deployment under AGENTS.md.

## Work

- [x] Inspect existing Gita passage layout, multi-text routing and generic storage model.
- [x] Acquire pinned Quran Roman/English reading layers and verify all 6,236 references.
- [x] Acquire Bible original-language and additional English witnesses with explicit numbering coverage.
- [x] Acquire Sanskrit script/English layers and Hebrew Ruth Roman/English layers.
- [x] Prepare/import the source-backed layers into disposable local PostgreSQL without schema changes.
- [x] Implement shared original/Roman/English/interpretations detail pages and verse links from chapter listings.
- [x] Verify actual server-rendered reading order, content alignment, notices, RTL, navigation, errors and Gita continuity using non-browser checks.
- [x] Run required project checks, document coverage/gaps, and leave local review handoff.

## Status

Verse detail and chapter presentation implementation and local verification complete, 2026-11-15. The user requested the same centered heading and two-column original/Roman/English verse cards as `/gita/1` for every chapter and surah, replacing the source-style chapter list. Bible, Quran, Hebrew Ruth and Aṣṭāvakragītā now share those chapter classes and typography. Raw source browsing, complete verse grouping, pagination, basmalas, links and source notices are preserved.

Chapter follow-up checks: all 72 tests, TypeScript, ESLint and production build passed. The extended HTTP verifier passed 237,327 assertions across 77 local requests, checking 838 chapter readings and 2,399 exact card representations, plus all 47 unchanged Gita chapter-1 cards. It also retained the existing verse-detail, search and source-record checks. Receipt: [layered-chapter-pages.json](../../research/corpus-model/layered-chapter-pages.json). No data import or remote mutation was needed for this presentation change.

Before the chapter follow-up, all 72 project tests, TypeScript, ESLint and the production build passed. Independent verification passed 231,277 assertions across 67 loopback HTTP requests, including 30 detail pages, 466 chapter readings and 89 deduplicated search results. The same 17-revision, 116,993-unit companion package imported successfully twice into disposable loopback PostgreSQL, preserving all existing corpus rows, schema, access grants and the unrelated sentinel. See [verification report](../reports/layered-reading-pages.md).

The preview is running at `http://localhost:5175`. User local review is the remaining release gate. No push, deployment or remote companion import has been performed; production rollout requires reviewed import preparation as well as application release.

### Chapter presentation follow-up

- [x] Reuse Gita chapter heading, card grid, typography and navigation across Bible, Quran, Hebrew Ruth and Aṣṭāvakragītā chapters.
- [x] Display original script, Roman aid and English on each card using the same source selection as verse detail pages. Keep unavailable/omitted readings explicit.
- [x] Keep unnumbered basmalas separate from verse cards and retain source/companion rights in the chapter footer.
- [x] Update local HTTP verification to compare all three card representations and verify grid structure, count, pagination, links and missing-source behavior; run project checks and refresh preview.

## Source decisions and limits

- Qur’an: preserve exact Tanzil Arabic; Risan Roman aid plus QuranEnc Noor International Center and Rowwad Translation Center English witnesses cover all 6,236 numbered ayahs. Preserve publisher metadata, versions, rights, terms and translator notes. Notes are not labelled independent tafsir. The Roman aid is machine-generated and awaits qualified review.
- Bible: retain the tested 84-book WEB edition as the main English. OSHB/WLC Hebrew/Aramaic and SBLGNT Greek supply 31,061 original/Roman pairs; 31,100 KJV readings provide comparison. The source witnesses do not supply all deuterocanonical originals. There are 6,593 references without originals, including 23 explicitly withheld unsafe boundary mappings. Missing text is visibly identified, with per-reference reasons where available.
- Bible mappings: 1,961 renumbered Hebrew/Aramaic references require agreement between independent SIL and OSHB mapping evidence. Source language varies by passage, including 267 wholly Aramaic readings. SBLGNT is a separately named critical witness, not asserted to be WEB’s exact underlying source. Noncommercial Byzantine material was excluded.
- Hebrew Ruth: all 85 exact existing Hebrew bodies have Roman, WEB and KJV companions. Original source annotations remain in stored/source-order records, including the source-marked empty qere at Ruth 3:12.
- Aṣṭāvakragītā: all 298 canonical readings have derived Devanagari, exact source IAST and Baijnath 1904 historical English. Printed verse markers govern the four split/group anomalies; displaced English paragraph 17:6 has an explicit review notice. English OCR has selective scan corrections, including 10:2 and 18:95, but complete transcription and expert review remain pending. No unimported commentary is invented.
- No old D1, remote PostgreSQL, Unspammed records, deployment configuration, billing or immutable API release was changed. Ramayana, Ramcharitmanas and Diamond Sutra remain on their existing publication-review pages.

## Restart recovery

Source acquisition and scripts were recovered from the interrupted Bible worker’s on-disk outputs and independently checked. The cancelled preview was replaced by the stable production-build preview on port 5175. One initial local import attempt timed out while fingerprinting existing relations and rolled back; indexed staging and an anti-join resolved it. The successful import and repeat both compare every inserted field and preserve existing data.

## Visual audit completion

Three independent browser reviewers completed the requested audit and inspected 20 actual desktop/mobile screenshots. Findings and a prioritized repair sequence are recorded in [the consolidated report](../reports/visual-reading-completeness-audit.md), with all three detailed reports, exact examples and source traces. The shared screenshot tool failed repeatedly; isolated Chrome screenshots and corrected CDP mobile viewport captures supplied real visual evidence. All reviewer tabs/profiles were closed. No application/corpus changes, database writes, push or deployment occurred. Existing automated source-preservation checks do not establish semantic witness alignment or linguistic transliteration quality.

Backblaze setup: created public bucket `openartha` in the same account as `ror-php`; other buckets/settings untouched. Canonical guidance is `docs/architecture.md`; README legacy D1 deployment and bundled-corpus runtime instructions retired. B2 publication remains staged until local review/activation.

## Backblaze migration handoff — November 16, 2026

Both immutable prefixes are fully uploaded and remotely inventoried: `reading-9a0174a548719120aa139a1c` (95,977 objects; Bible/Quran plus complete initial Gita publication) and the incremental Gita publication `reading-972254d26834a904d37869cb` (5,641 objects, also prebuilding V2 author/chapter JSON and Markdown). The active production pin selects the latter for Gita and the former for Bible/Quran. Both cold and warm actual local Worker reads passed against B2 after correcting Fetch/gzip cache header handling. The gzip regression is reproduced by the real-HTTP workerd check, not only service-binding mocks. The final suite has 85 passing tests; typecheck, build and lint (one pre-existing prototype warning) passed. Source-order/arbitrary V3 requests and searches remain on the separate dynamic path; Gita interpretation search uses one bounded PostgreSQL read and no per-result object fan-out.

Durable evidence: `research/corpus-model/backblaze-publication/receipt.json` and associated audits. The historical pre-activation receipt is retained as `review-receipt.json`; deployment and authorized production checks are recorded in `deployment.json`. The reviewed build was deployed with `--skip-build`; the temporary local review preview is now stopped. No Git push, hosted corpus write, D1 mutation, other-bucket change, billing change or browser use occurred.
