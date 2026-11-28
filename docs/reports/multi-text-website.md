# Multi-text website verification

Verified 2026-11-14 local time (2026-11-15 UTC). Local implementation only; no push or deployment.

## Result

The homepage and shared navigation lead to `/texts`. Eight religious texts have independent landing pages in the existing Gita visual system. Five works offer reading; the other three have publication-status pages without exposing their stored text. The Iliad and Aeneid are retained as structural fixtures in storage and the immutable API release, and are excluded from website routes, discovery and the sitemap.

| Page | Available reading |
| --- | --- |
| `/gita` | Existing 700-verse reader, translations and commentaries retained |
| `/bible` | Complete supplied World English Bible; 84 scriptural books, preface, glossary and notes |
| `/quran` | Tanzil Uthmani 1.1; 114 surahs, 6,236 numbered ayahs, 112 separate opening basmalas |
| `/hebrew-bible` | Ruth only; four chapters, 85 verses |
| `/ashtavakragita` | Complete supplied Sanskrit IAST transcription; 20 chapters, 298 printed verse references |
| `/valmiki-ramayana` | Availability/source-review page |
| `/ramcharitmanas` | Availability/source-review page |
| `/diamond-sutra` | Availability/source-review page |

New public readers provide section and exact-passage URLs, previous/next navigation, paginated literal Unicode search, complete source-order browsing, individual source records, checksums, source links and edition-specific notices. Arabic and Hebrew use explicit language and RTL attributes. The Sources, Open Data and sitemap pages include the reading editions. No Gita data, historical corpus release, database table, D1 resource or Unspammed resource was changed.

## Complete-verse correction

User review caught Genesis 1:1 rendered as two entries. The source stores two text fragments around an inline footnote about “Elohim.” The initial reader rendered each source fragment as a separate card. Its original audit checked exact fragments without asserting one complete reading per verse, so that audit passed while the reading behavior was wrong.

Numbered pages now group all fragments for a reference into one complete reading, joining the Bible’s exact source whitespace and preserving poetry line breaks. Notes are attached separately beneath the verse; every contributing source part remains linked with its checksum. Pagination selects up to 50 complete references, keeping a verse together across page boundaries. Combined printed verse labels appear once in chapter lists, and numeric alias URLs explain the source grouping. Bible search matches complete verse bodies and attached notes, including “God created” across the Genesis 1:1 fragment boundary. Source-order and individual-source pages retain the original records.

## Evidence

- `pnpm exec tsc --noEmit`, `pnpm lint`, `pnpm build`: passed.
- `pnpm test`: 69 passed, zero failures, including complete-verse/note/poetry and combined-label regressions.
- The immutable 197,999-byte navigation index retains all 1,531 API sections. The website selects its four new religious reading works, totaling 1,529 sections; release and revision pins match.
- Independent `python3 scripts/corpus-lab/verify-complete-verses.py`: **210,267 assertions**. Reconstructed all **37,654** canonical Bible verse bodies and **2,872** notes independently from raw USFX XML and matched them to all **55,286** stored text fragments. Checked omissions, five combined labels and all 17 numeric aliases. Over 86 loopback HTTP requests, compared 1,374 complete displayed verses and 371 attached notes, reconstructed 30 full chapters, and verified distinct complete search results. Includes Genesis 1:1, difficult multi-fragment prose/poetry, Psalm 119 over four pages, both source fragments, “God created” and “Elohim” searches.
- Independent `python3 scripts/corpus-lab/verify-reader-pages.py`: **9,013 assertions, 184 loopback HTTP requests, 981 exact Unicode text comparisons and all 1,529 website section-list links passed**. Visited all 84 Bible book indexes. Bible numbered/search semantics are covered by the separate semantic verifier above.
- Reconstructed Qur’an surah 2 across all six pages, including its separate opening basmala. Checked all eight landings, other reading works’ section/passage boundaries, source-record/source-order views, non-Bible search pagination, grouped Sanskrit references, RTL attributes, exact full Tanzil notice, SARIT attribution, invalid/repeated queries and restricted/unknown routes. Iliad/Aeneid routes return 404 and are absent from discovery and sitemap. Existing Gita root/chapter HTTP checks passed without querying D1.
- Built CSS served successfully and includes the new library and RTL typography rules. Built client JavaScript has no PostgreSQL URL or `OPENARTHA_DATABASE_URL` binding name.

Machine-readable receipts with implementation/input hashes: [complete-verses.json](../../research/corpus-model/complete-verses.json) and [reader-pages-corrected.json](../../research/corpus-model/reader-pages-corrected.json). The original [reader-pages.json](../../research/corpus-model/reader-pages.json) is preserved as historical evidence of the initial fragment-level audit, which missed the Bible grouping problem. Verification does not claim browser layout, hydration, production availability, every Bible chapter over HTTP or legacy D1 verse/commentary runtime coverage. All Bible source bodies were verified offline; HTTP covers the chapters and searches listed in the receipt. No browser, remote access or database writes were used.

## Local review and deployment

Review `http://localhost:5175/texts`; examples include `/bible/GEN/1`, `/bible/GEN/1/1`, `/bible?q=God+created`, `/quran/2` and `/hebrew-bible/Ruth/1/1`.

AGENTS.md requires local user review and confirmation before push/deployment. Production also needs the server-only PostgreSQL binding configured; it was not set or changed during this milestone. The original D1 remains alive.
