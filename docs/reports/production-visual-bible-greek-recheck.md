# Independent production Bible Greek and additional-book visual recheck

Status: **sampled Greek reading regressions are repaired, but the public site cannot receive a clean confirmation: intermittent Cloudflare 1102 errors interrupted the broader audit.**

Audited the deployed site at https://openartha.rittmang.xyz on 2026-11-16 UTC (2026-11-15 Pacific). This was an independent read-only review, expressly authorized by the user's current browser/subagent request. No code, database data, credentials, billing settings or deployment was changed.

## Method and evidence limits

I used one newly opened, isolated T3 browser tab and its returned tab ID; no other reviewer or human tabs were driven. The current T3 preview tools worked, including screenshot capture, so no alternative browser was used. I actually inspected the screenshots returned by the browser tool, alongside the full rendered main text and section hierarchy read from that same live browser.

The Gita 1:1 baseline was visually inspected at 1280 × 800 CSS pixels. Bible detail screenshots were captured at 1280px CSS width after requesting a 1280 × 1800 viewport; captured PNGs are 1280 × 1754. The browser reported innerWidth and document scrollWidth both 1280 on these samples. After a controlled recovery request, 2 Esdras 7:36 and Matthew chapter 17 were also actually inspected at a **true 390 × 1000 CSS viewport**, with innerWidth and document scrollWidth both 390. These screenshots are viewport captures, not full-page screenshots of the long commentary area.

In total **11 distinct Bible verse pages and one chapter page successfully rendered**. Ten detail samples have Greek/Roman/English; the eleventh has explicitly transmitted Latin/Roman/current English. **Five distinct Bible routes failed during the outage**, with one repeat request to John 5:4 also failing. A controlled later request recovered 2 Esdras 7:36; one additional chapter request then succeeded. All returned screenshots were actually viewed. There are **28 saved PNGs** (including baseline and supplemental captures) and 26 structured capture records. The list below distinguishes content verified by screenshots from sections read only as rendered DOM. Most additional-book and shifted-boundary checks remain incomplete.

Raw browser observations and screenshots are stored under [the evidence directory](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek), with a [JSON observation inventory](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/browser-observations.json).

## Repaired regressions actually observed

| Live page | Independent observation |
| --- | --- |
| [John 1:1](https://openartha.rittmang.xyz/bible/JHN/1/1) | Complete-looking Greek, corresponding Roman body, and WEB English all render in the expected Gita-like hierarchy. |
| [Matthew 6:9](https://openartha.rittmang.xyz/bible/MAT/6/9) | Roman starts `hoytōs`, repairing the earlier `ohytōs` rough-breathing ordering bug. Greek and Roman diacritics render without glyph boxes in this sample. |
| [Matthew 6:13](https://openartha.rittmang.xyz/bible/MAT/6/13) | Preferred Robinson–Pierpont Greek now includes the doxology, visibly continuing through “ἡ δύναμις … ἡ δόξα … Ἀμήν.” Roman continues through the corresponding words. WEB English retains “For yours is the Kingdom, the power, and the glory forever. Amen.” |
| [Matthew 5:44](https://openartha.rittmang.xyz/bible/MAT/5/44) | Greek/Roman visibly include the blessing/do-good clauses missing from the former SBL-only display. English text is present in the rendered DOM; only its beginning fits this top screenshot. |
| [Matthew 17:21](https://openartha.rittmang.xyz/bible/MAT/17/21) | Formerly empty Greek/Roman slots now contain the prayer/fasting text. English is populated. |
| [Matthew 18:11](https://openartha.rittmang.xyz/bible/MAT/18/11) | Formerly empty Greek/Roman slots now contain the Son-of-Man saving-the-lost reading. English is populated. |
| [Mark 7:16](https://openartha.rittmang.xyz/bible/MRK/7/16) | All three layers render, including the “ears to hear” reading. |
| [Mark 9:44](https://openartha.rittmang.xyz/bible/MRK/9/44) | All three layers render, including the worm/fire reading. |
| [Mark 16:9](https://openartha.rittmang.xyz/bible/MRK/16/9) | All three layers render. Main preferred witness has a continuous reading rather than critical-edition apparatus mixed into the primary Roman body. |
| [John 5:3](https://openartha.rittmang.xyz/bible/JHN/5/3) | Greek and Roman visibly continue to the water-motion clause, corresponding to WEB “waiting for the moving of the water.” |
| [2 Esdras 7:36](https://openartha.rittmang.xyz/bible/2ES/7/36) | Recovery sample: explicitly attributed surviving **Latin transmitted IV Esdras — Bensly 1875 restored fragment**, Roman body, and full current WEB English including “The furnace of hell will be shown” render. Original-language survival limits are stated beside the Latin. All three layers were visually inspected at desktop and 390px. |
| [Matthew chapter 17](https://openartha.rittmang.xyz/bible/MAT/17) | Recovery chapter sample: Gita-style cards display Greek, Roman, English and detail links. The chapter has 27 cards in the rendered DOM. The top cards and the formerly empty **17:21** card were visually inspected at desktop and 390px. All three 17:21 layers are populated and wrap within the card. |

The preferred Greek source is explicitly identified as **Robinson–Pierpont Byzantine Greek New Testament (2018)**. Its nearby note says it is a separate witness rather than asserting an exact word-for-word source relationship to WEB. A collapsed “Other textual witnesses / SBL Greek New Testament” control is present on applicable pages; this review did not expand it before the outage.

The full rendered DOM for Matthew 6:13 contains a genuine Matthew Henry commentary with the shared range label “Commentary on MAT 6:9–15 (KJV numbering),” an author/source trail, and WEB source notes. This was **DOM-verified, not visually inspected by scrolling the commentary section** before the availability failure. It confirms an actual commentary body exists in the live response, but does not establish Gita-comparable breadth or coverage across the additional books.

Representative screenshots:

- [Matthew 6:13, all three principal layers](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/mat6-13-desktop-full.png).
- [Matthew 6:9, corrected Roman prefix](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/mat6-9-desktop.png).
- [Matthew 17:21, formerly absent layers now present](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/mat17-21-desktop.png).
- [John 5:3, recovered closing clause](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/jhn5-3-desktop.png).
- [2 Esdras 7:36, complete preferred English](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/2es7-36-complete-english-desktop.png).
- [2 Esdras 7:36, 390px English](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/2es7-36-mobile-english.png).
- [Matthew 17:21 chapter card at 390px](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/mat17-21-chapter-card-mobile.png).

## Retained legacy comparison is still visibly incomplete

At **2 Esdras 7:36**, the preferred current WEB translation is complete. However, scrolling the interpretations area reveals the retained frozen WEB comparison reading **“and the furnace of / shall be showed”**, with the noun absent. The older card itself is labelled only “World English Bible” and “Source import checked; editorial review pending.” A note in the complete preferred translation above explains that the older frozen WEB remains retained for comparison.

This is preserved historical import content, rather than a missing word in the new preferred English or Latin. It is still a visibly incomplete alternate reading encountered by a reader. A clearer warning on that legacy card would help distinguish it from the current edition. The source trail also identifies the frozen WEB checksum, while the preferred current translation has a separately attributed trail in its own section.

[Retained old WEB comparison and source notes, actually inspected](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/2es7-36-retained-old-web-desktop.png).

There is no independent commentary on this additional-book sample: its interpretations area contains current/frozen translations and source notes. The sampled layout therefore does not establish Gita-level commentary breadth.

## Blocking production availability failure

Severity: **high**. At approximately **06:13 UTC**, the browser began receiving the full Cloudflare error page **“Error 1102 — Worker exceeded resource limits.”** These are unavailable application pages, not empty source-language records or intentional textual omissions.

| Route | Result and evidence |
| --- | --- |
| /bible/JHN/5/4 | Failed 06:13:10 UTC, ray `a5b459196fdd6807`. A second navigation failed 06:13:22 UTC, ray `a5b459717e366807`. |
| /bible/JHN/7/53 | Failed 06:13:23 UTC, ray `a5b45972de5b6807`. |
| /bible/JHN/8/1 | Failed 06:13:23 UTC, ray `a5b459741e6c6807`. |
| /bible/JHN/8/11 | Failed 06:13:23 UTC, ray `a5b459755e8a6807`. |
| /bible/TOB/1/1 | Still failed after saving notes, 06:14:00 UTC, ray `a5b45a5cede36807`. Browser body and title inspected; this particular initial navigation had no saved screenshot. |

[Initial John 5:4 failure screenshot](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/jhn5-4-desktop.png) and [retry screenshot](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/jhn5-4-retry-desktop.png).

Broad navigation stopped once multiple independent reviewers reported the same resource-limit failure. After saving notes, one controlled request to 2 Esdras 7:36 succeeded; a single Matthew 17 chapter request also succeeded, permitting the same-page narrow viewport and scrolling checks described above. This recovery makes the failure intermittent, and does not erase its repeated occurrence. An unavailable live route is not evidence that its stored source data is missing; it is nevertheless a release-level obstacle to confirming that users can reliably read it. This audit does not diagnose the exact Worker resource or recommend any paid plan change.

## Not verified because of the outage

These requested checks remain open: additional-book Greek such as Tobit/Sirach/Wisdom; transmitted Latin outside 2 Esdras 7:36, including Nehemiah 7:68; Acts' shifted boundaries; 1 John 5:7; Romans 14:24; 2 Corinthians 13:14; an explicit genuine omission sentinel; Sirach 1 chapter cards; Gita chapter comparison; Greek detail-page mobile layout; and visual scrolling through actual commentary bodies. John 5:4 and the failed John 7–8 routes were not successfully rechecked.

The successful samples support that the previously reported Greek omissions and the sampled rough-breathing bug were repaired. They do **not** justify a universal completeness, linguistic-accuracy, additional-book, mobile, or availability claim. My isolated browser tab was closed at completion.

