# Production Bible Hebrew/Aramaic visual recheck

Date: November 15, 2026 Pacific / November 16 UTC. Independent reviewer: `live_hebrew_visual_recheck`. Target: https://openartha.rittmang.xyz. Read-only production audit explicitly requested by the user; that request authorizes browser use for this audit despite the repository's default prohibition. No code, source data, database, credentials, infrastructure, or deployment was changed.

## Verdict

The successfully rendered Hebrew/Aramaic samples now contain their original, Roman, and English layers. The earlier Numbers 26:1 gap, Daniel qere readings, Isaiah missing glyphs/dropped consonantal waw, Psalm superscription omission, and Psalm 3:2 English word join are visibly repaired in the samples below. The chapter now follows Gita's verse-card presentation on desktop and narrow screens.

**I cannot confirm that production is consistently usable:** two navigation attempts returned Cloudflare **Error 1102, “Worker exceeded resource limits.”** Isaiah 53:5 had rendered correctly earlier in the same audit. This is an availability failure, independently of the repaired content. Broad navigation stopped after these errors; one final Psalm 3 chapter request succeeded.

## Production failures

| URL | Actual result | Evidence |
| --- | --- | --- |
| https://openartha.rittmang.xyz/bible/ISA/53/5 | Initially complete. Later request returned Error 1102 at 06:13:11 UTC, Ray `a5b4590d4ea76807`. | [Initial successful page](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/isa-53-5-initial-desktop.png), [later error](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/isa-53-5-desktop.png) |
| https://openartha.rittmang.xyz/bible/ECC/12/13 | Error 1102 at 06:13:12 UTC, Ray `a5b4592ea98a6807`. No usable verse page on this attempt. | [Error screenshot](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/ecc-12-13-desktop.png) |

These were normal serial browser navigations, with no load generator, automated concurrency within this reviewer, or HTTP crawl. The other independent reviewers were inspecting their own tabs. The audit does not identify the underlying Cloudflare resource-limit cause. It does not justify a billing change.

## Regressions checked

| Earlier issue | Current observed result | Evidence |
| --- | --- | --- |
| Isaiah 53:5 missing Hebrew glyph boxes and lost Roman waw | Successful initial screenshot shows pointed Hebrew without the earlier X-box placeholders. Roman reads `mēʿăwōnōṯênû`, retaining the `w`. The later 1102 remains separately recorded. | [Initial Isaiah page](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/isa-53-5-initial-desktop.png) |
| Daniel 2:4 / 2:5 unvocalized written forms used as the reading aid | Main source is visibly labelled `qere (read) witness`. Roman includes `ləʿaḇəḏāḵə` and `ləḵaśədāʾê`; the old consonant-only forms are no longer the preferred reading. The source-backed choice is explained; written witnesses remain separately available. | [Daniel 2:4](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/dan-2-4-desktop.png), [Daniel 2:5](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/dan-2-5-desktop.png) |
| Ruth 3:12 empty qere | Main preferred witness and Roman omit the source's empty reading, with an explanatory qere note and a collapsed alternate ketiv witness. No whole verse layer is empty. DOM contains empty alternate-body strings only because that disclosure is collapsed. | [Ruth 3:12](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/rut-3-12-desktop.png) |
| Numbers 26:1 missing original/Roman boundary mapping | Both layers are now present under `OSHB/WLC — explicitly mapped Hebrew boundary readings`, with the joined source references disclosed. English includes “After the plague” and the command to Moses and Eleazar. | [Numbers 26:1](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/num-26-1-desktop.png) |
| Psalm 3 superscription absent | Separate `PSALM HEADING · UNNUMBERED` block appears before numbered verse 1 on both detail and chapter pages, with Hebrew, Roman and English. Its source reference PSA/3/1 is distinguished from WEB verse 1's PSA/3/2. | [Detail](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-1-desktop.png), [chapter desktop](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-chapter-desktop.png), [390px heading](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-chapter-mobile-top.png) |
| Psalm 119 alphabetic heading absent | Verse 119:1 now displays the separate unnumbered `ALEPH` heading above the Hebrew/Roman/English body. This does not certify every later alphabetic heading. | [Psalm 119:1](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-119-1-desktop.png) |
| Psalm 3:2 `God.”Selah.` word join | English visibly puts `Selah.` on its own line on the detail page and chapter card. | [Detail](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-2-desktop.png), [mobile cards 1–2](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-chapter-mobile-verses-1-2.png) |
| Mixed Hebrew/Aramaic presented without explanation | Genesis 31:47 is still headed `HEBREW`, but its adjacent source note now explicitly says source morphology identifies both Hebrew and Aramaic. Daniel 2:4's main heading remains Hebrew; Daniel 2:5 is labelled Aramaic. This is a language-label limitation, not missing script content. | [Genesis 31:47](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/gen-31-47-desktop.png) |

## Narrow-screen and chapter inspection

The actual browser CSS viewport was resized to **390 × 844**; page evaluation confirmed `innerWidth=390`, `innerHeight=844`, and document width 390. These are responsive screenshots, not desktop crops.

Psalm 3's unnumbered title and all eight numbered cards were actually inspected across six narrow screenshots. Hebrew vowel/cantillation marks render, Roman and English wrap, and final verse 8 is followed by chapter navigation. No visible missing glyph box or clipped verse body was found in those cards. DOM measurement also found no horizontal or vertical clipping in the nine Hebrew/Roman pairs, including the heading. Desktop reflow of the same loaded page shows two columns comparable to the Gita chapter page.

- [Cards 1–2](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-chapter-mobile-verses-1-2.png)
- [Cards 3–4](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-chapter-mobile-verses-3-4.png)
- [Cards 5–6](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-chapter-mobile-verses-5-6.png)
- [Cards 7–8](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-chapter-mobile-verses-7-8.png)
- [Complete verse 8 and chapter navigation](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/psa-3-chapter-mobile-verse-8-end.png)

Source morpheme slashes and section/pause signs remain visible in Hebrew and some Roman aids. For example Numbers 26:1's Roman retains a terminal `p̄` in `hamagēp̄āhp̄` corresponding to the source's paragraph marker, and Psalm 3 has `|` pause markers. These do not represent missing content; the machine-derived aids remain a graphemic transcription rather than an independently certified pronunciation guide. A cleaner pronunciation display remains editorial work.

## Interpretations and limits

All thirteen successful Bible detail pages with full DOM captures contain a real `COMMENTARY · ENGLISH` article attributed to Matthew Henry, alongside WEB and KJV translation articles. The initially successful Isaiah page likewise contains its Matthew Henry passage and source range. That confirms imported content is delivered by the live page, beyond empty interpretation headings. The audit stopped before scrolling each commentary body into screenshots, so **this report does not certify visual layout throughout every interpretation**. The much larger selection of independent Gita commentaries also remains a real editorial-coverage difference.

The interrupted scope leaves Ecclesiastes 12:13's waw regression, the full Psalm 119 chapter and continuation links, Genesis 1 / Daniel 2 / Numbers 26 chapter views, mobile detail views, and all-verse linguistic accuracy unverified by this reviewer. Successful screenshots are samples, not corpus-wide proof of accurate language alignment, vowel interpretation, or pronunciation.

## Inventory and method

- **18 unique URLs attempted:** Gita detail 1:1 and chapter 1; 15 Bible detail URLs; Psalm 3 chapter.
- **14 distinct Bible detail URLs rendered successfully:** GEN 1:1, 1:2, 31:47, 31:55; EXO 20:2; NUM 26:1; RUT 1:1, 3:12; PSA 3:1, 3:2, 119:1; DAN 2:4, 2:5; ISA 53:5 initially. ECC 12:13 did not render. ISA 53:5 failed on a subsequent request.
- **25 retained browser screenshots**, excluding five derivative contact sheets. Desktop screenshots were inspected directly or in the five contact sheets; all six retained narrow screenshots were inspected directly. A few initial smooth-scroll captures were superseded by screenshots using instantaneous scroll positions; only the corrected retained files above are evidence.
- Current T3 `preview_status`, private `preview_open(reuseExistingTab:false)`, `preview_navigate`, `preview_evaluate`, `preview_resize`, and `preview_snapshot` were used. Screenshots succeeded; no fallback browser was used. Only my own tab was controlled, then closed.
- [Rendered DOM evidence and initial Isaiah snapshot](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/dom-evidence.json). Gita 1:1's first DOM extraction did not return its expected value; its saved screenshot was nevertheless successfully inspected. No content conclusions rely on that missing extraction.

