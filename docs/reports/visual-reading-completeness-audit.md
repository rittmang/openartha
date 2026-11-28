# Independent reading-completeness audit

Date: 2026-11-15. Status: all three independent reviews complete; content and rendering defects confirmed.

The newer readers do not yet have the Gita reader's content completeness. This is a combination of absent source coverage, mismatched textual witnesses, transliteration defects, omitted reading context and a much smaller interpretation collection. The sampled numbered Quran verses are complete; their short passages must not be confused with truncation.

The user explicitly requested independent subagents using a browser. That instruction overrides the repository's default browser restriction for this audit. Three independent reviewers covered Bible Hebrew/Aramaic, Bible Greek/additional books, and Quran, each comparing the actual reader with Gita. They actually inspected 20 desktop/mobile screenshots in addition to browser page/layout inspection and full artifact/source inventories. No corpus, database, application or deployment changes are part of this review.

## Coverage across the complete stored artifacts

| Reader | Canonical references | Original and Roman coverage | English and interpretations |
| --- | ---: | --- | --- |
| Gita | 700 | Existing Sanskrit/IAST corpus | Existing translations and commentary collection; the visual comparison at 1:1 shows 30 available readings. |
| Bible | 37,654 | 31,061 pairs; 6,593 references lack both | WEB primary; 31,100 KJV comparison readings; source notes where supplied; no independent commentary edition imported. |
| Quran | 6,236 numbered ayahs | Arabic and Roman at every numbered ayah | Two English translations at every numbered ayah; translator notes at 2,568 ayahs; no independent tafsir imported. |

Bible's 6,593 absent pairs comprise:

- **6,551** references across the edition's 18 additional books: no corresponding original-language source is imported at all.
- **18** Hebrew/Aramaic references withheld because of partial or disputed boundaries.
- **24** New Testament references with absent Greek, source omissions or incompatible verse boundaries. These are not all equivalent problems.

These counts use canonical source readings, not numeric aliases of joined verses. Quran's Arabic is in its base Tanzil revision, rather than duplicated in the companion JSON.

## Confirmed defects and gaps

1. **The displayed Bible Greek is not consistently the text represented by WEB English.** The selected SBLGNT is an independent critical witness. At Matthew 6:13 it lacks the kingdom/power/glory doxology present in WEB; Matthew 5:44 and John 5:3 have additional differences. The existing general witness notice does not make the three displayed layers textually equivalent. A faithful reader needs explicit variation/alignment data or a better matched Greek witness, with the separate witness retained and attributed.
2. **There are genuine transliteration bugs.** Hebrew HOLAM HASER FOR VAV (U+05BA) is treated as vowel-only waw, dropping a consonant in 412 tokens across 386 readings; examples include Isaiah 53:5 and Ecclesiastes 12:13. Greek rough breathing on the second member of a diphthong is emitted in the middle: Matthew 6:9 has `ohytōs` for Οὕτως rather than a conventional `houtōs`. The pattern occurs 2,985 times across 2,280 verses. These counts identify affected code paths, not a claim of complete linguistic review.
3. **Some Hebrew Roman output cannot serve as a pronunciation aid.** The chosen ketiv witness contains unpointed written forms; pointed qere reading variants are skipped. Daniel 2:4–5 visibly contains consonant strings such as `lʿḇḏyḵ` and `lḵšḏyʾ`. A repaired reading aid must distinguish ketiv from qere, preserve both witnesses and identify which one is transliterated; it must not invent vowels.
4. **Psalm superscriptions disappear from the numbered reader.** All 138 stored Psalm headings are missing from numbered chapter presentation: 116 superscriptions and Psalm 119's 22 alphabet headings. Psalm 3's WEB heading, “A Psalm by David, when he fled from Absalom his son,” is stored but absent from its chapter view. Its Hebrew counterpart is outside the English verse-1 alignment. Source preservation alone did not preserve the reading experience. Poetry joins can also glue fragments, such as `God.”Selah.` at Psalm 3:2.
5. **Quran chapter-opening basmalas have incomplete layers.** All 112 unnumbered opening records show Arabic only. The numbered basmala at 1:1 already has Roman and English; chapter openings should be represented explicitly with their own source-backed alignment, without creating an extra numbered ayah or adding a basmala to surah 9.
6. **Interpretation coverage is much smaller than Gita's.** Bible has WEB/KJV and source notes, while Quran has Noor/Rowwad translations and translator notes. Neither has an imported independent commentary/tafsir collection comparable to the Gita. Quran has no translator notes at 3,668 ayahs, although both translations remain present. Repeating the main translation in the interpretation panel does not add an independent witness.
7. **Some Hebrew marks are visibly missing in the browser.** Isaiah 53:5 shows X-box glyph placeholders at the U+05BA-bearing word. The current CSS font stack names Hebrew-capable fonts without guaranteeing an installed/bundled font covering the mark. A rendering repair needs actual glyph verification as well as source preservation.
8. **Long chapters can appear to stop early.** Quran 2 announces 286 ayahs but initially renders 50 cards, with continuation only below the final card. The remaining readings are available through pagination. The heading needs an explicit visible range and nearby continuation so a bounded page does not look like missing data.

Missing-layer examples include [Tobit 1:1](http://localhost:5175/bible/TOB/1/1), [Sirach 1:1](http://localhost:5175/bible/SIR/1/1), [Matthew 17:21](http://localhost:5175/bible/MAT/17/21) and [Numbers 26:1](http://localhost:5175/bible/NUM/26/1). Original-language sources are named textual witnesses, not a claim that one unique original survives for every book.

## Browser evidence and limits

The shared preview browser could navigate and evaluate rendered pages, but its screenshot command repeatedly failed with `Preview automation snapshot timed out after 15000ms`. Reviewers used isolated headless Google Chrome profiles to capture and actually inspect screenshots. They did not use the user's Chrome profile. Raw `--window-size=390` Chrome screenshots have a minimum-layout-width quirk, so those captures alone cannot establish application mobile overflow; viewport emulation/browser layout evidence must corroborate any mobile finding.

Long Quran 2:282 was checked with all Arabic, Roman and English present. Short readings such as Quran 2:1 and 36:1 are actual short ayahs. Reviewers recaptured mobile examples with CDP viewport emulation at a verified 390 CSS pixels; they wrap properly and do not show the broad clipping seen in the initial CLI captures. Genesis 31:47 has about 1px navigation overflow, not missing body text. The reviewed desktop detail/chapter text generally wraps rather than being clipped. Other missing original/Roman text is mostly absent from the data, not hidden by CSS. Sample visual inspection does not certify every verse, pronunciation tradition or translation.

The earlier automated checks primarily established that imported source strings, references and HTTP responses were preserved. They did not establish that a witness includes every phrase in another edition, that derived Roman output is linguistically correct, or that enough sources had been imported to match the Gita experience.

## Remediation order

1. Correct Hebrew/Greek transliteration and add independent linguistic examples, preserving original source bodies. Publish new companion revisions through the guarded additive path; do not overwrite immutable stored revisions. Guarantee font coverage for Hebrew marks and visually check the problem glyphs.
2. Restore Psalm superscriptions, poetry boundaries and complete basmala layers, using explicit non-verse records and source relations. Show pagination ranges and continuation near the heading. Verify chapter and individual reading views on desktop and mobile.
3. Align the Bible's original witnesses with the selected WEB readings at phrase boundaries. Record real omissions, additions and numbering differences per passage; display variants with their source rather than silently substituting another edition.
4. Acquire and verify the missing additional-book witnesses. Record the surviving language, recension and reference mapping per book; some books lack a surviving source-language original. “Original” must not hide that distinction. Generate Roman only from the identified reading witness.
5. Import properly attributable Bible commentary and Quran tafsir independently of translation notes. Specify the edition/author and verse coverage; do not manufacture commentary to fill empty panels.
6. Require a per-reference completeness inventory, source-to-source alignment review and independent browser regression examples before describing these readers as equivalent to Gita in content coverage.

Detailed independent reports:

- [Bible Hebrew and Aramaic](visual-bible-hebrew-audit.md)
- [Bible Greek and additional books](visual-bible-greek-audit.md)
- [Quran](visual-quran-audit.md)

Full stored coverage inventory: `work/reading-layers/visual-audit-coverage.json`. Review artifacts and screenshots remain under `work/reading-layers/visual-browser/` and `work/visual-audit/`. No content changes, hosted writes, push or deployment were performed for this audit.

Consolidated metadata receipt with input/report hashes: `research/corpus-model/visual-reading-completeness-audit.json`. Repairs above are documented follow-up work; the audit itself made no application or corpus changes.
