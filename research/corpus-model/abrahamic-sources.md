# Abrahamic real-source import experiment

Status: acquired and imported locally on November 14, 2026. The importer uses only Node.js built-ins and Python's standard-library XML parser. No application files, database bindings, Cloudflare services, account plans, or deployments were changed.

## Reproduce

```sh
pnpm exec node scripts/corpus-lab/import-abrahamic.mjs --acquire
pnpm exec node scripts/corpus-lab/import-abrahamic.mjs
pnpm exec node scripts/corpus-lab/verify-abrahamic.mjs
```

The first command explicitly acquires missing files. The other commands run offline. All seven requested URLs, source revisions, rights URLs, and exact expected SHA-256 values are pinned in tracked `scripts/corpus-lab/import-abrahamic.mjs`, independently of the ignored cache. Acquisition saves exact response bytes and `work/corpus-model/sources/abrahamic/sources.lock.json`. Import verifies both this lock against the tracked pins and every raw-file checksum. Changed upstream bytes or corrupted cached bytes fail closed. A cache containing corrupted bytes is never silently replaced.

The two exports are `acquireAbrahamicSources()` and `importAbrahamicSources()`. The latter returns the common importer-contract dataset array; it performs no network requests. XML is parsed by the adjacent `import-abrahamic.py`. Source display text is never Unicode-normalized.

## Complete editions and exact scope

| Dataset | Complete acquired/imported scope | Imported records |
|---|---|---:|
| `bible-web-usfx` | The pinned WEB source's **84 scriptural books**, plus its entire preface and glossary; 86 source book containers, 1,391 chapters, 37,654 source verse markers, 2,514 footnotes, 358 cross-reference notes, 139 Psalm superscriptions | 59,142 |
| `quran-tanzil-uthmani` | Complete Tanzil Uthmani 1.1 Arabic Qur'an: 114 surahs, 6,236 numbered ayahs, all 112 source-provided unnumbered basmalas; metadata for 30 juzs, 240 hizb quarters, 7 manzils, 556 rukus, 604 Madani pages, 15 sajda markers | 6,348 |
| `hebrew-oshb-ruth` | The complete Hebrew book of Ruth from OSHB/WLC: 4 chapters, 85 verses, 1,306 annotated words including qere, 269 punctuation/section markers, 36 editorial/variant notes, 13 ketiv/qere variants | 132 |

This is a complete source edition of the Bible rather than an assumed Protestant 66-book canon. It does **not** establish a universal Bible canon, cross-canon equivalences, or scholarly correctness of every passage. Hebrew coverage is explicitly the complete book of Ruth, **not** the full Tanakh, Talmud, or Jewish liturgical literature. Qur'an translations, tafsir, recitations, timings, and alternative readings are outside this acquisition.

## Source and rights evidence

### World English Bible

- Source repository revision: [`seven1m/open-bibles` at `8b330654ade69f7c96268c761da18dc83a1f49b7`](https://github.com/seven1m/open-bibles/tree/8b330654ade69f7c96268c761da18dc83a1f49b7).
- Raw source: [`eng-web.usfx.xml`](https://raw.githubusercontent.com/seven1m/open-bibles/8b330654ade69f7c96268c761da18dc83a1f49b7/eng-web.usfx.xml).
- SHA-256: `5ffa2626f170a109a4a96afc90775c06f0821cb4ba81ed34e63663e085708d68`.
- The same pinned [README rights catalog](https://raw.githubusercontent.com/seven1m/open-bibles/8b330654ade69f7c96268c761da18dc83a1f49b7/README.md) identifies WEB as **public domain**; its exact raw bytes are also cached and pinned.
- Direct eBible archive acquisition returned HTTP 403 during source investigation. The experiment therefore uses this commit-pinned public mirror, not an unverified later eBible release.

The reading projection preserves every **nonblank XML text node** exactly and in source order, including all source front/back matter, headings, superscriptions, notes, and inline text. XML whitespace-only nodes are excluded by an explicit projection policy. Inline element/attribute spans remain in record metadata. Verse/layout/note boundaries split the content stream; one verse can therefore realize multiple content records, and a paragraph or poetry block can span several verses. Text is not copied to give it another citation.

All 37,654 verse-marker identities are counted against a fixed, independently inventoried per-book table. Concatenating imported record text exactly equals the independently extracted substantive source XML text stream; both SHA-256 values are `27ce0adfb8e15c586048ff9611296ff1a9f58827e9db06cead0cc7ef4eb36285`. This establishes source text coverage; it does not claim full USFX semantic implementation or byte-for-byte reconstruction of XML markup.

There are five source joined verse labels and 30 genuinely empty source verse readings. For example, `SIR 26:19-27` contains a note saying that the verses are omitted, but no scripture text. The empty reading is an omission; its explanatory footnote is an independently cited note related to the passage. Joined nonempty bodies preserve one grouped source passage and mark individual verse aliases **partial**, because the source supplies no internal verse boundary. `S3Y 1:55` and `1:56` have actual source printed labels `56` and `55`; their canonical source citations and printed citations remain separate. No alternate boundaries are fabricated.

Non-text empty layout markers are not reconstructed by the display projection. Complete raw XML is retained as the archival source; this archive alone is not presented as semantic support for every possible USFX feature. Source-order layout IDs are local to this immutable revision.

### Qur'an / Tanzil

- [Exact original XML request](https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=xml&agree=true): **Tanzil Uthmani Version 1.1**.
- Raw text SHA-256: `203f0f1bf3158b1e5be4ab9f8f6870e570aab6d9a626fe6192a70b75d4afe0fd`.
- [Original metadata XML](https://tanzil.net/res/text/metadata/quran-data.xml), version 1.0, SHA-256 `8867c1d88191472adec9db694b3cd9f135b1a2ef580574d32cf888dcb22c5c7a`.
- Text [rights evidence](https://tanzil.net/docs/text_license): the source notice says CC BY 3.0 and explicitly requires **verbatim text**, attribution and a link to Tanzil, and preservation of its complete copyright notice. The full original comment is retained verbatim in `dataset.metadata.copyrightNotice`; it must survive in every substantial derived output. This is an attributed local research import, not public release approval.
- The metadata file separately declares copyright `(C) 2008-2009 Tanzil.info` and license `cc-by`; it does not specify a CC version, and the importer does not invent one.
- These original endpoints have upstream versions but no commit-addressed snapshot URL. The tracked expected hashes pin this acquisition and intentionally reject future changed responses. Other two source repositories use actual commit-pinned URLs.

Ayah and basmala strings are retained as exact parsed XML attributes; no character or mark is removed. The 112 unnumbered basmalas occur before the first ayah of surahs 2–114 except surah 9. They are separate ordered paratext, never fabricated ayah zero. Surah 1's numbered basmala remains ayah 1:1. Source surah metadata and every supplied division boundary are retained as structured metadata as well as queryable alternate references. Sixty full hizbs are derived from the source's 240 quarter indices by `floor((quarter - 1) / 4) + 1`, explicitly labeled as derived.

A fixed independent 114-surah ayah-count table agrees with both parsed text and the separately acquired source metadata. It totals 6,236. Independent opening/final Arabic sentinels, contiguous surah/ayah IDs, source attribute vocabulary, division inventories/boundaries, and basmala distribution are checked. Ordered numbered-ayah text SHA-256 (newline separated): `fc41b8ef000861bec5e4bdc734084099e4e7344359148aea3ae21b8883d841ac`.

**Real single-tree counterexample:** Juz 1 covers `1:1–2:141`, while surah 2 covers `2:1–2:286`. Their content intervals overlap, and neither contains the other. Both divisions are genuine imported source data. An ownership tree alone cannot preserve both; independent reference mappings can. Madani page 2 independently resolves to exactly `2:1–2:5`.

These are the supplied metadata edition's division conventions, not universal reference truth. No claim is made to Qur'anic alternative reading, word segmentation, recitation, or tajwid support.

### Hebrew / OSHB Westminster Leningrad Codex Ruth

- Repository revision: [`openscriptures/morphhb` at `db6c5c9b46b8f39346f10915ddb1a70dcd429901`](https://github.com/openscriptures/morphhb/tree/db6c5c9b46b8f39346f10915ddb1a70dcd429901).
- Raw source: [`wlc/Ruth.xml`](https://raw.githubusercontent.com/openscriptures/morphhb/db6c5c9b46b8f39346f10915ddb1a70dcd429901/wlc/Ruth.xml).
- SHA-256: `fb6a2660383c7176941cb87b2be182ef634b66d49d057635869f4d9cb1f0a11e`.
- Exact pinned [LICENSE](https://raw.githubusercontent.com/openscriptures/morphhb/db6c5c9b46b8f39346f10915ddb1a70dcd429901/LICENSE.md) and README are saved alongside it. WLC Hebrew text is **public domain**; OSHB morphological/lemma additions and annotations are **CC BY 4.0**.
- Required attribution retained: **“Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb”.**

The base verse retains its ketiv text. Editorial notes, ketiv catchword, and qere reading remain separate ordered records. Every word's immutable source ID, lemma, morphology, extra attributes, cantillation and vowel marks are preserved. `oshb-word` references resolve exact UTF-16 slices of all 1,306 source words; source metadata spans separately declare Unicode code-point offsets. Word spacing is an explicit display projection, retaining original morpheme `/` separators and punctuation/maqaf. Original XML remains authoritative for indentation/serialization.

The 13 real variants include two qere without a catchword and the explicit empty qere in **Ruth 3:12**. The empty qere is an independently referenced omission related by `qere_of` to the base verse; the base verse itself remains present. No unambiguous base-word alignment is invented when the source only gives a verse and catchword.

Fixed independent chapter counts are `[22, 23, 18, 22]`. All source word IDs are unique and exactly match the imported set; sorted ID-set SHA-256 is `b134a919bfdf863b1d660c0a367a94ec0192a8e9112757d5118b01aabcff6bbb`. A separate source leaf multiset comparison verifies exact word/punctuation/catchword text and every attribute against imported text slices, rather than trusting the same parser's verse count alone.

## Verification performed

The focused verifier rebuilds an in-memory instance of the shared six-table model and checks deterministic repeated offline imports, actual juz/page lookup, the empty qere independently of its base verse, exact morphology word slicing, the real joined omitted verses, and swapped printed verse labels. The root experiment additionally verifies complete dataset reconstruction, every imported reference, navigation, local SQLite integrity, and portable export/rebuild.

A manual corruption test appended bytes to the cached pinned OSHB README: offline import rejected the checksum mismatch, and original bytes were restored in `finally`. Deleting that one cached file and rerunning explicit acquisition fetched the expected bytes from the pinned commit URL and passed the checksum. No source-change allowance or mutable lock update was introduced.

These checks establish structural preservation of the stated real editions. They do not replace specialist textual/rights review, full manuscript/apparatus tests, alternative canon/versification imports, language-specific search validation, or production performance and Workers Free quota assessment.
