# Quran reading completeness repair

Date: 2026-11-15. Owner: `/root/repair_quran_layers`. Scope: source acquisition, importable companions, offline verification and read-only loopback HTTP verification. No database writes, browser use, application renderer changes, push or deployment were performed by this worker. The primary worker integrates the application and disposable local database.

## Completed data repairs

| Content | Before | Importable companion after repair |
| --- | --- | --- |
| Numbered ayahs | 6,236 Arabic/Roman/Noor/Rowwad readings | Same numbered readings; all **22,537 existing Roman/English/note strings** independently checked against raw source inputs. |
| Unnumbered opening basmalas | 112 Arabic-only openings | **112 Roman/English/parallel-English/note companions**, attached to the existing exact Tanzil source keys. Arabic stays in the original units. |
| Independent English commentary | None | **Tazkirul Quran**, **1,952 unique commentary groups** covering **all 6,236 numbered ayahs exactly once**. |

The opening companions retain `context: "chapter-opening"` and `isUnnumbered: true`. They reuse the separately attributed basmala witnesses at 1:1, preserving translator note markers and their note bodies. They do not introduce ayah zero, renumber verses, add an opening to surah 9, or replace surah 1's numbered 1:1. Tanzil's initial ba shadda at the openings of 95 and 97 remains verbatim in the existing source units, and those companions disclose the orthographic witness difference.

## Commentary rights and fidelity

Tazkirul Quran is by **Maulana Wahiduddin Khan**, translated into English by **Prof. Farida Khanam**. The primary Goodword Books/CPS publisher PDF identifies first publication in 2011 and reprint in 2024, ISBN 978-81-7898-746-0. PDF page **5** states:

> This translation and commentary of the Quran is copyright free

Source: <https://www.cpsglobal.org/sites/default/files/2025-01/Quran-Commentary.pdf>. Pinned PDF SHA-256: `e7a3c08bb0b4bac952f52fbfa6a553bd83b0ed2540b339c89da352147f3f6a71`. This is a primary publisher grant; neither Quran.com API access nor a scraper's software licence is used as a substitute for rights evidence. Other candidates whose resource pages lacked copyright information were not imported on that basis.

The digital commentary is Quran.com API resource **817**, slug `tazkirul-quran-en`. All **2,351** raw source inputs are pinned: the publisher PDF, 114 chapter responses, 1,952 group responses and 284 supplementary reference lookups. Every group's exact original HTML is retained alongside its plaintext display projection. Independent verification checked that every non-whitespace text character survives that projection.

There are **1,477 multi-ayah groups**, with a maximum of **33 references** in one group. The companion stores one body per source group and explicit relations, instead of repeating the passage as apparently independent verse commentaries. The first group at 1:2–1:7, for example, is one passage linked to all six references.

During verification, the API's `verses` object proved capped at **10 references** even when the group was longer. Naively importing it would have lost **284 references**. The acquisition retrieves every otherwise-unlisted reference individually and requires its exact source HTML and initial reference mapping to identify the same group. Full, non-overlapping source coverage is then checked against the existing 6,236 numbered ayahs. No range is silently extended based on adjacent wording alone.

The PDF and API are distinct transcript witnesses. Sample comparison confirms the work and authorship, but some edition wording differs; for example, the opening commentary's API text says “constitute a supplication” while the 2024 PDF says “constitutes a supplication”. The API wording is preserved. This audit does not claim word-for-word comparison of the complete 1,794-page publisher PDF with the API corpus.

## Verification

Passed locally:

- `python3 scripts/reading-layers/quran.py --check` — exact reproduction, numbered source strings, all 112 basmala boundaries and offset sentinels.
- `python3 scripts/reading-layers/quran-tafsir.py --check` — exact reproduction, all 2,351 pinned checksums, all 1,952 source bodies, group mappings and complete ayah coverage.
- Independent raw-source parse, without calling either artifact builder — all 22,537 existing source strings, 112 openings, 1,952 raw HTML bodies, 284 supplementary lookups, and all 6,236 unique reference targets passed. Receipt: `research/corpus-model/quran-reading-repair-verification.json`.
- Focused Node regression checks cover unnumbered openings, surah 9 absence, preserved numbering and full independent commentary mappings. No raw work-cache files or Python installation are required by these normal project tests.
- Python compile and focused ESLint passed.
- Read-only HTTP SSR parsing against the repaired local preview passed all **114 Quran chapter starts**, **112 complete opening basmalas**, **3,997 numbered cards** with **11,991 exact representations**, complete chapter 2 pagination, and eight verse detail/commentary samples. The targeted run made 127 requests and 381,859 assertions, including the independent raw-source checks. Interim receipt: `work/reading-layers/quran-current-preview-http-verification.json`. The maintained cross-text verifier is `scripts/reading-layers/verify-pages.py`; its final integration receipt is tracked by the primary repair report.

Artifacts: `corpus/reading-layers/quran.json`, `corpus/reading-layers/quran-tafsir.json`. Source contract and reproduction: `corpus/reading-layers/quran.md`, `corpus/reading-layers/quran-tafsir.md`.

The existing Quran Roman witness remains explicitly machine-generated and has not acquired a qualified recitation review through these data and source checks. The repair supplies the missing opening layers and one complete independently published tafsir; it does not claim Gita-equivalent numbers of commentary editions.
