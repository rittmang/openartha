# Independent post-B2 Bible Greek and additional-book visual audit

Result: **PASS for the sampled primary reading layers, mobile wrapping and live route availability. A blanket claim that every displayed reading is complete would still be inaccurate: the retained frozen WEB comparison at 2 Esdras 7:36 has its known missing noun.**

Target: https://openartha.rittmang.xyz. Audit completed 2026-11-17T05:22:03.869Z. This is a fresh independent review after the reported deployment `d71d650b-82ba-4bd4-b9e9-251318b0edd9`; it does not infer browser success from publication or HTTP-test reports. The current user explicitly requested independent browser inspection, authorizing this read-only exception to the repository's usual browser/post-deployment restriction. No app, corpus, hosted database, bucket, deployment or billing setting was changed.

## Exact scope and method

One separate T3 preview tab was opened with `reuseExistingTab=false`; every browser action used only that returned tab ID. The actual returned screenshots were inspected. Same-page rendered DOM and Navigation Timing supplemented the visual review; no curl, web fetch, independent browser automation or direct production API requests were used.

- **14 distinct Bible detail URLs**, of which **13 non-omitted readings** displayed original/transmitted witness, Roman aid and WEB English; the fourteenth is an explicit WEB omission.
- **One distinct Bible chapter URL**, Matthew 17, at desktop and mobile.
- **15 distinct Bible URLs, 21 Bible page visits**, retaining direct requests, repeats and link clicks. Including the Gita baseline: **16 distinct URLs and 22 visits**.
- **68 retained PNG screenshots**. Four are labelled interim tooling/scroll attempts and are not used as proof of their intended sections. A single invalid CSS-selector click was a preview-tool error, not an application failure; a later snapshot-ref click successfully opened the witness.
- Initial baseline/sample: 1280px CSS width; its screenshot was clipped by the preview panel. Complete-width desktop captures therefore used a verified **960 × 1000 CSS viewport**. Mobile used a verified **390 × 1000 CSS viewport**. Raster scale differs from CSS dimensions. Mobile `innerWidth` and document `scrollWidth` both measured 390.
- Gita 1:1 supplied the visual baseline: dedicated verse title, original, Roman/IAST, English, interpretations and source trail.
- All required primary-layer samples were scrolled through their endings. Matthew 6:13's long actual commentary was captured in overlapping desktop views to its end; its mobile ending was also inspected. Additional commentary endings were inspected for Matthew 5:44, John 5:3–4 and John 8:1/11. This is not a claim that every paragraph of every interpretation on every route was visually read.

[Raw observations and screenshot inventory](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/browser-observations.json) preserve every observed navigation, browser status, rendered text and image provenance. All listed Bible visits returned browser Navigation Timing responseStatus **200**, and actual page bodies were checked for real reading content or the expected omission message.

## Routes actually inspected

Durations below are browser Navigation Timing milliseconds, including cache visits; they are observations, not latency guarantees. All routes share the live origin above.

| Route | CSS viewport / navigation duration | Visual result |
| --- | --- | --- |
| /bible/MAT/5/44 | 1280: 287.9 ms; 960 revisit: 219.9 ms | Preferred Greek and Roman retain blessing/do-good and mistreatment/persecution clauses. WEB English complete through “persecute you,”. Actual Matthew Henry commentary ends normally. |
| /bible/MAT/6/13 | 960: 425.7 ms; 390: 256.1 ms | Greek/Roman include the doxology through Amen; WEB retains Kingdom/power/glory ending. Long commentary and mobile endings render. Expanded SBL comparison is separately attributed and legitimately lacks the Byzantine doxology. |
| /bible/MAT/6/9 | 960: 193.7 ms | Roman starts `hoytōs`, retaining repaired rough-breathing order; Greek, Roman and English finish visibly. |
| /bible/JHN/5/3 | 960: 257.0 ms; PREVIOUS-link return: 27.9 ms | Greek/Roman and WEB retain the water-motion clause. Actual commentary ending present. |
| /bible/JHN/5/4 | 960: 218.3 ms | Formerly 1102-failing route loads via actual NEXT click; angel/water/healing clauses are present in Greek/Roman/English through their ends. |
| /bible/JHN/7/53 | 960: 321.9 ms | Formerly failed route now has complete short Greek/Roman/English reading. |
| /bible/JHN/8/1 | 960: 244.0 ms | Formerly failed route now has Mount-of-Olives Greek/Roman/English and commentary ending. |
| /bible/JHN/8/11 | 960: 243.0 ms | Formerly failed route now has Greek/Roman/English through “sin no more” and commentary ending. |
| /bible/TOB/1/1 | 960: 343.6 ms; 390: 217.0 ms | Formerly failed additional-book route displays Brenton Greek surviving witness, matching Roman body and WEB genealogy ending Naphtali. Attribution explicitly describes surviving witness limits. |
| /bible/2ES/7/36 | 960: 64.9 ms; 390: 157.6 ms | Explicit transmitted Latin/Bensly label, complete Latin/Roman and preferred current WEB “The furnace of hell will be shown” present. Frozen comparison defect remains below. |
| /bible/ACT/19/40 | 960: 377.2 ms | Former shifted-boundary problem now has distinct populated preferred Greek/Roman/English ending at the commotion/account clause. |
| /bible/ACT/19/41 | 960: 318.9 ms | Separate Greek/Roman/English dismissal-of-assembly sentence; previous verse was not copied wholesale into this reference. |
| /bible/ACT/8/37 | 960: 245.0 ms | Expected genuine WEB omission: explicit omitted-source messages. KJV alternate and commentary remain identified below; no invented primary Greek was substituted. |
| /bible/MAT/17/21 | 960: 230.8 ms | Opened by clicking actual chapter card link; formerly blank Greek/Roman now contain prayer/fasting text and populated English. |
| /bible/MAT/17 | 960: 273.0 ms; 390: 431.3 ms | 27 rendered chapter cards. Top cards and repaired 17:21 card visually inspected; mobile last 17:27 card was inspected through all three endings and Read verse link. No chapter-card clipping observed. |

Actual internal reader interactions succeeded: **NEXT John 5:3 → 5:4**, **PREVIOUS John 5:4 → 5:3**, and **Matthew 17 chapter card → 17:21 detail**. These were browser clicks, not URL-only substitutes.

## Screenshot evidence

- [Matthew 5:44 Roman and English, settled scroll](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/mat5-44-desktop-roman-english-settled.png).
- [Matthew 6:13 complete principal Roman/English](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/mat6-13-desktop-roman-english.png).
- [Matthew 6:13 commentary ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/mat6-13-desktop-commentary-1.png).
- [Matthew 6:9 repaired Roman prefix](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/mat6-9-desktop-roman-english.png).
- [Formerly failing John 5:4 after NEXT click](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/jhn5-4-desktop-original-after-next.png).
- [John 5:4 English ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/jhn5-4-desktop-english-end.png).
- [Tobit at 390px, complete Greek witness](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/tob1-1-mobile-original-end.png).
- [Tobit at 390px, complete WEB ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/tob1-1-mobile-english-end.png).
- [2 Esdras at 390px, transmitted-Latin label](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/2es7-36-mobile-original-end.png).
- [2 Esdras at 390px, complete preferred current English](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/2es7-36-mobile-english-end.png).
- [Matthew 6:13 at 390px, expanded separate SBL witness](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/mat6-13-mobile-sbl-witness-expanded.png).
- [Matthew 17:21 repaired chapter card at 390px](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/mat17-21-mobile-chapter-card.png).
- [Matthew 17:27 final chapter card, all endings at 390px](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/mat17-27-mobile-last-card.png).
- [Acts 8:37 intentional omission](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/act8-37-omitted-desktop-top.png).

## Resource reliability observed

**Zero Cloudflare 1102 pages, zero “temporarily unavailable” fallbacks, zero failed Bible navigations in 21 visits.** Previously failing John 5:4, John 7:53, John 8:1/11 and Tobit 1:1 all rendered actual readings. Observed Bible navigation durations ranged **27.9–431.3 ms**. The parent captured independent Worker diagnostics during the review; this report makes no CPU claim from navigation time.

These successful samples support that the previous ordinary-reader resource failure is no longer reproduced after the B2 deployment. They do not establish that a 1102 can never occur, certify all API/search paths, or constitute a load test.

## Remaining objections and edition limits

1. **Known frozen WEB comparison defect remains visibly exposed at 2 Esdras 7:36.** The preferred current WEB is complete, while the lower preserved comparison still reads “and the furnace of / shall be showed,” lacking its noun. That particular card is labelled simply “World English Bible” and editorial review pending; the historical-edition explanation is higher up beside the preferred current edition. This is not B2 truncation or a blank preferred layer. It is still an incomplete displayed alternate and should not be described as fully fixed. [Direct labelled-card mobile evidence](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/greek/2es7-36-mobile-retained-frozen-defect.png).
2. **Some retained import notes are stale or confusing.** The KJV comparison at Acts 19:40–41 says whole-verse original/Roman alignment awaits review, while the separately attributed preferred Byzantine layers above are now populated. At genuine omitted Acts 8:37, the Roman slot says “not yet available,” and a KJV comparison note says WEB English remains available despite the main edition's explicit omission. These notes do not hide primary data, but can make intended edition limits look like unfinished imports.
3. Tobit 1:1 and 2 Esdras 7:36 have translations/source notes without independent additional-book commentary; the audit does not certify Gita's commentary breadth. The Latin is accurately presented as a transmitted witness, not a surviving lost-language original. Shorter critical Greek is a separate witness, not an empty substring of the preferred text. Genuine WEB omissions remain intentional.
4. This review establishes sampled rendered presence, obvious phrase endings, glyph rendering and wrapping. It does not certify expert Greek/Latin transliteration or pronunciation accuracy across the corpus.

The isolated audit tab was closed at completion. No further coverage was inferred from routes that were not visited.

