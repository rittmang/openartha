# Independent post-B2 Bible Hebrew/Aramaic visual audit

November 16, 2026 Pacific / November 17 UTC, approximately 05:13–05:19 UTC. Reviewer: `visual_hebrew_b2`. Live target: https://openartha.rittmang.xyz. Deployed version supplied for this audit: `d71d650b-82ba-4bd4-b9e9-251318b0edd9`.

## Independent verdict

**Sampled primary reading layers and availability pass. A claim that every reading-aid and responsive defect is resolved would be too broad.** All seven distinct Bible detail references inspected have populated original/source-witness, Roman and WEB English layers. No Cloudflare 1102 page or HTTP-200 unavailable fallback appeared in any of my **15 Bible navigations**, including three Isaiah 53:5 visits and two Ecclesiastes 12:13 visits. The Gita comparison was a sixteenth successful navigation. There were 13 distinct URLs overall, including the four Psalm 119 pagination URLs.

Two smaller defects remain: Numbers 26:1 still transliterates a paragraph marker as a terminal `p̄`; Psalm 119:176's previous/next row overflows a 390px screen. Neither removes its main verse layers. This is an independent visual sample, not exhaustive linguistic certification or proof that resource failures can never occur.

The user's current explicit request authorizes this scoped browser audit despite AGENTS.md's older default prohibition. No application, corpus, hosted database, infrastructure, billing or deployment changes were made. Only this report and local browser evidence were written.

## Actual content observations

| Sample | Result |
| --- | --- |
| [Isaiah 53:5](https://openartha.rittmang.xyz/bible/ISA/53/5) | Pointed Hebrew renders without earlier box glyphs. Roman retains `mēʿăwōnōṯênû` and the complete ending `nirəpāʾ-lānû.` WEB ends “and by his wounds we are healed.” Desktop and 390px screenshots show the layers and final English line. |
| [Daniel 2:4](https://openartha.rittmang.xyz/bible/DAN/2/4) | Preferred original is attributed to the qere read witness. Roman includes `ləʿaḇəḏāḵə`; original and Roman have full visible endings. English request for dream and interpretation is complete. |
| [Daniel 2:5](https://openartha.rittmang.xyz/bible/DAN/2/5) | Actual Next link from 2:4 succeeds. Aramaic/qere source and Roman are populated, including `ləḵaśədāʾê` and ending `yitəśāmûn.` Rendered English includes the clause through “made a dunghill.” |
| [Numbers 26:1](https://openartha.rittmang.xyz/bible/NUM/26/1) | Formerly missing boundary-mapped original/Roman are present. NUM/25/19 + NUM/26/1 mapping is disclosed. English includes “After the plague” and the command to Moses/Eleazar. **Residual pronunciation defect:** `hamagēp̄āhp̄` still has terminal `p̄` from source paragraph marker פ. |
| [Ecclesiastes 12:13](https://openartha.rittmang.xyz/bible/ECC/12/13) | Hebrew/Roman have full endings; Roman retains `miṣəwōṯāyw`. WEB ends “the whole duty of man.” Both navigations succeed. Main layers fit 390px; full Matthew Henry commentary scrolled through on desktop. |
| [Nehemiah 7:68](https://openartha.rittmang.xyz/bible/NEH/7/68) | All layers contain 736 horses / 245 mules. Source is correctly labelled Latin and explains selected Hebrew/Greek witnesses omit the clause. Roman repeats Latin, which already uses Roman letters; it is not a reconstructed Hebrew original. |
| [Psalm 119:176](https://openartha.rittmang.xyz/bible/PSA/119/176) | Actual Read verse link from final chapter page succeeds. At 390px, Hebrew/Roman/English display through full endings. Full Matthew Henry commentary was visually inspected across three overlapping screenshots through “Happy those who live in such delightful exercises.” Main text has no clipping or glyph boxes. Navigation row overflows, as described below. |

Daniel 2:4 remains headed “Hebrew” although its source/translation notes identify the mixed Hebrew/Aramaic context. This is a language-label simplification. Retained ketiv comparisons are separately collapsed, not blank main layers.

Every inspected detail page has real WEB/KJV translation articles and attributed Matthew Henry commentary in its rendered DOM. Full commentary was visually scrolled for Ecclesiastes 12:13 on desktop and Psalm 119:176 at 390px; this does not certify every commentary's typography. Bible still has fewer independent commentaries than Gita's 30 readings.

## Chapters, navigation and narrow layouts

[Psalm 3](https://openartha.rittmang.xyz/bible/PSA/3) has a separate **PSALM HEADING · UNNUMBERED**, with Hebrew/Roman/English before numbered verse 1. All eight numbered cards were actually inspected at **390×844** across overlapping screenshots. Every card has original/Roman/English; combining marks render; verse 8 is followed by chapter navigation. `Selah.` remains separated. Document width is 390; no original/Roman paragraph measured wider or taller than its content box. No duplicate numbered card appeared.

[Psalm 119](https://openartha.rittmang.xyz/bible/PSA/119) has ALEPH as a separate heading, a stated 176-verse total and explicit continuation. I clicked all three Continue reading links. Four pages contain **1–50, 51–100, 101–150 and 151–176**, exactly 176 unique consecutive rendered card references without duplicates across boundaries. Screenshots confirm first-page ALEPH, each continuation's first verse and complete final card 176. This does not mean all 176 cards were visually read. I then clicked the final Read verse link and inspected its detail page.

The last continuation took **5,834.3ms**, returning the full page with HTTP 200. Other navigations ranged from 54.4 to 684.6ms. The slow request remains in the log; it was not retried or discarded. No error or unavailable fallback appeared.

**Narrow navigation defect:** at Psalm 119:176, `innerWidth=390` but document width is 403. The Next anchor extends from x=224.85 to **403.56**, visibly clipping its right border. Main Hebrew/Roman/English sections have no internal overflow. [Screenshot](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-119-176-mobile-navigation-overflow.png). Long reference labels need wrapping or stacked navigation.

## Evidence

**43 actual browser screenshots** remain in [the Hebrew evidence directory](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew). Selected evidence:

- [Numbers original/Roman marker](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/num-26-1-desktop-original-roman.png)
- [Daniel qere and complete Roman ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/dan-2-5-desktop-original.png)
- [Psalm 3 heading](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-3-mobile-heading.png), [verse 8](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-3-mobile-verse-8.png)
- [Psalm 119 final continuation](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-119-mobile-page-4-top.png), [last card](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-119-mobile-verse-176.png)
- [119:176 original](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-119-176-mobile-original.png), [Roman/English](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-119-176-mobile-roman-english.png)
- [119:176 commentary beginning](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-119-176-mobile-commentary-start.png), [middle](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-119-176-mobile-commentary-middle.png), [end](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/psa-119-176-mobile-commentary-end.png)
- [Isaiah complete mobile English ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/isa-53-5-mobile-english-ending.png)
- [Rendered DOM, exact continuation URLs, per-attempt times and complete card inventory](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/hebrew/browser-evidence.json)

Each row below was an actual successful navigation. Resizing/screenshot observations do not add navigation counts. Times are browser PerformanceNavigationTiming durations, not Worker CPU.

| # | Actual URL | CSS viewport | HTTP | Duration ms |
| --- | --- | --- | --- | --- |
| 1 | [/gita/1/1](https://openartha.rittmang.xyz/gita/1/1) | 1280×800 | 200 | 620.7 |
| 2 | [/bible/ISA/53/5](https://openartha.rittmang.xyz/bible/ISA/53/5) | 1280×800 | 200 | 624.8 |
| 3 | [/bible/DAN/2/4](https://openartha.rittmang.xyz/bible/DAN/2/4) | 900×800 | 200 | 684.6 |
| 4 | [/bible/DAN/2/5](https://openartha.rittmang.xyz/bible/DAN/2/5) | 900×800 | 200 | 434.7 |
| 5 | [/bible/NUM/26/1](https://openartha.rittmang.xyz/bible/NUM/26/1) | 900×800 | 200 | 236.2 |
| 6 | [/bible/ECC/12/13](https://openartha.rittmang.xyz/bible/ECC/12/13) | 900×800 | 200 | 453.2 |
| 7 | [/bible/NEH/7/68](https://openartha.rittmang.xyz/bible/NEH/7/68) | 900×800 | 200 | 100.6 |
| 8 | [/bible/PSA/3](https://openartha.rittmang.xyz/bible/PSA/3) | 900×800 | 200 | 79.6 |
| 9 | [/bible/PSA/119](https://openartha.rittmang.xyz/bible/PSA/119) | 390×844 | 200 | 505.4 |
| 10 | [/bible/PSA/119 (continuation)](https://openartha.rittmang.xyz/bible/PSA/119?cursor=eyJ2IjoxLCJjb250ZXh0IjoiMThhZjU3OTg2MDNiMWExYzg4N2E4MmQyYTdhMGEwMmNhNWVjZjEyNzNhZDcwY2I5NmEyYmU0ODI4OWNhNWQ3OCIsInBvc2l0aW9uIjpbNTBdfQ) | 390×844 | 200 | 269.2 |
| 11 | [/bible/PSA/119 (continuation)](https://openartha.rittmang.xyz/bible/PSA/119?cursor=eyJ2IjoxLCJjb250ZXh0IjoiMThhZjU3OTg2MDNiMWExYzg4N2E4MmQyYTdhMGEwMmNhNWVjZjEyNzNhZDcwY2I5NmEyYmU0ODI4OWNhNWQ3OCIsInBvc2l0aW9uIjpbMTAwXX0) | 390×844 | 200 | 440.9 |
| 12 | [/bible/PSA/119 (continuation)](https://openartha.rittmang.xyz/bible/PSA/119?cursor=eyJ2IjoxLCJjb250ZXh0IjoiMThhZjU3OTg2MDNiMWExYzg4N2E4MmQyYTdhMGEwMmNhNWVjZjEyNzNhZDcwY2I5NmEyYmU0ODI4OWNhNWQ3OCIsInBvc2l0aW9uIjpbMTUwXX0) | 390×844 | 200 | 5834.3 |
| 13 | [/bible/PSA/119/176](https://openartha.rittmang.xyz/bible/PSA/119/176) | 390×844 | 200 | 289.3 |
| 14 | [/bible/ISA/53/5](https://openartha.rittmang.xyz/bible/ISA/53/5) | 900×800 | 200 | 54.4 |
| 15 | [/bible/ECC/12/13](https://openartha.rittmang.xyz/bible/ECC/12/13) | 900×800 | 200 | 66.6 |
| 16 | [/bible/ISA/53/5](https://openartha.rittmang.xyz/bible/ISA/53/5) | 390×844 | 200 | 72.3 |

## Method and limits

I used preview_status, a new preview_open(reuseExistingTab=false), and only that returned tab's navigate/evaluate/resize/snapshot/act operations. Actual screenshot images were inspected; DOM extraction supplemented them. No curl, direct fetch, alternative browser or page-content mutation was used. Initial 1280px screenshot capture was cropped by the browser surface despite DOM reporting that viewport, so retained full-width desktop Bible evidence uses verified **900×800** CSS pixels. Narrow evidence uses verified **390×844**, not a desktop crop. Gita baseline was 1280×800.

One tool-side CSS-selector rejection prevented an attempted Psalm 3 verse-8 click from navigating; this is explicitly recorded as a non-navigation. Psalm 119 pagination used current snapshot accessibility refs; final Read verse used visible link coordinates. Neither that rejected action nor an oversized initial Gita DOM extraction was an application failure. My tab was closed at finish; other reviewers' tabs were untouched.

No missing main layer, 1102 or unavailable fallback was seen. This supports sampled B2-release behavior, not an availability guarantee or all-corpus pronunciation certification. Numbers' paragraph-marker transcription and narrow previous/next overflow remain open defects. Source-witness choices and fewer commentaries remain editorial limitations. This audit did not compare every verse with critical editions or exercise all dynamic search/API routes, global load or daily Workers quotas.

