# Reading completeness remediation

Date: 2026-11-15. Status: deployed after local review and pre-deployment verification. The local remediation evidence below is retained as history; the approved hosted release is recorded at the end. This report supersedes the remediation status of the historical visual audit; the audit itself remains preserved.

## Corrected content and presentation

The Bible companions supply attributed surviving original-language or transmitted witnesses and paired Roman readings for every non-omitted reference in the frozen 84-book WEB collection. Thirty explicit omission records (25 Sirach entries and five NT entries) remain omissions. Numeric aliases do not inflate this canonical inventory. All 31,061 prior original objects and 31,100 KJV translation objects remain unchanged; corrected Roman aids, new witnesses and qere variants are additive.

Robinson–Pierpont 2018 Majority Greek supplies all 7,953 non-omitted NT references, including the previously flagged Matthew and John phrases; SBLGNT remains available as a separate alternative. Brenton Greek supplies 5,582 additional-book readings with source ranges and edition differences recorded. Seventeen reviewed Hebrew boundary gaps are recovered. Where an earlier-language body is unavailable, Latin is explicitly identified: 874 Clementine IV Esdras readings, 70 restored Bensly 1875 readings and Clementine Nehemiah 7:68. A filled witness slot does not assert exact word identity between independently transmitted editions.

Independent review of the additional-book mappings corrected neighboring clauses and cross-chapter boundaries, including Judith, Tobit, Wisdom, Sirach, Baruch, Maccabees and Prayer of Manasseh. All 5,582 Greek bodies and their Roman aids match their declared source ranges with no overlapping source characters; independently chosen semantic sentinels cover all 17 imported Greek books. All 19 Bensly scan pages were reviewed independently against the 70 restored Latin bodies, including editorial brackets, daggers and genuine differences from WEB.

The older pinned WEB export itself contains an incomplete English sentence at 2 Esdras 7:36. The publisher's official current WEB Classic edition supplies the complete sentence, including “The furnace of hell will be shown.” The complete 944-reference 2 Esdras book is therefore supplied as a separately labelled preferred English companion, rather than synthesizing a sentence from footnotes or mixing editions. Every body agrees between independently parsed publisher USFX and USFM exports. Its 90 footnotes and one cross-reference remain separately stored and are visible on their corresponding detail pages. The complete frozen older text and its notes remain available for comparison, with visible edition names.

Hebrew consonantal waw is restored in 386 Roman readings (412 consonants); initial Greek diphthong rough breathing is corrected in 2,280 verses. Source-backed vocalized qere is preferred where present, with written ketiv preserved as an alternative: 1,106 numbered verse pairs plus two heading pairs expose all 1,260 source qere annotations. Mixed Hebrew/Aramaic source morphology is explicitly noted at Genesis 31:47 and Daniel 2:4. Roman aids remain mechanically derived reading aids, without expert pronunciation certification.

All 138 stored English Psalm headings render before their corresponding verse, including later chapter pages. Sixty-three complete standalone Hebrew titles have paired Roman text; two retain separate qere heading witnesses. Fifty-three other Hebrew titles remain embedded in their complete verse bodies because an independently reviewed prefix split is unavailable. Display spacing restores all 219 legacy joins across paragraph/poetry blocks, musical pauses and inline notes. An independent audit of all 37,654 canonical English bodies found zero differences against normalized frozen USFX after these display separators; stored strings and checksums remain intact.

The bundled Noto Serif Hebrew font covers all 79 displayed Hebrew codepoints, including U+05BA. HarfBuzz 15 shaped 24,315 readings / 24,319 lines with zero missing glyphs. CSS applies the local font to Hebrew and Aramaic reading surfaces, and its served bytes match the pinned font.

All 112 unnumbered Quran openings now have Arabic, Roman and English layers, with source-backed reuse from numbered 1:1 clearly identified. Surah 9 has no added basmala and numbered ayah identities remain unchanged. All 22,537 prior companion strings remain intact.

Chapter pages state the visible verse/ayah range and place continuation links near the chapter heading, preventing a first page of a long chapter from appearing complete.

## Interpretations

Matthew Henry's Concise Commentary adds 4,047 distinct source passages covering 30,995 Bible references, stored once with explicit relations to their actual verse or chapter scope. Independent review removed nine false associations caused by two source-index/prose-heading discrepancies. Its public-domain source is a historical Protestant commentary on the 66-book collection; it does not cover the eighteen additional WEB books or match the number/diversity of Gita's commentators.

Tazkirul Quran adds 1,952 independent tafsir passages covering all 6,236 numbered ayahs exactly once. There are 1,477 groups covering multiple ayahs, displayed as shared ranges rather than pretending to be distinct per-verse essays. The publisher's copyright-free grant is pinned; the digital transcript and printed publisher edition remain separately identified. The source API capped some verse lists, so 284 additional exact-reference lookups verify all group relations. Existing translator notes retain their proper labels.

## Preservation and verification

Manifest `reading-layers-a700bf362891e483384ec96e` imported successfully twice: **31 companion revisions, 154,486 units and 185,718 relations**. Both runs compare every staged field with stored data and verify that the previous corpus, schema/grants and unrelated sentinel remain unchanged. Imports target only guarded disposable loopback PostgreSQL and create additive immutable revisions. Old D1, hosted PostgreSQL/Unspammed, deployment bindings and billing are untouched. No browser, push or deployment is used in this remediation.

Relevant independent evidence:

- `research/corpus-model/bible-transliteration-repair.json`
- `research/corpus-model/bible-lxx-independent-review.json`
- `research/corpus-model/bible-witness-recovery-verification.json`
- `research/corpus-model/bensly-independent-review.json`
- `research/corpus-model/quran-reading-repair-verification.json`
- `research/corpus-model/hebrew-font-verification.json`

All **80 Node tests**, **48 Python regressions**, TypeScript, ESLint and the production build pass. The independent final audit passed **434,751 assertions across 458 read-only loopback HTTP requests**, including:

- 130 detail pages with 378 exact main representations and 290 attributed interpretations.
- 7,510 numbered chapter cards and 22,521 exact card representations, including all 944 current WEB 2 Esdras bodies.
- All 112 unnumbered Quran openings and all 138 stored Psalm headings, with 63 Hebrew and two qere heading pairs.
- All 91 current-English footnotes/cross-reference notes, visible under the corresponding edition in main English and comparison sections.
- Corrected clause-boundary/transliteration examples, Latin witness labels, shared commentary ranges, chapter continuation, 129 search readings and eight raw source pages.
- All 47 Gita chapter-one cards and Gita 1:1 continuity.

The permanent detailed receipt is `research/corpus-model/reading-completeness-final-verification.json`; consolidated check and receipt hashes are in `research/corpus-model/reading-completeness-remediation.json`. This verifies source fidelity and actual server-rendered text; it is not a browser layout or expert pronunciation/theological certification.

The preview remains at **http://100.103.235.35:5175/texts** (tailnet IP) and http://localhost:5175/texts. Tablet-IP HTTP checks returned 200 for the library, Bible and Quran details and byte-identical bundled font. Local user review is required before any later push/deployment under AGENTS.md. No hosted companion import was performed.

Remaining source limits are explicit: thirty genuine WEB omission records stay empty; Latin is labelled as a transmitted witness where an earlier-language form is unavailable; different Greek/Latin/English editions retain genuine textual differences. Bible commentary covers the 66-book collection and has no invented coverage for the eighteen additional books. The Quran has one independently attributed complete tafsir, rather than a claim to the number or diversity of Gita's interpretations.

## Approved hosted release

The user's “ok deploy now” instruction approved the reviewed local changes for release. The complete manifest `reading-layers-a700bf362891e483384ec96e` is now installed in hosted PostgreSQL: 31 companion revisions, 154,486 units and 185,718 relations. Every staged field was compared before each batch commit; final whole-package counts and all 739,234 prior-row fingerprints matched. Schema, grants, outside catalogs, Unspammed and old D1 were preserved. No billing or allocation setting changed.

Large TLS transfers repeatedly failed across clients and endpoints, so the import used small verified transactions and exact reconciliation on fresh certificate-verified connections. Completed companion batches were retained across interruptions; no old row was replaced or deleted. The successful completing receipt verifies the entire package, including rows committed by earlier attempts. Evidence: `research/corpus-model/reading-layers-hosted-import.json`.

Pre-deployment integration exposed a slow whole-catalogue navigation plan on the hosted database. The reader now materializes only the selected anchor editions' IDs and positions before resolving navigation; exact and section reads retain their selective plans. No schema change was needed. The measured query improved from 1,825.664 ms to 300.682 ms, and complete ordered catalogue values matched the original SQL across 44,607 references. All 80 Node tests, TypeScript, ESLint and the rebuilt production bundle passed. The real hosted reader passed selected Hebrew/Aramaic/Greek/Latin and current-WEB verse reads, chapter cards, Quran openings and interpretations, plus the Gita V3 passage API, before publication.

The private PostgreSQL Worker binding was configured and Cloudflare acknowledged deployment version `fc1d426e-8057-4b59-ad2c-921ced858f51` at **https://openartha.rittmang.xyz/texts** on November 15 Pacific / November 16 UTC. Build digest: `c250212f4b2d1fa1e8c471e70f4c90dd0fa12fdf8e8b69d6c8e7287414775797`; upload: 1,125.15 KiB gzip. The existing Gita alias remains configured. No browser, post-deployment HTTP/database checks or Git push were performed, following AGENTS.md.

Release receipts: `research/corpus-model/reading-layers-deployment.json`, `reading-layers-hosted-predeployment-verification.json`, and `hosted-navigation-equivalence.json`. Earlier local-only statements in this report describe the preceding remediation milestone, not the completed release.
