# Independent Bible Hebrew/Aramaic reader audit

Date: 2026-11-15. Scope: local preview, before any repair. Reviewer: independent `visual_bible_hebrew` subagent. No application code, corpus data or hosted database was changed.

## Result

The user’s completeness concern is supported. The sampled verse bodies are not generally CSS-truncated, but the Hebrew Roman aid loses consonants in a reproducible case, renders unpointed written variants as unpronounceable consonant strings, and omits source-backed Psalm headings from the numbered reader. One original Hebrew mark visibly renders as missing-glyph boxes in Chrome. Bible also has far fewer imported interpretations than Gita; that is a real content-coverage difference.

## Reproducible findings

| Priority | Finding | Example and evidence | Cause / limit |
| --- | --- | --- | --- |
| High | Roman aid drops consonantal waw before holam-haser. | `/bible/ISA/53/5` renders `mēʿăōnōṯênû`; `/bible/ECC/12/13` renders `miṣəōṯāyw`. Both source words contain waw + U+05BA, whose Unicode name is HEBREW POINT HOLAM HASER FOR VAV. | `scripts/reading-layers/bible.py:240` conflates U+05B9 and U+05BA, replacing the entire waw cluster with `ō`. The latter mark disambiguates consonantal waw and must not erase that consonant. All 386 canonical readings containing this mark encounter this branch; the raw OSHB source has 412 such tokens in 386 verses. This is a content defect, not a shorter legitimate translation. |
| High | Written-only ketiv is presented as a pronunciation aid without its vocalized qere. | `/bible/DAN/2/4` has Roman `lʿḇḏyḵ`; `/bible/DAN/2/5` has `lḵšḏyʾ`. The respective pinned XML notes contain vocalized qere `לְ/עַבְדָ֖/ךְ` and `לְ/כַשְׂדָּאֵ֔/י`. `/bible/RUT/3/12` has `ʾm`; its qere is explicitly empty, so inventing vowels would also be wrong. | `bible.py:97` skips every note and derives Roman only from the unpointed ketiv. There are 1,268 base ketiv words, all unpointed, across the source corpus; qere readings occur in 1,108 source verses. These counts describe source scope, not a claim that every case should be silently substituted. Preserve ketiv as a witness, expose variant evidence, and make a source-backed reading choice explicit. |
| High | Missing-glyph boxes in original script. | Actual desktop Chrome screenshot of `/bible/ISA/53/5` shows two visible X-box placeholders over/around the Hebrew word carrying U+05BA. See the screenshot below. | `.detail-original` and `.passage-original` in `app/globals.css:192` and `:225` list script fonts but do not guarantee a Hebrew font with all required marks. Browser-specific glyph coverage needs checking; raw strings and matching hashes cannot catch this. |
| Medium | Psalm superscriptions and acrostic headings are stored but absent from the numbered chapter/detail presentation. | `/bible/PSA/3` starts immediately with WEB verse 1, “Yahweh, how my adversaries have increased!” The publisher’s `<d>A Psalm by David, when he fled from Absalom his son.</d>` is absent. Corresponding Hebrew Masoretic `Ps.3.1` is also outside the companion selected for English verse 1, which correctly maps to `Ps.3.2`. | Raw WEB has 138 `<d>` headings across 117 Psalm chapters: 116 superscriptions outside Psalm 119, plus its 22 alphabetic headings. All 138 survive as stored `heading` units. The website selects only the canonical `bible-web` verse references, whereas these units realize `bible-web-layout`. `reader-data.ts` only adds unnumbered Quran basmalas to chapter output. This is reader omission, not loss from storage; Psalm numbering should not be “fixed” by attaching the superscription to the wrong verse. |
| Medium | English inline elements lose whitespace. | `/bible/PSA/3/2` displays `“There is no help for him in God.”Selah.` on both detail and chapter cards. | Raw WEB puts a newline before `<qs>Selah.</qs>` after an inline footnote. Importer `append()` discards whitespace-only nodes and `reading-groups.ts:39` joins source parts with an empty separator. Recover a display boundary from source structure without mutating exact raw records. |
| Low | Mixed-language passages are labelled only Hebrew. | `/bible/DAN/2/4` switches to Aramaic after the opening clause but is labelled `HEBREW`, `lang=he`, Roman `he-Latn`. `/bible/GEN/31/47` likewise includes Aramaic words. | OSHB morphology marks both H and A in these two source verses; `bible.py:109` labels Aramaic only when the whole set is exactly `{A}`. This is a metadata/presentation limitation, not missing original words. |

## Exact Psalm 3 source → storage → render trace

1. `work/corpus-model/sources/abrahamic/web.usfx.xml:16908` contains the English superscription before verse 1. The chapter marker precedes `<d>`; the heading has no verse marker.
2. `scripts/corpus-lab/import-abrahamic.py:106` emits it as `kind=heading`, source key `PSA:record:17287`, metadata `{book:"PSA",chapter:"3",sourceVerseLabel:null,block:"d-7544"}`. Its exact body includes the terminal newline.
3. The frozen SQLite and actual local PostgreSQL both contain unit `unit_ab7ec057179dad0d1200a56645138d0670e28ff08ffd49cb4bdcba6f02d54b3f` in Bible revision `rev_19c0a1eb583dc595c433139ab5c55be173c7cca6097a9783a0c6997f8c44e80b`.
4. Its realization is `bible-web-layout`, path `["PSA","d-7544"]`, not a numbered `bible-web` verse. The read-only PostgreSQL query independently confirmed this retained body and reference.
5. `app/lib/reader-data.ts:80` requests `work.defaultSystem`, groups its numbered references, and adds only Quran-specific unnumbered openings. `/bible/PSA/3` renders eight verse cards, with no superscription/opening. `/bible/PSA/3/1` has no superscription either. The correct remedy is a separately labelled unnumbered source-backed heading, including its Hebrew/Roman witness where independently aligned.

## Sources deliberately missing versus UI defects

- `/bible/NUM/26/1` has no original or Roman aid because its first phrase crosses source verse boundaries. The page explicitly says so; the English remains complete. This is a withheld mapping, not clipping. The current manifest has 23 explicitly withheld mappings, including 18 Hebrew boundary/overlap cases and five Greek cases. They need editorial alignment rather than copying a neighbouring verse wholesale.
- The companion manifest covers 31,061 original/Roman pairs among 37,654 canonical Bible readings; 6,593 lack these layers. Most of that remaining inventory is outside this Hebrew audit’s book scope. The Greek/deuterocanonical reviewer should assess that coverage separately.
- `/bible/GEN/31/55` correctly shows Masoretic `GEN/32/1` and matching WEB English; `/bible/PSA/3/1` correctly shows Masoretic `PSA/3/2`. Different reference numbers alone are not evidence of corruption.
- Raw Hebrew slashes are source morpheme separators, not missing letters or HTML delimiters. `GEN/1/1`, for example, visibly contains `בְּ/רֵאשִׁ֖ית` and article prefixes. They are preserved intentionally and removed in Roman. A cleaned reading display could omit these separators while keeping the exact original record/source trail. Section letters and cantillation similarly need explicit display policy, not deletion from canonical storage.
- Gita 1.1 has 30 interpretation readings. Sampled Bible pages have WEB plus KJV, sometimes a WEB footnote, and no independent imported commentary. Matching the page layout cannot supply that absent content. The current comparison title mentions commentaries even when only translations exist.

## Browser method and actual screenshots

The user explicitly authorized browser review for this audit. A dedicated T3 tab was opened with `reuseExistingTab:false`; no other reviewer’s tab was used. Three `preview_snapshot(includeImage:true,save:true)` calls failed with `Preview automation snapshot timed out after 15000ms.` Navigation and rendered-DOM evaluation worked.

After these repeated failures, an isolated headless Google Chrome process captured desktop pages at 1440×2400; all listed screenshots were actually opened with `view_image`. Mobile screenshots were recaptured through Chrome DevTools device emulation at 390 CSS pixels because plain `--window-size=390,...` produced a misleading cropped image. The initial cropped mobile captures are superseded and must not be used as evidence of missing text. Each Chrome profile was temporary and closed.

- [Gita 1.1 baseline](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/hebrew-audit/gita-1-1-desktop.png)
- [Daniel 2.5: unvocalized ketiv and consonant-only Roman](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/hebrew-audit/dan-2-5-desktop.png)
- [Isaiah 53.5: missing-glyph boxes and dropped Roman waw](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/hebrew-audit/isa-53-5-desktop.png)
- [Psalm 3 chapter: superscription absent and Selah spacing](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/hebrew-audit/psa-3-chapter-desktop.png)
- [Genesis 31.47: true mobile viewport](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/hebrew-audit/gen-31-47-mobile-true.png)
- [Numbers 26.1: true mobile viewport and explicit layer gap](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/hebrew-audit/num-26-1-mobile-true.png)

The true mobile screenshots show full wrapped bodies rather than the broad clipping in the superseded captures. Browser DOM at 390×844 found only ~1px horizontal overflow on Genesis 31.47’s next-navigation link, not omitted verse content. In inspected original/Roman/English bodies, line-clamp and max-height were unset and no content-height clipping occurred. The Isaiah missing-glyph defect remains visible on desktop independently of mobile sizing.

## Sample inventory

Rendered detail pages: Gita 1.1; Bible GEN 1.1, 1.2, 31.47, 31.55; EXO 20.2; NUM 26.1; RUT 1.1, 3.12; PSA 3.1, 3.2, 119.1; DAN 2.4, 2.5; ISA 53.5; ECC 12.13. This covers short/long prose, poetry, renumbering, wholly Aramaic, mixed language, source variants and a withheld split boundary.

Rendered chapter pages: Gita 1; Bible GEN 1, PSA 3, PSA 119, DAN 2, NUM 26. Desktop had two equal columns. Mobile had one column. Psalm 119 correctly displays 50 of 176 verses with a “Continue reading” cursor link; this is pagination, not loss of the remaining 126 verses.

DOM evidence is saved at [dom-evidence.json](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/hebrew-audit/dom-evidence.json). This audit does not certify scholarly transliteration/pronunciation accuracy for all words, or assert that internal checksum equality proves editorial correctness.
